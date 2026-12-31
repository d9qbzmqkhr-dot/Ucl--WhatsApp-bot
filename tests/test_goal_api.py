"""Tests for the GOAL API client + live engine integration.

Payloads mirror the real GOAL API structure verified on 2026-12-31
(field names, string scores, GOAL events with scorer/assist/minute).
Run: python3 -m unittest discover -s tests -v
"""

import copy
import os
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import goal_api, messages
from src.goal_api import CHAMPIONS_LEAGUE_ID, snapshots
from src.leagues import LEAGUES, league_by_key
from src.live_engine import LiveEngine
from src.main import _confirm_finished, dispatch
from src.subscriptions import Subscriptions
from src.teams import TEAMS, find_team, team_id_for_api_name, teams_in_league
from src.whatsapp import ConsoleWhatsApp

LIGAT_HAAL_ID = league_by_key("ligat-haal")["goal_id"]
PREMIER_LEAGUE_ID = league_by_key("premier-league")["goal_id"]
LA_LIGA_ID = league_by_key("la-liga")["goal_id"]


def ucl_match(**overrides):
    """One Champions League match in real GOAL API shape."""
    match = {
        "id": "fixture-1",
        "leagueId": CHAMPIONS_LEAGUE_ID,
        "leagueName": "UEFA Champions League - League Phase",
        "leagueYear": "2026/2027",
        "matchDate": "2027-01-27",
        "kickoffUtc": "2027-01-27T20:00:00.000Z",
        "matchStatus": "SCHEDULED",
        "matchPeriod": "NOT_STARTED",
        "matchMinute": "Not Started",
        "matchElapsed": None,
        "homeTeamName": "Arsenal",
        "awayTeamName": "Real Madrid",
        "homeTeam": {"id": "t1", "name": "Arsenal FC"},
        "awayTeam": {"id": "t2", "name": "Real Madrid"},
        "homeTeamScore": None,
        "awayTeamScore": None,
        "events": [],
    }
    match.update(overrides)
    return match


def goal_event(minute, scorer, score, home=True):
    return {
        "id": f"ev-{minute}-{scorer}",
        "fixtureId": "fixture-1",
        "time": str(minute),
        "type": "GOAL",
        "homeScorer": scorer if home else None,
        "awayScorer": None if home else scorer,
        "homeAssist": "A. Assist" if home else None,
        "awayAssist": None if home else "A. Assist",
        "score": score,
        "info": None,
    }


def live_payload(matches):
    return {"success": True, "data": matches, "count": len(matches)}


def league_match(league_id, league_name, home, away, **overrides):
    """One match in a domestic league, real GOAL API shape."""
    match = ucl_match(leagueId=league_id, leagueName=league_name,
                      homeTeamName=home, awayTeamName=away,
                      homeTeam={"id": "th", "name": home},
                      awayTeam={"id": "ta", "name": away})
    match.update(overrides)
    return match


