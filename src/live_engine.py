"""Live engine: diff consecutive fixture snapshots into events.

A snapshot is a dict:
{
  "fixture_id": 123, "home": "Real Madrid", "away": "Barcelona",
  "home_team_id": "real-madrid", "away_team_id": "barcelona",
  "league": "לה ליגה", "league_id": "<goal league id>",
  "status": "NS|1H|HT|2H|FT|...", "minute": 67,
  "home_goals": 2, "away_goals": 1,
  "events": [{"type": "Goal", "minute": 23, "player": "..."},
             {"type": "Card", "detail": "Red Card", "minute": 55, "player": "..."}]
}
"""

LIVE_STATUSES = {"1H", "HT", "2H", "ET", "P", "LIVE"}


def _base(fixture, kind):
    return {
        "kind": kind,
        "fixture_id": fixture["fixture_id"],
        "home": fixture["home"],
        "away": fixture["away"],
        "home_team_id": fixture.get("home_team_id"),
        "away_team_id": fixture.get("away_team_id"),
        "league": fixture.get("league"),
        "league_id": fixture.get("league_id"),
        "home_goals": fixture.get("home_goals") or 0,
        "away_goals": fixture.get("away_goals") or 0,
        "minute": fixture.get("minute"),
    }


def diff_fixture(old, new):
    """Events that happened between two snapshots of the same fixture."""
    events = []
    old_status = old.get("status") if old else None
    new_status = new.get("status")

    if old_status in (None, "NS") and new_status == "1H":
        events.append(_base(new, "kickoff"))
    if old_status == "1H" and new_status == "HT":
        events.append(_base(new, "halftime"))
    if old_status in ("HT", "1H") and new_status == "2H":
        # 1H -> 2H means the halftime window fell between two polls.
        events.append(_base(new, "second_half"))
    if old_status in LIVE_STATUSES and new_status in ("FT", "AET", "PEN"):
        events.append(_base(new, "fulltime"))

    # Goals: compare score, attach scorers from the event list when
    # available. A goal first seen at halftime/full time still counts,
    # as long as the previous snapshot was live.
    old_goals = ((old.get("home_goals") or 0) + (old.get("away_goals") or 0)) if old else 0
    new_goals = (new.get("home_goals") or 0) + (new.get("away_goals") or 0)
    if new_goals > old_goals and (new_status in LIVE_STATUSES
                                  or old_status in LIVE_STATUSES):
        old_goal_events = [e for e in (old or {}).get("events", [])
                           if e.get("type") == "Goal"]
        goal_events = [e for e in new.get("events", [])
                       if e.get("type") == "Goal"]
        # Goal events added since the last snapshot, in order, so two
        # goals between polls each get their own scorer and minute.
        fresh = goal_events[len(old_goal_events):]
        for index in range(new_goals - old_goals):
            event = _base(new, "goal")
            source = (fresh[index] if index < len(fresh)
                      else goal_events[-1] if goal_events else None)
            if source:
                event["minute"] = source.get("minute", event["minute"])
                event["scorer"] = source.get("player")
                event["assist"] = source.get("assist")
                # Score right after this goal ("1 - 0"), so several
                # goals in one poll are announced in match order.
                score = str(source.get("score") or "").replace(" ", "")
                if "-" in score:
                    home, _, away = score.partition("-")
                    if home.isdigit() and away.isdigit():
                        event["home_goals"] = int(home)
                        event["away_goals"] = int(away)
            events.append(event)

    # Cards: new yellow/red card events since last snapshot.
    def cards(fixture, color):
        if not fixture:
            return []
        return [e for e in fixture.get("events", [])
                if e.get("type") == "Card"
                and color in (e.get("detail") or "")]

    for color, kind in (("Yellow", "yellow_card"), ("Red", "red_card")):
        old_cards, new_cards = cards(old, color), cards(new, color)
        for card in new_cards[len(old_cards):]:
            event = _base(new, kind)
            event["minute"] = card.get("minute", event["minute"])
            event["player"] = card.get("player")
            events.append(event)

    # Send in match order when several changes land in one poll:
    # a late goal is announced before halftime/full time.
    rank = {"kickoff": 0, "second_half": 1, "goal": 2, "yellow_card": 3,
            "red_card": 3, "halftime": 4, "fulltime": 5}
    events.sort(key=lambda e: rank.get(e["kind"], 6))
    return events


class LiveEngine:
    """Keeps last snapshot per fixture; feed it fresh snapshots, get events."""

    def __init__(self):
        self._snapshots = {}

    def update(self, fixtures):
        events = []
        for fixture in fixtures:
            old = self._snapshots.get(fixture["fixture_id"])
            events.extend(diff_fixture(old, fixture))
            self._snapshots[fixture["fixture_id"]] = fixture
        return events
