"""
PRL-Miner-Agent — Configuration Management

Loads and validates YAML config with environment variable overrides.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict


class Config:
    """Configuration loader with env var overrides."""

    DEFAULTS = {
        "agent": {
            "llm_provider": "deepseek",
            "model": "deepseek-chat",
            "decision_interval": 600,
            "max_price_5090": 1.5,
            "max_price_4090": 0.8,
            "max_price_h100": 2.5,
        },
        "miner": {
            "version": "v10",
            "download_url": "https://pearlhash.xyz/downloads/pearl-miner-v10",
            "pool_node": "129.226.55.135:9000",
        },
        "wallet": {
            "address": "",
        },
        "providers": {
            "vast": {"enabled": True, "api_key": ""},
            "seacloud": {"enabled": True, "api_key": ""},
            "autodl": {"enabled": False, "api_key": ""},
        },
        "notifications": {
            "telegram": {
                "enabled": True,
                "bot_token": "",
                "chat_id": "",
                "proxy": "",
            }
        },
        "naming": {
            "prefix": "算力自由",
            "start_index": 1,
        },
    }

    def __init__(self, path: str = "config.yaml"):
        self.path = Path(path)
        self._data: Dict[str, Any] = {}
        self.load()

    def load(self):
        """Load config from file, falling back to defaults."""
        self._data = dict(self.DEFAULTS)

        if self.path.exists():
            with open(self.path) as f:
                loaded = yaml.safe_load(f) or {}
                self._deep_merge(self._data, loaded)

        # Environment variable overrides
        self._env_override("WALLET_ADDRESS", "wallet", "address")
        self._env_override("VAST_API_KEY", "providers", "vast", "api_key")
        self._env_override("SEACLOUD_API_KEY", "providers", "seacloud", "api_key")
        self._env_override("TELEGRAM_BOT_TOKEN", "notifications", "telegram", "bot_token")
        self._env_override("TELEGRAM_CHAT_ID", "notifications", "telegram", "chat_id")
        self._env_override("TELEGRAM_PROXY", "notifications", "telegram", "proxy")

    def _env_override(self, env_var: str, *keys: str):
        """Override config value from environment variable if set."""
        val = os.environ.get(env_var)
        if val is not None:
            target = self._data
            for k in keys[:-1]:
                target = target.setdefault(k, {})
            target[keys[-1]] = val

    def _deep_merge(self, base: dict, override: dict):
        """Recursively merge override into base dict."""
        for key, val in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(val, dict):
                self._deep_merge(base[key], val)
            else:
                base[key] = val

    def get(self, *keys: str, default=None):
        """Get a nested config value safely."""
        target = self._data
        for k in keys:
            if isinstance(target, dict):
                target = target.get(k)
                if target is None:
                    return default
            else:
                return default
        return target

    def __getitem__(self, key):
        return self._data[key]

    @property
    def wallet_address(self) -> str:
        return self.get("wallet", "address") or self.DEFAULTS["wallet"]["address"]

    @property
    def pool_node(self) -> str:
        return self.get("miner", "pool_node") or self.DEFAULTS["miner"]["pool_node"]

    def dump(self) -> str:
        return yaml.dump(self._data, default_flow_style=False)
