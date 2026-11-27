# Dense Document Extraction Pipeline

Extracts and condenses large technical manuals, municipal codes, and engineering standards.

## Pipeline Flow

1. **Extraction**: Raw text and structural metadata extracted via PDFCraft (`doc_export_text` / `text_extract`).
2. **Noise Reduction**: RTK and Headroom strip formatting boilerplate and repetitive headers/footers.
3. **Structured Indexing**: Generates modular markdown sheets in `references/` for on-demand agent reading.
4. **Human Writer Filtering**: Extracted summaries are stripped of defensive disclaimers, conversational filler, and empty conclusions.

## Execution

```powershell
python C:\Projetos\agent-toolkit\office-suite\scripts\extract_doc.py <caminho_do_arquivo>
```
