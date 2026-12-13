#!/usr/bin/env python3
"""Headroom Payload Compressor & Token Savings Probe.

Compresses arbitrary files (JSON, logs, code, text) or raw strings using
Headroom's context optimization pipeline, outputting exact token counts
before/after and the compressed content.
"""

import argparse
import json
import os
import sys

# Fast load defaults for Windows / offline execution
os.environ.setdefault("HEADROOM_TIKTOKEN_LOAD_TIMEOUT_SECONDS", "0.2")
os.environ.setdefault("HEADROOM_DETECT_BACKEND", "pure_python")

try:
    from headroom import compress
except ImportError:
    # Fallback to local source tree if not installed in site-packages
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    from headroom import compress


def main():
    parser = argparse.ArgumentParser(
        description="Compress tool outputs, logs, or JSON with Headroom"
    )
    parser.add_argument(
        "--file", "-f", help="Path to input file to compress"
    )
    parser.add_argument(
        "--text", "-t", help="Raw text or JSON string to compress"
    )
    parser.add_argument(
        "--model", "-m", default="gpt-4o", help="Target LLM model (default: gpt-4o)"
    )
    parser.add_argument(
        "--role", choices=["tool", "user", "assistant"], default="tool",
        help="Message role (default: tool)"
    )
    parser.add_argument(
        "--compress-user", action="store_true",
        help="Allow compressing user role messages"
    )
    parser.add_argument(
        "--model-limit", type=int, default=None,
        help="Context window limit in tokens to drive adaptive compression"
    )
    parser.add_argument(
        "--json-output", action="store_true",
        help="Output results as structured JSON"
    )
    parser.add_argument(
        "--output-file", "-o", help="Save compressed content to file"
    )

    args = parser.parse_args()

    content = ""
    if args.file:
        if not os.path.exists(args.file):
            sys.stderr.write(f"Error: file not found: {args.file}\n")
            sys.exit(1)
        with open(args.file, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    elif args.text:
        content = args.text
    elif not sys.stdin.isatty():
        content = sys.stdin.read()
    else:
        parser.print_help()
        sys.exit(1)

    # Build messages structure
    messages = [
        {"role": "user", "content": "Analyze the following payload:"},
        {"role": args.role, "content": content}
    ]

    kwargs = {
        "model": args.model,
        "compress_user_messages": args.compress_user,
    }
    if args.model_limit:
        kwargs["model_limit"] = args.model_limit

    result = compress(messages, **kwargs)

    compressed_content = ""
    for msg in result.messages:
        if msg.get("role") == args.role:
            compressed_content = msg.get("content", "")

    tokens_before = result.tokens_before
    tokens_after = result.tokens_after
    tokens_saved = result.tokens_saved
    ratio = (tokens_saved / tokens_before * 100) if tokens_before > 0 else 0.0

    if args.output_file:
        with open(args.output_file, "w", encoding="utf-8") as f:
            f.write(compressed_content)

    if args.json_output:
        out = {
            "tokens_before": tokens_before,
            "tokens_after": tokens_after,
            "tokens_saved": tokens_saved,
            "reduction_percent": round(ratio, 2),
            "model": args.model,
            "compressed_content": compressed_content
        }
        print(json.dumps(out, indent=2))
    else:
        print("=" * 60)
        print(" HEADROOM CONTEXT OPTIMIZATION RESULT")
        print("=" * 60)
        print(f"Model:              {args.model}")
        print(f"Original Tokens:    {tokens_before}")
        print(f"Compressed Tokens:  {tokens_after}")
        print(f"Tokens Saved:       {tokens_saved} ({ratio:.1f}% reduction)")
        print("-" * 60)
        preview_len = min(500, len(compressed_content))
        print(f"Compressed Preview ({preview_len}/{len(compressed_content)} chars):")
        print(compressed_content[:preview_len])
        if len(compressed_content) > preview_len:
            print("\n... [truncated preview]")
        print("=" * 60)


if __name__ == "__main__":
    main()
