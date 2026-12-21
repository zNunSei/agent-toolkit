---
name: office-suite
description: Unified Office, Document & Visual Media Suite powered by ArtCraft native engines and MCP tools. Handles document generation (.docx via WordCraft), financial & spreadsheet analysis (.xlsx via GridCraft), presentation decks (.pptx via DeckCraft), PDF manipulation & OCR (.pdf via PDFCraft), visual image processing (PhotoCraft), and dense document extraction (RTK + Headroom).
---

# ArtCraft Office & Media Suite

Headless manipulation and automated generation of Word documents, Excel spreadsheets, PowerPoint presentations, PDFs, and images via ArtCraft engines and MCP.

## Modular References

- **Application engines and syntax**: [formats-and-tools.md](references/formats-and-tools.md)
- **Dense document extraction**: [extraction-pipeline.md](references/extraction-pipeline.md)
- **ABNT academic and technical standards**: [abnt-document-standards.md](references/abnt-document-standards.md)
- **Background removal CLI (`rembg` via `uvx`)**: [rembg-cli.md](references/rembg-cli.md)
- **Document QA checklist (`.xlsx`, `.pptx`, `.pdf`)**: [document-quality-checklist.md](references/document-quality-checklist.md)

## Fast-Path CLI Tools

```bash
# ArtCraft Unified Bridge
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\artcraft_bridge.py <word|grid|deck|pdf> <subcommand> [args...] [--json]

# Dense document extraction with token compression
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\extract_doc.py <arquivo>

# ABNT monochrome PDF reports (ReportLab 2-pass TOC + TTF glyph check) & PDF sheet crops (pypdfium2 + PIL; fitz is not installed)
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\abnt_report_pdf.py build spec.json -o parecer.pdf
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\abnt_report_pdf.py pdf-crop prancha.pdf --pages 1 --crop 0.04,0.67,0.55,0.97 -o zoom.png
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\abnt_report_pdf.py check-glyphs parecer.md

# Background removal on demand (zero global install)
uvx --from "rembg[cli]" rembg i <entrada.png> <saida.png>
```

## Writing, Visual & ABNT Standards

All generated text, reports, and slides strictly follow `human-writer` anti-slop rules: zero conversational filler, direct verbs, and clean sentence case in Portuguese. Academic and technical `.docx`/`.pdf` deliverables must follow [abnt-document-standards.md](references/abnt-document-standards.md) (including Section 4 full-page layout and anti-whitespace pagination rules: portrait photos in 2–3 column grids across `16 cm` width, cropped document photos, full-height cover distribution, `keep_with_next`, no artificial mid-section page breaks) and [visual-anti-slop.md](../../../../human-writer/references/visual-anti-slop.md) (monochrome `#000000` on `#FFFFFF`, no blue headings or colored table headers) and pass `python C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py <arquivo> --abnt` before delivery.

## Integração automática (Handoffs)
- **Extração e compressão**: usar `token-compressor` + `rtk` (`extract_doc.py`) ao ingerir PDFs ou planilhas extensas, e `llm-router` para resumir o conteúdo.
- **Redação obrigatória**: validar todo texto gerado com `human-writer` antes da exportação final.
- **Entrega e arquivamento**: enviar os artefatos finais (`.pdf`, `.docx`, `.xlsx`, `.pptx`) para o Google Drive via `gdrive` (ou `gdocs`/`gsheets`/`gslides` para edição colaborativa).
