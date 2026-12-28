#!/usr/bin/env python3
"""
Non-blocking post-commit reindex trigger for codebase-memory-mcp.
Only reindexes repositories that are already registered in codebase-memory-mcp,
spawning a detached background process (--mode moderate) so git commit never blocks.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

CBM_BIN = Path(r"C:\Agentes\tools\bin\codebase-memory-mcp.exe")


def is_indexed(repo_root: Path) -> bool:
    if not CBM_BIN.is_file():
        return False
    target = str(repo_root.resolve()).replace("\\", "/").rstrip("/").lower()
    try:
        proc = subprocess.run(
            [str(CBM_BIN), "cli", "--quiet", "list_projects", "--format", "json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=5, check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return False
        for proj in json.loads(proc.stdout).get("projects", []):
            if proj.get("root_path", "").replace("\\", "/").rstrip("/").lower() == target:
                return True
    except Exception:
        return False
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Async post-commit code-graph reindex")
    parser.add_argument("--repo", default=".", help="Repository path")
    parser.add_argument("--dry-run", action="store_true", help="Check status without spawning")
    args = parser.parse_args()

    repo_root = Path(args.repo).resolve()
    if not is_indexed(repo_root):
        if args.dry_run:
            print(f"[post-commit] Skip (not indexed): {repo_root}")
        return 0

    cmd = [
        str(CBM_BIN), "cli", "--quiet", "index_repository",
        "--repo-path", str(repo_root), "--mode", "moderate",
    ]
    if args.dry_run:
        print(f"[post-commit] Would spawn: {' '.join(cmd)}")
        return 0

    kwargs: dict = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        kwargs["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
        )
    else:
        kwargs["start_new_session"] = True

    try:
        subprocess.Popen(cmd, **kwargs)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
