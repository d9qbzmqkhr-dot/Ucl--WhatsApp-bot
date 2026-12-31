"""API-Football client (api-sports.io). Champions League = league 2."""

import json
import os
import urllib.request

from .teams import team_id_for_api_name

BASE = "https://v3.football.api-sports.io"
CHAMPIONS_LEAGUE_ID = 2


class ApiFootball:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get("API_FOOTBALL_KEY")
        if not self.api_key:
            raise RuntimeError("Missing API_FOOTBALL_KEY environment variable")

    def _get(self, path):
        req = urllib.request.Request(
            BASE + path, headers={"x-apisports-key": self.api_key})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.load(resp)

    def live_champions_league(self):
        """Current live UCL fixtures as engine snapshots."""
        data = self._get(f"/fixtures?live=all&league={CHAMPIONS_LEAGUE_ID}")
        return [self._snapshot(item) for item in data.get("response", [])]

    def fixture_events(self, fixture_id):
        data = self._get(f"/fixtures/events?fixture={fixture_id}")
        events = []
        for item in data.get("response", []):
            events.append({
                "type": item.get("type"),
                "detail": item.get("detail"),
                "minute": (item.get("time") or {}).get("elapsed"),
                "player": (item.get("player") or {}).get("name"),
            })
        return events

    @staticmethod
    def _snapshot(item):
        fixture = item["fixture"]
        home = item["teams"]["home"]["name"]
        away = item["teams"]["away"]["name"]
        return {
            "fixture_id": fixture["id"],
            "home": home,
            "away": away,
            "home_team_id": team_id_for_api_name(home),
            "away_team_id": team_id_for_api_name(away),
            "league": "ליגת האלופות",
            "league_id": CHAMPIONS_LEAGUE_ID,
            "status": fixture["status"]["short"],
            "minute": fixture["status"].get("elapsed"),
            "home_goals": item["goals"]["home"],
            "away_goals": item["goals"]["away"],
            "events": [],
        }
