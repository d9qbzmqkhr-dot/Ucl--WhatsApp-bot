"""Subscriptions: which phone numbers follow which teams.

Stored as JSON: {"9725XXXXXXXX": ["real-madrid", "barcelona"], ...}
A user may follow one team or many.
"""

import json
import os


class Subscriptions:
    def __init__(self, path="data/subscriptions.json"):
        self.path = path
        self._data = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self._data = json.load(f)

    def _save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def subscribe(self, phone: str, team_id: str) -> bool:
        """Add a team to a user. Returns True if newly added."""
        teams = self._data.setdefault(phone, [])
        if team_id in teams:
            return False
        teams.append(team_id)
        self._save()
        return True

    def unsubscribe(self, phone: str, team_id: str) -> bool:
        teams = self._data.get(phone, [])
        if team_id not in teams:
            return False
        teams.remove(team_id)
        if not teams:
            del self._data[phone]
        self._save()
        return True

    def teams_of(self, phone: str):
        return list(self._data.get(phone, []))

    def subscribers_of(self, team_id: str):
        return [phone for phone, teams in self._data.items() if team_id in teams]

    def subscribers_for_match(self, home_team_id, away_team_id):
        """Everyone following either side, deduplicated."""
        phones = set()
        for team_id in (home_team_id, away_team_id):
            if team_id:
                phones.update(self.subscribers_of(team_id))
        return sorted(phones)
