"""Hebrew message templates for match events."""

from .teams import team_by_id


def _name(team_id, fallback):
    team = team_by_id(team_id) if team_id else None
    return team["he"] if team else fallback


def format_event(event) -> str:
    home = _name(event.get("home_team_id"), event["home"])
    away = _name(event.get("away_team_id"), event["away"])
    score = f"{event['home_goals']}–{event['away_goals']}"
    minute = event.get("minute")
    kind = event["kind"]

    if kind == "kickoff":
        return f"⚽ שריקת פתיחה! {home} נגד {away} — ליגת האלופות יצאה לדרך."
    if kind == "goal":
        scorer = event.get("scorer")
        who = f" ({scorer})" if scorer else ""
        return f"⚽ גול!{who} דקה {minute}: {home} {score} {away}"
    if kind == "halftime":
        return f"⏸️ מחצית: {home} {score} {away}"
    if kind == "second_half":
        return f"▶️ המחצית השנייה יצאה לדרך: {home} {score} {away}"
    if kind == "red_card":
        player = event.get("player")
        who = f" ל{player}" if player else ""
        return f"🟥 כרטיס אדום{who}! דקה {minute}: {home} {score} {away}"
    if kind == "fulltime":
        return f"🏁 סיום: {home} {score} {away}"
    return f"{home} {score} {away}"


def subscribe_reply(team, added: bool) -> str:
    if added:
        return (f"✅ נרשמת לעדכוני {team['he']} בליגת האלופות. "
                f"בכל משחק תקבל עדכון חי על גולים ותוצאה. "
                f"אפשר להוסיף עוד קבוצה בכל רגע — פשוט שלח את שמה.")
    return f"אתה כבר רשום לעדכוני {team['he']} 🙂"


def unsubscribe_reply(team, removed: bool) -> str:
    if removed:
        return f"הוסרת מעדכוני {team['he']}. אפשר להירשם שוב בכל רגע."
    return f"לא היית רשום לעדכוני {team['he']}."


HELP = ("שלח שם קבוצה כדי להירשם לעדכונים חיים מליגת האלופות, למשל: ריאל מדריד\n"
        "אפשר להירשם לכמה קבוצות. לביטול: הסר ריאל מדריד\n"
        "לרשימת הקבוצות שלך: הקבוצות שלי")
