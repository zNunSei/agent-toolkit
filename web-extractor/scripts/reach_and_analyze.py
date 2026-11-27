#!/usr/bin/env python3
"""
Agent Reach + FreeLLMAPI Pipeline.
Fetches external content via agent-reach CLI (YouTube transcripts, GitHub repos, Reddit discussions),
compresses it with Headroom + Caveman, and delegates summarization/analysis to FreeLLMAPI router.
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\freellmapi-router\scripts\call_freellmapi.py")

def main():
    parser = argparse.ArgumentParser(description="Fetch via agent-reach and analyze with FreeLLMAPI.")
    parser.add_argument("command", choices=["read", "search", "youtube", "github"], help="Agent Reach command type")
    parser.add_argument("target", help="URL, query, or target identifier")
    parser.add_argument("--prompt", default="Summarize and extract key takeaways from this content.", help="Analysis prompt")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (smart, fast, balanced)")
    args = parser.parse_args()

    # Build agent-reach command
    if args.command == "read":
        reach_cmd = ["agent-reach", "read", args.target]
    elif args.command == "youtube":
        reach_cmd = ["agent-reach", "youtube", "subtitles", args.target]
    elif args.command == "github":
        reach_cmd = ["agent-reach", "github", "read", args.target]
    else:
        reach_cmd = ["agent-reach", "web", "search", args.target]

    print(f"[1/2] Fetching content via agent-reach ({' '.join(reach_cmd)})...")
    res = subprocess.run(reach_cmd, capture_output=True, text=True, check=False)
    content = res.stdout.strip()
    if not content:
        print(f"Error fetching content: {res.stderr}", file=sys.stderr)
        sys.exit(1)

    print(f"[2/2] Offloading analysis to FreeLLMAPI ({args.model}) with stacked token compression...")
    analysis_prompt = f"{args.prompt}\n\nFetched Content:\n{content}"
    
    router_cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--compress", "stacked",
        "--prompt", analysis_prompt
    ]
    analysis_res = subprocess.run(router_cmd, capture_output=True, text=True, check=False)
    print("\n" + "=" * 60)
    print(analysis_res.stdout)
    print("=" * 60)

if __name__ == "__main__":
    main()
