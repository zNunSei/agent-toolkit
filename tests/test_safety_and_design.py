#!/usr/bin/env python3
"""Unit tests for validate_tool_call.py (PreToolUse guard) and extract_design_md.py."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Agentes\agent-toolkit")
GUARD_SCRIPT = TOOLKIT / "skill-security" / "scripts" / "validate_tool_call.py"
DESIGN_SCRIPT = TOOLKIT / "plugins" / "dev-suite" / "themes" / "dev-frontend" / "skills" / "design-suite" / "scripts" / "extract_design_md.py"
FIND_SKILLS_SCRIPT = TOOLKIT / "find-skills" / "scripts" / "find_skills_cli.py"
AUDIT_SCRIPT = TOOLKIT / "skill-security" / "scripts" / "audit_with_freellmapi.py"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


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

    def test_guard_blocks_malformed_pdf_and_allows_valid_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            empty_pdf = tmp_dir / "empty.pdf"
            empty_pdf.write_bytes(b"")
            bad_hdr = tmp_dir / "bad_hdr.pdf"
            bad_hdr.write_bytes(b"NOTAPDF\n%%EOF\n")
            no_eof = tmp_dir / "no_eof.pdf"
            no_eof.write_bytes(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n")
            good_pdf = tmp_dir / "good.pdf"
            good_pdf.write_bytes(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n")
            normal_md = tmp_dir / "note.md"
            normal_md.write_text("# ok\n", encoding="utf-8")

            for pdf_path, expected_rule in (
                (empty_pdf, "pdf-empty"),
                (bad_hdr, "pdf-invalid-header"),
                (no_eof, "pdf-missing-eof"),
            ):
                rc, out = self._run_guard(json.dumps({"tool_args": {"Path": str(pdf_path)}}))
                self.assertEqual(rc, 2, f"Expected block for {expected_rule}")
                self.assertEqual(out["decision"], "deny")
                self.assertEqual(out["rule"], expected_rule)

            for ok_path in (good_pdf, normal_md):
                rc, out = self._run_guard(json.dumps({"toolCall": {"args": {"Path": str(ok_path)}}}))
                self.assertEqual(rc, 0, f"Expected allow for {ok_path}")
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

    def test_find_skills_fail_closed_audit(self):
        mod = _load_module("find_skills_cli", FIND_SKILLS_SCRIPT)
        for rc, out in (
            (1, "- **Verdict**: APPROVE"),
            (2, ""),
            (0, ""),
            (0, "- **Verdict**: BLOCKED"),
            (0, "- **Verdict**: REJECT"),
            (0, "- **Verdict**: MANUAL_REVIEW_REQUIRED"),
            (0, "- **Verdict**: CAUTION"),
        ):
            self.assertFalse(mod.audit_passed(rc, out), f"Expected fail for rc={rc}, out={out!r}")
        self.assertTrue(mod.audit_passed(0, "- **Verdict**: APPROVE"))

    def test_find_skills_package_validation(self):
        mod = _load_module("find_skills_cli", FIND_SKILLS_SCRIPT)
        for bad in ("owner/repo; calc", "../evil", "-y", "", "owner/repo/../../x"):
            self.assertFalse(mod.is_valid_package_descriptor(bad), f"Expected reject for {bad!r}")
        for good in ("vercel-labs/agent-skills@react-best-practices", "multica-ai/andrej-karpathy-skills"):
            self.assertTrue(mod.is_valid_package_descriptor(good), f"Expected accept for {good!r}")

    def test_find_skills_source_guard(self):
        mod = _load_module("find_skills_cli", FIND_SKILLS_SCRIPT)
        self.assertFalse(mod.check_package_source("evil.surge.sh/skill")[0])
        self.assertFalse(mod.check_package_source("evil.surge.sh/skill", allow_unverified=True)[0])
        self.assertFalse(mod.check_package_source("random-user/react-kit@foo")[0])
        self.assertTrue(mod.check_package_source("random-user/react-kit@foo", allow_unverified=True)[0])
        self.assertFalse(mod.check_package_source("unknown-org/some-skill")[0])
        self.assertTrue(mod.check_package_source("unknown-org/some-skill", allow_unverified=True)[0])
        self.assertTrue(mod.check_package_source("vercel-labs/agent-skills@react-best-practices")[0])
        self.assertFalse(mod.check_package_source("no-owner-here")[0])

    def test_audit_parse_verdict(self):
        mod = _load_module("audit_with_freellmapi", AUDIT_SCRIPT)
        self.assertEqual(mod.parse_verdict("- **Verdict**: APPROVE"), "APPROVE")
        self.assertEqual(mod.parse_verdict("- **Verdict**: BLOCKED"), "BLOCKED")
        self.assertEqual(mod.parse_verdict("- **Verdict**: REJECT"), "BLOCKED")
        self.assertEqual(mod.parse_verdict("- **Verdict**: MANUAL_REVIEW_REQUIRED"), "MANUAL_REVIEW_REQUIRED")
        self.assertEqual(mod.parse_verdict(""), "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
