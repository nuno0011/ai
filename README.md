# PRL-Miner-Agent 🤖⛏️

> AI-powered autonomous GPU miner management for Pearl (PRL) network.

An intelligent agent that automatically hunts for cheap GPU rentals, deploys Pearl miners, monitors their health, and recovers from failures — all driven by LLM-based decision making.

## Features

- **🤖 AI-Driven Decisions** — Uses LLM to decide which cloud provider, GPU type, and price threshold to target
- **🎯 Auto Hunt** — Scans Vast.ai, Seacloud, and AutoDL for available GPUs (RTX 4090, RTX 5090, H100)
- **🚀 Auto Deploy** — SSH in and deploy `pearl-miner-v10` with zero manual config
- **💀 Auto Recover** — Detects dead miners, terminates orphaned instances, and re-rents
- **📢 Telegram Alerts** — Reports every action: rented, deployed, earning, dead, recovered
- **📊 Fleet Dashboard** — Real-time hashrate, uptime, and earnings across all workers
- **🌐 GFW-Friendly** — Works behind the Great Firewall with proxy support

## Quick Start

```bash
# 1. Clone & install
git clone https://github.com/nuno0011/ai.git
cd ai/prl-miner-agent

# 2. Configure
cp config.example.yaml config.yaml
# Edit config.yaml with your API keys

# 3. Run
python3 agent.py
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│  LLM Brain  │────▶│  Scheduler   │────▶│  Hunter      │
│ (DeepSeek)  │     │  (Cron Loop) │     │  Vast/Seacloud│
└─────────────┘     └──────────────┘     └──────────────┘
                          │                      │
                          ▼                      ▼
                    ┌──────────────┐     ┌──────────────┐
                    │  Deployer    │     │  Monitor     │
                    │  SSH + scp   │     │  Hashrate    │
                    └──────────────┘     └──────────────┘
                          │                      │
                          └──────────┬───────────┘
                                     ▼
                            ┌────────────────┐
                            │  Telegram Bot   │
                            │  Notifications  │
                            └────────────────┘
```

## Supported Providers

| Provider | Status | Notes |
|----------|--------|-------|
| Vast.ai | ✅ Production | Auto-bid, SSH deploy |
| Seacloud | ✅ Production | westc region |
| AutoDL | ⚠️ Beta | Mining bans, expect kills |
| Clore.ai | 🚧 Planned | |

## Configuration

See `config.example.yaml` for all options. Key settings:

```yaml
agent:
  llm_provider: deepseek
  model: deepseek-chat
  decision_interval: 600  # seconds

miner:
  version: v10
  download_url: https://pearlhash.xyz/downloads/pearl-miner-v10
  pool_node: 129.226.55.135:9000

wallet:
  address: prl1p6ma7a9gk5pgkuf3v4zc5p44ej28ze6xkrlwqhmg9v4tsd73mp0fqg89pxz
```

## Telemetry

```
[2026-06-01 12:00] 🤖 Agent: scanning Vast for RTX 5090 < $1.5/h
[2026-06-01 12:01] 🎯 Found! Instance 12345678 @ $1.2/h
[2026-06-01 12:02] 🚀 Deploying pearl-miner-v10...
[2026-06-01 12:03] ✅ Deployed. Hashrate: 345 TH/s
[2026-06-01 12:10] 📊 Fleet: 3 workers, total 890 TH/s
[2026-06-01 14:05] 💀 Worker "westc1" dead. Re-renting...
```

## Why This Exists

This project emerged from real-world Pearl mining operations. After manually managing dozens of instances across multiple cloud providers — and having them killed, banned, and resurrected countless times — we built an AI agent to handle the grunt work autonomously.

## License

MIT
