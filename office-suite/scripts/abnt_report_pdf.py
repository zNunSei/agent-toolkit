#!/usr/bin/env python3
"""Utilitario ABNT monocromatico em PDF (ReportLab 2 passagens) + pdf-crop (pypdfium2).

Subcomandos:
  build         Compila relatorio/parecer ABNT (.json -> .pdf) com sumario 2 passagens e check de glifos.
  pdf-crop      Renderiza paginas ou recortes (origem top-left normalizada 0..1) via pypdfium2 + PIL.
  check-glyphs  Audita caracteres Unicode ausentes na tabela cmap de uma fonte TrueType (.ttf).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
from pathlib import Path

DEFAULT_FONT_DIR = r"C:\Windows\Fonts"


def read_ttf_codepoints(ttf_path: str) -> set[int]:
    """Le codepoints Unicode suportados pela tabela cmap (formatos 4 e 12) de um TTF (stdlib)."""
    data = Path(ttf_path).read_bytes()
    num_tables = struct.unpack_from(">H", data, 4)[0]
    cmap_off = None
    for i in range(num_tables):
        tag, _, off, _ = struct.unpack_from(">4sIII", data, 12 + i * 16)
        if tag == b"cmap":
            cmap_off = off
            break
    if cmap_off is None:
        raise ValueError(f"Tabela cmap ausente em {ttf_path}")

    n_sub = struct.unpack_from(">H", data, cmap_off + 2)[0]
    cps: set[int] = set()
    for i in range(n_sub):
        plat, enc, sub_off = struct.unpack_from(">HHI", data, cmap_off + 4 + i * 8)
        if (plat, enc) not in ((3, 10), (3, 1), (0, 3), (0, 4)):
            continue
        pos = cmap_off + sub_off
        fmt = struct.unpack_from(">H", data, pos)[0]
        if fmt == 4:
            seg_count = struct.unpack_from(">H", data, pos + 6)[0] // 2
            end_codes = struct.unpack_from(f">{seg_count}H", data, pos + 14)
            start_codes = struct.unpack_from(f">{seg_count}H", data, pos + 16 + 2 * seg_count)
            for s, e in zip(start_codes, end_codes):
                if s == 0xFFFF and e == 0xFFFF:
                    continue
                cps.update(range(s, e + 1))
        elif fmt == 12:
            n_groups = struct.unpack_from(">I", data, pos + 12)[0]
            for g in range(n_groups):
                s, e, _ = struct.unpack_from(">III", data, pos + 16 + g * 12)
                if e - s <= 65536:
                    cps.update(range(s, e + 1))
    return cps


def find_missing_glyphs(text: str, ttf_path: str) -> list[dict]:
    supported = read_ttf_codepoints(ttf_path)
    missing = []
    for ch in sorted(set(text)):
        cp = ord(ch)
        if cp < 32 or ch in "\r\n\t":
            continue
        if cp not in supported:
            missing.append({"char": ch, "codepoint": f"U+{cp:04X}"})
    return missing


def _resolve_arial_ttf() -> dict[str, str]:
    pairs = {
        "normal": [os.path.join(DEFAULT_FONT_DIR, "arial.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
        "bold": [os.path.join(DEFAULT_FONT_DIR, "arialbd.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
        "italic": [os.path.join(DEFAULT_FONT_DIR, "ariali.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"],
        "boldItalic": [os.path.join(DEFAULT_FONT_DIR, "arialbi.ttf"), "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"],
    }
    resolved = {}
    for k, cands in pairs.items():
        hit = next((c for c in cands if os.path.exists(c)), None)
        if hit is None:
            raise FileNotFoundError(f"Fonte TTF '{k}' nao encontrada em {cands}")
        resolved[k] = hit
    return resolved


def cmd_check_glyphs(args: argparse.Namespace) -> dict:
    ttf = args.font or _resolve_arial_ttf()["normal"]
    txt = Path(args.input).read_text(encoding="utf-8")
    miss = find_missing_glyphs(txt, ttf)
    return {"font": ttf, "missing_count": len(miss), "missing": miss, "status": "OK" if not miss else "MISSING_GLYPHS"}


def cmd_pdf_crop(args: argparse.Namespace) -> dict:
    """Renderiza pagina(s) de PDF com crop opcional top-left normalizado x0,y0,x1,y1 (pypdfium2 + PIL)."""
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("pypdfium2 nao instalado (fitz/PyMuPDF nao e usado). Execute: pip install pypdfium2 pillow") from exc

    doc = pdfium.PdfDocument(args.pdf)
    total = len(doc)
    pages = list(range(1, total + 1)) if args.pages.lower() == "all" else [int(x.strip()) for x in args.pages.split(",")]
    crop_frac = None
    if args.crop:
        vals = [float(x.strip()) for x in args.crop.split(",")]
        if len(vals) != 4 or not all(0.0 <= v <= 1.0 for v in vals):
            raise ValueError("--crop exige x0,y0,x1,y1 normalizados entre 0 e 1 (origem top-left).")
        crop_frac = tuple(vals)

    out_path = Path(args.output).resolve()
    single = len(pages) == 1 and out_path.suffix.lower() == ".png"
    (out_path.parent if single else out_path).mkdir(parents=True, exist_ok=True)
    saved = []

    for pnum in pages:
        if not (1 <= pnum <= total):
            raise ValueError(f"Pagina {pnum} fora do intervalo 1..{total}.")
        page = doc[pnum - 1]
        pw, ph = page.get_size()
        scale = args.scale if args.scale else (args.max_px / max(pw, ph))
        if crop_frac:
            x0, y0, x1, y1 = crop_frac
            # Convert PIL top-left (x0,y0,x1,y1) to pypdfium2 bottom-left margins (left, bottom, right, top)
            bmp = page.render(scale=scale, crop=(x0 * pw, (1.0 - y1) * ph, (1.0 - x1) * pw, y0 * ph))
        else:
            bmp = page.render(scale=scale)
        img = bmp.to_pil()
        if args.max_px and max(img.size) > args.max_px:
            r = args.max_px / max(img.size)
            img = img.resize((int(img.width * r), int(img.height * r)))
        target = out_path if single else (out_path / f"page_{pnum:02d}.png")
        img.save(str(target))
        saved.append({"page": pnum, "file": str(target), "size_px": list(img.size)})

    return {"pdf": str(Path(args.pdf).resolve()), "total_pages": total, "rendered": saved}


def _collect_strings(obj) -> str:
    if isinstance(obj, str):
        return re.sub(r"<[^>]+>", "", obj)
    if isinstance(obj, list):
        return "\n".join(_collect_strings(x) for x in obj)
    if isinstance(obj, dict):
        return "\n".join(_collect_strings(v) for v in obj.values())
    return ""


def cmd_build(args: argparse.Namespace) -> dict:
    """Gera PDF ABNT monocromatico (3/3/2/2 cm, Arial, IBGE/Quadro, sumario 2 passagens) a partir de JSON."""
    from PIL import Image as PILImage
    from pypdf import PdfReader
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import HRFlowable, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    fonts = _resolve_arial_ttf()
    missing = find_missing_glyphs(_collect_strings(spec), fonts["normal"])
    if missing and not args.allow_missing_glyphs:
        raise ValueError(f"Glifos ausentes na fonte {fonts['normal']}: {missing}. Substitua ou passe --allow-missing-glyphs.")

    pdfmetrics.registerFont(TTFont("DocFont", fonts["normal"]))
    pdfmetrics.registerFont(TTFont("DocFont-Bold", fonts["bold"]))
    pdfmetrics.registerFont(TTFont("DocFont-Italic", fonts["italic"]))
    pdfmetrics.registerFont(TTFont("DocFont-BI", fonts["boldItalic"]))
    pdfmetrics.registerFontFamily("DocFont", normal="DocFont", bold="DocFont-Bold", italic="DocFont-Italic", boldItalic="DocFont-BI")

    pw, ph = A4
    ml, mr, mt, mb = 30 * mm, 20 * mm, 30 * mm, 20 * mm
    uw = pw - ml - mr
    black = colors.HexColor("#000000")
    gray_hdr = colors.HexColor("#F2F2F2")
    gray_ln = colors.HexColor("#555555")

    st_org = ParagraphStyle("Org", fontName="DocFont-Bold", fontSize=11, leading=15, alignment=TA_CENTER, textColor=black)
    st_sub = ParagraphStyle("Sub", fontName="DocFont", fontSize=10, leading=14, alignment=TA_CENTER, textColor=black)
    st_ttl = ParagraphStyle("Ttl", fontName="DocFont-Bold", fontSize=16, leading=21, alignment=TA_CENTER, textColor=black, spaceAfter=6)
    st_h1 = ParagraphStyle("H1", fontName="DocFont-Bold", fontSize=11.5, leading=15, textColor=black, spaceBefore=13, spaceAfter=5, keepWithNext=True)
    st_h2 = ParagraphStyle("H2", fontName="DocFont-Bold", fontSize=10.5, leading=14, textColor=black, spaceBefore=9, spaceAfter=3.5, keepWithNext=True)
    st_hc = ParagraphStyle("HC", fontName="DocFont-Bold", fontSize=11.5, leading=15, alignment=TA_CENTER, textColor=black, spaceBefore=8, spaceAfter=6, keepWithNext=True)
    st_p = ParagraphStyle("P", fontName="DocFont", fontSize=10.2, leading=14.4, alignment=TA_JUSTIFY, firstLineIndent=12.5 * mm, textColor=black, spaceAfter=3.5)
    st_li = ParagraphStyle("LI", fontName="DocFont", fontSize=9.8, leading=13.5, alignment=TA_JUSTIFY, leftIndent=6 * mm, firstLineIndent=-3.5 * mm, textColor=black, spaceAfter=2.5)
    st_cap = ParagraphStyle("Cap", fontName="DocFont-Bold", fontSize=9.2, leading=12, textColor=black, spaceBefore=8, spaceAfter=2.5, keepWithNext=True)
    st_src = ParagraphStyle("Src", fontName="DocFont", fontSize=8.3, leading=10.8, textColor=black, spaceBefore=2, spaceAfter=7)
    st_ref = ParagraphStyle("Ref", fontName="DocFont", fontSize=9.8, leading=12.8, alignment=TA_LEFT, textColor=black, spaceAfter=6)
    st_note = ParagraphStyle("Note", fontName="DocFont", fontSize=9.8, leading=13.6, alignment=TA_JUSTIFY, textColor=black)

    def cell_style(al: str, bold: bool = False):
        align = TA_RIGHT if al == "R" else (TA_CENTER if al == "C" else TA_LEFT)
        return ParagraphStyle(f"C_{al}_{bold}", fontName="DocFont-Bold" if bold else "DocFont", fontSize=8.1, leading=10.3, alignment=align, textColor=black)

    hdr_label = spec.get("header_text", spec.get("title", ""))
    ftr_label = spec.get("footer_text", "")
    date_label = spec.get("date", "")
    has_pre = bool(spec.get("abstract") or spec.get("toc", True))
    body_start_page = 3 if has_pre else 2

    def on_page(canvas, doc):
        pnum = canvas.getPageNumber()
        if pnum < body_start_page:
            return
        canvas.saveState()
        canvas.setFont("DocFont", 9.5)
        canvas.setFillColor(black)
        canvas.drawRightString(pw - mr, ph - 18 * mm, str(pnum))
        canvas.setFont("DocFont", 7.5)
        canvas.setFillColor(gray_ln)
        canvas.drawString(ml, ph - 18 * mm, hdr_label[:95])
        canvas.setStrokeColor(gray_ln)
        canvas.setLineWidth(0.35)
        canvas.line(ml, ph - 20.5 * mm, pw - mr, ph - 20.5 * mm)
        canvas.line(ml, 14.5 * mm, pw - mr, 14.5 * mm)
        if ftr_label:
            canvas.drawString(ml, 10.8 * mm, ftr_label[:105])
        if date_label:
            canvas.drawRightString(pw - mr, 10.8 * mm, date_label)
        canvas.restoreState()

    toc_entries = []
    for blk in spec.get("blocks", []):
        if blk["type"] in ("h1", "h2"):
            toc_entries.append((blk["type"], blk.get("num", ""), blk["text"]))
    if spec.get("references"):
        toc_entries.append(("h1", "", "REFERÊNCIAS"))

    def make_story(toc_pages: dict[str, int]):
        st = []
        # Cover (page 1)
        st.append(Spacer(1, 5 * mm))
        if spec.get("organization"):
            st.append(Paragraph(spec["organization"], st_org))
        if spec.get("tagline"):
            st.append(Paragraph(spec["tagline"], st_sub))
        st.append(HRFlowable(width="100%", thickness=0.9, color=black, spaceBefore=6, spaceAfter=16))
        st.append(Paragraph(spec.get("title", "RELATÓRIO TÉCNICO"), st_ttl))
        if spec.get("subtitle"):
            st.append(Paragraph(spec["subtitle"], st_sub))
        st.append(Spacer(1, 6 * mm))
        if spec.get("verdict"):
            vt = Table([[Paragraph(spec["verdict"], st_note)]], colWidths=[uw])
            vt.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.9, black), ("LINEBEFORE", (0, 0), (0, -1), 2.8, black), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 11)]))
            st.append(vt)
            st.append(Spacer(1, 8 * mm))
        if spec.get("metadata"):
            md = [[Paragraph(f"<b>{k}</b>", cell_style("L")), Paragraph(str(v), cell_style("L"))] for k, v in spec["metadata"]]
            mtbl = Table(md, colWidths=[52 * mm, uw - 52 * mm])
            mtbl.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.45, black), ("BOX", (0, 0), (-1, -1), 0.75, black), ("BACKGROUND", (0, 0), (0, -1), gray_hdr), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5)]))
            st.append(mtbl)
        if spec.get("location_date"):
            st.append(Spacer(1, 10 * mm))
            st.append(Paragraph(spec["location_date"], st_sub))
        st.append(PageBreak())

        # Abstract + TOC (page 2)
        if has_pre:
            if spec.get("abstract"):
                st.append(Paragraph("RESUMO", st_hc))
                st.append(Paragraph(spec["abstract"], st_note))
                if spec.get("keywords"):
                    st.append(Paragraph(f"<b>Palavras-chave:</b> {spec['keywords']}", ParagraphStyle("KW", fontName="DocFont", fontSize=9.2, leading=12.5, spaceBefore=4, textColor=black)))
                st.append(HRFlowable(width="100%", thickness=0.5, color=gray_ln, spaceBefore=8, spaceAfter=6))
            if spec.get("toc", True) and toc_entries:
                st.append(Paragraph("SUMÁRIO", st_hc))
                trows = []
                for tp, num, txt in toc_entries:
                    key = f"{num} {txt}".strip()
                    bold = tp == "h1"
                    sl = ParagraphStyle(f"TL_{bold}", fontName="DocFont-Bold" if bold else "DocFont", fontSize=9.8, leading=13.5, textColor=black)
                    sr = ParagraphStyle(f"TR_{bold}", fontName="DocFont-Bold" if bold else "DocFont", fontSize=9.8, leading=13.5, alignment=TA_RIGHT, textColor=black)
                    trows.append([Paragraph(num if bold else f"&nbsp;&nbsp;{num}", sl), Paragraph(txt, sl), Paragraph(str(toc_pages.get(key, "—")), sr)])
                tt = Table(trows, colWidths=[15 * mm, uw - 27 * mm, 12 * mm])
                tt.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#CCCCCC")), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
                st.append(tt)
            st.append(PageBreak())

        # Body blocks
        for blk in spec.get("blocks", []):
            bt = blk["type"]
            if bt == "h1":
                st.append(Paragraph(f"{blk.get('num', '')} {blk['text']}".strip(), st_h1))
            elif bt == "h2":
                st.append(Paragraph(f"{blk.get('num', '')} {blk['text']}".strip(), st_h2))
            elif bt == "p":
                st.append(Paragraph(blk["text"], st_p))
            elif bt == "bullets":
                for it in blk["items"]:
                    st.append(Paragraph(f"• {it}", st_li))
            elif bt in ("ibge_table", "quadro"):
                aligns = blk.get("aligns", ["L"] * len(blk["headers"]))
                ws = [w * mm for w in blk["widths_mm"]]
                data = [[Paragraph(h, cell_style(a, True)) for h, a in zip(blk["headers"], aligns)]]
                for r in blk["rows"]:
                    data.append([Paragraph(str(v), cell_style(a, False)) for v, a in zip(r, aligns)])
                tb = Table(data, colWidths=ws, repeatRows=1)
                if bt == "ibge_table":
                    tb.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.8, black), ("LINEBELOW", (0, 0), (-1, 0), 0.6, black), ("LINEBELOW", (0, -1), (-1, -1), 0.8, black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
                else:
                    tb.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.45, black), ("BOX", (0, 0), (-1, -1), 0.75, black), ("BACKGROUND", (0, 0), (-1, 0), gray_hdr), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
                src = f"Nota: {blk['note']}<br/>Fonte: {blk['source']}" if blk.get("note") else f"Fonte: {blk['source']}"
                st.append(KeepTogether([Paragraph(blk["caption"], st_cap), tb, Paragraph(src, st_src)]))
            elif bt == "figure":
                with PILImage.open(blk["path"]) as im:
                    iw, ih = im.size
                ratio = min((blk.get("max_w_mm", 156) * mm) / iw, (blk.get("max_h_mm", 80) * mm) / ih)
                fr = Table([[Image(blk["path"], width=iw * ratio, height=ih * ratio)]], colWidths=[iw * ratio + 2 * mm])
                fr.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, black), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("TOPPADDING", (0, 0), (-1, -1), 1 * mm), ("BOTTOMPADDING", (0, 0), (-1, -1), 1 * mm)]))
                fr.hAlign = "CENTER"
                st.append(KeepTogether([Paragraph(blk["caption"], st_cap), fr, Paragraph(f"Fonte: {blk['source']}", st_src)]))

        if spec.get("references"):
            st.append(Spacer(1, 5 * mm))
            st.append(Paragraph("REFERÊNCIAS", st_hc))
            for rf in spec["references"]:
                st.append(Paragraph(rf, st_ref))
        return st

    out_pdf = str(Path(args.output).resolve())
    Path(out_pdf).parent.mkdir(parents=True, exist_ok=True)
    def render_once(tp):
        doc = SimpleDocTemplate(out_pdf, pagesize=A4, leftMargin=ml, rightMargin=mr, topMargin=mt, bottomMargin=mb, title=spec.get("title", "Relatório Técnico"))
        doc.build(make_story(tp), onFirstPage=on_page, onLaterPages=on_page)

    render_once({})
    reader = PdfReader(out_pdf)
    found: dict[str, int] = {}
    for _, num, txt in toc_entries:
        key = f"{num} {txt}".strip()
        probe = key[:34]
        for idx in range(body_start_page - 1, len(reader.pages)):
            if probe in (reader.pages[idx].extract_text() or ""):
                found[key] = idx + 1
                if key != "REFERÊNCIAS":
                    break
    render_once(found)
    return {"output": out_pdf, "pages": len(PdfReader(out_pdf).pages), "size_kb": round(os.path.getsize(out_pdf) / 1024.0, 1), "missing_glyphs": missing, "toc_pages": found}


def main() -> int:
    p = argparse.ArgumentParser(description="Gerador PDF ABNT monocromatico + pdf-crop (office-suite)")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="Compila parecer/relatorio JSON -> PDF ABNT em 2 passagens")
    b.add_argument("spec", help="Arquivo JSON de especificacao")
    b.add_argument("-o", "--output", required=True, help="PDF de saida")
    b.add_argument("--allow-missing-glyphs", action="store_true")

    c = sub.add_parser("pdf-crop", help="Renderiza paginas ou recortes de PDF via pypdfium2 + PIL")
    c.add_argument("pdf", help="Arquivo PDF fonte")
    c.add_argument("-o", "--output", required=True, help="Arquivo PNG (1 pagina) ou pasta de saida")
    c.add_argument("--pages", default="all", help="'all' ou lista '1,2,4'")
    c.add_argument("--crop", default=None, help="x0,y0,x1,y1 normalizados 0..1 (origem top-left)")
    c.add_argument("--scale", type=float, default=None, help="Fator de escala PDFium (ex: 2.0)")
    c.add_argument("--max-px", type=int, default=2200, help="Lado maximo em pixels (padrao 2200)")

    g = sub.add_parser("check-glyphs", help="Verifica caracteres Unicode ausentes em uma fonte TTF")
    g.add_argument("input", help="Arquivo texto/markdown/json")
    g.add_argument("--font", default=None, help="Caminho .ttf (padrao Arial)")

    args = p.parse_args()
    fn = {"build": cmd_build, "pdf-crop": cmd_pdf_crop, "check-glyphs": cmd_check_glyphs}[args.cmd]
    try:
        print(json.dumps(fn(args), ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
