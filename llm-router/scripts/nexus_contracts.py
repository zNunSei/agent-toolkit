#!/usr/bin/env python3
"""
Contratos operacionais NEXUS para o Orquestrador Time IA:
- Modos de escopo (micro, sprint, full)
- Handoffs estruturados entre executor e revisor
- Relatorio formal de escalonamento ao esgotar tentativas
"""

from __future__ import annotations

from typing import Any

NEXUS_MODES: dict[str, dict[str, Any]] = {
    "micro": {
        "max_rounds": 2,
        "max_chain": 3,
        "max_seconds": 180,
        "description": "Tarefa pontual ou correcao isolada (1 executor <-> 1 revisor).",
    },
    "sprint": {
        "max_rounds": 3,
        "max_chain": 5,
        "max_seconds": 600,
        "description": "Feature ou entregavel em ciclo Dev<->QA com portao de evidencia.",
    },
    "full": {
        "max_rounds": 4,
        "max_chain": 5,
        "max_seconds": 1200,
        "description": "Pipeline completo com checagem rigorosa de especificacao e integracao.",
    },
}

DEFAULT_ACCEPTANCE_CRITERIA = [
    "Atender ao objetivo declarado sem escopo especulativo (code-minimalist)",
    "Passar nas checagens deterministicas (segredo, anti-slop, verify-cmd)",
    "Apresentar evidencia reproduzivel; marcar escopo nao checado como NOT TESTED",
]


def resolve_mode_rounds(mode: str, max_rounds: int | None, cfg_default: int) -> int:
    if max_rounds is not None:
        return max(1, int(max_rounds))
    if mode in NEXUS_MODES:
        return int(NEXUS_MODES[mode]["max_rounds"])
    return max(1, int(cfg_default))


def resolve_mode_seconds(mode: str, max_seconds: int | None, cfg_default: int) -> int:
    if max_seconds is not None:
        return max(1, int(max_seconds))
    if mode in NEXUS_MODES and "max_seconds" in NEXUS_MODES[mode]:
        return int(NEXUS_MODES[mode]["max_seconds"])
    return max(1, int(cfg_default))


def build_handoff_payload(
    task_id: str,
    mode: str,
    round_num: int,
    from_role: str,
    to_role: str,
    goal: str,
    current_state: str,
    required_evidence: str,
    criteria: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "schema": "nexus-handoff/v1",
        "task_id": task_id,
        "mode": mode,
        "round": round_num,
        "from": from_role,
        "to": to_role,
        "goal": goal[:300],
        "current_state": current_state[:600],
        "acceptance_criteria": criteria or DEFAULT_ACCEPTANCE_CRITERIA,
        "required_evidence": required_evidence,
    }


def build_escalation_report(
    task_id: str,
    mode: str,
    attempts_used: int,
    max_rounds: int,
    reason: str,
    history: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema": "nexus-escalation/v1",
        "task_id": task_id,
        "mode": mode,
        "attempts_exhausted": f"{attempts_used}/{max_rounds}",
        "reason": reason,
        "failure_history": history[-max_rounds:],
        "recommended_resolutions": [
            "Decompor a tarefa em sub-tarefas menores e verificaveis",
            "Reatribuir para outro conector ou elevar nivel de roteamento",
            "Revisar restricoes/especificacao antes de nova rodada",
            "Aceitar estado atual registrando limitacoes e itens NOT TESTED",
        ],
    }
