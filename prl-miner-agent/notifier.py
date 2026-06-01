"""
PRL-Miner-Agent — Notifier

Sends notifications via Telegram bot.
"""

import urllib.request
import urllib.parse
import json
from typing import Optional

from .config import Config


class Notifier:
    """Sends Telegram notifications for miner events."""

    def __init__(self, config: Config):
        self.config = config
        self._cached_bot_token: Optional[str] = None
        self._cached_chat_id: Optional[str] = None

    @property
    def _enabled(self) -> bool:
        return self.config.get("notifications", "telegram", "enabled", default=False)

    @property
    def _bot_token(self) -> Optional[str]:
        if self._cached_bot_token is None:
            self._cached_bot_token = self.config.get("notifications", "telegram", "bot_token")
        return self._cached_bot_token

    @property
    def _chat_id(self) -> Optional[str]:
        if self._cached_chat_id is None:
            self._cached_chat_id = self.config.get("notifications", "telegram", "chat_id")
        return self._cached_chat_id

    @property
    def _proxy(self) -> Optional[str]:
        return self.config.get("notifications", "telegram", "proxy")

    def send(self, message: str):
        """Send a message to Telegram."""
        if not self._enabled or not self._bot_token or not self._chat_id:
            print(f"[Notify] {message}")
            return

        url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        data = urllib.parse.urlencode({
            "chat_id": self._chat_id,
            "text": message[:4096],
            "parse_mode": "HTML",
        }).encode()

        req = urllib.request.Request(url, data=data, method="POST")
        if self._proxy:
            proxy_handler = urllib.request.ProxyHandler({"https": self._proxy, "http": self._proxy})
            opener = urllib.request.build_opener(proxy_handler)
        else:
            opener = urllib.request.build_opener()

        try:
            with opener.open(req, timeout=10) as resp:
                result = json.loads(resp.read().decode())
                if not result.get("ok"):
                    print(f"[Notify] Telegram error: {result}")
        except Exception as e:
            print(f"[Notify] Send failed: {e}")

    def send_decision(self, decision: dict):
        """Send agent decision notification."""
        decision_text = decision.get("decision", "unknown")
        reasoning = decision.get("reasoning", "")[:200]
        emoji = {
            "hunt": "🎯", "wait": "⏳", "recover": "🔄", "scale_down": "📉",
        }.get(decision_text, "🤖")

        self.send(
            f"{emoji} Agent decision: <b>{decision_text}</b>\n"
            f"└ {reasoning}"
        )

    def send_fleet_summary(self, summary: str):
        """Send fleet summary."""
        self.send(summary)
