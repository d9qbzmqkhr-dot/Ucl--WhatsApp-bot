"""GOAL API client (goal-api.com). Default live data source.

Base: https://api.goal-api.com/v1, auth: Authorization: Bearer <key>.
The key is read from the GOAL_API_KEY environment variable (deployment
secret); it is never stored in code.

Verified against the real API on 2026-12-31:
- GET /fixtures/live returns every live match in all leagues in one
  request, so the four followed leagues (leagues.py: Champions
  League, Ligat Ha'al, Premier League, La Liga) are filtered here by
  leagueId, still in a single request.
- Match fields: id, leagueId, leagueName, kickoffUtc, matchStatus
  (SCHEDULED / LIVE / HALF_TIME / FINISHED observed), matchPeriod
  (NOT_STARTED / FIRST_HALF / HALF_TIME / SECOND_HALF / FINISHED
  observed), matchMinute ("45+", "Half Time", ...), matchElapsed,
  homeTeamName / awayTeamName, homeTeamScore / awayTeamScore
  (strings or null), and events.
- Goal events: {"time": "39", "type": "GOAL", "homeScorer": ...,
  "awayScorer": ..., "homeAssist": ..., "awayAssist": ...,
  "score": "0 - 1"}.
- GET /leagues/<id>/fixtures and GET /results/league/<id> return
  current-season fixtures and results for all four leagues. The
  fixtures list comes back latest-first and limit above 100 is
  rejected with HTTP 400 (both observed 2026-12-31), so the nearest
  kickoff is found through GET /fixtures/date/<YYYY-MM-DD> instead,
  scanning forward day by day.
- Team name forms for the three domestic leagues were taken from
  real results (for example "Manchester Utd", "Ath Bilbao",
  "Hap. Ramat Gan", "H. Beer Sheva"); see teams.py aliases.

Not yet verified (needs a real match night, Ligat Ha'al included):
- The event "type" values for yellow/red cards. Only "GOAL" was
  observed in live data (checked again 2026-12-31), so card mapping
  below is defensive: any type containing "RED" is a red card
  (including a second-yellow type), any other type containing
  "YELLOW" is a yellow card, with the player taken from the
  scorer/info fields if present. It may need adjusting once a real
  card is seen, and it is unknown whether GOAL API reports cards at
  all.
- Whether a finished match disappears from /fixtures/live at full
  time (assumed yes) and how quickly /results reflects the final
  score. main.run confirms full time through results for that reason.
- Team name variants beyond the ones observed (see teams.py aliases).
"""

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

from .leagues import LEAGUES, LEAGUE_IDS, league_hebrew_name
from .teams import team_id_for_api_name

BASE = "https://api.goal-api.com/v1"
# UEFA Champions League in GOAL API (apiId "3", season 2026/2027).
# All followed leagues are configured in leagues.py.
CHAMPIONS_LEAGUE_ID = "cmr77dw3900f5rx06j05wgzv4"


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _minute(item):
    """Elapsed minute as int, from matchElapsed or matchMinute text."""
    elapsed = _int_or_none(item.get("matchElapsed"))
    if elapsed is not None:
        return elapsed
    match = re.match(r"\s*(\d+)", str(item.get("matchMinute") or ""))
    return int(match.group(1)) if match else None


def _status(item):
    """Map GOAL matchStatus/matchPeriod to the engine status codes."""
    status = (item.get("matchStatus") or "").upper()
    period = (item.get("matchPeriod") or "").upper()
    if status == "SCHEDULED" or period == "NOT_STARTED":
        return "NS"
    if status == "HALF_TIME" or period == "HALF_TIME":
        return "HT"
    if status == "FINISHED" or period == "FINISHED":
        return "FT"
    if status == "LIVE":
        if period == "SECOND_HALF":
            return "2H"
        if period == "FIRST_HALF":
            return "1H"
        # Period missing/unknown: fall back to the clock.
        minute = _minute(item)
        return "2H" if minute and minute > 45 else "1H"
    return status or "NS"


def _team_id(item, side):
    """Resolve a team to our catalog id, trying both name forms."""
    names = [item.get(f"{side}TeamName"),
             (item.get(f"{side}Team") or {}).get("name")]
    for name in names:
        if name:
            team_id = team_id_for_api_name(name)
            if team_id:
                return team_id
    return None


def _event(raw):
    """Map one GOAL event to the engine event shape, or None to skip."""
    kind = (raw.get("type") or "").upper()
    minute = raw.get("time")
    if isinstance(minute, str) and minute.isdigit():
        minute = int(minute)
    # Player name: scorer fields are verified for goals; the extra
    # fallbacks cover card events, whose shape is unverified.
    scorer = (raw.get("homeScorer") or raw.get("awayScorer")
              or raw.get("player") or raw.get("playerName")
              or raw.get("name"))
    if kind == "GOAL":
        return {
            "type": "Goal",
            "minute": minute,
            "player": scorer,
            "assist": raw.get("homeAssist") or raw.get("awayAssist"),
            "detail": raw.get("info"),
            "score": raw.get("score"),
        }
    if "RED" in kind:
        # Unverified type name; see module docstring. Checked before
        # YELLOW so a second-yellow type still counts as red.
        return {
            "type": "Card",
            "detail": "Red Card",
            "minute": minute,
            "player": scorer or raw.get("info"),
        }
    if "YELLOW" in kind:
        return {
            "type": "Card",
            "detail": "Yellow Card",
            "minute": minute,
            "player": scorer or raw.get("info"),
        }
    return None


