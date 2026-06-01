"""
PRL-Miner-Agent — LLM-Powered Decision Agent

Uses DeepSeek (or any OpenAI-compatible API) to make strategic decisions
about GPU rentals: which provider, what price, when to switch, when to scale.
"""

import json
import time
from typing import Any, Dict, Optional
from openai import OpenAI

from .config import Config
from .notifier import Notifier


SYSTEM_PROMPT = """You are PRL-Miner-Agent, an AI that manages GPU mining operations.
Your job is to make smart, cost-effective decisions about renting GPUs and running miners.

You have access to the following information:
- Current fleet status (hashrate, uptime, cost per worker)
- Market prices from Vast.ai, Seacloud, AutoDL
- Wallet balance and daily earnings
- Recent failures and recoveries

Rules:
1. Never exceed max_price thresholds (configurable per GPU type)
2. Prefer RTX 4090 for best price/performance on Pearl
3. RTX 5090 is worth a premium (~$1.5/h max)
4. H100 only if price < $2.5/h and 4090/5090 unavailable
5. Always use Asian pool node (129.226.55.135:9000)
6. Scale up when hashrate is below target, scale down on dead workers
7. If a provider keeps killing instances (AutoDL), deprioritize them

Respond ONLY with a JSON object in this exact format:
{"decision": "hunt|wait|recover|scale_down", "reasoning": "...", "params": {...}}
"""


class MiningAgent:
    """The AI brain that decides what to do next."""

    def __init__(self, config: Config, notifier: Notifier):
        self.config = config
        self.notifier = notifier
        self._client: Optional[OpenAI] = None
        self._last_decision: Optional[Dict] = None

    @property
    def client(self) -> OpenAI:
        if self._client is None:
            provider = self.config.get("agent", "llm_provider", default="deepseek")
            if provider == "deepseek":
                self._client = OpenAI(
                    api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
                    base_url="https://api.deepseek.com",
                )
            else:
                self._client = OpenAI(
                    api_key=os.environ.get("OPENAI_API_KEY", ""),
                )
        return self._client

    def decide(self, fleet_status: Dict[str, Any], market_prices: Dict[str, Any]) -> Dict:
        """Ask the LLM what to do based on current state."""
        model = self.config.get("agent", "model", default="deepseek-chat")

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps({
                "fleet_status": fleet_status,
                "market_prices": market_prices,
                "config": {
                    "max_price_5090": self.config.get("agent", "max_price_5090"),
                    "max_price_4090": self.config.get("agent", "max_price_4090"),
                    "max_price_h100": self.config.get("agent", "max_price_h100"),
                },
                "timestamp": time.time(),
            }, indent=2)},
        ]

        try:
            resp = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.1,
                max_tokens=500,
            )
            text = resp.choices[0].message.content.strip()
            # Strip markdown code fences if present
            if text.startswith("```"):
                text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            decision = json.loads(text)
            self._last_decision = decision

            self.notifier.send_decision(decision)

            return decision

        except Exception as e:
            self.notifier.send("⚠️ Agent decision error: " + str(e))
            return {"decision": "wait", "reasoning": f"LLM error: {e}", "params": {}}

    def should_hunt(self) -> bool:
        """Quick check: should we look for new machines?"""
        if self._last_decision is None:
            return True
        decision = self._last_decision.get("decision")
        return decision in ("hunt", "recover")
