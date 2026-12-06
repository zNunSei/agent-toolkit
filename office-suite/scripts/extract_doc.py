#!/usr/bin/env python3
"""
Deep Doc Extractor: Reads large text/code/PDF files (PyMuPDF/pypdf fallback for
malformed PDFs without %%EOF), compresses with Headroom, and delegates deep
structured summarization to FreeLLMAPI (or outputs --raw-text directly).
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")

EXTRACT_PROMPT = """
You are a senior technical analyst.
Extract a comprehensive, high-density reference guide from the following document.
Focus on:
1. Core Architecture / Key Formulas / Logic
2. Critical Commands, Parameters, and Configs
3. Edge Cases, Quirks, and Troubleshooting Notes
Format the response in clean, searchable Markdown.
"""


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract text from PDF using PyMuPDF (fitz) first, falling back to pypdf(strict=False)."""
    try:
        import fitz  # PyMuPDF

        parts: list[str] = []
        with fitz.open(str(pdf_path)) as doc:
            for idx, page in enumerate(doc, 1):
                txt = (page.get_text("text") or "").strip()
                if txt:
                    parts.append(f"--- Página {idx} ---\n{txt}")
        return "\n\n".join(parts)
    except ImportError:
        pymupdf_available = False
        _ = pymupdf_available

    try:
        import pypdf

        reader = pypdf.PdfReader(str(pdf_path), strict=False)
        parts = []
        for idx, page in enumerate(reader.pages, 1):
            txt = (page.extract_text() or "").strip()
            if txt:
                parts.append(f"--- Página {idx} ---\n{txt}")
        return "\n\n".join(parts)
    except ImportError as exc:
        raise RuntimeError("Nenhum extrator PDF disponível. Instale PyMuPDF: pip install pymupdf") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract structured knowledge from dense documents.")
    parser.add_argument("file", help="Path to input document, PDF, or code file")
    parser.add_argument("--output", help="Optional output markdown/text file path")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart)")
    parser.add_argument("--raw-text", action="store_true", help="Print/save extracted text directly without calling FreeLLMAPI")
    args = parser.parse_args()

    doc_path = Path(args.file)
    if not doc_path.exists():
        print(f"Error: File not found: {doc_path}", file=sys.stderr)
        return 1

    temp_txt: Path | None = None
    target_for_router = doc_path

    if doc_path.suffix.lower() == ".pdf":
        try:
            extracted = extract_pdf_text(doc_path)
        except Exception as exc:
            print(f"Error extracting PDF {doc_path}: {exc}", file=sys.stderr)
            return 1
        if args.raw_text:
            if args.output:
                out_p = Path(args.output)
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_text(extracted, encoding="utf-8")
                print(f"Text saved to: {out_p}")
            else:
                print(extracted)
            return 0
        with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as tf:
            tf.write(extracted)
            temp_txt = Path(tf.name)
        target_for_router = temp_txt
    elif args.raw_text:
        content = doc_path.read_text(encoding="utf-8", errors="replace")
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(content, encoding="utf-8")
        else:
            print(content)
        return 0

    try:
        print(f"Extracting knowledge from {doc_path} via FreeLLMAPI ({args.model})...")
        cmd = [
            sys.executable,
            str(ROUTER_SCRIPT),
            "--model", args.model,
            "--file", str(target_for_router),
            "--compress", "stacked",
            "--prompt", EXTRACT_PROMPT,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        output = res.stdout
        if args.output:
            out_p = Path(args.output)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(output, encoding="utf-8")
            print(f"Summary saved to: {out_p}")
        else:
            print("\n" + "=" * 60)
            print(output)
            print("=" * 60)
        return res.returncode
    finally:
        if temp_txt and temp_txt.exists():
            try:
                os.unlink(temp_txt)
            except OSError as exc:
                print(f"Warning: could not remove temp file {temp_txt}: {exc}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
