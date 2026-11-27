---
name: office-suite
description: Unified Office, Document & Visual Media Suite powered by ArtCraft native engines and MCP tools. Handles document generation (.docx via WordCraft), financial & spreadsheet analysis (.xlsx via GridCraft), presentation decks (.pptx via DeckCraft), PDF manipulation & OCR (.pdf via PDFCraft), visual image processing (PhotoCraft), and dense document extraction (RTK + Headroom).
---

# ArtCraft Office & Media Suite

Headless manipulation and automated generation of Word documents, Excel spreadsheets, PowerPoint presentations, PDFs, and images via ArtCraft engines and MCP.

## Modular References

- **Application engines and syntax**: [formats-and-tools.md](references/formats-and-tools.md)
- **Dense document extraction**: [extraction-pipeline.md](references/extraction-pipeline.md)

## Fast-Path CLI Tools

```bash
# ArtCraft Unified Bridge
python C:\Projetos\agent-toolkit\office-suite\scripts\artcraft_bridge.py <word|grid|deck|pdf> <subcommand> [args...] [--json]

# Dense document extraction with token compression
python C:\Projetos\agent-toolkit\office-suite\scripts\extract_doc.py <arquivo>
```

## Writing Quality Standards

All generated text, reports, and slides strictly follow `human-writer` anti-slop rules: zero conversational filler, direct verbs, and clean sentence case in Portuguese.

## Integração automática (Handoffs)
- **Extração e compressão**: usar `token-compressor` + `rtk` (`extract_doc.py`) ao ingerir PDFs ou planilhas extensas, e `llm-router` para resumir o conteúdo.
- **Redação obrigatória**: validar todo texto gerado com `human-writer` antes da exportação final.
- **Entrega e arquivamento**: enviar os artefatos finais (`.pdf`, `.docx`, `.xlsx`, `.pptx`) para o Google Drive via `gdrive` (ou `gdocs`/`gsheets`/`gslides` para edição colaborativa).
