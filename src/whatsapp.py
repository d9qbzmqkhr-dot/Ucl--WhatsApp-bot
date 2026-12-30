"""WhatsApp Cloud API sender (Meta).

Free-form text works inside the 24-hour customer-service window.
Outside it, Meta requires a pre-approved template message; template
sending is stubbed here with the exact payload shape to fill in once
templates are approved in Meta Business Manager.
"""

import json
import os
import urllib.request


class WhatsApp:
    def __init__(self, token=None, phone_number_id=None):
        self.token = token or os.environ.get("WHATSAPP_TOKEN")
        self.phone_number_id = phone_number_id or os.environ.get(
            "WHATSAPP_PHONE_NUMBER_ID")
        if not self.token or not self.phone_number_id:
            raise RuntimeError(
                "Missing WHATSAPP_TOKEN / WHATSAPP_PHONE_NUMBER_ID")

    def _post(self, payload):
        url = f"https://graph.facebook.com/v21.0/{self.phone_number_id}/messages"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.load(resp)

    def send_text(self, phone: str, text: str):
        return self._post({
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "text",
            "text": {"body": text},
        })

    def send_template(self, phone: str, template_name: str, params):
        return self._post({
            "messaging_product": "whatsapp",
            "to": phone,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "he"},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": p} for p in params],
                }],
            },
        })


class ConsoleWhatsApp:
    """Dry-run sender for simulation and tests."""

    def __init__(self):
        self.sent = []

    def send_text(self, phone, text):
        self.sent.append((phone, text))
        print(f"→ {phone}: {text}")
