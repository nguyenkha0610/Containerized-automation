
#!/usr/bin/env python3

import argparse
import ipaddress
import os
import re
from pathlib import Path
import time
import io
from contextlib import redirect_stdout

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


def save_router(router, password):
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

    try:
        with ConnectHandler(**device) as connection:
            output = read_command(connection, "write memory")

        if output is None:
            return report(False, f"{hostname}: Save failed")

        if "[OK]" not in output or re.search(
            r"error|failed|denied|cannot|can't",
            output,
            re.IGNORECASE,
        ):
            return report(False, f"{hostname}: Save not confirmed")

        return report(True, f"{hostname}: Configuration saved")

    except Exception as exc:
        return report(
            False, f"{hostname}: Save failed ({type(exc).__name__})"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Verify FRR router configuration"
    )

    parser.add_argument(
        "--inventory",
        type=Path,
        default=DEFAULT_INVENTORY,
    )

    parser.add_argument(
        "--save",
        action="store_true",
        help="Save only after all routers pass verification",
    )

    parser.add_argument(
        "--wait",
        type=int,
        default=45,
        help="OSPF convergence wait time in seconds",
    )

    args = parser.parse_args()

    if args.wait < 0:
        print("[FAIL] Invalid wait time")
        return 1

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
    deadline = time.monotonic() + args.wait
    attempt = 0

    while True:
        attempt += 1
        buffer = io.StringIO()
        results = []

        print(f"[INFO] Verification attempt {attempt}")

        with redirect_stdout(buffer):
            for key, router in routers.items():
                results.append(
                    verify_router(key, router, routers, password)
                )

        print(f"[INFO] Verified routers: {sum(results)}/{len(routers)}")

        if all(results):
            print(buffer.getvalue(), end="")
            break

        remaining = deadline - time.monotonic()

        if remaining <= 0:
            print(buffer.getvalue(), end="")
            print("[INFO] Configuration was NOT saved")
            print("RESULT: FAIL")
            return 1

        delay = min(5, remaining)
        print(f"[INFO] Waiting {delay:.1f}s before retry...")
        time.sleep(delay)

    if args.save:
        print("\n===== SAVING CONFIGURATION =====")

        for router in routers.values():
            if not save_router(router, password):
                print("[FAIL] Save operation incomplete")
                print("RESULT: FAIL")
                return 1
    else:
        print("[INFO] Verification only. Configuration was NOT saved")

    print("\nRESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

