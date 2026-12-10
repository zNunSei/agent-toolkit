# ArtCraft Formats & Application Guide

Supported document engines and command syntax.

## 1. WordCraft (`word` / `.docx`)
- Document structure inspection: `artcraft_bridge.py word info contrato.docx --json`
- Page rendering to PNG: `artcraft_bridge.py word render contrato.docx -p 1 -o page1.png`
- Format conversion: `artcraft_bridge.py word convert doc.docx out.pdf`

## 2. GridCraft (`grid` / `.xlsx`)
- Workbook inspection: `artcraft_bridge.py grid info orcamento.xlsx --json`
- Range extraction: `artcraft_bridge.py grid cat planilha.xlsx --range A1:E20`
- Formula calculation and fidelity validation.

## 3. DeckCraft (`deck` / `.pptx`)
- Deck structure inspection: `artcraft_bridge.py deck info apresentacao.pptx --json`
- Slide preview rendering: `artcraft_bridge.py deck render apresentacao.pptx -s 1 -o slide1.png`
- Presentation export and batch slide updates.

## 4. PDFCraft (`pdf` / `.pdf`)
- Text extraction: `artcraft_bridge.py pdf text relatorio.pdf`
- Document merging: `artcraft_bridge.py pdf combine a.pdf b.pdf --out out.pdf`
- OCR recognition and redaction.

## 5. PhotoCraft (`photo`)
- Image layer manipulation, asset resizing, and inspection via MCP.
