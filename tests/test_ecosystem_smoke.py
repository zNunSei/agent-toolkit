#!/usr/bin/env python3
"""Smoke tests for critical agent-toolkit CLI tools and SDK integration."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS_ROOT = ROOT.parent / "tools"


class EcosystemSmokeTests(unittest.TestCase):
    def _run_help(self, rel_path: str, extra_args: list[str] | None = None, base: Path | None = None):
        script = (base or ROOT) / rel_path
        self.assertTrue(script.exists(), f"Missing script: {script}")
        cmd = [sys.executable, str(script), *(extra_args or ["--help"])]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"{rel_path} failed: {proc.stderr}")

    def test_ecosystem_hub_help(self):
        self._run_help("cli-generator/scripts/ecosystem.py", base=TOOLS_ROOT)

    def test_sdk_agent_help(self):
        self._run_help("llm-router/scripts/sdk_agent.py")

    def test_sdk_civil_pipeline_help(self):
        self._run_help("plugins/civil-suite/skills/civil-suite/scripts/sdk_civil_pipeline.py")

    def test_infra_calc_help(self):
        self._run_help("plugins/civil-suite/skills/civil-suite/scripts/infra_calc.py")

    def test_check_short_video_help(self):
        self._run_help("plugins/media-studio/themes/media-distribuicao/skills/social-distribution/scripts/check_short_video.py")

    def test_check_ai_slop_help(self):
        self._run_help("human-writer/scripts/check_ai_slop.py")

    def test_context7_cli_help(self):
        self._run_help("plugins/web-extractor/skills/web-extractor/scripts/context7_cli.py")

    def test_scholar_cli_help(self):
        self._run_help("plugins/deep-research/skills/deep-research/scripts/scholar_cli.py")

    def test_council_dry_run(self):
        self._run_help("code-minimalist/scripts/council_deliberate.py", ["--mode", "duo", "--dry-run", "Teste"])

    def test_x_thread_help(self):
        self._run_help("plugins/web-extractor/skills/web-extractor/scripts/x_thread.py")

    def test_opencad_cli_status(self):
        self._run_help("plugins/civil-suite/skills/civil-suite/scripts/opencad_cli.py", ["status", "--json"])

    def test_skill_evals_validate(self):
        self._run_help("skill-security/scripts/run_skill_evals.py", ["--validate-only", "--json"])

    def test_outcome_ledger_due_reviews(self):
        distill = ROOT / "memory-engine" / "scripts" / "distill_trajectory.py"
        indexer = ROOT / "memory-engine" / "scripts" / "index_memory_tiers.py"
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            traj_dir = tmp_path / "trajectories"
            p1 = subprocess.run(
                [sys.executable, str(distill), "--task", "t1", "--solution", "s1", "--title", "rev-test",
                 "--type", "decision", "--prediction", "ok", "--review-after", "2020-01-01",
                 "--derived-from", "adr-01", "--supersedes", "old-01", "--no-llm", "--out-dir", str(traj_dir)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr)
            p2 = subprocess.run(
                [sys.executable, str(indexer), "--root", str(tmp_path), "--recall", "", "--due-reviews", "--json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr)
            data = json.loads(p2.stdout)
            self.assertEqual(data["count"], 1)
            self.assertEqual(data["results"][0]["outcome"], "pending")
            self.assertEqual(data["results"][0]["supersedes"], "old-01")

    def test_windows_optimizer_scan_json(self):
        ps_script = ROOT / "plugins" / "windows-optimizer" / "core" / "engine" / "Invoke-StorageAndMemory.ps1"
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_script), "-Mode", "ScanCleanup", "-AsJson"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertIn("Targets", data)
        self.assertTrue(any(t.get("CacheReset") is True for t in data["Targets"]))

    def test_antigravity_sdk_imports(self):
        from google.antigravity import Agent, LocalOpenAIAgentConfig, types  # noqa: F401
        from google.antigravity.hooks import policy  # noqa: F401

    def test_review_goldfish_and_distill_correction_cli_flags(self):
        env = {**os.environ, "PYTHONUTF8": "1"}
        rev = subprocess.run(
            [sys.executable, str(TOOLS_ROOT / "cli-generator" / "scripts" / "ecosystem.py"), "review", "--help"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(rev.returncode, 0, rev.stderr)
        self.assertIn("--goldfish", rev.stdout)
        self.assertIn("--goal", rev.stdout)

        dis = subprocess.run(
            [sys.executable, str(TOOLS_ROOT / "cli-generator" / "scripts" / "ecosystem.py"), "distill", "--help"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(dis.returncode, 0, dis.stderr)
        self.assertIn("--correction", dis.stdout)


if __name__ == "__main__":
    unittest.main()
