#!/usr/bin/env python3
"""Unit tests for Tailscale Serve & Taildrop integration and remote FreeLLMAPI URLs."""

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = ROOT.parent / "tools"
sys.path.insert(0, str(TOOLS_ROOT / "cli-generator" / "scripts"))
sys.path.insert(0, str(ROOT / "llm-router" / "scripts"))

import call_freellmapi  # noqa: E402
import tailscale_mesh  # noqa: E402


class TailscaleMeshTests(unittest.TestCase):
    def test_funnel_is_strictly_blocked(self):
        self.assertIn("llm", tailscale_mesh.SERVICES)
        self.assertNotIn("mem", tailscale_mesh.SERVICES)
        with self.assertRaises(ValueError):
            tailscale_mesh.run_tailscale(["funnel", "3001"])
        with self.assertRaises(ValueError):
            tailscale_mesh.run_tailscale(["FUNNEL", "--bg", "3001"])

    def test_choose_scheme_uses_cert_domains_and_overrides(self):
        self.assertEqual(tailscale_mesh.choose_scheme({"CertDomains": []}), "http")
        self.assertEqual(tailscale_mesh.choose_scheme({"CertDomains": ["box.ts.net"]}), "https")
        self.assertEqual(tailscale_mesh.choose_scheme({"CertDomains": []}, force_https=True), "https")
        self.assertEqual(tailscale_mesh.choose_scheme({"CertDomains": ["box.ts.net"]}, force_http=True), "http")

    def test_validate_custom_port_blocks_sensitive_ports(self):
        self.assertEqual(tailscale_mesh.validate_custom_port(5173), 5173)
        for bad in (80, 445, 3389, 70000):
            with self.assertRaises(ValueError):
                tailscale_mesh.validate_custom_port(bad)

    def test_resolve_send_target(self):
        single = {"Peer": {"p1": {"HostName": "muse", "DNSName": "muse.tail207bd0.ts.net.", "TailscaleIPs": ["100.87.121.35"]}}}
        self.assertEqual(tailscale_mesh.resolve_send_target(single, None), "muse")
        self.assertEqual(tailscale_mesh.resolve_send_target(single, "100.87.121.35"), "muse")
        self.assertEqual(tailscale_mesh.resolve_send_target(single, "muse:"), "muse")

        multi = {
            "Peer": {
                "p1": {"HostName": "muse", "TailscaleIPs": ["100.87.121.35"]},
                "p2": {"HostName": "pixel", "TailscaleIPs": ["100.90.0.2"]},
            }
        }
        with self.assertRaises(ValueError):
            tailscale_mesh.resolve_send_target(multi, None)
        self.assertEqual(tailscale_mesh.resolve_send_target(multi, "pixel"), "pixel")

    def test_extract_funnel_active(self):
        self.assertFalse(tailscale_mesh.extract_funnel_active({}))
        self.assertTrue(tailscale_mesh.extract_funnel_active({"AllowFunnel": {"host:443": True}}))

    def test_normalize_base_url_security(self):
        url, local = call_freellmapi.normalize_base_url("http://127.0.0.1:3001")
        self.assertEqual(url, "http://127.0.0.1:3001/v1")
        self.assertTrue(local)

        url_ts, local_ts = call_freellmapi.normalize_base_url("http://desktop-r8t5bou.tail207bd0.ts.net:3001")
        self.assertEqual(url_ts, "http://desktop-r8t5bou.tail207bd0.ts.net:3001/v1")
        self.assertFalse(local_ts)

        url_ip, local_ip = call_freellmapi.normalize_base_url("http://100.81.239.13:3001/v1")
        self.assertEqual(url_ip, "http://100.81.239.13:3001/v1")
        self.assertFalse(local_ip)

        url_tls, local_tls = call_freellmapi.normalize_base_url("https://api.example.com")
        self.assertEqual(url_tls, "https://api.example.com/v1")
        self.assertFalse(local_tls)

        for unsafe in ("http://8.8.8.8:3001", "http://example.com:3001"):
            with self.assertRaises(ValueError):
                call_freellmapi.normalize_base_url(unsafe)

    def test_ecosystem_net_help(self):
        proc = subprocess.run(
            [sys.executable, str(TOOLS_ROOT / "cli-generator" / "scripts" / "ecosystem.py"), "net", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
