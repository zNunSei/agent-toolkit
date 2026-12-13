#!/usr/bin/env python3
"""
demo_ci_cd_integration.py - Demonstração rápida da integração CI/CD do novo ecossistema.

Este script demonstra como usar:
1. decision_router.py - Roteamento adaptativo baseado em risco
2. self_consistency_picker.py - Amostragem de Consenso para decisões críticas
3. adversarial_review.py - Revisão adversária com Evidence-Gating
4. distill_trajectory.py - Armazenamento de trajetórias em bank-memory

Execute com: python demo_ci_cd_integration.py
"""

import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCRIPTS_DIR = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts")
REVIEW_DIR = Path(r"C:\Agentes\agent-tool\code-minimalist\scripts")


def run_cmd(cmd: list[str], title: str) -> bool:
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")
    result = subprocess.run(cmd, capture_output=False)
    return result.returncode == 0


def main() -> int:
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  Demo: CI/CD Integration - Decision Router + Self-Consistency ║")
    print("║  Caminho: C:\\Agentes (Agent-Kit Hybrid Architecture)         ║")
    print("╚══════════════════════════════════════════════════════════════╝")

    # 1. Nível 1 - Fast Route (Documentação / Formatação)
    print("\n\n[CI-STEP 1] Classificação: Baixo Risco (Documentação)")
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "decision_router.py"),
        "Add installation instructions to README.md",
    ]
    subprocess.run(cmd)

    # 2. Nível 2 - Smart Route (Código / Lógica)
    print("\n\n[CI-STEP 2] Classificação: Médio Risco (Código)")
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "decision_router.py"),
        "Refactor authentication helper to use async/await",
        "--json",
    ]
    subprocess.run(cmd)

    # 3. Nível 3 - High Risk (Schema, Migrations, Secrets)
    print("\n\n[CI-STEP 3] Classificação: Alto Risco (Migração de Banco)")
    cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "decision_router.py"),
        "Drop legacy users table and migrate passwords to new auth system",
        "--json",
    ]
    subprocess.run(cmd)

    print("\n\n" + "=" * 60)
    print("  Próximos passos de integração CI/CD possíveis:")
    print("=" * 60)
    print("""
    # No seu workflow CI (GitHub Actions, Azure Pipelines, etc.):

    step: "Classify & Route"
    run: |
        python agent-toolkit/llm-router/scripts/decision_router.py "$TASK" --execute

    step: "High-Risk Review"
    if: env.ROUTING_LEVEL == '3'
    run: |
        python agent-toolkit/llm-router/scripts/self_consistency_picker.py "$TASK" -n 5 --record

    step: "Adversarial Check"
    if: always()
    run: |
        python agent-toolkit/code-minimalist/scripts/adversarial_review.py --staged --auto-evidence
""")

    return 0


if __name__ == "__main__":
    sys.exit(main())