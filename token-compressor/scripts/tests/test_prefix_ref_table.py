#!/usr/bin/env python3
"""Unit tests for prefix_ref_table.py (reversible prefix compression & semantic truncation)."""

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from prefix_ref_table import compress_table, decode_table


class TestPrefixRefTable(unittest.TestCase):
    def test_compress_and_roundtrip_decode(self):
        rows = [
            {
                "qualified_name": f"agent_toolkit.plugins.dev_suite.handlers.fn_{i}",
                "file_path": f"agent-toolkit/plugins/dev-suite/handlers/mod_{i}.py",
            }
            for i in range(8)
        ]
        res = compress_table(rows)
        self.assertTrue(res["compressed"])
        self.assertLess(res["bytes_final"], res["bytes_plain"])
        self.assertIn("rows_refs:", res["text"])
        self.assertIn("@0+", res["text"])

        decoded = decode_table(res["text"])
        self.assertEqual(decoded, rows)

    def test_gate_skips_overhead_on_tiny_table(self):
        rows = [{"name": "a", "path": "x.py"}, {"name": "b", "path": "y.py"}]
        res = compress_table(rows)
        self.assertFalse(res["compressed"])
        self.assertNotIn("rows_refs:", res["text"])
        self.assertEqual(decode_table(res["text"]), rows)

    def test_semantic_row_truncation_never_cuts_mid_row(self):
        rows = [
            {
                "qualified_name": f"pkg.subpkg.module.func_{i}",
                "file_path": f"src/pkg/subpkg/module/file_{i}.py",
            }
            for i in range(30)
        ]
        res = compress_table(rows, max_output_tokens=100)
        self.assertTrue(res["has_more"])
        self.assertLess(res["returned"], 30)
        self.assertLessEqual(res["bytes_final"], 400)
        decoded = decode_table(res["text"])
        self.assertEqual(len(decoded), res["returned"])
        self.assertEqual(decoded, rows[: res["returned"]])


if __name__ == "__main__":
    unittest.main()
