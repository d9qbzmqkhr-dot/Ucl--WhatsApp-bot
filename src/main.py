"""Entry point.

  python3 -m src.main simulate   # fake match, prints messages (no keys)
  python3 -m src.main run        # live polling + WhatsApp sending
  python3 -m src.main webhook    # receive subscribe/unsubscribe messages
"""

import sys
import time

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


def run(poll_seconds=45):
    from .api_football import ApiFootball
    from .whatsapp import WhatsApp

    api = ApiFootball()
    whatsapp = WhatsApp()
    subs = Subscriptions()
    engine = LiveEngine()
    print("Polling Champions League live fixtures…")
    while True:
        try:
            fixtures = api.live_champions_league()
            for fixture in fixtures:
                fixture["events"] = api.fixture_events(fixture["fixture_id"])
            dispatch(engine.update(fixtures), subs, whatsapp)
        except Exception as exc:  # keep the loop alive on API hiccups
            print(f"poll error: {exc}")
        time.sleep(poll_seconds)


def webhook():
    from .whatsapp import WhatsApp
    from .webhook import serve
    serve(Subscriptions(), WhatsApp())


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "simulate"
    {"simulate": simulate, "run": run, "webhook": webhook}[command]()