class SnapshotMappingTest(unittest.TestCase):
    def test_filters_to_followed_leagues(self):
        other = ucl_match(id="other", leagueId="some-other-league",
                          leagueName="Some Other League")
        result = snapshots(live_payload([ucl_match(), other]))
        self.assertEqual([s["fixture_id"] for s in result], ["fixture-1"])
        self.assertEqual(result[0]["league"], "ליגת האלופות")

    def test_one_live_payload_covers_four_leagues(self):
        matches = [
            ucl_match(id="ucl"),
            league_match(LIGAT_HAAL_ID, "Ligat Ha'al",
                         "Maccabi Haifa", "Beitar Jerusalem", id="isr"),
            league_match(PREMIER_LEAGUE_ID, "Premier League",
                         "Liverpool", "Arsenal", id="epl"),
            league_match(LA_LIGA_ID, "La Liga",
                         "Real Madrid", "Barcelona", id="esp"),
            ucl_match(id="other", leagueId="some-other-league",
                      leagueName="Serie A"),
        ]
        result = snapshots(live_payload(matches))
        self.assertEqual([s["fixture_id"] for s in result],
                         ["ucl", "isr", "epl", "esp"])
        self.assertEqual([s["league"] for s in result],
                         ["ליגת האלופות", "ליגת העל",
                          "הפרמייר ליג", "לה ליגה"])
        self.assertEqual(result[1]["home_team_id"], "maccabi-haifa")
        self.assertEqual(result[1]["away_team_id"], "beitar-jerusalem")

    def test_status_minute_score_mapping(self):
        cases = [
            ({"matchStatus": "SCHEDULED", "matchPeriod": "NOT_STARTED",
              "matchMinute": "Not Started", "matchElapsed": None}, "NS", None),
            ({"matchStatus": "LIVE", "matchPeriod": "FIRST_HALF",
              "matchMinute": "23", "matchElapsed": 23}, "1H", 23),
            ({"matchStatus": "LIVE", "matchPeriod": "FIRST_HALF",
              "matchMinute": "45+", "matchElapsed": 45}, "1H", 45),
            ({"matchStatus": "HALF_TIME", "matchPeriod": "HALF_TIME",
              "matchMinute": "Half Time", "matchElapsed": 45}, "HT", 45),
            ({"matchStatus": "LIVE", "matchPeriod": "SECOND_HALF",
              "matchMinute": "67", "matchElapsed": 67}, "2H", 67),
            ({"matchStatus": "FINISHED", "matchPeriod": "FINISHED",
              "matchMinute": "Finished", "matchElapsed": None}, "FT", None),
        ]
        for overrides, status, minute in cases:
            snap = snapshots(live_payload([ucl_match(
                homeTeamScore="2", awayTeamScore="1", **overrides)]))[0]
            self.assertEqual(snap["status"], status, overrides)
            self.assertEqual(snap["minute"], minute, overrides)
            self.assertEqual((snap["home_goals"], snap["away_goals"]), (2, 1))
            self.assertEqual(snap["home_team_id"], "arsenal")
            self.assertEqual(snap["away_team_id"], "real-madrid")

    def test_goal_event_mapping(self):
        snap = snapshots(live_payload([ucl_match(
            matchStatus="LIVE", matchPeriod="FIRST_HALF",
            matchMinute="23", matchElapsed=23,
            homeTeamScore="1", awayTeamScore="0",
            events=[goal_event(23, "B. Saka", "1 - 0")])]))[0]
        self.assertEqual(snap["events"], [{
            "type": "Goal", "minute": 23, "player": "B. Saka",
            "assist": "A. Assist", "detail": None, "score": "1 - 0"}])

    def test_goal_team_name_variants(self):
        # Name forms observed in real GOAL API responses.
        self.assertEqual(team_id_for_api_name("Atl. Madrid"), "atletico")
        self.assertEqual(team_id_for_api_name("Atlético de Madrid"),
                         "atletico")
        self.assertEqual(team_id_for_api_name("Dortmund"), "dortmund")
        self.assertEqual(team_id_for_api_name("Internazionale"), "inter")
        self.assertEqual(team_id_for_api_name("Arsenal FC"), "arsenal")
        self.assertEqual(team_id_for_api_name("Bayern München"), "bayern")
        self.assertEqual(team_id_for_api_name("Barcelona"), "barcelona")


class LiveFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.subs = Subscriptions(
            path=os.path.join(self.tmp.name, "subs.json"))
        self.subs.subscribe("972501111111", "real-madrid")
        self.subs.subscribe("972503333333", "liverpool")
        self.whatsapp = ConsoleWhatsApp()
        self.engine = LiveEngine()

    def tearDown(self):
        self.tmp.cleanup()

    def poll(self, match):
        events = self.engine.update(snapshots(live_payload([match])))
        dispatch(events, self.subs, self.whatsapp)
        return events

    def test_full_match_hebrew_messages_and_team_filter(self):
        goal = goal_event(23, "B. Saka", "1 - 0")
        timeline = [
            ucl_match(),
            ucl_match(matchStatus="LIVE", matchPeriod="FIRST_HALF",
                      matchMinute="1", matchElapsed=1,
                      homeTeamScore="0", awayTeamScore="0"),
            ucl_match(matchStatus="LIVE", matchPeriod="FIRST_HALF",
                      matchMinute="23", matchElapsed=23,
                      homeTeamScore="1", awayTeamScore="0", events=[goal]),
            ucl_match(matchStatus="HALF_TIME", matchPeriod="HALF_TIME",
                      matchMinute="Half Time", matchElapsed=45,
                      homeTeamScore="1", awayTeamScore="0", events=[goal]),
            ucl_match(matchStatus="LIVE", matchPeriod="SECOND_HALF",
                      matchMinute="46", matchElapsed=46,
                      homeTeamScore="1", awayTeamScore="0", events=[goal]),
            ucl_match(matchStatus="FINISHED", matchPeriod="FINISHED",
                      matchMinute="Finished", matchElapsed=None,
                      homeTeamScore="1", awayTeamScore="0", events=[goal]),
        ]
        kinds = []
        for match in timeline:
            kinds += [e["kind"] for e in self.poll(match)]
        self.assertEqual(kinds, ["kickoff", "goal", "halftime",
                                 "second_half", "fulltime"])

        texts = [text for _phone, text in self.whatsapp.sent]
        self.assertIn("⚽ גול! (B. Saka) דקה 23: ארסנל 1–0 ריאל מדריד (ליגת האלופות)",
                      texts)
        self.assertIn("🏁 סיום: ארסנל 1–0 ריאל מדריד (ליגת האלופות)", texts)
        # Only the Real Madrid follower is notified, never Liverpool's.
        self.assertEqual({phone for phone, _ in self.whatsapp.sent},
                         {"972501111111"})

    def test_two_goals_between_polls_keep_their_scorers(self):
        self.poll(ucl_match(matchStatus="LIVE", matchPeriod="FIRST_HALF",
                            matchMinute="10", matchElapsed=10,
                            homeTeamScore="0", awayTeamScore="0"))
        events = self.poll(ucl_match(
            matchStatus="LIVE", matchPeriod="FIRST_HALF",
            matchMinute="23", matchElapsed=23,
            homeTeamScore="1", awayTeamScore="1",
            events=[goal_event(20, "B. Saka", "1 - 0"),
                    goal_event(23, "K. Mbappé", "1 - 1", home=False)]))
        goals = [e for e in events if e["kind"] == "goal"]
        self.assertEqual([(g["scorer"], g["minute"]) for g in goals],
                         [("B. Saka", 20), ("K. Mbappé", 23)])
        self.assertEqual([(g["home_goals"], g["away_goals"]) for g in goals],
                         [(1, 0), (1, 1)])

    def test_late_goal_seen_at_fulltime_announced_before_fulltime(self):
        self.poll(ucl_match(matchStatus="LIVE", matchPeriod="SECOND_HALF",
                            matchMinute="88", matchElapsed=88,
                            homeTeamScore="0", awayTeamScore="0"))
        events = self.poll(ucl_match(
            matchStatus="FINISHED", matchPeriod="FINISHED",
            matchMinute="Finished", matchElapsed=None,
            homeTeamScore="0", awayTeamScore="1",
            events=[goal_event(90, "K. Mbappé", "0 - 1", home=False)]))
        self.assertEqual([e["kind"] for e in events], ["goal", "fulltime"])
        self.assertEqual(messages.format_event(events[0]),
                         "⚽ גול! (K. Mbappé) דקה 90: ארסנל 0–1 ריאל מדריד (ליגת האלופות)")

    def test_red_card_mapping_is_defensive(self):
        # The real red-card event type is unverified; any type
        # containing "RED" must at least not crash and should notify.
        self.poll(ucl_match(matchStatus="LIVE", matchPeriod="SECOND_HALF",
                            matchMinute="50", matchElapsed=50,
                            homeTeamScore="0", awayTeamScore="0"))
        red = {"id": "ev-red", "fixtureId": "fixture-1", "time": "55",
               "type": "RED_CARD", "homeScorer": "Some Player",
               "awayScorer": None, "info": None}
        events = self.poll(ucl_match(
            matchStatus="LIVE", matchPeriod="SECOND_HALF",
            matchMinute="56", matchElapsed=56,
            homeTeamScore="0", awayTeamScore="0", events=[red]))
        self.assertEqual([e["kind"] for e in events], ["red_card"])
        self.assertIn("כרטיס אדום", messages.format_event(events[0]))

    def test_yellow_card_mapping_is_defensive(self):
        # Same unverified-type caveat as red cards. A second-yellow
        # type must count as red, not yellow.
        self.poll(ucl_match(matchStatus="LIVE", matchPeriod="FIRST_HALF",
                            matchMinute="20", matchElapsed=20,
                            homeTeamScore="0", awayTeamScore="0"))
        yellow = {"id": "ev-yellow", "fixtureId": "fixture-1",
                  "time": "23", "type": "YELLOW_CARD",
                  "homeScorer": None, "awayScorer": "Some Player",
                  "info": None}
        events = self.poll(ucl_match(
            matchStatus="LIVE", matchPeriod="FIRST_HALF",
            matchMinute="24", matchElapsed=24,
            homeTeamScore="0", awayTeamScore="0", events=[yellow]))
        self.assertEqual([e["kind"] for e in events], ["yellow_card"])
        self.assertIn("🟨 כרטיס צהוב לSome Player",
                      messages.format_event(events[0]))
        second = dict(yellow, id="ev-second", time="70",
                      type="YELLOW_RED_CARD")
        events = self.poll(ucl_match(
            matchStatus="LIVE", matchPeriod="SECOND_HALF",
            matchMinute="71", matchElapsed=71,
            homeTeamScore="0", awayTeamScore="0",
            events=[yellow, second]))
        self.assertEqual([e["kind"] for e in events],
                         ["second_half", "red_card"])


class MultiLeagueFlowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.subs = Subscriptions(
            path=os.path.join(self.tmp.name, "subs.json"))
        self.whatsapp = ConsoleWhatsApp()
        self.engine = LiveEngine()

    def tearDown(self):
        self.tmp.cleanup()

    def poll(self, matches):
        events = self.engine.update(snapshots(live_payload(matches)))
        dispatch(events, self.subs, self.whatsapp)
        return events

    def test_ligat_haal_goal_hebrew_and_subscriber_filter(self):
        self.subs.subscribe("972501111111", "maccabi-haifa")
        self.subs.subscribe("972503333333", "liverpool")
        base = dict(id="isr-1", matchStatus="LIVE",
                    matchPeriod="FIRST_HALF")
        self.poll([league_match(
            LIGAT_HAAL_ID, "Ligat Ha'al",
            "Maccabi Haifa", "Beitar Jerusalem",
            matchMinute="10", matchElapsed=10,
            homeTeamScore="0", awayTeamScore="0", **base)])
        events = self.poll([league_match(
            LIGAT_HAAL_ID, "Ligat Ha'al",
            "Maccabi Haifa", "Beitar Jerusalem",
            matchMinute="23", matchElapsed=23,
            homeTeamScore="1", awayTeamScore="0",
            events=[goal_event(23, "D. David", "1 - 0")], **base)])
        self.assertEqual([e["kind"] for e in events], ["goal"])
        texts = [text for _phone, text in self.whatsapp.sent]
        self.assertIn(
            '⚽ גול! (D. David) דקה 23: מכבי חיפה 1–0 בית"ר ירושלים '
            "(ליגת העל)", texts)
        # Maccabi Haifa follower notified, Liverpool follower not.
        self.assertEqual({phone for phone, _ in self.whatsapp.sent},
                         {"972501111111"})

    def test_real_madrid_notified_from_ucl_and_la_liga(self):
        self.subs.subscribe("972501111111", "real-madrid")
        live = dict(matchStatus="LIVE", matchPeriod="FIRST_HALF",
                    matchMinute="1", matchElapsed=1,
                    homeTeamScore="0", awayTeamScore="0")
        events = self.poll([
            ucl_match(id="ucl-1", **live),
            league_match(LA_LIGA_ID, "La Liga",
                         "Real Madrid", "Barcelona", id="esp-1", **live),
        ])
        self.assertEqual([e["kind"] for e in events],
                         ["kickoff", "kickoff"])
        texts = [text for _phone, text in self.whatsapp.sent]
        self.assertIn("⚽ שריקת פתיחה! ארסנל נגד ריאל מדריד "
                      "(ליגת האלופות)", texts)
        self.assertIn("⚽ שריקת פתיחה! ריאל מדריד נגד ברצלונה "
                      "(לה ליגה)", texts)

    def test_confirm_finished_groups_results_by_league(self):
        self.subs.subscribe("972501111111", "maccabi-haifa")
        live = snapshots(live_payload([
            ucl_match(id="ucl-1", matchStatus="LIVE",
                      matchPeriod="SECOND_HALF", matchMinute="88",
                      matchElapsed=88, homeTeamScore="1",
                      awayTeamScore="0"),
            league_match(LIGAT_HAAL_ID, "Ligat Ha'al",
                         "Maccabi Haifa", "Beitar Jerusalem", id="isr-1",
                         matchStatus="LIVE", matchPeriod="SECOND_HALF",
                         matchMinute="88", matchElapsed=88,
                         homeTeamScore="2", awayTeamScore="0"),
        ]))
        self.engine.update(live)
        known = {snap["fixture_id"]: snap for snap in live}
        calls = []

        class FakeApi:
            def recent_results(self, league_id=None, limit=20):
                calls.append(league_id)
                finals = {
                    CHAMPIONS_LEAGUE_ID: ucl_match(
                        id="ucl-1", matchStatus="FINISHED",
                        matchPeriod="FINISHED", matchMinute="Finished",
                        matchElapsed=None, homeTeamScore="1",
                        awayTeamScore="0"),
                    LIGAT_HAAL_ID: league_match(
                        LIGAT_HAAL_ID, "Ligat Ha'al",
                        "Maccabi Haifa", "Beitar Jerusalem", id="isr-1",
                        matchStatus="FINISHED", matchPeriod="FINISHED",
                        matchMinute="Finished", matchElapsed=None,
                        homeTeamScore="2", awayTeamScore="0"),
                }
                return snapshots(live_payload([finals[league_id]]),
                                 league_ids=league_id)

        pending = _confirm_finished(FakeApi(), self.engine, self.subs,
                                    self.whatsapp, known, live_ids=set())
        self.assertEqual(pending, [])
        self.assertEqual(sorted(calls),
                         sorted([CHAMPIONS_LEAGUE_ID, LIGAT_HAAL_ID]))
        texts = [text for _phone, text in self.whatsapp.sent]
        self.assertIn('🏁 סיום: מכבי חיפה 2–0 בית"ר ירושלים (ליגת העל)',
                      texts)


