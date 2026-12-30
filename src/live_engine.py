"""Live engine: diff consecutive fixture snapshots into events.

A snapshot is a dict:
{
  "fixture_id": 123, "home": "Real Madrid", "away": "Barcelona",
  "home_team_id": "real-madrid", "away_team_id": "barcelona",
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
    if old_status == "HT" and new_status == "2H":
        events.append(_base(new, "second_half"))
    if old_status in LIVE_STATUSES and new_status in ("FT", "AET", "PEN"):
        events.append(_base(new, "fulltime"))

    # Goals: compare score, attach scorer from the event list when available.
    old_goals = ((old.get("home_goals") or 0) + (old.get("away_goals") or 0)) if old else 0
    new_goals = (new.get("home_goals") or 0) + (new.get("away_goals") or 0)
    if new_goals > old_goals and new_status in LIVE_STATUSES:
        goal_events = [e for e in new.get("events", []) if e.get("type") == "Goal"]
        for _ in range(new_goals - old_goals):
            event = _base(new, "goal")
            if goal_events:
                latest = goal_events[-1]
                event["minute"] = latest.get("minute", event["minute"])
                event["scorer"] = latest.get("player")
            events.append(event)

    # Red cards: new red-card events since last snapshot.
    def reds(fixture):
        if not fixture:
            return []
        return [e for e in fixture.get("events", [])
                if e.get("type") == "Card" and "Red" in (e.get("detail") or "")]

    old_reds, new_reds = reds(old), reds(new)
    for red in new_reds[len(old_reds):]:
        event = _base(new, "red_card")
        event["minute"] = red.get("minute", event["minute"])
        event["player"] = red.get("player")
        events.append(event)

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
