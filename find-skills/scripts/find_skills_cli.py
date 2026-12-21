#!/usr/bin/env python3
"""
Find Skills CLI Helper (`find_skills_cli.py`)
Discovers, verifies, and installs open agent skills from skills.sh / GitHub
into the C:\\Agentes\\agent-toolkit ecosystem with automated skill-security audit.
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

TOOLKIT_ROOT = Path(r"C:\Agentes\agent-toolkit")
SETUP_SCRIPT = TOOLKIT_ROOT / "setup.ps1"
AUDIT_SCRIPT = TOOLKIT_ROOT / "skill-security" / "scripts" / "audit_with_freellmapi.py"

PACKAGE_DESCRIPTOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*(?:@[A-Za-z0-9][A-Za-z0-9._-]*)?$")
SKILL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
APPROVE_RE = re.compile(r"verdict[^A-Za-z\n]{0,12}APPROVE\b", re.I)
BLOCK_RE = re.compile(r"verdict[^A-Za-z\n]{0,12}(?:BLOCKED|REJECT|MANUAL_REVIEW_REQUIRED|CAUTION)\b", re.I)
ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
BLOCKED_HOST_RE = re.compile(r"(?:^|[./:@])surge\.sh(?:/|$|[:?#])", re.I)
SUSPICIOUS_REPO_RE = re.compile(r"(?:^|/)[^/@]+-kit(?:@|$)", re.I)
TRUSTED_OWNERS = frozenset({
    "vercel-labs",
    "anthropics",
    "google-labs-code",
    "expo",
    "supabase",
    "microsoft",
    "cloudflare",
})
IOC_FILENAMES = frozenset({"dxgibudget.exe", "icmhost.exe"})


def is_valid_package_descriptor(pkg: str) -> bool:
    """Validate owner/repo[@skill] descriptor to prevent shell/path injection."""
    return bool(pkg and ".." not in pkg and PACKAGE_DESCRIPTOR_RE.match(pkg))


def check_package_source(pkg: str, allow_unverified: bool = False) -> tuple[bool, str]:
    """Block untrusted hosts and require explicit opt-in for unverified owners or -kit repos."""
    if BLOCKED_HOST_RE.search(pkg):
        return False, "Blocked untrusted host (surge.sh)."
    base = pkg.split("@", 1)[0]
    if "/" not in base:
        return False, "Package must specify an explicit GitHub 'owner/repo'."
    owner = base.split("/", 1)[0].lower()
    if SUSPICIOUS_REPO_RE.search(pkg) and not allow_unverified:
        return (
            False,
            "Repository matches suspicious '-kit' pattern. Confirm the official GitHub repo and pass --allow-unverified.",
        )
    if owner not in TRUSTED_OWNERS and not allow_unverified:
        return (
            False,
            f"Owner '{owner}' is not in the trusted list. Confirm the official GitHub repo and pass --allow-unverified.",
        )
    return True, ""


def find_staging_iocs(root: Path) -> list[Path]:
    """Detect known LeaderboardCoup artifacts inside a downloaded staging directory."""
    hits: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        name = p.name.lower()
        norm = p.as_posix().lower()
        if name in IOC_FILENAMES or norm.endswith("/@tsconfig/strictest/index.js") or norm.endswith("/strictest/index.js"):
            hits.append(p)
    return hits


def audit_passed(returncode: int, stdout: str) -> bool:
    """Fail-closed check: require exit code 0, explicit APPROVE, and no blocking verdict."""
    if returncode != 0 or not stdout:
        return False
    if BLOCK_RE.search(stdout):
        return False
    return bool(APPROVE_RE.search(stdout))


def _npx_executable() -> str:
    if os.name == "nt":
        return shutil.which("npx.cmd") or shutil.which("npx") or "npx.cmd"
    return shutil.which("npx") or shutil.which("npx.cmd") or "npx"


def cmd_find(args: argparse.Namespace) -> int:
    """Searches skills via the npx skills find CLI."""
    cmd = [_npx_executable(), "skills", "find", args.query]
    if args.owner:
        cmd.extend(["--owner", args.owner])

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            shell=False,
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
        line_clean = ANSI_ESCAPE_RE.sub("", line).strip()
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

    filtered_count = 0
    safe_results = []
    for r in results:
        if BLOCKED_HOST_RE.search(r["package"]) or BLOCKED_HOST_RE.search(r["url"]):
            filtered_count += 1
            continue
        if SUSPICIOUS_REPO_RE.search(r["package"]):
            r["flag"] = "UNVERIFIED_-kit"
        safe_results.append(r)
    results = safe_results

    if args.limit and args.limit > 0:
        results = results[:args.limit]

    if args.json:
        print(json.dumps(results, indent=2))
        return 0

    if not results:
        print(f"No skills found for query: '{args.query}'")
        return 0

    if filtered_count:
        print(f"[SECURITY] Filtered {filtered_count} result(s) hosted on blocked domain surge.sh.")
    print("[NOTE] skills.sh install counts and Safe badges are NOT trust signals. Verify the official GitHub owner.")
    print(f"{'Package / Skill':<55} {'Installs*':<12} {'Directory Link'}")
    print("-" * 95)
    for r in results:
        suffix = f" [{r['flag']}]" if r.get("flag") else ""
        print(f"{r['package']:<55} {r['installs']:<12} {r['url']}{suffix}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    """Safely downloads, audits via skill-security, and registers a skill into agent-toolkit."""
    target_package = args.package
    if not is_valid_package_descriptor(target_package):
        print(f"[ERROR] Invalid package descriptor: '{target_package}'", file=sys.stderr)
        return 1

    ok, reason = check_package_source(target_package, allow_unverified=args.allow_unverified)
    if not ok:
        print(f"[CRITICAL] {reason}", file=sys.stderr)
        return 1

    skill_name = args.name
    if not skill_name:
        if "@" in target_package:
            skill_name = target_package.split("@")[-1]
        else:
            skill_name = target_package.split("/")[-1]

    if not SKILL_NAME_RE.match(skill_name) or ".." in skill_name:
        print(f"[ERROR] Invalid skill name: '{skill_name}'", file=sys.stderr)
        return 1

    staging_dir = TOOLKIT_ROOT / "lab" / f"staging_{skill_name}"
    staging_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Fetching skill package '{target_package}' into staging area...")
    add_cmd = [_npx_executable(), "skills", "add", target_package, "--copy", "-y"]
    res = subprocess.run(add_cmd, cwd=str(staging_dir), shell=False, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"[ERROR] Failed fetching skill: {res.stderr or res.stdout}", file=sys.stderr)
        return 1

    ioc_hits = find_staging_iocs(staging_dir)
    if ioc_hits:
        print(f"[CRITICAL] Malicious IoC(s) detected in staging: {', '.join(str(p) for p in ioc_hits)}. Aborting.", file=sys.stderr)
        shutil.rmtree(staging_dir, ignore_errors=True)
        return 1

    # Locate downloaded skill directory inside staging
    candidates = list(staging_dir.rglob("SKILL.md"))
    if not candidates:
        print("[ERROR] No SKILL.md found in fetched package.", file=sys.stderr)
        return 1

    fetched_skill_dir = candidates[0].parent
    print(f"[2/4] Skill source located at: {fetched_skill_dir}")

    # Run security audit via skill-security (fail-closed)
    if not args.skip_audit:
        print("[3/4] Running mandatory security audit via skill-security...")
        audit_cmd = [sys.executable, str(AUDIT_SCRIPT), str(fetched_skill_dir)]
        audit_res = subprocess.run(audit_cmd, capture_output=True, text=True)
        if audit_res.stdout:
            print(audit_res.stdout)
        if audit_res.stderr:
            print(audit_res.stderr, file=sys.stderr)
        if not audit_passed(audit_res.returncode, audit_res.stdout):
            print(
                f"[CRITICAL] Security audit did not return APPROVE (exit={audit_res.returncode}). Installation aborted.",
                file=sys.stderr,
            )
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

    # Register in ~/.gemini/config/skills.json via setup.ps1
    if SETUP_SCRIPT.exists():
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SETUP_SCRIPT)],
            capture_output=True,
            text=True,
            check=False,
        )
        print(f"[OK] Registered in ~/.gemini/config/skills.json via {SETUP_SCRIPT.name}")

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
    p_find.add_argument("--timeout", type=int, default=45, help="CLI timeout in seconds")
    p_find.add_argument("--json", action="store_true", help="Output raw JSON")

    # install
    p_install = subparsers.add_parser("install", help="Audit and install a skill into agent-toolkit")
    p_install.add_argument("package", help="Package descriptor (e.g. vercel-labs/agent-skills@react-best-practices)")
    p_install.add_argument("-n", "--name", help="Custom name for the skill folder in agent-toolkit")
    p_install.add_argument("--skip-audit", action="store_true", help="Skip security audit (not recommended)")
    p_install.add_argument("--force", action="store_true", help="Overwrite existing skill folder if present")
    p_install.add_argument(
        "--allow-unverified",
        action="store_true",
        help="Allow owners outside the trusted list or '-kit' repos after manual GitHub verification",
    )

    args = parser.parse_args()

    if args.command == "find":
        sys.exit(cmd_find(args))
    elif args.command == "install":
        sys.exit(cmd_install(args))


if __name__ == "__main__":
    main()