class CatalogTest(unittest.TestCase):
    def test_catalog_counts_per_league(self):
        counts = {league["key"]: len(teams_in_league(league["key"]))
                  for league in LEAGUES}
        self.assertEqual(counts, {"champions-league": 20,
                                  "ligat-haal": 14,
                                  "premier-league": 20,
                                  "la-liga": 20})
        self.assertEqual(len(TEAMS), 65)

    def test_hebrew_search_and_goal_name_forms(self):
        for text, team_id in [
                ("מכבי חיפה", "maccabi-haifa"),
                ("מכבי תל אביב", "maccabi-tel-aviv"),
                ('בית"ר ירושלים', "beitar-jerusalem"),
                ("הפועל באר שבע", "hapoel-beer-sheva"),
                ("ליברפול", "liverpool"),
                ("מנצ'סטר סיטי", "man-city"),
                ("מנצ'סטר יונייטד", "man-united"),
                ("ברצלונה", "barcelona"),
                ("ריאל מדריד", "real-madrid")]:
            self.assertEqual(find_team(text)["id"], team_id, text)
        # GOAL API name forms observed in real results 2026-12-31.
        for api_name, team_id in [
                ("Hap. Ramat Gan", "hapoel-ramat-gan"),
                ("H. Beer Sheva", "hapoel-beer-sheva"),
                ("Sakhnin", "bnei-sakhnin"),
                ("Netanya", "maccabi-netanya"),
                ("Kiryat Shmona", "ironi-kiryat-shmona"),
                ("Manchester Utd", "man-united"),
                ("Nottingham", "nottingham"),
                ("Ath Bilbao", "athletic-bilbao"),
                ("Dep. A Coruna", "deportivo"),
                ("Betis", "betis")]:
            self.assertEqual(team_id_for_api_name(api_name), team_id,
                             api_name)

    def test_no_alias_collisions(self):
        from src.teams import _norm
        owners = {}
        for team in TEAMS:
            for alias in team["aliases"] + [team["he"], team["api_name"]]:
                owners.setdefault(_norm(alias), set()).add(team["id"])
        collisions = {a: ids for a, ids in owners.items() if len(ids) > 1}
        self.assertEqual(collisions, {})


