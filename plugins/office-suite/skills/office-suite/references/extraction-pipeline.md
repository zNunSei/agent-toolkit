# Dense Document Extraction Pipeline

Extracts and condenses large technical manuals, municipal codes, and engineering standards.

## Pipeline Flow

1. **Extraction**: Raw text and structural metadata extracted via PDFCraft (`doc_export_text` / `text_extract`).
2. **Noise Reduction**: RTK and Headroom strip formatting boilerplate and repetitive headers/footers.
3. **Structured Indexing**: Generates modular markdown sheets in `references/` for on-demand agent reading.
4. **Human Writer Filtering**: Extracted summaries are stripped of defensive disclaimers, conversational filler, and empty conclusions.

## Execution

```powershell
python C:\Agentes\agent-toolkit\plugins\office-suite\skills\office-suite\scripts\extract_doc.py <caminho_do_arquivo>
```

## Fallback para PDFs gerados no iOS (Safari / Atalhos)

PDFs gerados pelo Safari ou Atalhos do iOS usam fontes CID não embutidas que o `poppler` (`pdftotext` / `pdftoppm`) descarta silenciosamente. Se a extração padrão retornar texto vazio ou truncado em um PDF aparentemente textual, reteste a extração com `PyMuPDF` (`fitz`) antes de classificá-lo como imagem ou acionar OCR.
