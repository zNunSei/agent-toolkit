#!/usr/bin/env python3
"""Unit tests for index_memory_tiers.py (L0/L1/L2) and quality_ratchet.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Projetos\agent-toolkit")
INDEX_SCRIPT = TOOLKIT / "memory-engine" / "scripts" / "index_memory_tiers.py"
RATCHET_SCRIPT = TOOLKIT / "code-minimalist" / "scripts" / "quality_ratchet.py"


class TestMemoryTiersAndRatchet(unittest.TestCase):
    def test_index_memory_tiers_generates_l0_l1_and_searches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "demo-project"
            proj.mkdir()
            (proj / "MEMORY.md").write_text(
                "# Demo Project\n\nResumo de arquitetura para testes locais.\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(INDEX_SCRIPT), "--root", str(root)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((root / ".abstract.md").exists())
            self.assertTrue((root / ".overview.md").exists())
            self.assertTrue((proj / ".abstract.md").exists())
            self.assertTrue((proj / ".overview.md").exists())

            search = subprocess.run(
                [sys.executable, str(INDEX_SCRIPT), "--root", str(root), "--search", "arquitetura", "--scope", "demo-project"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(search.returncode, 0, search.stderr)
            self.assertIn("demo-project", search.stdout)

    def test_quality_ratchet_detects_regression_and_improvement(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            src = repo / "sample.py"
            src.write_text("def ok():\n    return 1\n", encoding="utf-8")

            init_proc = subprocess.run(
                [sys.executable, str(RATCHET_SCRIPT), "--repo", str(repo), "--init", "--skip-rust"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(init_proc.returncode, 0, init_proc.stderr)
            baseline = json.loads((repo / ".quality-baseline.json").read_text(encoding="utf-8"))
            self.assertEqual(baseline["metrics"]["debt_markers"], 0)

            # Introduce regression (marker + silent except)
            marker = "# " + "TODO: fix later"
            src.write_text(f"def bad():\n    {marker}\n    try:\n        return 1\n    except Exception:\n        pass\n", encoding="utf-8")
            fail_proc = subprocess.run(
                [sys.executable, str(RATCHET_SCRIPT), "--repo", str(repo), "--skip-rust"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 1)

            # Fix regression -> passes again
            src.write_text("def ok():\n    return 2\n", encoding="utf-8")
            pass_proc = subprocess.run(
                [sys.executable, str(RATCHET_SCRIPT), "--repo", str(repo), "--skip-rust"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(pass_proc.returncode, 0, pass_proc.stdout)


if __name__ == "__main__":
    unittest.main()
