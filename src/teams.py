"""Team catalog: Hebrew names and aliases users can type to subscribe.

Matching is by normalized alias, so "ריאל", "ריאל מדריד" and "Real Madrid"
all resolve to the same team. `api_name` is the name API-Football uses,
used to match fixtures to subscriptions.
"""

TEAMS = [
    {"id": "real-madrid", "he": "ריאל מדריד", "api_name": "Real Madrid",
     "aliases": ["ריאל", "ריאל מדריד", "real madrid", "real"]},
    {"id": "barcelona", "he": "ברצלונה", "api_name": "Barcelona",
     "aliases": ["ברצלונה", "בארסה", "barcelona", "barca"]},
    {"id": "man-city", "he": "מנצ'סטר סיטי", "api_name": "Manchester City",
     "aliases": ["סיטי", "מנצסטר סיטי", "manchester city", "man city"]},
    {"id": "liverpool", "he": "ליברפול", "api_name": "Liverpool",
     "aliases": ["ליברפול", "liverpool"]},
    {"id": "arsenal", "he": "ארסנל", "api_name": "Arsenal",
     "aliases": ["ארסנל", "arsenal"]},
    {"id": "bayern", "he": "באיירן מינכן", "api_name": "Bayern Munich",
     "aliases": ["באיירן", "באיירן מינכן", "bayern"]},
    {"id": "psg", "he": "פריז סן ז'רמן", "api_name": "Paris Saint Germain",
     "aliases": ["פריז", "פסז", "psg", "paris"]},
    {"id": "inter", "he": "אינטר", "api_name": "Inter",
     "aliases": ["אינטר", "inter"]},
    {"id": "milan", "he": "מילאן", "api_name": "AC Milan",
     "aliases": ["מילאן", "milan", "ac milan"]},
    {"id": "juventus", "he": "יובנטוס", "api_name": "Juventus",
     "aliases": ["יובנטוס", "יובה", "juventus"]},
    {"id": "atletico", "he": "אתלטיקו מדריד", "api_name": "Atletico Madrid",
     "aliases": ["אתלטיקו", "אתלטיקו מדריד", "atletico"]},
    {"id": "dortmund", "he": "דורטמונד", "api_name": "Borussia Dortmund",
     "aliases": ["דורטמונד", "dortmund"]},
    {"id": "chelsea", "he": "צ'לסי", "api_name": "Chelsea",
     "aliases": ["צלסי", "chelsea"]},
    {"id": "newcastle", "he": "ניוקאסל", "api_name": "Newcastle",
     "aliases": ["ניוקאסל", "newcastle"]},
    {"id": "napoli", "he": "נאפולי", "api_name": "Napoli",
     "aliases": ["נאפולי", "napoli"]},
    {"id": "ajax", "he": "איאקס", "api_name": "Ajax",
     "aliases": ["איאקס", "ajax"]},
    {"id": "benfica", "he": "בנפיקה", "api_name": "Benfica",
     "aliases": ["בנפיקה", "benfica"]},
    {"id": "porto", "he": "פורטו", "api_name": "Porto",
     "aliases": ["פורטו", "porto"]},
    {"id": "celtic", "he": "סלטיק", "api_name": "Celtic",
     "aliases": ["סלטיק", "celtic"]},
    {"id": "maccabi-haifa", "he": "מכבי חיפה", "api_name": "Maccabi Haifa",
     "aliases": ["מכבי חיפה", "חיפה", "maccabi haifa"]},
]

_BY_ID = {t["id"]: t for t in TEAMS}


def _norm(text: str) -> str:
    return " ".join(text.strip().lower().replace("'", "").replace("׳", "").split())


_ALIAS_INDEX = {}
for _team in TEAMS:
    for _alias in _team["aliases"] + [_team["he"], _team["api_name"]]:
        _ALIAS_INDEX[_norm(_alias)] = _team["id"]


def find_team(text: str):
    """Resolve free text (Hebrew or English) to a team dict, or None."""
    team_id = _ALIAS_INDEX.get(_norm(text))
    return _BY_ID.get(team_id) if team_id else None


def team_by_id(team_id: str):
    return _BY_ID.get(team_id)


def team_id_for_api_name(api_name: str):
    """Map an API-Football team name to our team id, or None if unknown."""
    return _ALIAS_INDEX.get(_norm(api_name))
