"""Hebrew message templates for match events.

Every update names its league in parentheses, consistently across
kinds, so a goal message stays short but unambiguous now that the
bot covers four leagues:
"⚽ גול! (X) דקה 23: מכבי חיפה 1–0 בית"ר ירושלים (ליגת העל)".
"""

from .leagues import LEAGUES
from .teams import team_by_id

_LEAGUE_HE = {league["key"]: league["he"] for league in LEAGUES}
ALL_LEAGUES_HE = ", ".join(league["he"] for league in LEAGUES)


def _name(team_id, fallback):
    team = team_by_id(team_id) if team_id else None
    return team["he"] if team else fallback


def _league_suffix(event):
    league = event.get("league")
    return f" ({league})" if league else ""


def format_event(event) -> str:
    home = _name(event.get("home_team_id"), event["home"])
    away = _name(event.get("away_team_id"), event["away"])
    score = f"{event['home_goals']}–{event['away_goals']}"
    minute = event.get("minute")
    kind = event["kind"]
    league = _league_suffix(event)

    if kind == "kickoff":
        return f"⚽ שריקת פתיחה! {home} נגד {away}{league}"
    if kind == "goal":
        scorer = event.get("scorer")
        who = f" ({scorer})" if scorer else ""
        return f"⚽ גול!{who} דקה {minute}: {home} {score} {away}{league}"
    if kind == "halftime":
        return f"⏸️ מחצית: {home} {score} {away}{league}"
    if kind == "second_half":
        return f"▶️ המחצית השנייה יצאה לדרך: {home} {score} {away}{league}"
    if kind == "yellow_card":
        player = event.get("player")
        who = f" ל{player}" if player else ""
        return f"🟨 כרטיס צהוב{who}. דקה {minute}: {home} {score} {away}{league}"
    if kind == "red_card":
        player = event.get("player")
        who = f" ל{player}" if player else ""
        return f"🟥 כרטיס אדום{who}! דקה {minute}: {home} {score} {away}{league}"
    if kind == "fulltime":
        return f"🏁 סיום: {home} {score} {away}{league}"
    return f"{home} {score} {away}{league}"


def _team_leagues_he(team):
    return ", ".join(_LEAGUE_HE[key] for key in team.get("leagues", [])
                     if key in _LEAGUE_HE)


def subscribe_reply(team, added: bool) -> str:
    if added:
        return (f"✅ נרשמת לעדכוני {team['he']} ({_team_leagues_he(team)}). "
                f"בכל משחק תקבל עדכון חי על גולים ותוצאה. "
                f"אפשר להוסיף עוד קבוצה בכל רגע — פשוט שלח את שמה.")
    return f"אתה כבר רשום לעדכוני {team['he']} 🙂"


def unsubscribe_reply(team, removed: bool) -> str:
    if removed:
        return f"הוסרת מעדכוני {team['he']}. אפשר להירשם שוב בכל רגע."
    return f"לא היית רשום לעדכוני {team['he']}."


HELP = ("שלח שם קבוצה כדי להירשם לעדכונים חיים, למשל: מכבי חיפה, "
        "ליברפול או ריאל מדריד\n"
        f"הליגות במעקב: {ALL_LEAGUES_HE}\n"
        "אפשר להירשם לכמה קבוצות. לביטול: הסר ריאל מדריד\n"
        "לרשימת הקבוצות שלך: הקבוצות שלי")
