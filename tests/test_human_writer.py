#!/usr/bin/env python3
"""Unit tests for human-writer anti-slop, visual DOCX/PDF, and ABNT checks."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Cm, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

TOOLKIT = Path(r"C:\Projetos\agent-toolkit")
LINTER = TOOLKIT / "human-writer" / "scripts" / "check_ai_slop.py"


def _run_linter(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(LINTER), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


class TestHumanWriterLinter(unittest.TestCase):
    def test_clean_markdown_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "clean.md"
            md.write_text(
                "# Análise de responsabilidade civil\n\n"
                "A construtora responde pela solidez e segurança da obra por cinco anos.\n",
                encoding="utf-8",
            )
            proc = _run_linter(str(md))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_slop_markdown_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "slop.md"
            md.write_text(
                "# Análise Da Responsabilidade Civil Na Construção\n\n"
                "Este tema é crucial e serve como um divisor de águas, "
                "não apenas na teoria, mas também na prática.\n",
                encoding="utf-8",
            )
            proc = _run_linter(str(md))
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn("VOCABULÁRIO IA", proc.stdout)
            self.assertIn("TITLE CASE INDEVIDO", proc.stdout)

    def test_clean_abnt_docx_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / "clean_abnt.docx"
            doc = Document()
            sec = doc.sections[0]
            sec.page_width = Cm(21.0)
            sec.page_height = Cm(29.7)
            sec.top_margin = Cm(3.0)
            sec.left_margin = Cm(3.0)
            sec.bottom_margin = Cm(2.0)
            sec.right_margin = Cm(2.0)

            p = doc.add_paragraph()
            run = p.add_run("1 Introdução")
            run.bold = True
            run.font.name = "Arial"
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

            tbl = doc.add_table(rows=2, cols=2)
            tbl.cell(0, 0).text = "Item"
            tbl.cell(0, 1).text = "Valor"
            _set_cell_shading(tbl.cell(0, 0), "F2F2F2")
            _set_cell_shading(tbl.cell(0, 1), "F2F2F2")
            tbl.cell(1, 0).text = "Prazo"
            tbl.cell(1, 1).text = "24 meses"

            doc.save(str(docx_path))
            proc = _run_linter(str(docx_path), "--abnt")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_blue_ai_docx_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / "blue_ai.docx"
            doc = Document()
            p = doc.add_paragraph()
            run = p.add_run("1. Análise Executiva")
            run.bold = True
            run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

            tbl = doc.add_table(rows=2, cols=2)
            c0 = tbl.cell(0, 0)
            _set_cell_shading(c0, "2E74B5")
            r0 = c0.paragraphs[0].add_run("Critério")
            r0.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            tbl.cell(0, 1).text = "Status"
            tbl.cell(1, 0).text = "ART"
            tbl.cell(1, 1).text = "Emitida"

            doc.save(str(docx_path))
            proc = _run_linter(str(docx_path))
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn("TÍTULO/TEXTO COLORIDO", proc.stdout)
            self.assertIn("CABEÇALHO/CÉLULA DE TABELA CHAMATIVO", proc.stdout)

    def test_clean_abnt_pdf_passes_and_blue_pdf_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            styles = getSampleStyleSheet()
            normal = styles["Normal"]
            normal.textColor = colors.black

            clean_pdf = Path(tmp) / "clean_abnt.pdf"
            doc_ok = SimpleDocTemplate(str(clean_pdf), pagesize=A4)
            tbl_ok = Table([["Item", "Valor"], ["Área", "6200 m2"]])
            tbl_ok.setStyle(TableStyle([
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
                ("LINEABOVE", (0, 0), (-1, 0), 0.5, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.black),
            ]))
            doc_ok.build([Paragraph("1 Introdução", normal), tbl_ok])
            proc_ok = _run_linter(str(clean_pdf), "--abnt")
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)

            blue_pdf = Path(tmp) / "blue_ai.pdf"
            doc_bad = SimpleDocTemplate(str(blue_pdf), pagesize=A4)
            tbl_bad = Table([["Item", "Valor"], ["Área", "6200 m2"]])
            tbl_bad.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ]))
            doc_bad.build([Paragraph("1 Introdução", normal), tbl_bad])
            proc_bad = _run_linter(str(blue_pdf), "--abnt")
            self.assertEqual(proc_bad.returncode, 1, proc_bad.stdout)
            self.assertIn("COR CHAMATIVA EM PDF", proc_bad.stdout)

    def test_abnt_citation_case_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "cit_bad.md"
            bad.write_text("Conforme a doutrina (SILVA, 2024, p. 12).\n", encoding="utf-8")
            self.assertEqual(_run_linter(str(bad), "--abnt").returncode, 1)

            good = Path(tmp) / "cit_good.md"
            good.write_text(
                "Conforme a doutrina (Silva, 2024, p. 12) e a norma (ABNT, 2024).\n",
                encoding="utf-8",
            )
            self.assertEqual(_run_linter(str(good), "--abnt").returncode, 0)


if __name__ == "__main__":
    unittest.main()
