#!/usr/bin/env python3
"""
UI/UX Pro Max Design & Motion Search Tool
Unified CLI lookup for design styles, palettes, transitions, and component animations.
"""

import sys
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REF_DIR = BASE_DIR / "references"

PALETTES = {
    "corporate": {"primary": "#0F172A", "secondary": "#3B82F6", "bg": "#F8FAFC", "text": "#1E293B"},
    "fintech": {"primary": "#0A2540", "secondary": "#635BFF", "bg": "#FFFFFF", "text": "#425466"},
    "creative": {"primary": "#18181B", "secondary": "#F43F5E", "bg": "#09090B", "text": "#FAFAFA"},
    "infra": {"primary": "#1E293B", "secondary": "#0D9488", "bg": "#F1F5F9", "text": "#0F172A"},
    "minimal": {"primary": "#111111", "secondary": "#71717A", "bg": "#FAFAFA", "text": "#27272A"}
}

def search_text_in_files(query: str, domain: str = None):
    query_lower = query.lower()
    results = []

    files_to_check = list(REF_DIR.glob("*.md"))
    if (BASE_DIR / "SKILL.md").exists():
        files_to_check.append(BASE_DIR / "SKILL.md")

    if domain:
        if domain in ("taste", "style"):
            files_to_check = [f for f in files_to_check if "taste" in f.name.lower() or "skill" in f.name.lower()]
        elif domain in ("transition", "motion"):
            files_to_check = [f for f in files_to_check if "transitions" in f.name.lower()]
        elif domain in ("react-bits", "component", "animation"):
            files_to_check = [f for f in files_to_check if "react-bits" in f.name.lower()]
        elif domain in ("astryx", "meta", "stylex"):
            files_to_check = [f for f in files_to_check if "astryx" in f.name.lower()]

    for f in files_to_check:
        lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        for i, line in enumerate(lines):
            if query_lower in line.lower():
                context = "\n".join(lines[max(0, i-1):min(len(lines), i+3)])
                results.append((f.name, i+1, context))

    return results

def main():
    parser = argparse.ArgumentParser(description="UI/UX Pro Max Design, Taste & Motion Search Tool")
    parser.add_argument("query", nargs="?", default="", help="Keyword to search (e.g. 'modal', 'aurora', 'hero', 'palette')")
    parser.add_argument("--domain", choices=["taste", "transition", "react-bits", "astryx", "color", "typography", "style"], help="Filter domain")
    parser.add_argument("--design-system", action="store_true", help="Print standard design system tokens")
    parser.add_argument("-p", "--palette", help="Lookup color palette for a product domain")

    args = parser.parse_args()

    if args.design_system:
        print("[DESIGN SYSTEM TOKENS]")
        print("  - Spacing Scale: 4px, 8px, 12px, 16px, 24px, 32px, 48px, 64px")
        print("  - Radius Scale: sm (4px), md (8px), lg (12px), full (9999px)")
        print("  - Motion Durations: 100ms (instant), 180ms (fast), 260ms (normal), 400ms (slow)")
        print("  - Standard Easing: cubic-bezier(0.16, 1, 0.3, 1)")
        return 0

    if args.palette:
        key = args.palette.lower()
        if key in PALETTES:
            print(f"[PALETTE: {key.upper()}]")
            for k, v in PALETTES[key].items():
                print(f"  {k:<10}: {v}")
        else:
            print(f"Palette '{args.palette}' not found. Available: {list(PALETTES.keys())}")
        return 0

    if not args.query:
        print("UI/UX Pro Max — Available Modules:")
        print("  - Taste & Anti-Slop (taste-skill): Run with '--domain taste'")
        print("  - Transitions & Motion Tokens (transitions.dev): Run with '--domain transition'")
        print("  - React Bits Components & FX (react-bits): Run with '--domain react-bits'")
        print("  - Design System & Palettes: Use '--design-system' or '-p <product>'")
        return 0

    results = search_text_in_files(args.query, args.domain)
    if not results:
        print(f"No results found for '{args.query}' in domain '{args.domain or 'all'}'.")
        return 0

    print(f"Found {len(results)} matches for '{args.query}':\n")
    for fname, line_no, ctx in results[:5]:
        print(f"[{fname}:{line_no}]")
        print(ctx)
        print("-" * 40)

    return 0

if __name__ == "__main__":
    sys.exit(main())
