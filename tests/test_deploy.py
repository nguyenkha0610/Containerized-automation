"""Unit tests for Hiển's B01-B03 deployment scripts.

Run from the repository root with:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "deploy.py"

spec = importlib.util.spec_from_file_location("deploy", SCRIPT_PATH)
deploy = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(deploy)


class FakeConnection:
    def __init__(self, outputs=None):
        self.outputs = list(outputs or [])
        self.commands = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.closed = True
        return False

    def send_command_timing(self, command, **kwargs):
        self.commands.append((command, kwargs))
        if self.outputs:
            return self.outputs.pop(0)
        return ""


class DeployTests(unittest.TestCase):
    def setUp(self):
        self.inventory = deploy.load_inventory(ROOT / "scripts" / "inventory.yaml")
        env = deploy.Environment(
            loader=deploy.FileSystemLoader(str(ROOT / "scripts" / "templates")),
            undefined=deploy.StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.template = env.get_template("ospf.j2")

    def test_inventory_has_three_routers_and_expected_identity(self):
        routers = self.inventory["routers"]
        self.assertEqual(set(routers), {"r1", "r2", "r3"})
        self.assertEqual(routers["r1"]["hostname"], "R1-0850")
        self.assertEqual(routers["r2"]["mgmt"], "172.20.50.12")
        self.assertEqual(routers["r3"]["loopback"], "10.108.50.3/32")

    def test_template_renders_router_id_and_all_required_networks(self):
        expected = {
            "r1": ["10.8.50.0/29", "10.8.50.8/29", "10.108.50.1/32", "10.108.150.0/26"],
            "r2": ["10.8.50.0/29", "10.8.50.16/29", "10.108.50.2/32", "10.108.150.64/26"],
            "r3": ["10.8.50.8/29", "10.8.50.16/29", "10.108.50.3/32", "10.108.150.128/26"],
        }
        for key, router in self.inventory["routers"].items():
            rendered = deploy.render_config(key, router, self.template)
            self.assertIn(f"ospf router-id {router['loopback'].split('/')[0]}", rendered)
            self.assertIn(f"ip address {router['loopback']}", rendered)
            for network in expected[key]:
                self.assertIn(f"network {network} area 0.0.0.0", rendered)
            self.assertNotIn("172.20.50", rendered)

    def test_config_commands_remove_frr_separators(self):
        commands = deploy.config_commands("! comment\ninterface lo\n ip address 1.1.1.1/32\n!\n")
        self.assertEqual(commands, ["interface lo", "ip address 1.1.1.1/32"])

    def test_error_lines_detect_percent_and_ignore_ansi_prefix(self):
        output = (
            "OK\n  % Invalid command\n"
            "\x1b[31m% Unknown command\x1b[0m\n"
            "R1-0850(config)#% Rejected command\n"
        )
        self.assertEqual(
            deploy.error_lines(output),
            ["% Invalid command", "% Unknown command", "% Rejected command"],
        )

    def test_deploy_one_uses_generic_ssh_and_enters_and_exits_vtysh_config(self):
        connection = FakeConnection()
        captured = {}

        def connect_handler(**kwargs):
            captured.update(kwargs)
            return connection

        fake_module = types.SimpleNamespace(ConnectHandler=connect_handler)
        config = deploy.render_config("r1", self.inventory["routers"]["r1"], self.template)
        with patch.dict(sys.modules, {"netmiko": fake_module}), \
             patch.dict(os.environ, {"NET_USER": "netadmin"}), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(
                deploy.deploy_one("r1", self.inventory["routers"]["r1"], config, "test-password")
            )

        commands = [item[0] for item in connection.commands]
        self.assertEqual(commands[0], "configure terminal")
        self.assertEqual(commands[-1], "end")
        self.assertIn("device_type", captured)
        self.assertEqual(captured["device_type"], "generic")
        self.assertEqual(captured["host"], "172.20.50.11")
        self.assertEqual(captured["password"], "test-password")
        self.assertTrue(connection.closed)
        self.assertFalse(any("write memory" in command for command in commands))
        self.assertFalse(any("save" == command for command in commands))

    def test_deploy_one_reports_router_error_and_stops_config_commands(self):
        connection = FakeConnection(["Entered config mode", "% Unknown command", "Exited config mode"])
        fake_module = types.SimpleNamespace(ConnectHandler=lambda **kwargs: connection)
        config = "interface lo\n ip address 10.1.1.1/32\nrouter ospf\n"
        output = io.StringIO()
        with patch.dict(sys.modules, {"netmiko": fake_module}), contextlib.redirect_stdout(output):
            result = deploy.deploy_one(
                "r1", self.inventory["routers"]["r1"], config, "test-password"
            )
        self.assertFalse(result)
        self.assertIn("[FAIL]", output.getvalue())
        self.assertIn("% Unknown command", output.getvalue())
        self.assertEqual([x[0] for x in connection.commands], ["configure terminal", "interface lo", "end"])

    def test_dry_run_finishes_without_net_pass(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["deploy.py", "--dry-run"]), contextlib.redirect_stdout(output):
            result = deploy.main()
        self.assertEqual(result, 0)
        self.assertIn("[PASS] Dry-run completed", output.getvalue())
        self.assertIn("R1-0850", output.getvalue())
        self.assertIn("R2-0850", output.getvalue())
        self.assertIn("R3-0850", output.getvalue())

    def test_real_deploy_returns_zero_only_when_all_three_pass(self):
        connections = []

        def connect_handler(**kwargs):
            connection = FakeConnection()
            connections.append(connection)
            return connection

        fake_module = types.SimpleNamespace(ConnectHandler=connect_handler)
        with patch.dict(sys.modules, {"netmiko": fake_module}), \
             patch.dict(os.environ, {"NET_PASS": "test-password"}), \
             patch.object(sys, "argv", ["deploy.py"]), \
             contextlib.redirect_stdout(io.StringIO()):
            result = deploy.main()

        self.assertEqual(result, 0)
        self.assertEqual(len(connections), 3)
        self.assertTrue(all(c.commands[0][0] == "configure terminal" for c in connections))
        self.assertTrue(all(c.commands[-1][0] == "end" for c in connections))

    def test_main_returns_nonzero_when_router_rejects_command(self):
        connections = []

        def connect_handler(**kwargs):
            if not connections:
                connection = FakeConnection(["Entered config mode", "% Unknown command", "Exited config mode"])
            else:
                connection = FakeConnection()
            connections.append(connection)
            return connection

        fake_module = types.SimpleNamespace(ConnectHandler=connect_handler)
        output = io.StringIO()
        with patch.dict(sys.modules, {"netmiko": fake_module}), \
             patch.dict(os.environ, {"NET_PASS": "test-password"}), \
             patch.object(sys, "argv", ["deploy.py"]), \
             contextlib.redirect_stdout(output):
            result = deploy.main()

        self.assertEqual(result, 1)
        self.assertEqual(len(connections), 3)
        self.assertIn("[FAIL]", output.getvalue())
        self.assertIn("% Unknown command", output.getvalue())

    def test_main_returns_two_when_net_pass_is_missing(self):
        output = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(sys, "argv", ["deploy.py"]), \
             contextlib.redirect_stderr(output):
            result = deploy.main()
        self.assertEqual(result, 2)
        self.assertIn("NET_PASS is empty", output.getvalue())


if __name__ == "__main__":
    unittest.main()
