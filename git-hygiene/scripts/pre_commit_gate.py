#!/usr/bin/env python3
"""
pre_commit_gate.py - Universal Pre-Commit Safety & Anti-Slop Hook.
Protects repositories by enforcing three automated gates before any commit:
1. Sensitive file leak prevention (.env, credentials, service accounts, private keys)
2. Human-Writer anti-slop linter on modified documents (.md, .txt, .docx)
3. Cargo check verification on Rust repositories (if Cargo.toml exists)

Usage:
    python pre_commit_gate.py [--repo <path>]
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path

CBM_BIN = Path(r"C:\Agentes\tools\bin\codebase-memory-mcp.exe")
CODE_EXTS = {
    ".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".c", ".cpp", ".h", ".hpp",
    ".cs", ".java", ".kt", ".php", ".rb", ".sh", ".ps1", ".sql",
}

FORBIDDEN_FILES = [
    ".env",
    "service-account",
    ".session_email",
    "id_rsa",
    ".pem",
    ".key",
    "credentials.json",
    "token.json",
]

SLOP_LINTER = Path(r"C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py")
EXCLUDED_FROM_SLOP = [
    "gemini.md",
    "claude.md",
    "skill.md",
    "check_ai_slop.py",
    "pre_commit_gate.py",
    "wikipedia-ai-signals.md",
    "agents.md",
]

def get_staged_entries(repo_path: Path) -> list[tuple[str, str]]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "diff", "--cached", "--name-status", "-M"],
            capture_output=True,
            text=True,
            check=False,
        )
        entries = []
        for line in proc.stdout.splitlines():
            parts = line.strip().split("\t")
            if len(parts) >= 2:
                status = parts[0]
                path = parts[-1]
                entries.append((status, path))
        return entries
    except Exception:
        return []

def _print_cbm_blast_radius(repo: Path, staged_entries: list[tuple[str, str]]) -> None:
    """Non-blocking blast radius notice via codebase-memory-mcp CLI if repo is already indexed."""
    if not CBM_BIN.is_file():
        return
    has_code = any(
        status != "D" and Path(f).suffix.lower() in CODE_EXTS
        for status, f in staged_entries
    )
    if not has_code:
        return
    try:
        lp = subprocess.run(
            [str(CBM_BIN), "cli", "--quiet", "list_projects", "--format", "json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=5, check=False,
        )
        if lp.returncode != 0 or not lp.stdout.strip():
            return
        repo_norm = str(repo).replace("\\", "/").rstrip("/").lower()
        proj_name = None
        for p in json.loads(lp.stdout).get("projects", []):
            if p.get("root_path", "").replace("\\", "/").rstrip("/").lower() == repo_norm:
                proj_name = p.get("name")
                break
        if not proj_name:
            return
        dc = subprocess.run(
            [str(CBM_BIN), "cli", "--quiet", "detect_changes", "--project", proj_name, "--limit", "15"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=8, check=False,
        )
        if dc.returncode == 0 and dc.stdout.strip():
            lines = [ln for ln in dc.stdout.splitlines() if ln.strip() and not ln.startswith("level=")]
            if lines:
                print("\n[~] Blast radius (CBM - aviso nao bloqueante):")
                for ln in lines[:12]:
                    print(f"  {ln}")
    except Exception:
        return


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"Aviso stdout: {exc}", file=sys.stderr)
    parser = argparse.ArgumentParser(description="Universal git pre-commit safety gate.")
    parser.add_argument("--repo", default=".", help="Path to repository root.")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    staged_entries = get_staged_entries(repo)

    if not staged_entries:
        # Nothing staged, allow git commit to report 'no changes'
        return 0

    print("=" * 65)
    print("      GIT PRE-COMMIT SAFETY GATE (git-hygiene)")
    print("=" * 65)

    failures = []

    # 1. Sensitive Files Check (all non-deleted staged paths, including renames)
    for status, f in staged_entries:
        if status == "D":
            continue
        f_lower = f.lower().replace("\\", "/")
        if f_lower.endswith(".enc"):
            cand = repo / f
            if cand.is_file() and "ENC[AES256_GCM," in cand.read_text(encoding="utf-8", errors="ignore"):
                continue
        for forbidden in FORBIDDEN_FILES:
            if forbidden in f_lower:
                failures.append(f"ARQUIVO PROTEGIDO: '{f}' parece conter credenciais/segredos sensíveis.")

    # 2. Human Writer Anti-Slop Check on added/modified documents (skip pure R100 renames)
    if SLOP_LINTER.exists():
        for status, f in staged_entries:
            if status in ("D", "R100"):
                continue
            target_path = repo / f
            f_norm = f.lower().replace("\\", "/")
            if f_norm.startswith("private-refs/"):
                continue
            if any(target_path.name.lower() == exc.lower() for exc in EXCLUDED_FROM_SLOP):
                continue
            if target_path.exists() and target_path.suffix.lower() in [".md", ".txt", ".docx"]:
                proc = subprocess.run(
                    [sys.executable, str(SLOP_LINTER), str(target_path)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                if proc.returncode != 0:
                    failures.append(f"ANTI-SLOP: '{f}' contém vícios de texto de IA detectados pelo linter.")

    # 3. Rust Cargo Check (if repo has Cargo.toml)
    if (repo / "Cargo.toml").exists():
        check_proc = subprocess.run(
            ["cargo", "check", "--manifest-path", str(repo / "Cargo.toml")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if check_proc.returncode != 0:
            failures.append("CARGO CHECK FALHOU: O código Rust possui erros de compilação.")

    if failures:
        print("\n✗ COMMIT BLOQUEADO PELO PRE-COMMIT GATE:")
        for fail in failures:
            print(f"  ! {fail}")
        print("\nCorrija os problemas acima antes de realizar o commit.\n")
        return 1

    _print_cbm_blast_radius(repo, staged_entries)
    print(f"[OK] Gate Aprovado: {len(staged_entries)} arquivo(s) verificado(s) com sucesso.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
