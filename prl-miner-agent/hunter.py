"""
PRL-Miner-Agent — GPU Hunter

Scans cloud GPU marketplaces for available hardware within budget.
Currently supports Vast.ai and Seacloud.
"""

import time
import json
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional

from .config import Config
from .notifier import Notifier


class GPUHunter:
    """Hunts for cheap GPU rentals across providers."""

    def __init__(self, config: Config, notifier: Notifier):
        self.config = config
        self.notifier = notifier

    def scan_vast(self) -> List[Dict[str, Any]]:
        """Scan Vast.ai for available GPUs within budget."""
        api_key = self.config.get("providers", "vast", "api_key")
        if not api_key:
            return []

        max_5090 = self.config.get("agent", "max_price_5090", default=1.5)
        max_4090 = self.config.get("agent", "max_price_4090", default=0.8)
        max_h100 = self.config.get("agent", "max_price_h100", default=2.5)

        offers = []
        gpu_types = [
            ("RTX_5090", max_5090, 340),
            ("RTX_4090", max_4090, 240),
            ("H100", max_h100, 675),
        ]

        for gpu_name, max_price, expected_th in gpu_types:
            url = (
                f"https://console.vast.ai/api/v0/bundles/"
                f"?gpu_name={gpu_name}"
                f"&limit=5"
                f"&order=total_floating_cost+asc"
            )
            req = urllib.request.Request(url)
            req.add_header("Authorization", f"Bearer {api_key}")

            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode())
                    for bundle in data.get("offers", []):
                        price = float(bundle.get("total_floating_cost", 999))
                        if price <= max_price:
                            offers.append({
                                "source": "vast",
                                "gpu": gpu_name,
                                "price": price,
                                "expected_hashrate": expected_th,
                                "bundle_id": bundle.get("id"),
                                "provider": bundle.get("machine", {}).get("provider", {}).get("slug", "unknown"),
                                "reliability": bundle.get("reliability", 0),
                                "score": bundle.get("score", 0),
                                "gpu_ram": bundle.get("gpu_ram", 0),
                                "cpu_cores": bundle.get("cpu_cores", 0),
                                "ram": bundle.get("ram", 0),
                                "storage": bundle.get("storage_cost", 0),
                            })
            except Exception as e:
                self.notifier.send(f"⚠️ Vast scan error ({gpu_name}): {e}")

        return offers

    def scan_seacloud(self) -> List[Dict[str, Any]]:
        """Scan Seacloud (westc) for available machines."""
        # Seacloud doesn't have a public API for instance availability,
        # this is a placeholder for future implementation.
        return []

    def scan(self) -> List[Dict[str, Any]]:
        """Scan all configured providers for available GPUs."""
        all_offers = []

        if self.config.get("providers", "vast", "enabled", default=False):
            all_offers.extend(self.scan_vast())

        if self.config.get("providers", "seacloud", "enabled", default=False):
            all_offers.extend(self.scan_seacloud())

        # Sort by price ascending
        all_offers.sort(key=lambda o: o["price"])

        return all_offers

    def find_best(self, offers: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Pick the best offer based on price/hashrate ratio."""
        if not offers:
            return None

        # Prefer RTX 4090 for best price/performance ratio
        # Unless RTX 5090 is close in price
        for o in offers:
            o["score"] = o["expected_hashrate"] / o["price"] if o["price"] > 0 else 0

        offers.sort(key=lambda o: o["score"], reverse=True)
        best = offers[0]
        self.notifier.send(
            f"🎯 Best offer: {best['gpu']} @ ${best['price']:.2f}/h "
            f"(~{best['expected_hashrate']} TH/s, score: {best['score']:.0f})"
        )
        return best
