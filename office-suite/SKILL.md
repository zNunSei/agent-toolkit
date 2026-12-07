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

## Fast-Path CLI Tools

```bash
# ArtCraft Unified Bridge
python C:\Projetos\agent-toolkit\office-suite\scripts\artcraft_bridge.py <word|grid|deck|pdf> <subcommand> [args...] [--json]

# Dense document extraction with token compression
python C:\Projetos\agent-toolkit\office-suite\scripts\extract_doc.py <arquivo>

# Background removal on demand (zero global install)
uvx --from "rembg[cli]" rembg i <entrada.png> <saida.png>
```

## Writing, Visual & ABNT Standards

All generated text, reports, and slides strictly follow `human-writer` anti-slop rules: zero conversational filler, direct verbs, and clean sentence case in Portuguese. Academic and technical `.docx`/`.pdf` deliverables must follow [abnt-document-standards.md](references/abnt-document-standards.md) and [visual-anti-slop.md](../human-writer/references/visual-anti-slop.md) (monochrome `#000000` on `#FFFFFF`, no blue headings or colored table headers) and pass `python C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py <arquivo> --abnt` before delivery.

## Integração automática (Handoffs)
- **Extração e compressão**: usar `token-compressor` + `rtk` (`extract_doc.py`) ao ingerir PDFs ou planilhas extensas, e `llm-router` para resumir o conteúdo.
- **Redação obrigatória**: validar todo texto gerado com `human-writer` antes da exportação final.
- **Entrega e arquivamento**: enviar os artefatos finais (`.pdf`, `.docx`, `.xlsx`, `.pptx`) para o Google Drive via `gdrive` (ou `gdocs`/`gsheets`/`gslides` para edição colaborativa).
