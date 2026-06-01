"""
PRL-Miner-Agent — Deployer

SSH into rented instances and deploys Pearl miner.
Supports password and key-based auth.
"""

import time
import paramiko
from typing import Dict, Any, Optional, Tuple

from .config import Config
from .notifier import Notifier


MINER_INSTALL_SCRIPT = """#!/bin/bash
set -e

# Download miner
curl -sL {download_url} -o pearl-miner
chmod +x pearl-miner

# Create worker name
WORKER="{worker_name}"

# Run miner in background
nohup ./pearl-miner \
    --pool {pool_node} \
    --wallet {wallet_address} \
    --worker "$WORKER" \
    > miner.log 2>&1 &

echo "Miner started. PID: $!"
echo "Worker: $WORKER"
echo "Pool: {pool_node}"
"""


class Deployer:
    """SSH-based Pearl miner deployer."""

    def __init__(self, config: Config, notifier: Notifier):
        self.config = config
        self.notifier = notifier

    def deploy(
        self,
        host: str,
        port: int,
        username: str,
        password: Optional[str] = None,
        key_path: Optional[str] = None,
        worker_name: str = "worker",
    ) -> Tuple[bool, str]:
        """
        SSH into a machine and deploy the Pearl miner.

        Returns (success, message).
        """
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            # Connect
            if password:
                client.connect(host, port=port, username=username, password=password, timeout=30)
            elif key_path:
                key = paramiko.RSAKey.from_private_key_file(key_path)
                client.connect(host, port=port, username=username, pkey=key, timeout=30)
            else:
                return False, "No auth method provided (need password or key_path)"

            # Build install script
            script = MINER_INSTALL_SCRIPT.format(
                download_url=self.config.get("miner", "download_url"),
                pool_node=self.config.get("miner", "pool_node"),
                wallet_address=self.config.wallet_address,
                worker_name=worker_name,
            )

            # Upload and run
            stdin, stdout, stderr = client.exec_command(
                f"bash -s << 'HERMES_DEPLOY'\n{script}\nHERMES_DEPLOY"
            )
            exit_code = stdout.channel.recv_exit_status()
            output = stdout.read().decode().strip()
            error = stderr.read().decode().strip()

            client.close()

            if exit_code == 0:
                self.notifier.send(
                    f"🚀 Deployed {worker_name} on {host}:{port}\n"
                    f"├ Pool: {self.config.pool_node}\n"
                    f"├ Wallet: {self.config.wallet_address[:16]}...\n"
                    f"└ Output: {output[:200]}"
                )
                return True, output
            else:
                self.notifier.send(f"❌ Deploy failed on {host}: {error[:200]}")
                return False, error

        except Exception as e:
            msg = f"SSH error on {host}:{port}: {e}"
            self.notifier.send(f"❌ {msg}")
            return False, msg

    def check_health(self, host: str, port: int, username: str,
                     password: Optional[str] = None,
                     key_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """SSH in and check miner status."""
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            if password:
                client.connect(host, port=port, username=username, password=password, timeout=15)
            elif key_path:
                key = paramiko.RSAKey.from_private_key_file(key_path)
                client.connect(host, port=port, username=username, pkey=key, timeout=15)
            else:
                return None

            # Check miner process
            stdin, stdout, stderr = client.exec_command(
                "ps aux | grep pearl-miner | grep -v grep || echo 'NOT_RUNNING'"
            )
            process_info = stdout.read().decode().strip()

            # Check hashrate from logs
            stdin, stdout, stderr = client.exec_command(
                "tail -20 miner.log 2>/dev/null || echo 'NO_LOG'"
            )
            log_tail = stdout.read().decode().strip()

            # Get uptime
            stdin, stdout, stderr = client.exec_command("uptime -p")
            uptime = stdout.read().decode().strip()

            client.close()

            is_running = "pearl-miner" in process_info and "NOT_RUNNING" not in process_info

            return {
                "host": host,
                "running": is_running,
                "process": process_info[:200],
                "log_tail": log_tail[:500],
                "uptime": uptime,
            }

        except Exception:
            return None
