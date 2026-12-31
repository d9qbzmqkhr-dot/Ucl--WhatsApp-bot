"""League configuration: the competitions the bot follows.

One entry per league: GOAL API league id (verified 2026-12-31,
season 2026/2027) and the Hebrew name shown in messages. To add a
league: find its id via GET /leagues on GOAL API, add an entry here,
and add its teams to teams.py with this league key in their
"leagues" list. Live filtering, full-time confirmation and the
next-kickoff sleep all read this list, so nothing else changes.
"""

LEAGUES = [
    {"key": "champions-league", "he": "ליגת האלופות",
     "goal_id": "cmr77dw3900f5rx06j05wgzv4"},
    {"key": "ligat-haal", "he": "ליגת העל",
     "goal_id": "cmr77dwbc00i0rx06adepi1hb"},
    {"key": "premier-league", "he": "הפרמייר ליג",
     "goal_id": "cmr77dvkr005nrx06lp7rvp49"},
    {"key": "la-liga", "he": "לה ליגה",
     "goal_id": "cmr77dvnt006nrx063v3w622e"},
]

LEAGUE_IDS = {league["goal_id"] for league in LEAGUES}
_BY_GOAL_ID = {league["goal_id"]: league for league in LEAGUES}
_BY_KEY = {league["key"]: league for league in LEAGUES}


def league_by_goal_id(goal_id):
    return _BY_GOAL_ID.get(goal_id)


def league_by_key(key):
    return _BY_KEY.get(key)


def league_hebrew_name(goal_id, fallback=None):
    league = _BY_GOAL_ID.get(goal_id)
    return league["he"] if league else fallback
