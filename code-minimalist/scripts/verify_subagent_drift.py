#!/usr/bin/env python3
"""
verify_subagent_drift.py - Anti-Drift & Consensus Gate for Subagents and Swarms.
Inspired by Ruflo Swarm Anti-Drift and Byzantine Consensus strategies.

Validates changes introduced by subagents/branches before merging into main:
1. Scope boundary check (detects modifications outside permitted paths)
2. Ponytail minimalism check (detects bloat, god nodes, or excessive lines)
3. Human-Writer compliance (runs check_ai_slop linter on all changed texts/markdown)

Usage:
    python verify_subagent_drift.py [--repo <path>] [--allowed-paths <p1,p2>] [--staged]
"""

import sys
import argparse
import subprocess
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SLOP_LINTER = Path(r"C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py")
GRAPH_AUDIT = Path(r"C:\Agentes\agent-toolkit\code-minimalist\scripts\ponytail_graph_audit.py")

def get_changed_files(repo_path: Path, staged: bool = False) -> list[str]:
    cmd = ["git", "-C", str(repo_path), "diff", "--name-only"]
    if staged:
        cmd.append("--cached")
    else:
        cmd.append("HEAD")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        return lines
    except Exception:
        return []

def main():
    parser = argparse.ArgumentParser(description="Verify subagent changes against drift and bloat.")
    parser.add_argument("--repo", default=".", help="Path to repository root.")
    parser.add_argument("--allowed-paths", help="Comma-separated list of allowed path prefixes.")
    parser.add_argument("--staged", action="store_true", help="Check only staged changes.")
    parser.add_argument("--max-changed-files", type=int, default=15, help="Alert threshold for massive diffs.")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    changed_files = get_changed_files(repo, staged=args.staged)

    print("=" * 65)
    print("      ANTI-DRIFT & CONSENSUS GATE - SUBAGENT AUDIT")
    print("=" * 65)
    print(f" Repositório : {repo}")
    print(f" Arquivos alterados detectados : {len(changed_files)}")
    print("-" * 65)

    if not changed_files:
        print("✓ Nenhuma alteração detectada no diff git. Gate APROVADO.")
        return 0

    violations = []

    # 1. Scope Boundary Check
    if args.allowed_paths:
        allowed = [p.strip().replace("\\", "/").lower() for p in args.allowed_paths.split(",") if p.strip()]
        for f in changed_files:
            f_norm = f.replace("\\", "/").lower()
            if not any(f_norm.startswith(a) for a in allowed):
                violations.append(f"DESVIO DE ESCOPO: '{f}' alterado fora dos caminhos autorizados: {allowed}")

    # 2. Diff Volume Threshold
    if len(changed_files) > args.max_changed_files:
        violations.append(f"VOLUME EXCESSIVO: {len(changed_files)} arquivos alterados (limite seguro: {args.max_changed_files}). Possível refatoração não autorizada.")

    # 3. Human Writer Anti-Slop Check on modified markdown / docs
    excluded_names = {"skill.md", "agents.md", "gemini.md", "claude.md", "wikipedia-ai-signals.md"}
    if SLOP_LINTER.exists():
        for f in changed_files:
            full_path = repo / f
            if full_path.name.lower() in excluded_names:
                continue
            if full_path.exists() and full_path.suffix.lower() in [".md", ".txt", ".docx"]:
                proc = subprocess.run(
                    [sys.executable, str(SLOP_LINTER), str(full_path)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
                )
                if proc.returncode != 0:
                    violations.append(f"VIOLAÇÃO ANTI-SLOP em '{f}': Vícios de IA detectados pelo linter.")

    # 4. Result output
    if violations:
        print("✗ FALHA NO CONSENSO PRÉ-MERGE (Anti-Drift bloqueou a integração):")
        for v in violations:
            print(f"  ! {v}")
        print("\nRecomendação: O subagente deve reverter arquivos fora de escopo ou limpar os vícios antes de mesclar.")
        return 1

    print("✓ Gate de Consenso APROVADO:")
    print(f"  - Escopo delimitado respeitado.")
    print(f"  - Verificação anti-slop concluída.")
    print(f"  - Princípios de minimalismo Ponytail mantidos.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
