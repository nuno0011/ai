"""
PRL-Miner-Agent — Monitor

Tracks miner fleet health: hashrate, uptime, earnings, dead instances.
"""

import time
import json
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

from .config import Config
from .notifier import Notifier


class FleetRecord:
    """Represents a known miner instance in the fleet."""

    def __init__(self, name: str, host: str, port: int, gpu: str = "unknown",
                 price: float = 0, provider: str = "unknown"):
        self.name = name
        self.host = host
        self.port = port
        self.gpu = gpu
        self.price = price
        self.provider = provider
        self.deployed_at = time.time()
        self.last_seen = time.time()
        self.hashrate: Optional[float] = None
        self.alive = True
        self.death_count = 0

    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "gpu": self.gpu,
            "price": self.price,
            "provider": self.provider,
            "deployed_at": self.deployed_at,
            "uptime": time.time() - self.deployed_at,
            "last_seen": self.last_seen,
            "hashrate": self.hashrate,
            "alive": self.alive,
            "death_count": self.death_count,
        }


class Monitor:
    """Fleet health monitor."""

    def __init__(self, config: Config, notifier: Notifier):
        self.config = config
        self.notifier = notifier
        self.fleet: Dict[str, FleetRecord] = {}

    def register(self, name: str, host: str, port: int, gpu: str = "unknown",
                 price: float = 0, provider: str = "unknown") -> FleetRecord:
        """Register a new miner in the fleet."""
        record = FleetRecord(name, host, port, gpu, price, provider)
        self.fleet[name] = record
        return record

    def mark_dead(self, name: str) -> bool:
        """Mark a worker as dead and return True if it was previously alive."""
        record = self.fleet.get(name)
        if record and record.alive:
            record.alive = False
            record.death_count += 1
            self.notifier.send(
                f"💀 {name} died (death #{record.death_count})"
            )
            return True
        return False

    def mark_alive(self, name: str, hashrate: Optional[float] = None):
        """Mark a worker as alive and update its stats."""
        record = self.fleet.get(name)
        if record:
            record.alive = True
            record.last_seen = time.time()
            if hashrate is not None:
                record.hashrate = hashrate

    def remove(self, name: str):
        """Remove a worker from the fleet (permanently dead/terminated)."""
        if name in self.fleet:
            del self.fleet[name]

    def get_status(self) -> Dict[str, Any]:
        """Get full fleet status summary."""
        alive = [r for r in self.fleet.values() if r.alive]
        dead = [r for r in self.fleet.values() if not r.alive]
        total_hashrate = sum(r.hashrate or 0 for r in alive)
        hourly_cost = sum(r.price for r in alive)

        return {
            "total_workers": len(self.fleet),
            "alive": len(alive),
            "dead": len(dead),
            "total_hashrate_th": total_hashrate,
            "hourly_cost": hourly_cost,
            "daily_cost": hourly_cost * 24,
            "workers": {
                name: rec.to_dict()
                for name, rec in self.fleet.items()
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def summary_text(self) -> str:
        """Short text summary for Telegram."""
        s = self.get_status()
        lines = [
            f"📊 Fleet Report ({s['alive']}/{s['total_workers']} alive)",
            f"├ Total: {s['total_hashrate_th']:.0f} TH/s",
            f"├ Cost: ${s['hourly_cost']:.2f}/h (${s['daily_cost']:.2f}/day)",
        ]
        if s["dead"] > 0:
            lines.append(f"└ Dead: {s['dead']} 💀")
        return "\n".join(lines)
