#!/usr/bin/env python3
"""Offline unit tests for context7_cli.py (ecosystem docs) and scholar_cli.py (ecosystem scholar)."""

import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

TOOLKIT = Path(r"C:\Agentes\agent-toolkit")
TOOLS_DIR = Path(r"C:\Agentes\tools")
CONTEXT7_PATH = TOOLKIT / "plugins" / "web-extractor" / "skills" / "web-extractor" / "scripts" / "context7_cli.py"
SCHOLAR_PATH = TOOLKIT / "plugins" / "deep-research" / "skills" / "deep-research" / "scripts" / "scholar_cli.py"
ECOSYSTEM_PATH = TOOLS_DIR / "cli-generator" / "scripts" / "ecosystem.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestContext7Cli(unittest.TestCase):
    def setUp(self):
        self.c7 = _load("context7_cli", CONTEXT7_PATH)

    def test_strip_control_chars_and_validate_library_id(self):
        dirty = {"\x1b[31mkey\x1b[0m": "val\x07\x00ue", "arr": ["\x1b]0;title\x07ok"]}
        clean = self.c7.strip_control_chars(dirty)
        self.assertEqual(clean, {"key": "value", "arr": ["ok"]})

        self.assertEqual(self.c7.validate_library_id("/emilk/egui"), "/emilk/egui")
        for bad in ("emilk/egui", "/single", "/bad/../path", "/has space/lib"):
            with self.assertRaises(ValueError):
                self.c7.validate_library_id(bad)

    def test_truncate_text(self):
        self.assertEqual(self.c7.truncate_text("abcdef", 0), "abcdef")
        out = self.c7.truncate_text("abcdefghij", 4)
        self.assertTrue(out.startswith("abcd"))
        self.assertIn("truncado em 4 chars", out)

    def test_mocked_docs_429_and_code_202(self):
        with mock.patch.object(self.c7, "_request", return_value=(429, '{"message":"Monthly quota reached"}')):
            err = io.StringIO()
            with redirect_stderr(err):
                rc = self.c7.main(["docs", "/emilk/egui", "viewport"])
            self.assertEqual(rc, 1)
            self.assertIn("CONTEXT7_API_KEY", err.getvalue())

        with mock.patch.object(self.c7, "_request", return_value=(202, '{"retryAfter": 5}')):
            err = io.StringIO()
            with redirect_stderr(err):
                rc = self.c7.main(["code", "/emilk/egui", "ViewportBuilder"])
            self.assertEqual(rc, 2)
            self.assertIn("HTTP 202", err.getvalue())

    def test_ecosystem_docs_help(self):
        proc = subprocess.run(
            [sys.executable, str(ECOSYSTEM_PATH), "docs", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("library", proc.stdout)


class TestScholarCli(unittest.TestCase):
    def setUp(self):
        self.sc = _load("scholar_cli", SCHOLAR_PATH)

    def test_helpers_abstract_doi_arxiv_and_similarity(self):
        self.assertEqual(
            self.sc.reconstruct_abstract({"Asphalt": [0], "rutting": [1], "model": [2]}),
            "Asphalt rutting model",
        )
        self.assertTrue(self.sc.is_plan_upgrade_429(429, '{"error":"Plan upgrade required"}'))
        self.assertFalse(self.sc.is_plan_upgrade_429(429, "rate limit"))

        self.assertEqual(self.sc.normalize_doi("https://doi.org/10.1016/j.trd.2022.103395."), "10.1016/j.trd.2022.103395")
        self.assertIsNone(self.sc.normalize_doi("no doi here"))

        self.assertEqual(self.sc.validate_arxiv_id("2305.10601v1"), "2305.10601v1")
        for bad in ("../secret", "2305.10601;calc", "invalid"):
            with self.assertRaises(ValueError):
                self.sc.validate_arxiv_id(bad)

        self.assertGreater(self.sc.title_similarity("Asphalt Pavement Rutting", "asphalt pavement rutting"), 0.99)
        self.assertLess(self.sc.title_similarity("Quantum Computing", "Asphalt Pavement Rutting"), 0.2)

    def test_parse_arxiv_atom_and_formatters(self):
        xml = b"""<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>http://arxiv.org/abs/2305.10601v1</id>
            <title>Traffic Flow Simulation</title>
            <summary>Clean summary</summary>
            <published>2023-05-18T00:00:00Z</published>
            <author><name>Jane Doe</name></author>
            <link title="pdf" href="https://arxiv.org/pdf/2305.10601v1"/>
          </entry>
        </feed>"""
        papers = self.sc.parse_arxiv_atom(xml)
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["id"], "2305.10601v1")
        self.assertEqual(papers[0]["authors"], ["Jane Doe"])

        meta = {"title": "Pavement Design", "authors": ["Jane Doe"], "year": 2024, "venue": "TRD", "doi": "10.1016/x"}
        self.assertIn("JANE DOE. Pavement Design.", self.sc.format_abnt(meta))
        self.assertIn("@article{doe2024,", self.sc.format_bibtex(meta))

        meta4 = {"title": "Pavement Design", "authors": ["A", "B", "C", "D"], "year": 2024}
        abnt4 = self.sc.format_abnt(meta4)
        self.assertIn("et al. ", abnt4)
        self.assertNotIn("et al..", abnt4)

    def test_mocked_cite_verified_and_unverified(self):
        verified_payload = json.dumps({
            "message": {
                "DOI": "10.1016/j.trd.2022.103395",
                "title": ["Resilience assessment"],
                "author": [{"given": "A.", "family": "Silva"}],
                "container-title": ["TRD"],
                "published": {"date-parts": [[2022]]},
            }
        }).encode("utf-8")
        with mock.patch.object(self.sc, "_http_get", return_value=verified_payload):
            out = io.StringIO()
            with redirect_stdout(out):
                rc = self.sc.main(["cite", "10.1016/j.trd.2022.103395", "--format", "abnt"])
            self.assertEqual(rc, 0)
            self.assertIn("[VERIFIED", out.getvalue())

        unverified_payload = json.dumps({"message": {"items": []}}).encode("utf-8")
        with mock.patch.object(self.sc, "_http_get", return_value=unverified_payload):
            out = io.StringIO()
            with redirect_stdout(out):
                rc = self.sc.main(["cite", "Nonexistent Paper Title"])
            self.assertEqual(rc, 2)
            self.assertIn("UNVERIFIED", out.getvalue())

    def test_ecosystem_scholar_help(self):
        proc = subprocess.run(
            [sys.executable, str(ECOSYSTEM_PATH), "scholar", "--help"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("openalex", proc.stdout)


if __name__ == "__main__":
    unittest.main()