def snapshot(item):
    """One GOAL match dict -> engine snapshot dict."""
    return {
        "fixture_id": item["id"],
        "home": item.get("homeTeamName")
                or (item.get("homeTeam") or {}).get("name"),
        "away": item.get("awayTeamName")
                or (item.get("awayTeam") or {}).get("name"),
        "home_team_id": _team_id(item, "home"),
        "away_team_id": _team_id(item, "away"),
        "status": _status(item),
        "minute": _minute(item),
        "home_goals": _int_or_none(item.get("homeTeamScore")) or 0,
        "away_goals": _int_or_none(item.get("awayTeamScore")) or 0,
        "events": [e for e in (_event(raw) for raw in item.get("events") or [])
                   if e],
        "league_id": item.get("leagueId"),
        # Hebrew league name for messages; falls back to GOAL's name.
        "league": league_hebrew_name(item.get("leagueId"),
                                     item.get("leagueName")),
        "kickoff_utc": item.get("kickoffUtc"),
    }


def snapshots(payload, league_ids=LEAGUE_IDS):
    """Snapshots from a GOAL response envelope, filtered to leagues.

    Accepts the real envelope {"success": true, "data": [...]} and,
    defensively, a bare list. league_ids is a set/list of GOAL league
    ids (default: the four followed leagues), a single id string, or
    None to keep every league.
    """
    if isinstance(league_ids, str):
        league_ids = {league_ids}
    items = payload.get("data") if isinstance(payload, dict) else payload
    if isinstance(items, dict):
        items = items.get("data") or []
    return [snapshot(item) for item in items or []
            if league_ids is None or item.get("leagueId") in league_ids]


class GoalApi:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("GOAL_API_KEY")
        if not self.api_key:
            raise RuntimeError("Missing GOAL_API_KEY environment variable")

    def _get(self, path):
        req = urllib.request.Request(
            BASE + path,
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            # Never include the key or request headers in errors.
            raise RuntimeError(
                f"GOAL API GET {path} failed with HTTP {exc.code}") from None

    def live_matches(self):
        """Live fixtures in all followed leagues (one request total)."""
        return snapshots(self._get("/fixtures/live"))

    def live_champions_league(self):
        """Current live UCL fixtures only (kept for compatibility)."""
        return snapshots(self._get("/fixtures/live"),
                         league_ids=CHAMPIONS_LEAGUE_ID)

    def upcoming_fixtures(self, days=7, now=None):
        """Fixtures on the next day that has a followed-league match.

        Used only when nothing is live, to sleep until the next
        kickoff in any league. Scans /fixtures/date/<day> forward
        from today (UTC), one request per day, and stops at the
        first day with a future kickoff in a followed league, so a
        normal match week costs one or two requests. Returns that
        day's followed-league snapshots; next_kickoff() then picks
        the earliest future one. Empty when no match is found within
        the scan window.
        """
        now = now or datetime.now(timezone.utc)
        for offset in range(days + 1):
            day = (now + timedelta(days=offset)).strftime("%Y-%m-%d")
            fixtures = snapshots(
                self._get(f"/fixtures/date/{day}?limit=100"))
            if next_kickoff(fixtures, now=now):
                return fixtures
        return []

    def upcoming_champions_league(self, limit=100):
        """Upcoming UCL fixtures only (kept for compatibility).

        Note the league fixtures list is latest-first, so this is
        not the nearest matches; use upcoming_fixtures() for those.
        """
        return snapshots(
            self._get(f"/leagues/{CHAMPIONS_LEAGUE_ID}/fixtures"
                      f"?limit={min(limit, 100)}"),
            league_ids=CHAMPIONS_LEAGUE_ID)

    def recent_results(self, league_id=CHAMPIONS_LEAGUE_ID, limit=20):
        """Recent results in one league as snapshots (one request)."""
        return snapshots(
            self._get(f"/results/league/{league_id}?limit={limit}"),
            league_ids=league_id)

    def result_for(self, fixture_id, league_id=CHAMPIONS_LEAGUE_ID,
                   limit=20):
        """Finished snapshot for a fixture that left the live list.

        Returns None when the fixture is not in recent results yet or
        is not marked finished, so the caller can retry on a later poll.
        """
        for snap in self.recent_results(league_id=league_id, limit=limit):
            if snap["fixture_id"] == fixture_id and snap["status"] == "FT":
                return snap
        return None


def next_kickoff(fixtures, now=None):
    """Earliest future kickoff (aware datetime) among snapshots, or None."""
    now = now or datetime.now(timezone.utc)
    kickoffs = []
    for fixture in fixtures:
        raw = fixture.get("kickoff_utc")
        if not raw:
            continue
        try:
            kickoff = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            continue
        if kickoff.tzinfo is None:
            kickoff = kickoff.replace(tzinfo=timezone.utc)
        if kickoff > now:
            kickoffs.append(kickoff)
    return min(kickoffs) if kickoffs else None
