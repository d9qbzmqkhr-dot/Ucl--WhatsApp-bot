"""Incoming WhatsApp messages: subscribe / unsubscribe / help.

handle_incoming(phone, text, subs) -> reply text (pure logic, testable).
serve() runs a tiny stdlib HTTP server for Meta's webhook.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import messages
from .teams import find_team, team_by_id


def handle_incoming(phone: str, text: str, subs) -> str:
    text = (text or "").strip()
    if text in ("הקבוצות שלי", "my teams"):
        teams = [team_by_id(t)["he"] for t in subs.teams_of(phone)
                 if team_by_id(t)]
        if not teams:
            return "עדיין לא נרשמת לאף קבוצה.\n" + messages.HELP
        return "הקבוצות שלך: " + ", ".join(teams)

    for prefix in ("הסר ", "בטל ", "remove "):
        if text.startswith(prefix):
            team = find_team(text[len(prefix):])
            if team:
                return messages.unsubscribe_reply(
                    team, subs.unsubscribe(phone, team["id"]))
            return "לא זיהיתי את הקבוצה. " + messages.HELP

    team = find_team(text)
    if team:
        return messages.subscribe_reply(team, subs.subscribe(phone, team["id"]))

    return messages.HELP


def serve(subs, whatsapp, port=8080):
    verify_token = os.environ.get("WHATSAPP_VERIFY_TOKEN", "")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # Meta webhook verification
            from urllib.parse import parse_qs, urlparse
            params = parse_qs(urlparse(self.path).query)
            if params.get("hub.verify_token", [""])[0] == verify_token:
                body = params.get("hub.challenge", [""])[0].encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(403)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    for msg in change.get("value", {}).get("messages", []):
                        phone = msg.get("from")
                        text = (msg.get("text") or {}).get("body", "")
                        if phone:
                            reply = handle_incoming(phone, text, subs)
                            whatsapp.send_text(phone, reply)
            self.send_response(200)
            self.end_headers()

        def log_message(self, *args):
            pass

    print(f"Webhook listening on :{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
