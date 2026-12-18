#!/usr/bin/env python3
"""
Deep Doc Extractor: Converts PDF/Office/code files to Markdown via MarkItDown
(with PyMuPDF/pypdf fallback for malformed PDFs without %%EOF), compresses with
Headroom, and delegates deep structured summarization to FreeLLMAPI (or outputs
--raw-text / --dir batch Markdown directly).
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")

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


def extract_with_markitdown(doc_path: Path) -> str:
    """Convert PDF/Office/HTML files to Markdown using MarkItDown, returning '' on failure."""
    try:
        from markitdown import MarkItDown

        res = MarkItDown().convert(str(doc_path))
        return (getattr(res, "text_content", "") or "").strip()
    except Exception as exc:
        print(f"[WARN] MarkItDown fallback para {doc_path.name}: {exc}", file=sys.stderr)
        return ""


def extract_document(doc_path: Path, use_markitdown: bool = True) -> str:
    """Extract Markdown/text using MarkItDown first, falling back to PyMuPDF/pypdf or plain read."""
    ext = doc_path.suffix.lower()
    if use_markitdown and ext in {".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm"}:
        md_text = extract_with_markitdown(doc_path)
        if md_text:
            return md_text
    if ext == ".pdf":
        return extract_pdf_text(doc_path)
    return doc_path.read_text(encoding="utf-8", errors="replace")


def batch_convert_dir(
    src_dir: Path, out_dir: Path | None, *, force: bool = False, use_markitdown: bool = True
) -> tuple[int, int, int]:
    """Convert all PDFs in src_dir to .md (alongside or under out_dir). Returns (converted, skipped, failed)."""
    converted = skipped = failed = 0
    for pdf in sorted(src_dir.rglob("*.pdf")):
        rel = pdf.relative_to(src_dir)
        dest = (out_dir / rel).with_suffix(".md") if out_dir else pdf.with_suffix(".md")
        if not force and dest.is_file() and dest.stat().st_mtime >= pdf.stat().st_mtime:
            skipped += 1
            continue
        try:
            text = extract_document(pdf, use_markitdown=use_markitdown)
            if not text.strip():
                failed += 1
                print(f"[SKIP-EMPTY] {pdf}", file=sys.stderr)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text + "\n", encoding="utf-8")
            converted += 1
            print(f"[OK] {pdf} -> {dest}")
        except Exception as exc:
            failed += 1
            print(f"[FAIL] {pdf}: {exc}", file=sys.stderr)
    return converted, skipped, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract structured knowledge from dense documents.")
    parser.add_argument("file", nargs="?", help="Path to input document, PDF, or code file")
    parser.add_argument("--dir", type=Path, help="Batch-convert all PDFs under directory to .md")
    parser.add_argument("--output", help="Optional output markdown/text file (or dir with --dir)")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart)")
    parser.add_argument("--raw-text", action="store_true", help="Print/save extracted text directly without calling FreeLLMAPI")
    parser.add_argument("--no-markitdown", action="store_true", help="Skip MarkItDown and use PyMuPDF/pypdf directly")
    parser.add_argument("--force", action="store_true", help="Reconvert existing .md files in --dir mode")
    args = parser.parse_args()

    use_md = not args.no_markitdown
    if args.dir:
        if not args.dir.is_dir():
            print(f"Error: Directory not found: {args.dir}", file=sys.stderr)
            return 1
        out_dir = Path(args.output) if args.output else None
        conv, skip, fail = batch_convert_dir(args.dir, out_dir, force=args.force, use_markitdown=use_md)
        print(f"[DONE] converted={conv} skipped={skip} failed={fail}")
        return 1 if fail and conv == 0 else 0

    if not args.file:
        parser.error("provide a file path or --dir <directory>")

    doc_path = Path(args.file)
    if not doc_path.exists():
        print(f"Error: File not found: {doc_path}", file=sys.stderr)
        return 1

    temp_txt: Path | None = None
    target_for_router = doc_path

    if doc_path.suffix.lower() in {".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".htm"}:
        try:
            extracted = extract_document(doc_path, use_markitdown=use_md)
        except Exception as exc:
            print(f"Error extracting {doc_path}: {exc}", file=sys.stderr)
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
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as tf:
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
