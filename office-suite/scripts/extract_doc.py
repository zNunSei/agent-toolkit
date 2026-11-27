#!/usr/bin/env python3
"""
Deep Doc Extractor: Reads large text/code files, compresses with Headroom,
and delegates deep structured summarization to FreeLLMAPI.
"""

import sys
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\freellmapi-router\scripts\call_freellmapi.py")

EXTRACT_PROMPT = """
You are a senior technical technical analyst.
Extract a comprehensive, high-density reference guide from the following document.
Focus on:
1. Core Architecture / Key Formulas / Logic
2. Critical Commands, Parameters, and Configs
3. Edge Cases, Quirks, and Troubleshooting Notes
Format the response in clean, searchable Markdown.
"""

def main():
    parser = argparse.ArgumentParser(description="Extract structured knowledge from dense documents.")
    parser.add_argument("file", help="Path to input document or code file")
    parser.add_argument("--output", help="Optional output markdown file path")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart)")
    args = parser.parse_args()

    doc_path = Path(args.file)
    if not doc_path.exists():
        print(f"Error: File not found: {doc_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Extracting knowledge from {doc_path} via FreeLLMAPI ({args.model})...")
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--file", str(doc_path),
        "--compress", "stacked",
        "--prompt", EXTRACT_PROMPT
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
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

if __name__ == "__main__":
    main()
