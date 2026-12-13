#!/usr/bin/env python3
"""
Generates clean Conventional Commits by inspecting git diff --staged,
checking for sensitive file leaks, and generating messages via FreeLLMAPI.
"""

import sys
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
FORBIDDEN_FILES = [".env", "service-account.json", ".session_email", "id_rsa", ".pem", ".key"]

def main():
    # 1. Check staged files
    status_proc = subprocess.run(["git", "diff", "--name-only", "--cached"], capture_output=True, text=True, check=False)
    staged_files = status_proc.stdout.strip().splitlines()

    if not staged_files or staged_files == [""]:
        print("No staged files detected. Stage changes first with 'git add'.")
        sys.exit(0)

    # 2. Safety filter
    for f in staged_files:
        for forbidden in FORBIDDEN_FILES:
            if forbidden in f.lower():
                print(f"SECURITY ALERT: Staged file '{f}' appears sensitive! Aborting commit.", file=sys.stderr)
                sys.exit(1)

    # 3. Read diff (using RTK for 60-80% token condensation when available)
    diff_proc = subprocess.run(["rtk", "git", "diff", "--cached"], capture_output=True, text=True, check=False)
    if diff_proc.returncode != 0 or not diff_proc.stdout.strip():
        diff_proc = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True, check=False)
    diff_text = diff_proc.stdout.strip()
    if not diff_text:
        print("Diff is empty.")
        sys.exit(0)

    # 4. Graphify Impact Analysis (if graphify-out exists)
    graph_context = ""
    graph_path = Path("graphify-out/graph.json")
    if graph_path.exists():
        affected_nodes = []
        for sf in staged_files[:5]:
            try:
                aff_proc = subprocess.run(["graphify", "affected", sf, "--depth", "1"], capture_output=True, text=True, check=False)
                if aff_proc.returncode == 0 and aff_proc.stdout.strip():
                    first_lines = aff_proc.stdout.strip().splitlines()[:3]
                    affected_nodes.append(f"{sf}: " + "; ".join(first_lines))
            except OSError as exc:
                print(f"Aviso graphify ({sf}): {exc}", file=sys.stderr)
        if affected_nodes:
            graph_context = "\n\nGraphify Architectural Impact:\n" + "\n".join(affected_nodes)
            print(f"[graphify] Detected impact across {len(affected_nodes)} components.")

    print(f"Generating commit message for {len(staged_files)} staged files via FreeLLMAPI...")
    prompt = (
        "Generate a single, concise Conventional Commit message (e.g. feat: ..., fix: ..., chore: ...) "
        "following Ponytail minimalism and human-writer anti-slop guidelines. "
        "Do NOT use inflated AI verbs like 'enhance', 'bolster', 'foster', 'crucial', or 'streamline'. "
        "State the exact functional change directly in lowercase imperative. Output ONLY the commit message:\n\n"
        + diff_text[:12000]
        + graph_context
    )

    res = subprocess.run([
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", "fast",
        "--compress", "stacked",
        "--prompt", prompt
    ], capture_output=True, text=True, check=False)

    commit_msg = res.stdout.strip()
    print("\n" + "=" * 50)
    print("Suggested Commit Message:")
    print(commit_msg)
    print("=" * 50)
    if graph_path.exists():
        print("\nTip: Run 'graphify update .' after committing to keep graph.json in sync (zero API cost).")

if __name__ == "__main__":
    main()
