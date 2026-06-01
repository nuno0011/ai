#!/usr/bin/env python3
"""
PRL-Miner-Agent 🤖⛏️

AI-powered autonomous GPU miner management for Pearl (PRL) network.

Usage:
    python3 agent.py                    # Run with config.yaml
    python3 agent.py --config my.yaml   # Custom config path
    python3 agent.py --once             # Single decision cycle
"""

import os
import sys
import time
import signal
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from prl_miner_agent.config import Config
from prl_miner_agent.notifier import Notifier
from prl_miner_agent.agent import MiningAgent
from prl_miner_agent.hunter import GPUHunter
from prl_miner_agent.deployer import Deployer
from prl_miner_agent.monitor import Monitor


running = True


def signal_handler(sig, frame):
    global running
    print("\n⏹️  Shutting down...")
    running = False


def main():
    global running
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    parser = argparse.ArgumentParser(description="PRL-Miner-Agent")
    parser.add_argument("--config", default="config.yaml", help="Config file path")
    parser.add_argument("--once", action="store_true", help="Run one decision cycle and exit")
    args = parser.parse_args()

    # Init
    config = Config(args.config)
    notifier = Notifier(config)
    agent = MiningAgent(config, notifier)
    hunter = GPUHunter(config, notifier)
    deployer = Deployer(config, notifier)
    monitor = Monitor(config, notifier)

    notifier.send("🤖⛏️ <b>PRL-Miner-Agent</b> starting up...")

    decision_interval = config.get("agent", "decision_interval", default=600)

    while running:
        try:
            # 1. Get fleet status
            fleet_status = monitor.get_status()
            print(f"\n[{time.strftime('%H:%M:%S')}] Fleet: {fleet_status['alive']}/{fleet_status['total_workers']} alive, {fleet_status['total_hashrate_th']:.0f} TH/s")

            # 2. Scan market prices
            offers = hunter.scan()
            print(f"[{time.strftime('%H:%M:%S')}] Market: {len(offers)} offers found")

            # 3. LLM decides what to do
            decision = agent.decide(fleet_status, {
                "offers": [{"gpu": o["gpu"], "price": o["price"]} for o in offers[:5]],
                "offer_count": len(offers),
            })
            print(f"[{time.strftime('%H:%M:%S')}] Decision: {decision.get('decision')} — {decision.get('reasoning', '')[:80]}")

            # 4. Execute decision
            if decision.get("decision") == "hunt" and offers:
                best = hunter.find_best(offers)
                if best:
                    notifier.send(
                        f"🎯 Would rent: {best['gpu']} @ ${best['price']:.2f}/h "
                        f"(bundle {best.get('bundle_id')})\n"
                        f"└ Auto-rent not implemented yet — rent manually or via GPU-Hunter"
                    )

            # 5. Fleet report
            if fleet_status["alive"] > 0:
                notifier.send_fleet_summary(monitor.summary_text())

            if args.once:
                break

            # Wait for next cycle
            print(f"[{time.strftime('%H:%M:%S')}] Next decision in {decision_interval}s...")
            for _ in range(decision_interval // 5):
                if not running:
                    break
                time.sleep(5)

        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error in main loop: {e}")
            notifier.send(f"⚠️ Agent error: {e}")
            time.sleep(60)

    notifier.send("🤖⛏️ <b>PRL-Miner-Agent</b> shutting down.")
    print("Done.")


if __name__ == "__main__":
    main()
