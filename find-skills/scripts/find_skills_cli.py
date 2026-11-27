#!/usr/bin/env python3
"""
Find Skills CLI Helper (`find_skills_cli.py`)
Discovers, verifies, and installs open agent skills from skills.sh / GitHub
into the C:\\Projetos\\agent-toolkit ecosystem with automated skill-governor audit.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TOOLKIT_ROOT = Path(r"C:\Projetos\agent-toolkit")
GEMINI_SKILLS = Path(os.environ.get("USERPROFILE", r"C:\Users\Cassio")) / ".gemini" / "skills"
AUDIT_SCRIPT = TOOLKIT_ROOT / "skill-governor" / "scripts" / "audit_with_freellmapi.py"


def cmd_find(args: argparse.Namespace) -> int:
    """Searches skills via the npx skills find CLI."""
    cmd = ["npx", "skills", "find", args.query]
    if args.owner:
        cmd.extend(["--owner", args.owner])

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            shell=True,
            timeout=args.timeout,
            encoding="utf-8",
            errors="replace"
        )
    except subprocess.TimeoutExpired:
        print("[ERROR] Search timed out.", file=sys.stderr)
        return 1

    lines = proc.stdout.splitlines()
    results = []
    current_pkg = None

    for line in lines:
        line_clean = line.strip()
        if not line_clean or line_clean.startswith("Install with") or line_clean.startswith("npm "):
            continue

        # Pattern: owner/repo@skill-name 123K installs
        m = re.match(r"^([^\s@]+/[^\s@]+@[^\s]+)\s+([\d\.]+[KkMm]?)\s+installs?", line_clean)
        if m:
            current_pkg = {
                "package": m.group(1),
                "installs": m.group(2),
                "url": ""
            }
            results.append(current_pkg)
        elif line_clean.startswith("└") and current_pkg:
            url_part = line_clean.replace("└", "").strip()
            current_pkg["url"] = url_part
            current_pkg = None

    if args.limit and args.limit > 0:
        results = results[:args.limit]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    if not results:
        print(f"No skills found for query: '{args.query}'")
        return 0

    print(f"{'Package / Skill':<55} {'Installs':<12} {'Directory Link'}")
    print("-" * 95)
    for r in results:
        print(f"{r['package']:<55} {r['installs']:<12} {r['url']}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    """Safely downloads, audits via skill-governor, and registers a skill into agent-toolkit."""
    target_package = args.package
    skill_name = args.name

    if not skill_name:
        # Extract skill name from package if formatted as owner/repo@skill
        if "@" in target_package:
            skill_name = target_package.split("@")[-1]
        else:
            skill_name = target_package.split("/")[-1]

    staging_dir = TOOLKIT_ROOT / "lab" / f"staging_{skill_name}"
    staging_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Fetching skill package '{target_package}' into staging area...")
    add_cmd = ["npx", "skills", "add", target_package, "--copy", "-y"]
    res = subprocess.run(add_cmd, cwd=str(staging_dir), shell=True, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[ERROR] Failed fetching skill: {res.stderr or res.stdout}", file=sys.stderr)
        return 1

    # Locate downloaded skill directory inside staging
    candidates = list(staging_dir.rglob("SKILL.md"))
    if not candidates:
        print("[ERROR] No SKILL.md found in fetched package.", file=sys.stderr)
        return 1

    fetched_skill_dir = candidates[0].parent
    print(f"[2/4] Skill source located at: {fetched_skill_dir}")

    # Run security audit via skill-governor
    if not args.skip_audit:
        print("[3/4] Running mandatory security audit via skill-governor...")
        audit_cmd = [sys.executable, str(AUDIT_SCRIPT), str(fetched_skill_dir)]
        audit_res = subprocess.run(audit_cmd, capture_output=True, text=True)
        print(audit_res.stdout)
        if "REJECT" in audit_res.stdout:
            print("[CRITICAL] Security audit REJECTED the skill. Installation aborted.", file=sys.stderr)
            shutil.rmtree(staging_dir, ignore_errors=True)
            return 1

    # Final destination in agent-toolkit
    final_dir = TOOLKIT_ROOT / skill_name
    print(f"[4/4] Deploying to canonical ecosystem path: {final_dir}")
    if final_dir.exists():
        if args.force:
            shutil.rmtree(final_dir, ignore_errors=True)
        else:
            print(f"[ERROR] Destination already exists: {final_dir}. Use --force to overwrite.", file=sys.stderr)
            shutil.rmtree(staging_dir, ignore_errors=True)
            return 1

    shutil.copytree(fetched_skill_dir, final_dir)
    shutil.rmtree(staging_dir, ignore_errors=True)

    # Link junction in ~/.gemini/skills
    if GEMINI_SKILLS.exists():
        junction_path = GEMINI_SKILLS / skill_name
        if junction_path.exists():
            subprocess.run(["cmd", "/c", f'rmdir "{junction_path}"'], capture_output=True)
        mk_res = subprocess.run(["cmd", "/c", f'mklink /J "{junction_path}" "{final_dir}"'], capture_output=True, text=True)
        print(f"[OK] Linked into Antigravity: {junction_path} -> {final_dir}")

    print(f"[SUCCESS] Skill '{skill_name}' successfully installed and registered in agent-toolkit!")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Find Skills Ecosystem CLI Bridge")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # find
    p_find = subparsers.add_parser("find", help="Search skills across skills.sh and GitHub")
    p_find.add_argument("query", help="Search terms or keywords")
    p_find.add_argument("--owner", help="Filter by GitHub owner (e.g. vercel-labs, anthropics)")
    p_find.add_argument("--limit", type=int, default=15, help="Maximum number of results to display")
    p_find.add_argument("--timeout", type=int, default=30, help="CLI timeout in seconds")
    p_find.add_argument("--json", action="store_true", help="Output raw JSON")

    # install
    p_install = subparsers.add_parser("install", help="Audit and install a skill into agent-toolkit")
    p_install.add_argument("package", help="Package descriptor (e.g. vercel-labs/agent-skills@react-best-practices)")
    p_install.add_argument("-n", "--name", help="Custom name for the skill folder in agent-toolkit")
    p_install.add_argument("--skip-audit", action="store_true", help="Skip security audit (not recommended)")
    p_install.add_argument("--force", action="store_true", help="Overwrite existing skill folder if present")

    args = parser.parse_args()

    if args.command == "find":
        sys.exit(cmd_find(args))
    elif args.command == "install":
        sys.exit(cmd_install(args))


if __name__ == "__main__":
    main()
