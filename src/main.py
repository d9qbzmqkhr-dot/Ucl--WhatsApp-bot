"""Entry point.

  python3 -m src.main simulate   # fake match, prints messages (no keys)
  python3 -m src.main run        # live polling + WhatsApp sending
  python3 -m src.main webhook    # receive subscribe/unsubscribe messages

Live data comes from GOAL API by default (GOAL_API_KEY). Set
DATA_SOURCE=api-football to use the old API-Football client instead.
POLL_SECONDS overrides the in-match polling interval.
"""

import os
import sys
import time
from datetime import datetime, timezone

from . import messages
from .live_engine import LiveEngine
from .subscriptions import Subscriptions


def dispatch(events, subs, whatsapp):
    for event in events:
        text = messages.format_event(event)
        for phone in subs.subscribers_for_match(
                event.get("home_team_id"), event.get("away_team_id")):
            whatsapp.send_text(phone, text)


def simulate():
    from .whatsapp import ConsoleWhatsApp
    from .webhook import handle_incoming

    subs = Subscriptions(path="data/simulate-subscriptions.json")
    whatsapp = ConsoleWhatsApp()

    # Two users: one follows Real Madrid only, one follows both teams.
    for phone, text in [("972501111111", "ריאל מדריד"),
                        ("972502222222", "ריאל"),
                        ("972502222222", "ברצלונה"),
                        ("972503333333", "ליברפול")]:
        print(f"← {phone}: {text}")
        print("  " + handle_incoming(phone, text, subs))

    base = {"fixture_id": 1, "home": "Real Madrid", "away": "Barcelona",
            "home_team_id": "real-madrid", "away_team_id": "barcelona",
            "league": "ליגת האלופות",
            "home_goals": 0, "away_goals": 0, "events": []}
    timeline = [
        {**base, "status": "NS", "minute": None},
        {**base, "status": "1H", "minute": 1},
        {**base, "status": "1H", "minute": 23, "home_goals": 1,
         "events": [{"type": "Goal", "minute": 23, "player": "Mbappé"}]},
        {**base, "status": "HT", "minute": 45, "home_goals": 1,
         "events": [{"type": "Goal", "minute": 23, "player": "Mbappé"}]},
        {**base, "status": "2H", "minute": 46, "home_goals": 1,
         "events": [{"type": "Goal", "minute": 23, "player": "Mbappé"}]},
        {**base, "status": "2H", "minute": 67, "home_goals": 1, "away_goals": 1,
         "events": [{"type": "Goal", "minute": 23, "player": "Mbappé"},
                    {"type": "Goal", "minute": 67, "player": "Yamal"}]},
        {**base, "status": "FT", "minute": 90, "home_goals": 1, "away_goals": 1,
         "events": [{"type": "Goal", "minute": 23, "player": "Mbappé"},
                    {"type": "Goal", "minute": 67, "player": "Yamal"}]},
    ]
    engine = LiveEngine()
    for snapshot in timeline:
        dispatch(engine.update([snapshot]), subs, whatsapp)


def _confirm_finished(api, engine, subs, whatsapp, known, live_ids):
    """Full-time events for fixtures that disappeared from the live list.

    GOAL API live polling only returns matches still playing, so a
    fixture that vanishes is confirmed against recent results before
    a full-time message is sent. Unconfirmed fixtures stay in `known`
    and are retried on the next poll. Returns ids still unconfirmed.
    """
    disappeared = [fid for fid in known if fid not in live_ids]
    if not disappeared:
        return []
    # One results request per league with disappeared fixtures
    # confirms every finished fixture in that league at once.
    finals = {}
    for league_id in {known[fid].get("league_id") for fid in disappeared}:
        for snap in api.recent_results(league_id=league_id):
            if snap["status"] == "FT":
                finals[snap["fixture_id"]] = snap
    pending = []
    for fixture_id in disappeared:
        final = finals.get(fixture_id)
        if final is None:
            pending.append(fixture_id)
            continue
        dispatch(engine.update([final]), subs, whatsapp)
        del known[fixture_id]
    return pending


def _idle_sleep_seconds(api, poll_seconds):
    """Sleep until just before the next kickoff when nothing is live.

    Keeps daily requests low outside match windows: one fixtures check
    per followed league, then sleep (capped at 6 hours so schedule
    changes are picked up). Falls back to 30 minutes when the next
    kickoff is unknown.
    """
    from .goal_api import next_kickoff
    try:
        kickoff = next_kickoff(api.upcoming_fixtures())
    except Exception as exc:
        print(f"fixtures check error: {exc}")
        return 1800
    if kickoff is None:
        return 1800
    seconds = (kickoff - datetime.now(timezone.utc)).total_seconds() - 120
    return max(poll_seconds, min(seconds, 6 * 3600))


def run(poll_seconds=None):
    from .whatsapp import WhatsApp

    source = os.environ.get("DATA_SOURCE", "goal").lower()
    if poll_seconds is None:
        # 180s in-match respects even a 100 requests/day limit for one
        # match evening; raise/lower with POLL_SECONDS once the
        # enforced GOAL API limit is known.
        poll_seconds = int(os.environ.get("POLL_SECONDS", "180"))
    whatsapp = WhatsApp()
    subs = Subscriptions()
    engine = LiveEngine()

    if source == "api-football":
        from .api_football import ApiFootball
        api = ApiFootball()
        print("Polling Champions League live fixtures (API-Football)…")
        while True:
            try:
                fixtures = api.live_champions_league()
                for fixture in fixtures:
                    fixture["events"] = api.fixture_events(
                        fixture["fixture_id"])
                dispatch(engine.update(fixtures), subs, whatsapp)
            except Exception as exc:  # keep the loop alive on API hiccups
                print(f"poll error: {exc}")
            time.sleep(poll_seconds)

    from .goal_api import GoalApi
    from .leagues import LEAGUES
    api = GoalApi()
    known = {}  # fixture_id -> last live snapshot
    print("Polling live fixtures in "
          + ", ".join(league["he"] for league in LEAGUES)
          + " (GOAL API, one request per poll)…")
    while True:
        sleep = poll_seconds
        try:
            fixtures = api.live_matches()
            live_ids = {f["fixture_id"] for f in fixtures}
            dispatch(engine.update(fixtures), subs, whatsapp)
            for fixture in fixtures:
                known[fixture["fixture_id"]] = fixture
            pending = _confirm_finished(
                api, engine, subs, whatsapp, known, live_ids)
            if not fixtures and not pending:
                sleep = _idle_sleep_seconds(api, poll_seconds)
        except Exception as exc:  # keep the loop alive on API hiccups
            print(f"poll error: {exc}")
        time.sleep(sleep)


def webhook():
    from .whatsapp import WhatsApp
    from .webhook import serve
    serve(Subscriptions(), WhatsApp())


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "simulate"
    {"simulate": simulate, "run": run, "webhook": webhook}[command]()
