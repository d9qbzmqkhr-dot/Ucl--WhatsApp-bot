"""Team catalog: Hebrew names and aliases users can type to subscribe.

Matching is by normalized alias, so "ריאל", "ריאל מדריד" and "Real Madrid"
all resolve to the same team. `api_name` is the name API-Football uses;
aliases also include the name forms GOAL API uses (observed 2026-12-31,
for example "Atl. Madrid", "Manchester Utd", "Hap. Ramat Gan",
"H. Beer Sheva"), so fixtures from either source match subscriptions.
Normalization ignores case, diacritics and punctuation.

Each team lists the leagues it plays in (keys from leagues.py). A team
can be in two leagues (Real Madrid: Champions League + La Liga); a
subscription is per team, so subscribers get updates from every league
the team plays in. Ambiguous bare names ("חיפה", "ירושלים", "מנצ'סטר")
are deliberately not aliases, since two catalog teams share them.
"""

UCL = "champions-league"
ISR = "ligat-haal"
EPL = "premier-league"
ESP = "la-liga"

TEAMS = [
    # --- Champions League (some also in their domestic league) ---
    {"id": "real-madrid", "he": "ריאל מדריד", "api_name": "Real Madrid",
     "leagues": [UCL, ESP],
     "aliases": ["ריאל", "ריאל מדריד", "real madrid", "real"]},
    {"id": "barcelona", "he": "ברצלונה", "api_name": "Barcelona",
     "leagues": [UCL, ESP],
     "aliases": ["ברצלונה", "בארסה", "barcelona", "barca"]},
    {"id": "man-city", "he": "מנצ'סטר סיטי", "api_name": "Manchester City",
     "leagues": [UCL, EPL],
     "aliases": ["סיטי", "מנצסטר סיטי", "manchester city", "man city"]},
    {"id": "liverpool", "he": "ליברפול", "api_name": "Liverpool",
     "leagues": [UCL, EPL],
     "aliases": ["ליברפול", "liverpool"]},
    {"id": "arsenal", "he": "ארסנל", "api_name": "Arsenal",
     "leagues": [UCL, EPL],
     "aliases": ["ארסנל", "arsenal", "arsenal fc"]},
    {"id": "bayern", "he": "באיירן מינכן", "api_name": "Bayern Munich",
     "leagues": [UCL],
     "aliases": ["באיירן", "באיירן מינכן", "bayern", "bayern munchen"]},
    {"id": "psg", "he": "פריז סן ז'רמן", "api_name": "Paris Saint Germain",
     "leagues": [UCL],
     "aliases": ["פריז", "פסז", "psg", "paris", "paris saint-germain"]},
    {"id": "inter", "he": "אינטר", "api_name": "Inter",
     "leagues": [UCL],
     "aliases": ["אינטר", "inter", "internazionale"]},
    {"id": "milan", "he": "מילאן", "api_name": "AC Milan",
     "leagues": [UCL],
     "aliases": ["מילאן", "milan", "ac milan"]},
    {"id": "juventus", "he": "יובנטוס", "api_name": "Juventus",
     "leagues": [UCL],
     "aliases": ["יובנטוס", "יובה", "juventus"]},
    {"id": "atletico", "he": "אתלטיקו מדריד", "api_name": "Atletico Madrid",
     "leagues": [UCL, ESP],
     "aliases": ["אתלטיקו", "אתלטיקו מדריד", "atletico", "atl madrid",
                 "atletico de madrid"]},
    {"id": "dortmund", "he": "דורטמונד", "api_name": "Borussia Dortmund",
     "leagues": [UCL],
     "aliases": ["דורטמונד", "dortmund"]},
    {"id": "chelsea", "he": "צ'לסי", "api_name": "Chelsea",
     "leagues": [UCL, EPL],
     "aliases": ["צלסי", "chelsea"]},
    {"id": "newcastle", "he": "ניוקאסל", "api_name": "Newcastle",
     "leagues": [UCL, EPL],
     "aliases": ["ניוקאסל", "newcastle", "newcastle united"]},
    {"id": "napoli", "he": "נאפולי", "api_name": "Napoli",
     "leagues": [UCL],
     "aliases": ["נאפולי", "napoli"]},
    {"id": "ajax", "he": "איאקס", "api_name": "Ajax",
     "leagues": [UCL],
     "aliases": ["איאקס", "ajax"]},
    {"id": "benfica", "he": "בנפיקה", "api_name": "Benfica",
     "leagues": [UCL],
     "aliases": ["בנפיקה", "benfica"]},
    {"id": "porto", "he": "פורטו", "api_name": "Porto",
     "leagues": [UCL],
     "aliases": ["פורטו", "porto"]},
    {"id": "celtic", "he": "סלטיק", "api_name": "Celtic",
     "leagues": [UCL],
     "aliases": ["סלטיק", "celtic"]},
    {"id": "maccabi-haifa", "he": "מכבי חיפה", "api_name": "Maccabi Haifa",
     "leagues": [UCL, ISR],
     "aliases": ["מכבי חיפה", "maccabi haifa"]},

    # --- Ligat Ha'al (Israel), GOAL names observed 2026-12-31 ---
    {"id": "maccabi-tel-aviv", "he": "מכבי תל אביב",
     "api_name": "Maccabi Tel Aviv", "leagues": [ISR],
     "aliases": ["מכבי תל אביב", "מכבי תא", "maccabi tel aviv"]},
    {"id": "beitar-jerusalem", "he": "בית\"ר ירושלים",
     "api_name": "Beitar Jerusalem", "leagues": [ISR],
     "aliases": ["ביתר ירושלים", "ביתר", "beitar jerusalem", "beitar"]},
    {"id": "hapoel-beer-sheva", "he": "הפועל באר שבע",
     "api_name": "Hapoel Beer Sheva", "leagues": [ISR],
     "aliases": ["הפועל באר שבע", "באר שבע", "hapoel beer sheva",
                 "h beer sheva"]},
    {"id": "hapoel-tel-aviv", "he": "הפועל תל אביב",
     "api_name": "Hapoel Tel Aviv", "leagues": [ISR],
     "aliases": ["הפועל תל אביב", "הפועל תא", "hapoel tel aviv"]},
    {"id": "hapoel-haifa", "he": "הפועל חיפה",
     "api_name": "Hapoel Haifa", "leagues": [ISR],
     "aliases": ["הפועל חיפה", "hapoel haifa"]},
    {"id": "hapoel-jerusalem", "he": "הפועל ירושלים",
     "api_name": "Hapoel Jerusalem", "leagues": [ISR],
     "aliases": ["הפועל ירושלים", "hapoel jerusalem"]},
    {"id": "hapoel-ramat-gan", "he": "הפועל רמת גן",
     "api_name": "Hapoel Ramat Gan", "leagues": [ISR],
     "aliases": ["הפועל רמת גן", "רמת גן", "hapoel ramat gan",
                 "hap ramat gan"]},
    {"id": "hapoel-petah-tikva", "he": "הפועל פתח תקווה",
     "api_name": "Hapoel Petah Tikva", "leagues": [ISR],
     "aliases": ["הפועל פתח תקווה", "hapoel petah tikva"]},
    {"id": "maccabi-petah-tikva", "he": "מכבי פתח תקווה",
     "api_name": "Maccabi Petah Tikva", "leagues": [ISR],
     "aliases": ["מכבי פתח תקווה", "maccabi petah tikva"]},
    {"id": "maccabi-netanya", "he": "מכבי נתניה",
     "api_name": "Maccabi Netanya", "leagues": [ISR],
     "aliases": ["מכבי נתניה", "נתניה", "maccabi netanya", "netanya"]},
    {"id": "bnei-sakhnin", "he": "בני סכנין",
     "api_name": "Bnei Sakhnin", "leagues": [ISR],
     "aliases": ["בני סכנין", "סכנין", "bnei sakhnin", "sakhnin"]},
    {"id": "ironi-kiryat-shmona", "he": "עירוני קריית שמונה",
     "api_name": "Ironi Kiryat Shmona", "leagues": [ISR],
     "aliases": ["עירוני קריית שמונה", "קריית שמונה",
                 "ironi kiryat shmona", "kiryat shmona"]},
    {"id": "ironi-tiberias", "he": "עירוני טבריה",
     "api_name": "Ironi Tiberias", "leagues": [ISR],
     "aliases": ["עירוני טבריה", "טבריה", "ironi tiberias"]},

    # --- Premier League (England), GOAL names observed 2026-12-31 ---
    {"id": "man-united", "he": "מנצ'סטר יונייטד",
     "api_name": "Manchester United", "leagues": [EPL],
     "aliases": ["יונייטד", "מנצסטר יונייטד", "manchester united",
                 "manchester utd", "man united", "man utd"]},
    {"id": "tottenham", "he": "טוטנהאם", "api_name": "Tottenham",
     "leagues": [EPL],
     "aliases": ["טוטנהאם", "ספרס", "tottenham", "tottenham hotspur",
                 "spurs"]},
    {"id": "aston-villa", "he": "אסטון וילה", "api_name": "Aston Villa",
     "leagues": [EPL],
     "aliases": ["אסטון וילה", "וילה", "aston villa"]},
    {"id": "brighton", "he": "ברייטון", "api_name": "Brighton",
     "leagues": [EPL],
     "aliases": ["ברייטון", "brighton", "brighton hove albion"]},
    {"id": "bournemouth", "he": "בורנמות'", "api_name": "Bournemouth",
     "leagues": [EPL],
     "aliases": ["בורנמות", "bournemouth", "afc bournemouth"]},
    {"id": "brentford", "he": "ברנטפורד", "api_name": "Brentford",
     "leagues": [EPL],
     "aliases": ["ברנטפורד", "brentford"]},
    {"id": "coventry", "he": "קובנטרי", "api_name": "Coventry",
     "leagues": [EPL],
     "aliases": ["קובנטרי", "coventry", "coventry city"]},
    {"id": "crystal-palace", "he": "קריסטל פאלאס",
     "api_name": "Crystal Palace", "leagues": [EPL],
     "aliases": ["קריסטל פאלאס", "פאלאס", "crystal palace"]},
    {"id": "everton", "he": "אברטון", "api_name": "Everton",
     "leagues": [EPL],
     "aliases": ["אברטון", "everton"]},
    {"id": "fulham", "he": "פולהאם", "api_name": "Fulham",
     "leagues": [EPL],
     "aliases": ["פולהאם", "fulham"]},
    {"id": "hull", "he": "האל סיטי", "api_name": "Hull",
     "leagues": [EPL],
     "aliases": ["האל סיטי", "האל", "hull", "hull city"]},
    {"id": "ipswich", "he": "איפסוויץ'", "api_name": "Ipswich",
     "leagues": [EPL],
     "aliases": ["איפסוויץ", "ipswich", "ipswich town"]},
    {"id": "leeds", "he": "לידס", "api_name": "Leeds",
     "leagues": [EPL],
     "aliases": ["לידס", "leeds", "leeds united"]},
    {"id": "nottingham", "he": "נוטינגהאם פורסט",
     "api_name": "Nottingham", "leagues": [EPL],
     "aliases": ["נוטינגהאם", "נוטינגהאם פורסט", "nottingham",
                 "nottingham forest"]},
    {"id": "sunderland", "he": "סנדרלנד", "api_name": "Sunderland",
     "leagues": [EPL],
     "aliases": ["סנדרלנד", "sunderland"]},

    # --- La Liga (Spain), GOAL names observed 2026-12-31 ---
    {"id": "athletic-bilbao", "he": "אתלטיק בילבאו",
     "api_name": "Ath Bilbao", "leagues": [ESP],
     "aliases": ["אתלטיק בילבאו", "בילבאו", "ath bilbao",
                 "athletic club", "athletic bilbao"]},
    {"id": "betis", "he": "בטיס", "api_name": "Betis",
     "leagues": [ESP],
     "aliases": ["בטיס", "ריאל בטיס", "betis", "real betis"]},
    {"id": "villarreal", "he": "ויאריאל", "api_name": "Villarreal",
     "leagues": [ESP],
     "aliases": ["ויאריאל", "villarreal"]},
    {"id": "real-sociedad", "he": "ריאל סוסיאדד",
     "api_name": "Real Sociedad", "leagues": [ESP],
     "aliases": ["ריאל סוסיאדד", "סוסיאדד", "real sociedad"]},
    {"id": "sevilla", "he": "סביליה", "api_name": "Sevilla",
     "leagues": [ESP],
     "aliases": ["סביליה", "sevilla"]},
    {"id": "valencia", "he": "ולנסיה", "api_name": "Valencia",
     "leagues": [ESP],
     "aliases": ["ולנסיה", "valencia"]},
    {"id": "celta-vigo", "he": "סלטה ויגו", "api_name": "Celta Vigo",
     "leagues": [ESP],
     "aliases": ["סלטה ויגו", "סלטה", "celta vigo", "celta de vigo"]},
    {"id": "espanyol", "he": "אספניול", "api_name": "Espanyol",
     "leagues": [ESP],
     "aliases": ["אספניול", "espanyol"]},
    {"id": "getafe", "he": "חטאפה", "api_name": "Getafe",
     "leagues": [ESP],
     "aliases": ["חטאפה", "getafe"]},
    {"id": "osasuna", "he": "אוסאסונה", "api_name": "Osasuna",
     "leagues": [ESP],
     "aliases": ["אוסאסונה", "osasuna"]},
    {"id": "rayo-vallecano", "he": "ראיו ואיקאנו",
     "api_name": "Rayo Vallecano", "leagues": [ESP],
     "aliases": ["ראיו ואיקאנו", "ראיו", "rayo vallecano"]},
    {"id": "alaves", "he": "אלאבס", "api_name": "Alaves",
     "leagues": [ESP],
     "aliases": ["אלאבס", "alaves"]},
    {"id": "elche", "he": "אלצ'ה", "api_name": "Elche",
     "leagues": [ESP],
     "aliases": ["אלצה", "elche"]},
    {"id": "levante", "he": "לבאנטה", "api_name": "Levante",
     "leagues": [ESP],
     "aliases": ["לבאנטה", "levante"]},
    {"id": "malaga", "he": "מלאגה", "api_name": "Malaga",
     "leagues": [ESP],
     "aliases": ["מלאגה", "malaga"]},
    {"id": "racing-santander", "he": "ראסינג סנטנדר",
     "api_name": "Racing Santander", "leagues": [ESP],
     "aliases": ["ראסינג סנטנדר", "סנטנדר", "racing santander",
                 "racing de santander"]},
    {"id": "deportivo", "he": "דפורטיבו לה קורוניה",
     "api_name": "Dep. A Coruna", "leagues": [ESP],
     "aliases": ["דפורטיבו לה קורוניה", "דפורטיבו", "לה קורוניה",
                 "dep a coruna", "deportivo de la coruna"]},
]

_BY_ID = {t["id"]: t for t in TEAMS}


def _norm(text: str) -> str:
    import unicodedata
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("'", "").replace("׳", "")
    text = "".join(c if c.isalnum() else " " for c in text)
    return " ".join(text.split())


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
    """Map a data-source team name to our team id, or None if unknown."""
    return _ALIAS_INDEX.get(_norm(api_name))


def teams_in_league(league_key: str):
    """Catalog teams playing in one league (key from leagues.py)."""
    return [t for t in TEAMS if league_key in t["leagues"]]
