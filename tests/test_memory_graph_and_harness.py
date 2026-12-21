#!/usr/bin/env python3
"""Unit tests for MemHarness utility, QMD RRF wikilinks, junctions, and Obsidian graph."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLKIT = Path(r"C:\Agentes\agent-toolkit")


class TestMemoryGraphAndHarness(unittest.TestCase):
    def test_memharness_utility_dedupe_trim_and_adapt(self):
        sys.path.insert(0, str(TOOLKIT / "memory-engine" / "scripts"))
        import distill_trajectory as dt
        import index_memory_tiers as imt
        import semantic_recall as sr
        import numpy as np

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "notes"
            proj.mkdir()
            (proj / "good.md").write_text("---\ntype: learning\ndate: 2026-12-04\n---\n\n# Rust Tip\n\nUse Arc Mutex for shared state.\n", encoding="utf-8")
            (proj / "bad.md").write_text("---\ntype: learning\ndate: 2026-12-04\n---\n\n# Rust Tip Old\n\nUse Arc Mutex raw pointer.\n", encoding="utf-8")

            self.assertEqual(imt.compute_utility_score(0, 0), 0.5)
            for _ in range(3):
                imt.record_usage(root, ["notes/bad.md"])
                imt.record_usage(root, ["notes/good.md"], success=True)
            flagged = imt.list_low_utility(root, threshold=0.35, min_uses=3)
            self.assertEqual([f["rel"] for f in flagged], ["notes/bad.md"])
            fb = imt.record_feedback(root, "notes/bad.md", helpful=True)
            self.assertGreater(fb["utility"], 0.2)

            ranked = imt.rank_memory(root, "Arc Mutex", touch=False)
            self.assertEqual(ranked[0]["rel"], "notes/good.md")
            self.assertIn("utility", ranked[0])

            v1 = sr.embed_text("Arc RwLock borrow checker rust")
            v2 = sr.embed_text("Arc RwLock borrow checker rust")
            v3 = sr.embed_text("Tailscale subnet router windows")
            mat = np.vstack([v1, v2, v3])
            kept = sr.dedupe_by_cosine(mat, [0, 1, 2], threshold=0.88)
            self.assertEqual(kept, [0, 2])

            long_text = ("HEAD_START " * 40) + "\nnoise middle\n" * 300 + "\nERROR: critical root cause\n" + ("TAIL_END " * 60)
            trimmed = dt.trim_head_tail_text(long_text, max_chars=800)
            self.assertLessEqual(len(trimmed), 900)
            self.assertIn("HEAD_START", trimmed)
            self.assertIn("TAIL_END", trimmed)
            self.assertIn("ERROR: critical root cause", trimmed)

            sim = dt.find_semantic_similar(proj, "Use Arc Mutex for shared state", threshold=0.70)
            self.assertIsNotNone(sim)

    def test_qmd_rrf_wikilinks_and_frontmatter_preserve(self):
        sys.path.insert(0, str(TOOLKIT / "memory-engine" / "scripts"))
        import index_memory_tiers as imt
        import semantic_recall as sr

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "trajectories"
            proj.mkdir()
            (proj / ".abstract.md").write_text("Decisões de arquitetura e aprendizado.\n", encoding="utf-8")
            note = proj / "2026-12-18-demo.md"
            note.write_text(
                "---\n"
                "# keep comment\n"
                "type: decision\n"
                'prediction: "Texto com : dois pontos"\n'
                "outcome: pending\n"
                "---\n\n"
                "# Demo RRF\n\n"
                "Fusão RRF com BM25 e contexto hierárquico.\n"
                "Veja [[2026-12-18-demo]] e [[nota-inexistente]].\n",
                encoding="utf-8",
            )

            ok = imt.update_frontmatter_preserving(note, {"outcome": "confirmed", "tags": ["rrf", "qmd"]})
            self.assertTrue(ok)
            updated = note.read_text(encoding="utf-8")
            self.assertIn("# keep comment", updated)
            self.assertIn('prediction: "Texto com : dois pontos"', updated)
            self.assertIn("outcome: confirmed", updated)
            self.assertIn("tags: [rrf, qmd]", updated)

            report = imt.validate_wikilinks(root)
            self.assertEqual(report["total_links"], 2)
            self.assertEqual(len(report["broken"]), 1)
            self.assertEqual(report["broken"][0]["target"], "nota-inexistente")

            db_path = root / "sem.db"
            stats = sr.build_index(sources=[proj], db_path=db_path)
            self.assertGreaterEqual(stats["inserted"], 1)
            hits = sr.search("Fusão RRF", top_k=3, db_path=db_path, mode="hybrid")
            self.assertGreaterEqual(len(hits), 1)
            self.assertTrue(hits[0]["docid"].startswith("#"))
            self.assertIn("trajectories:", hits[0]["context"])

    def test_indexers_ignore_junctions_and_excluded_dirs(self):
        sys.path.insert(0, str(TOOLKIT / "memory-engine" / "scripts"))
        import index_memory_tiers as imt
        import semantic_recall as sr

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "bank"
            ext = Path(tmp) / "external_vendor"
            (root / "real-proj").mkdir(parents=True)
            (root / "_skills-toolkit").mkdir(parents=True)
            (root / "_plugins-instalados").mkdir(parents=True)
            ext.mkdir(parents=True)

            (root / "real-proj" / "MEMORY.md").write_text("# Real Project\n\nConteudo valido para busca.\n", encoding="utf-8")
            (root / "_skills-toolkit" / "noise.md").write_text("# Noise Toolkit\n\nRuido que nao deve ser indexado.\n", encoding="utf-8")
            (root / "_plugins-instalados" / "noise.md").write_text("# Noise Plugin\n\nRuido de plugin externo.\n", encoding="utf-8")
            (ext / "vendor_changelog.md").write_text("# Vendor Changelog\n\nTexto externo atras de junction.\n", encoding="utf-8")

            junc = root / "linked-vendor"
            if sys.platform == "win32":
                subprocess.run(["cmd", "/c", "mklink", "/J", str(junc), str(ext)], capture_output=True, check=False)

            found_imt = [p.name for p in imt._iter_md_files(root)]
            self.assertEqual(found_imt, ["MEMORY.md"])
            self.assertFalse((ext / ".overview.md").exists())

            db_path = Path(tmp) / "sem.db"
            stats = sr.build_index(sources=[root], db_path=db_path, rebuild=True)
            self.assertEqual(stats["files"], 1)
            self.assertGreaterEqual(stats["total_chunks"], 1)

    def test_obsidian_graph_zero_broken_and_zero_ambiguous_links(self):
        sys.path.insert(0, str(TOOLKIT / "memory-engine" / "scripts"))
        sys.path.insert(0, str(TOOLKIT / "scripts"))
        import generate_obsidian_graph as gog
        import index_memory_tiers as imt

        with tempfile.TemporaryDirectory() as tmp:
            tmp_out = Path(tmp) / "ecosystem-graph"
            stats = gog.generate_graph(out_dir=tmp_out)
            self.assertEqual(stats["domains"], 6)
            self.assertGreaterEqual(stats["nodes"], 50)
            self.assertTrue((tmp_out / "00-Mapa-Ecossistema.md").is_file())
            self.assertTrue((tmp_out / "dominios" / "Dom-Core-Orquestracao.md").is_file())

        bank_dir = Path(r"C:\Agentes\bank-memory")
        if bank_dir.is_dir():
            report = imt.validate_wikilinks(bank_dir)
            self.assertEqual(report["broken"], [], f"Broken wikilinks: {report['broken'][:5]}")
            self.assertEqual(report["ambiguous"], [], f"Ambiguous wikilinks: {report['ambiguous'][:5]}")


if __name__ == "__main__":
    unittest.main()
