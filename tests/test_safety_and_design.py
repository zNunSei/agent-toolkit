#!/usr/bin/env python3
"""Unit tests for validate_tool_call.py (PreToolUse guard) and extract_design_md.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Projetos\agent-toolkit")
GUARD_SCRIPT = TOOLKIT / "skill-governor" / "scripts" / "validate_tool_call.py"
DESIGN_SCRIPT = TOOLKIT / "design-suite" / "scripts" / "extract_design_md.py"


class TestSafetyAndDesign(unittest.TestCase):
    def _run_guard(self, payload_text: str) -> tuple[int, dict]:
        proc = subprocess.run(
            [sys.executable, str(GUARD_SCRIPT), "--strict-exit"],
            input=payload_text,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode, json.loads(proc.stdout)

    def test_guard_blocks_destructive_and_allows_safe_commands(self):
        for cmd in (
            "rm -rf /",
            "Remove-Item -Recurse -Force C:\\",
            "format C:",
            "taskkill /F /IM node.exe 3001",
        ):
            rc, out = self._run_guard(json.dumps({"tool_args": {"CommandLine": cmd}}))
            self.assertEqual(rc, 2, f"Expected block for: {cmd}")
            self.assertEqual(out["decision"], "deny")

        for cmd in ("npm test", "Remove-Item -Recurse -Force dist", "cargo test"):
            rc, out = self._run_guard(json.dumps({"toolCall": {"args": {"CommandLine": cmd}}}))
            self.assertEqual(rc, 0, f"Expected allow for: {cmd}")
            self.assertEqual(out["decision"], "allow")

        # Fail-open on malformed JSON
        rc, out = self._run_guard("{invalid json")
        self.assertEqual(rc, 0)
        self.assertEqual(out["decision"], "allow")

    def test_extract_design_md_and_site_md(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "theme.css").write_text(
                ":root { --primary: #2563eb; }\nbody { font-family: 'Inter', sans-serif; color: #111827; }\n",
                encoding="utf-8",
            )
            (proj / "router.ts").write_text(
                "export const routes = [{ path: '/dashboard' }, { path: '/settings' }];\n",
                encoding="utf-8",
            )
            design_out = proj / "DESIGN.md"
            site_out = proj / "SITE.md"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(DESIGN_SCRIPT),
                    "--project",
                    str(proj),
                    "--out",
                    str(design_out),
                    "--site",
                    str(site_out),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            design_txt = design_out.read_text(encoding="utf-8")
            site_txt = site_out.read_text(encoding="utf-8")
            self.assertIn("#2563eb", design_txt)
            self.assertIn("--primary", design_txt)
            self.assertIn("/dashboard", site_txt)
            self.assertIn("/settings", site_txt)


if __name__ == "__main__":
    unittest.main()
