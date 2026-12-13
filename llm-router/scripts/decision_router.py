#!/usr/bin/env python3
"""
decision_router.py - One-Step Decision & Reasoning Router for C:\\Agentes.

Inspired by Nir Diamant's one-step router pattern and production agent architectures.
Classifies tasks and diffs into 3 risk/complexity levels to optimize token budget and safety:

  - Level 1 (Low): Fast model, zero extra CoT (docs, formatting, leaf edits)
  - Level 2 (Medium): Smart model, Struct-CoT with [FACT], [INFERENCE], [ASSUMPTION], [UNKNOWN]
  - Level 3 (High): Smart model with Self-Consistency sampling (N=3) + Council Deliberation

Usage:
    python decision_router.py "Update README with installation instructions"
    python decision_router.py --diff-file my_diff.patch
    python decision_router.py "Refactor database migration script" --execute
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
SC_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\self_consistency_picker.py")
COUNCIL_SCRIPT = Path(r"C:\Agentes\agent-toolkit\code-minimalist\scripts\council_deliberate.py")

# Trust boundary and high-risk indicators
LEVEL_3_PATTERNS = re.compile(
    r"\b(auth|token|secret|password|passwd|credentials|private_key|api_key|drop\s+table|"
    r"alter\s+table|migration|schema|rmtree|unlink|remove-item|del\s+/f|format|kill|taskkill|"
    r"subprocess|popen|eval\(|exec\(|iptables|tailscale\s+down|firewall)\b",
    re.IGNORECASE,
)

LEVEL_1_PATTERNS = re.compile(
    r"\b(readme|docs?|typo|comment|formata[çc][ãa]o|lint|whitespace|docstring|license|changelog)\b",
    re.IGNORECASE,
)


@dataclass
class RouteDecision:
    level: int  # 1, 2, or 3
    level_name: str  # "LOW", "MEDIUM", "HIGH"
    recommended_model: str  # "fast" or "smart"
    cot_mode: str  # "none", "struct_cot", "self_consistency_council"
    reason: str
    risk_factors: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "level": self.level,
            "level_name": self.level_name,
            "recommended_model": self.recommended_model,
            "cot_mode": self.cot_mode,
            "reason": self.reason,
            "risk_factors": self.risk_factors,
        }


def classify_task_and_diff(prompt: str, diff_text: str = "") -> RouteDecision:
    """Evaluates task intent, diff content, and trust boundaries to return a RouteDecision."""
    combined_text = f"{prompt}\n{diff_text}".strip()
    risk_factors: List[str] = []

    # Check for Level 3 triggers
    matches_l3 = LEVEL_3_PATTERNS.findall(combined_text)
    if matches_l3:
        unique_matches = sorted(list(set(m.lower() for m in matches_l3)))
        risk_factors.append(f"Fronteira crítica/segurança detectada: {', '.join(unique_matches[:5])}")

    # Check diff size/complexity
    diff_lines = diff_text.count("\n")
    if diff_lines > 250:
        risk_factors.append(f"Diff extenso ({diff_lines} linhas)")
    elif diff_lines > 80:
        risk_factors.append(f"Diff moderado ({diff_lines} linhas)")

    # Decision logic
    if any("Fronteira crítica" in rf for rf in risk_factors) or diff_lines > 300:
        return RouteDecision(
            level=3,
            level_name="HIGH",
            recommended_model="smart",
            cot_mode="self_consistency_council",
            reason="Presença de fronteira de confiança crítica ou diff extenso. Requer Self-Consistency e Deliberação.",
            risk_factors=risk_factors,
        )

    # Check for Level 1 triggers
    is_doc_only = LEVEL_1_PATTERNS.search(prompt) is not None and not diff_text
    is_tiny_diff = diff_text and diff_lines < 25 and not matches_l3

    if is_doc_only or (is_tiny_diff and LEVEL_1_PATTERNS.search(prompt)):
        return RouteDecision(
            level=1,
            level_name="LOW",
            recommended_model="fast",
            cot_mode="none",
            reason="Tarefa de documentação, correção trivial ou baixa complexidade. Execução direta cota zero rápida.",
            risk_factors=risk_factors or ["Baixa superfície de impacto"],
        )

    # Default to Level 2 (Standard engineering workflow)
    return RouteDecision(
        level=2,
        level_name="MEDIUM",
        recommended_model="smart",
        cot_mode="struct_cot",
        reason="Tarefa de desenvolvimento padrão. Raciocínio estruturado via [FACT], [INFERENCE] e [ASSUMPTION].",
        risk_factors=risk_factors or ["Lógica de negócio / código funcional"],
    )


def execute_routing(prompt: str, decision: RouteDecision, diff_text: str = "") -> int:
    """Dispatches execution to the appropriate tool based on routing decision."""
    print(f"\n[Decision Router] Executando Nível {decision.level} ({decision.level_name}) -> Modelo: {decision.recommended_model}")

    if decision.level == 1:
        # Fast model, direct invocation
        cmd = [
            sys.executable,
            str(ROUTER_SCRIPT),
            "--model",
            "fast",
            "--compress",
            "stacked",
            "--prompt",
            prompt,
        ]
        return subprocess.run(cmd).returncode

    elif decision.level == 2:
        # Smart model with Struct-CoT system guidance
        system_cot = (
            "ESTRUTURA OBRIGATÓRIA DE RACIOCÍNIO:\n"
            "Antes de emitir a solução final, decomponha a análise explicitamente usando:\n"
            "[FACT]: Invariantes e dados comprovados no contexto.\n"
            "[INFERENCE]: Deduções lógicas derivadas dos fatos.\n"
            "[ASSUMPTION]: Suposições a serem validadas.\n"
            "[UNKNOWN]: Informações ausentes ou incertezas.\n"
            "Finalize com a resolução direta e cirúrgica (Ponytail minimalism)."
        )
        cmd = [
            sys.executable,
            str(ROUTER_SCRIPT),
            "--model",
            "smart",
            "--compress",
            "stacked",
            "--system",
            system_cot,
            "--prompt",
            f"{prompt}\n\nContexto Diff:\n{diff_text}" if diff_text else prompt,
        ]
        return subprocess.run(cmd).returncode

    else:  # Level 3
        # Self-consistency with 3 samples
        print("[Decision Router] Disparando Amostragem de Self-Consistency (N=3)...")
        cmd = [
            sys.executable,
            str(SC_SCRIPT),
            "-n",
            "3",
            "--model",
            "smart",
            "--voting-strategy",
            "majority",
            prompt,
        ]
        return subprocess.run(cmd).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="One-Step Decision & Reasoning Router (C:\\Agentes)")
    parser.add_argument("prompt", nargs="?", default="", help="Prompt ou descrição da tarefa")
    parser.add_argument("--diff-file", help="Arquivo contendo diff para análise de complexidade")
    parser.add_argument("--repo", default=".", help="Repositório git para extrair diff caso staged/unstaged")
    parser.add_argument("--staged", action="store_true", help="Usar diff preparado do git")
    parser.add_argument("--force-level", type=int, choices=[1, 2, 3], help="Sobrescrever nível de roteamento")
    parser.add_argument("--execute", action="store_true", help="Executar automaticamente o comando correspondente ao roteamento")
    parser.add_argument("--json", action="store_true", help="Exibir resultado em formato JSON")
    args = parser.parse_args()

    diff_content = ""
    if args.diff_file:
        df = Path(args.diff_file)
        if df.is_file():
            diff_content = df.read_text(encoding="utf-8", errors="replace")
    elif args.staged:
        try:
            cmd = ["git", "-C", args.repo, "diff", "--cached"]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            diff_content = proc.stdout
        except (subprocess.SubprocessError, OSError) as exc:
            print(f"Aviso git diff: {exc}", file=sys.stderr)

    if not args.prompt and not diff_content:
        parser.error("Forneça pelo menos um 'prompt' ou '--diff-file'.")

    decision = classify_task_and_diff(args.prompt, diff_content)

    if args.force_level:
        decision.level = args.force_level
        decision.level_name = {1: "LOW", 2: "MEDIUM", 3: "HIGH"}[args.force_level]
        if args.force_level == 1:
            decision.recommended_model = "fast"
            decision.cot_mode = "none"
        elif args.force_level == 2:
            decision.recommended_model = "smart"
            decision.cot_mode = "struct_cot"
        else:
            decision.recommended_model = "smart"
            decision.cot_mode = "self_consistency_council"
        decision.reason = f"Nível forçado manualmente para {args.force_level}."

    if args.json:
        print(json.dumps(decision.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(f"=== DECISION ROUTER: NÍVEL {decision.level} ({decision.level_name}) ===")
        print(f"Modelo Recomendado : {decision.recommended_model}")
        print(f"Modo CoT           : {decision.cot_mode}")
        print(f"Motivo             : {decision.reason}")
        if decision.risk_factors:
            print(f"Fatores de Risco   : {', '.join(decision.risk_factors)}")

    if args.execute:
        return execute_routing(args.prompt, decision, diff_content)

    return 0


if __name__ == "__main__":
    sys.exit(main())
