#!/usr/bin/env python3
"""Smoke tests for critical agent-toolkit CLI tools and SDK integration."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class EcosystemSmokeTests(unittest.TestCase):
    def _run_help(self, rel_path: str, extra_args: list[str] | None = None):
        script = ROOT / rel_path
        self.assertTrue(script.exists(), f"Missing script: {script}")
        cmd = [sys.executable, str(script), *(extra_args or ["--help"])]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, f"{rel_path} failed: {proc.stderr}")

    def test_ecosystem_hub_help(self):
        self._run_help("cli-generator/scripts/ecosystem.py")

    def test_sdk_agent_help(self):
        self._run_help("llm-router/scripts/sdk_agent.py")

    def test_sdk_civil_pipeline_help(self):
        self._run_help("plugins/civil-suite/skills/civil-suite/scripts/sdk_civil_pipeline.py")

    def test_infra_calc_help(self):
        self._run_help("plugins/civil-suite/skills/civil-suite/scripts/infra_calc.py")

    def test_check_short_video_help(self):
        self._run_help("plugins/video-studio/skills/social-distribution/scripts/check_short_video.py")

    def test_check_ai_slop_help(self):
        self._run_help("human-writer/scripts/check_ai_slop.py")

    def test_context7_cli_help(self):
        self._run_help("web-extractor/scripts/context7_cli.py")

    def test_scholar_cli_help(self):
        self._run_help("deep-research/scripts/scholar_cli.py")

    def test_antigravity_sdk_imports(self):
        from google.antigravity import Agent, LocalOpenAIAgentConfig, types  # noqa: F401
        from google.antigravity.hooks import policy  # noqa: F401


if __name__ == "__main__":
    unittest.main()
