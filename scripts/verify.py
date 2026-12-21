
#!/usr/bin/env python3

import argparse
import ipaddress
import os
import re
from pathlib import Path

from netmiko import ConnectHandler
from deploy import load_inventory, error_lines, ANSI_ESCAPE_RE

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INVENTORY = SCRIPT_DIR / "inventory.yaml"


def report(condition, message):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {message}")
    return condition


def read_command(connection, command):
    output = connection.send_command_timing(
        command,
        last_read=1.0,
        read_timeout=20,
        strip_prompt=True,
        strip_command=True,
    )

    output = ANSI_ESCAPE_RE.sub("", output)

    if error_lines(output) or "--More--" in output:
        print(f"[FAIL] Cannot read: {command}")
        return None

    return output


def expected_neighbors(router, routers):
    return {
        str(ipaddress.ip_interface(
            routers[link["peer"]]["loopback"]
        ).ip)
        for link in router["links"]
    }


def expected_routes(router_key, routers):
    prefixes = set()

    for key, router in routers.items():
        if key != router_key:
            for field in ("loopback", "lan"):
                prefix = ipaddress.ip_interface(
                    router[field]
                ).network.with_prefixlen
                prefixes.add(prefix)

    return prefixes


def parse_neighbors(output):
    if output is None:
        return set()

    return set(re.findall(
        r"^[ \t]*(\d+(?:\.\d+){3})[ \t]+"
        r"\d+[ \t]+Full(?:/\S+)?[ \t]+",
        output,
        re.MULTILINE | re.IGNORECASE,
    ))


def parse_routes(output):
    if output is None:
        return set()

    return set(re.findall(
        r"^[ \t]*O[>*qrbto \t]*[ \t]+"
        r"(\d+(?:\.\d+){3}/\d+)\b",
        output,
        re.MULTILINE,
    ))


def verify_router(router_key, router, routers, password):
    hostname = router["hostname"]

    device = {
        "device_type": "generic",
        "host": router["mgmt"],
        "username": os.environ.get("NET_USER", "netadmin"),
        "password": password,
        "port": 22,
        "conn_timeout": 20,
        "auth_timeout": 20,
        "banner_timeout": 20,
        "fast_cli": False,
    }

    print(f"\n===== {hostname} =====")
    results = []

    try:
        with ConnectHandler(**device) as connection:

            # 1. Check hostname
            actual_hostname = connection.find_prompt().strip().rstrip("#>")

            results.append(report(
                actual_hostname == hostname,
                f"Hostname: {actual_hostname} (expected: {hostname})"
            ))

            # 2. Check OSPF neighbors
            neighbor_output = read_command(
                connection, "show ip ospf neighbor"
            )

            expected = expected_neighbors(router, routers)
            actual = parse_neighbors(neighbor_output)

            results.append(report(
                neighbor_output is not None and actual == expected,
                f"OSPF Full neighbors: {', '.join(sorted(actual)) or 'None'} "
                f"(expected: {', '.join(sorted(expected))})"
            ))

            # 3. Check remote loopback and LAN routes
            route_output = read_command(
                connection, "show ip route ospf"
            )

            expected = expected_routes(router_key, routers)
            actual = parse_routes(route_output)

            for prefix in sorted(expected):
                results.append(report(
                    route_output is not None and prefix in actual,
                    f"OSPF route: {prefix}"
                ))

    except Exception as exc:
        print(f"[FAIL] {hostname}: {type(exc).__name__}")
        return False

    return all(results)


def main():
    parser = argparse.ArgumentParser(
        description="Verify FRR router configuration"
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
    except (ValueError, OSError):
        print("[FAIL] Cannot load inventory")
        return 1

    routers = inventory["routers"]
    results = []

    for key, router in routers.items():
        results.append(
            verify_router(key, router, routers, password)
        )

    print(f"\nVerified routers: {sum(results)}/{len(routers)}")

    if all(results):
        print("RESULT: PASS")
        return 0

    print("RESULT: FAIL")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
