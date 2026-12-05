#!/usr/bin/env python3
"""
Lemo-Opuscar Script Director via FreeLLMAPI.
Takes a theme, article, or source text and uses FreeLLMAPI to direct a screenplay,
structure scenes, and generate animation code for Lemo-Opuscar's 99 styles.
"""

import sys
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")

DIRECTOR_PROMPT = """
You are a creative film director and creative coder utilizing the Lemo-Opuscar engine (C:/Projetos/agent-toolkit/plugins/video-studio/skills/video-director).
Selected Style: {style}
Brief / Source Material:
{brief}

Design a short animation / explainer script matching Lemo-Opuscar's visual and audio conventions:
1. **Concept & Mood**: Visual tone, pacing, palette.
2. **Scene Breakdown**: Split into 3-5 distinct scenes with exact timing (seconds), visual cues, and voiceover lines.
3. **HTML5 Canvas / Three.js Implementation Outline**: Key rendering elements, motion math, and visual assets required.
"""

def main():
    parser = argparse.ArgumentParser(description="Direct a Lemo-Opuscar production with FreeLLMAPI.")
    parser.add_argument("style", help="Lemo-Opuscar style name (e.g. impasto, watercolor, blueprint, whiteboard)")
    parser.add_argument("brief", help="Topic, summary, or path to brief text file")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart/coding)")
    args = parser.parse_args()

    brief_path = Path(args.brief)
    if brief_path.exists() and brief_path.is_file():
        brief_text = brief_path.read_text(encoding="utf-8")
    else:
        brief_text = args.brief

    prompt = DIRECTOR_PROMPT.format(style=args.style, brief=brief_text)

    print(f"Directing production for style '{args.style}' with FreeLLMAPI ({args.model})...")
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--compress", "stacked",
        "--prompt", prompt
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print("\n" + "=" * 60)
    print(res.stdout)
    print("=" * 60)

if __name__ == "__main__":
    main()
