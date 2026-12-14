#!/usr/bin/env python3
"""Testes para lint/shingles do catalogo, lazy_skill_loader ranqueado e postura Goldfish."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Agentes\agent-toolkit")
sys.path.insert(0, str(TOOLKIT / "scripts"))
sys.path.insert(0, str(TOOLKIT / "code-minimalist" / "scripts"))

import adversarial_review  # noqa: E402
import audit_ecosystem  # noqa: E402
import lazy_skill_loader  # noqa: E402


class TestCatalogGovernance(unittest.TestCase):
    def test_lazy_skill_loader_ranked_search_and_triggers(self):
        idx = lazy_skill_loader.load_json(TOOLKIT / "skill-index.json")
        triggers = lazy_skill_loader.load_json(TOOLKIT / "skill-triggers.json")

        hits = lazy_skill_loader.search_skills("code graph god nodes", idx, trigger_map=triggers, limit=3)
        self.assertTrue(hits)
        self.assertEqual(hits[0]["skill"], "code-graph")

        triggered = lazy_skill_loader.get_skills_for_message("preciso fazer onboarding e mapear drift", triggers, idx)
        self.assertIn("code-graph", triggered)

    def test_audit_ecosystem_lint_and_shingles(self):
        ok, lines = audit_ecosystem.audit_catalog_quality(TOOLKIT)
        self.assertTrue(ok, "\n".join(lines))

        with tempfile.TemporaryDirectory() as tmp:
            bad_md = Path(tmp) / "SKILL.md"
            bad_md.write_text("---\nname: x\ndescription: y\n---\n\n```python\nprint(1)\n", encoding="utf-8")
            errs, _ = audit_ecosystem.lint_skill_markdown(bad_md, require_handoffs=True)
            self.assertTrue(any("Handoffs" in e for e in errs))
            self.assertTrue(any("nao fechado" in e for e in errs))

        sample = " ".join(f"palavra{i}" for i in range(30))
        corpus = {"skill-a": audit_ecosystem._shingles(sample)}
        overlaps = audit_ecosystem.find_skill_overlaps(corpus, candidate=("skill-b", audit_ecosystem._shingles(sample)))
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0]["level"], "FAIL")
        self.assertEqual(overlaps[0]["pct"], 100.0)

    def test_adversarial_review_goldfish_needs_work_posture(self):
        prompt = adversarial_review.build_review_prompt("def f(): return 1", "OK", goldfish=True, goal_block="")
        self.assertIn("NEEDS WORK", prompt)
        self.assertIn("NOT TESTED", prompt)


if __name__ == "__main__":
    unittest.main()