class ClientTest(unittest.TestCase):
    def test_missing_key_raises(self):
        env = dict(os.environ)
        env.pop("GOAL_API_KEY", None)
        with unittest.mock.patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError):
                goal_api.GoalApi()

    def test_next_kickoff(self):
        from datetime import datetime, timezone
        fixtures = snapshots(live_payload([
            ucl_match(),
            ucl_match(id="fixture-2",
                      kickoffUtc="2027-01-28T20:00:00.000Z"),
        ]))
        now = datetime(2027, 1, 20, tzinfo=timezone.utc)
        self.assertEqual(goal_api.next_kickoff(fixtures, now=now),
                         datetime(2027, 1, 27, 20, tzinfo=timezone.utc))

    def test_upcoming_fixtures_scans_by_date(self):
        # limit above 100 is rejected by GOAL API (HTTP 400, observed
        # 2026-12-31), so the next kickoff is found via the date
        # endpoint, stopping at the first day with a future match.
        from datetime import datetime, timezone
        api = goal_api.GoalApi(api_key="test-key")
        calls = []

        def fake_get(path):
            calls.append(path)
            if "2027-01-02" in path:
                return live_payload([league_match(
                    LIGAT_HAAL_ID, "Ligat Ha'al",
                    "Sakhnin", "Hapoel Haifa",
                    matchDate="2027-01-02",
                    kickoffUtc="2027-01-02T16:00:00.000Z")])
            return live_payload([])

        api._get = fake_get
        now = datetime(2026, 12, 31, 14, tzinfo=timezone.utc)
        fixtures = api.upcoming_fixtures(now=now)
        self.assertEqual([f["league"] for f in fixtures], ["ליגת העל"])
        self.assertEqual(goal_api.next_kickoff(fixtures, now=now),
                         datetime(2027, 1, 2, 16, tzinfo=timezone.utc))
        self.assertTrue(all("limit=100" in c for c in calls))


if __name__ == "__main__":
    unittest.main()
