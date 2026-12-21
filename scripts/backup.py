
#!/usr/bin/env python3

import argparse
import os
import re
from datetime import datetime
from pathlib import Path

from netmiko import ConnectHandler
from deploy import load_inventory, error_lines

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INVENTORY = SCRIPT_DIR / "inventory.yaml"
BACKUP_DIR = SCRIPT_DIR / "backups"


def backup_router(router, password, timestamp):
    hostname = router["hostname"]

    if not re.fullmatch(r"[A-Za-z0-9_-]+", hostname):
        print("[FAIL] Invalid hostname")
        return False

    device = {
        "device_type": "generic",
        "host": router["mgmt"],
        "username": os.environ.get("NET_USER", "netadmin"),
        "password": password,
        "port": 22,
        "timeout": 20,
        "conn_timeout": 20,
        "auth_timeout": 20,
        "banner_timeout": 20,
        "fast_cli": False,
    }

    try:
        print(f"[INFO] Connecting to {hostname}...")

        with ConnectHandler(**device) as connection:
            config = connection.send_command_timing(
                "show running-config",
                last_read=2.0,
                read_timeout=30,
                strip_prompt=True,
                strip_command=True,
            )

        if not config.strip() or error_lines(config):
            print(f"[FAIL] {hostname}: Cannot read configuration")
            return False

        if "--More--" in config or not re.search(
            r"^\s*end\s*$", config, re.MULTILINE
        ):
            print(f"[FAIL] {hostname}: Incomplete configuration")
            return False

        if re.search(
            r"^\s*(?:enable\s+password|password|"
            r"neighbor\s+\S+\s+password|ip\s+ospf\s+"
            r"(?:authentication-key|message-digest-key))\b",
            config,
            re.MULTILINE | re.IGNORECASE,
        ):
            print(f"[FAIL] {hostname}: Sensitive configuration detected")
            return False

        filename = BACKUP_DIR / f"{hostname}-{timestamp}.cfg"

        with filename.open("x", encoding="utf-8") as file:
            file.write(config.strip() + "\n")

        print(f"[PASS] {hostname}: Saved {filename.name}")
        return True

    except Exception as exc:
        print(f"[FAIL] {hostname}: {type(exc).__name__}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Backup running configurations of FRR routers"
    )

    parser.add_argument(
        "--inventory",
        type=Path,
        default=DEFAULT_INVENTORY,
    )

    args = parser.parse_args()

    password = os.environ.get("NET_PASS")

    if not password:
        print("[FAIL] NET_PASS is not set")
        return 1

    try:
        inventory = load_inventory(args.inventory)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    except (ValueError, OSError):
        print("[FAIL] Cannot load inventory or create backup directory")
        return 1

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")

    success = 0
    routers = inventory["routers"]

    for router in routers.values():
        if backup_router(router, password, timestamp):
            success += 1

    print(f"\nBackup completed: {success}/{len(routers)} routers")

    if success == len(routers):
        print("RESULT: PASS")
        return 0

    print("RESULT: FAIL")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
