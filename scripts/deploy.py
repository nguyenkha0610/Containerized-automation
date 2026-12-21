#!/usr/bin/env python3
"""Render and apply FRRouting OSPF configuration from inventory.yaml.

The router image opens /usr/bin/vtysh directly as the SSH login shell. For that
reason the script uses Netmiko's generic SSH transport and explicitly sends
'configure terminal' / 'end'; Netmiko's Linux driver is intended for a Linux
shell and its privilege handling is not suitable for this vtysh login shell.

The script never saves the running configuration. Save is handled separately
by verify.py --save after the whole topology has passed verification.
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import re
import sys
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_INVENTORY = SCRIPT_DIR / "inventory.yaml"
DEFAULT_TEMPLATE = SCRIPT_DIR / "templates" / "ospf.j2"
ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render and apply OSPF configuration to the three FRR routers."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Render and print configuration without opening SSH connections.",
    )
    parser.add_argument(
        "--inventory",
        type=Path,
        default=DEFAULT_INVENTORY,
        help="Path to inventory YAML (default: scripts/inventory.yaml).",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=DEFAULT_TEMPLATE,
        help="Path to Jinja2 template (default: scripts/templates/ospf.j2).",
    )
    return parser.parse_args()


def require_ipv4_interface(value: Any, context: str) -> ipaddress.IPv4Interface:
    if not isinstance(value, str):
        raise ValueError(f"{context} must be an IPv4 interface string.")
    try:
        interface = ipaddress.ip_interface(value)
    except ValueError as exc:
        raise ValueError(f"Invalid IPv4 interface '{value}' in {context}.") from exc
    if not isinstance(interface, ipaddress.IPv4Interface):
        raise ValueError(f"{context} must use IPv4, not IPv6.")
    return interface


def require_ipv4_address(value: Any, context: str) -> ipaddress.IPv4Address:
    if not isinstance(value, str):
        raise ValueError(f"{context} must be an IPv4 address string.")
    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError(f"Invalid IPv4 address '{value}' in {context}.") from exc
    if not isinstance(address, ipaddress.IPv4Address):
        raise ValueError(f"{context} must use IPv4, not IPv6.")
    return address


def load_inventory(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as file:
            data = yaml.safe_load(file)
    except OSError as exc:
        raise ValueError(f"Cannot read inventory '{path}': {exc}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in '{path}': {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("routers"), dict):
        raise ValueError("Inventory must contain a 'routers' mapping.")
    routers = data["routers"]
    if len(routers) != 3:
        raise ValueError(f"This project requires exactly 3 routers; found {len(routers)}.")

    hostnames: set[str] = set()
    router_ids: set[str] = set()
    for router_key, router in routers.items():
        if not isinstance(router, dict):
            raise ValueError(f"Router '{router_key}' must be a mapping.")
        required = ("hostname", "mgmt", "loopback", "lan", "links")
        missing = [key for key in required if key not in router]
        if missing:
            raise ValueError(
                f"Router '{router_key}' is missing fields: {', '.join(missing)}"
            )
        if not isinstance(router["hostname"], str) or not router["hostname"].strip():
            raise ValueError(f"Router '{router_key}' has an empty/invalid hostname.")
        if router["hostname"] in hostnames:
            raise ValueError(f"Duplicate router hostname: {router['hostname']}.")
        hostnames.add(router["hostname"])

        require_ipv4_address(router["mgmt"], f"{router_key}.mgmt")
        loopback = require_ipv4_interface(router["loopback"], f"{router_key}.loopback")
        if loopback.network.prefixlen != 32:
            raise ValueError(f"{router_key}.loopback must be /32.")
        router_id = str(loopback.ip)
        if router_id in router_ids:
            raise ValueError(f"Duplicate OSPF router ID: {router_id}.")
        router_ids.add(router_id)
        require_ipv4_interface(router["lan"], f"{router_key}.lan")

        if not isinstance(router["links"], list):
            raise ValueError(f"Router '{router_key}': 'links' must be a list.")
        for index, link in enumerate(router["links"]):
            context = f"{router_key}.links[{index}]"
            if not isinstance(link, dict):
                raise ValueError(f"{context} must be a mapping.")
            for field in ("name", "address", "peer"):
                if field not in link:
                    raise ValueError(f"{context} is missing '{field}'.")
            if not isinstance(link["name"], str) or not link["name"].strip():
                raise ValueError(f"{context}.name must be a non-empty string.")
            if not isinstance(link["peer"], str) or link["peer"] not in routers:
                raise ValueError(f"{context}.peer must reference a router in inventory.")
            if link["peer"] == router_key:
                raise ValueError(f"{context}.peer cannot reference itself.")
            require_ipv4_interface(link["address"], f"{context}.address")

    return data


def network_prefix(value: str, context: str) -> str:
    return require_ipv4_interface(value, context).network.with_prefixlen


def build_router_context(router_key: str, router: dict[str, Any]) -> dict[str, Any]:
    loopback = require_ipv4_interface(router["loopback"], f"{router_key}.loopback")
    networks = {
        loopback.network.with_prefixlen,
        network_prefix(router["lan"], f"{router_key}.lan"),
    }
    for index, link in enumerate(router["links"]):
        networks.add(
            network_prefix(link["address"], f"{router_key}.links[{index}].address")
        )

    return {
        "hostname": router["hostname"],
        "mgmt": router["mgmt"],
        "loopback": str(loopback),
        "loopback_ip": str(loopback.ip),
        # Numeric ordering makes the rendered output easier to scan.
        "ospf_networks": sorted(
            networks,
            key=lambda item: (
                int(ipaddress.ip_network(item).network_address),
                ipaddress.ip_network(item).prefixlen,
            ),
        ),
    }


def render_config(router_key: str, router: dict[str, Any], template: Any) -> str:
    context = build_router_context(router_key, router)
    rendered = template.render(**context).strip()
    if not rendered:
        raise ValueError(f"Template rendered an empty configuration for '{router_key}'.")
    return rendered + "\n"


def config_commands(config: str) -> list[str]:
    """Convert a FRR-style config into CLI commands, omitting '!' separators."""
    return [
        line.strip()
        for line in config.splitlines()
        if line.strip() and line.strip() != "!" and not line.lstrip().startswith("!")
    ]


def error_lines(output: str) -> list[str]:
    """Return device error lines beginning with '%' (ignoring ANSI colour codes)."""
    failures: list[str] = []
    for line in output.splitlines():
        clean_line = ANSI_ESCAPE_RE.sub("", line).strip()
        if clean_line.startswith("%"):
            failures.append(clean_line)
            continue
        # Some terminal sessions can echo the prompt immediately before an
        # error on the same line (for example: R1(config)#% Unknown command).
        prompt_error = re.match(r"^[^\s]+[>#]\s*(%.*)$", clean_line)
        if prompt_error:
            failures.append(prompt_error.group(1).strip())
    return failures


def send_timed(connection: Any, command: str) -> str:
    """Send one vtysh command without relying on Linux-shell prompt patterns."""
    return connection.send_command_timing(
        command,
        last_read=0.5,
        read_timeout=15,
        strip_prompt=False,
        strip_command=False,
    )


def deploy_one(
    router_key: str,
    router: dict[str, Any],
    config: str,
    password: str,
) -> bool:
    try:
        from netmiko import ConnectHandler
    except ImportError:
        print("[FAIL] Netmiko is not installed. Run this script inside netauto.")
        return False

    device = {
        # The SSH login shell in router/start.sh is vtysh, not a Linux shell.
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

    entered_config_mode = False
    failures: list[str] = []
    try:
        with ConnectHandler(**device) as connection:
            output = send_timed(connection, "configure terminal")
            failures.extend(error_lines(output))
            if failures:
                print(f"[FAIL] {router_key} ({router['hostname']}): cannot enter config mode")
                for line in failures:
                    print(f"       {line}")
                return False
            entered_config_mode = True

            for command in config_commands(config):
                output = send_timed(connection, command)
                command_failures = error_lines(output)
                if command_failures:
                    failures.extend(command_failures)
                    print(
                        f"[FAIL] {router_key} ({router['hostname']}): command rejected: {command}"
                    )
                    for line in command_failures:
                        print(f"       {line}")
                    break

            if entered_config_mode:
                end_output = send_timed(connection, "end")
                end_failures = error_lines(end_output)
                if end_failures:
                    failures.extend(end_failures)
                    print(f"[FAIL] {router_key} ({router['hostname']}): failed to leave config mode")
                    for line in end_failures:
                        print(f"       {line}")
                entered_config_mode = False

        if failures:
            return False
        print(
            f"[PASS] {router_key} ({router['hostname']}): configuration applied; not saved"
        )
        return True
    except Exception as exc:
        print(f"[FAIL] {router_key} ({router['hostname']}): {type(exc).__name__}: {exc}")
        return False


def main() -> int:
    args = parse_args()
    try:
        inventory = load_inventory(args.inventory)
        if not args.template.is_file():
            raise ValueError(f"Template file does not exist: '{args.template}'.")
        environment = Environment(
            loader=FileSystemLoader(str(args.template.resolve().parent)),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=False,
        )
        template = environment.get_template(args.template.name)
        rendered = [
            (router_key, router, render_config(router_key, router, template))
            for router_key, router in inventory["routers"].items()
        ]
    except (ValueError, OSError, TemplateError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        for router_key, router, config in rendered:
            print(f"\n===== {router_key} | {router['hostname']} | mgmt {router['mgmt']} =====")
            print(config, end="")
        print("\n[PASS] Dry-run completed. No SSH connection and no router changes were made.")
        return 0

    password = os.environ.get("NET_PASS", "")
    if not password:
        print("[FAIL] NET_PASS is empty. Set it in the environment before real deployment.", file=sys.stderr)
        return 2

    all_ok = True
    for router_key, router, config in rendered:
        if not deploy_one(router_key, router, config, password):
            all_ok = False

    if all_ok:
        print("[PASS] Deployment completed on all routers. Configuration was NOT saved.")
        return 0

    print("[FAIL] Deployment failed on one or more routers. Configuration was NOT saved.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
