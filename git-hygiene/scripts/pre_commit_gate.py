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
import argparse
import subprocess
from pathlib import Path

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

SLOP_LINTER = Path(r"C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py")
EXCLUDED_FROM_SLOP = [
    "gemini.md",
    "claude.md",
    "skill.md",
    "check_ai_slop.py",
    "pre_commit_gate.py",
    "wikipedia-ai-signals.md",
    "agents.md",
]

def get_staged_files(repo_path: Path) -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "diff", "--name-only", "--cached"],
            capture_output=True,
            text=True,
            check=False,
        )
        return [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    except Exception:
        return []

def main():
    parser = argparse.ArgumentParser(description="Universal git pre-commit safety gate.")
    parser.add_argument("--repo", default=".", help="Path to repository root.")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    staged = get_staged_files(repo)

    if not staged:
        # Nothing staged, allow git commit to report 'no changes'
        return 0

    print("=" * 65)
    print("      GIT PRE-COMMIT SAFETY GATE (git-hygiene)")
    print("=" * 65)

    failures = []

    # 1. Sensitive Files Check
    for f in staged:
        f_lower = f.lower().replace("\\", "/")
        for forbidden in FORBIDDEN_FILES:
            if forbidden in f_lower:
                failures.append(f"ARQUIVO PROTEGIDO: '{f}' parece conter credenciais/segredos sensíveis.")

    # 2. Human Writer Anti-Slop Check on staged documents
    if SLOP_LINTER.exists():
        for f in staged:
            target_path = repo / f
            if any(target_path.name.lower() == exc.lower() for exc in EXCLUDED_FROM_SLOP):
                continue
            if target_path.exists() and target_path.suffix.lower() in [".md", ".txt", ".docx"]:
                proc = subprocess.run(
                    [sys.executable, str(SLOP_LINTER), str(target_path)],
                    capture_output=True,
                    text=True,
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

    print(f"✓ Gate Aprovado: {len(staged)} arquivo(s) verificado(s) com sucesso.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
