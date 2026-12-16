#!/usr/bin/env python3
"""
agent_loop.py - Loop de 3 estagios (implementador -> revisor -> critico)
otimizado para Zona de Genialidade (< 300k tokens por agente, contexto limpo).

Cada ciclo instancia um novo implementador com janela limpa contendo apenas
o objetivo e o Rejection Brief comprimido do critico anterior.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable

SCRIPT_DIR = Path(__file__).resolve().parent
TOOLKIT_DIR = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(TOOLKIT_DIR / "code-minimalist" / "scripts"))

import adversarial_review  # noqa: E402
import call_freellmapi  # noqa: E402
import decision_router  # noqa: E402
from team_connectors import (  # noqa: E402
    SECRET_LEAK_RE,
    check_connector_availability,
    dispatch_notification,
    invoke_connector,
    invoke_with_fallback,
    now_iso,
    select_connectors,
)

DEFAULT_GENIUS_ZONE_TOKENS = 80_000
DEFAULT_MAX_AGENT_TOKENS = 250_000  # Estritamente < 300k por agente
HARD_CONTEXT_CEILING = 300_000


def classify_genius_zone(tokens: int, limit: int = DEFAULT_MAX_AGENT_TOKENS) -> str:
    if tokens >= HARD_CONTEXT_CEILING or tokens >= limit:
        return "exceeded"
    if tokens >= int(limit * 0.8):
        return "critical"
    if tokens > DEFAULT_GENIUS_ZONE_TOKENS:
        return "warning"
    return "optimal"


def compress_for_genius_zone(text: str, max_chars: int = 12000) -> str:
    """Comprime texto usando pipeline stacked (Headroom + RTK + Caveman) com limite seguro."""
    if not text:
        return ""
    try:
        compressed, _ = call_freellmapi.apply_compression(text, "stacked")
    except Exception:
        compressed = text
    if len(compressed) <= max_chars:
        return compressed
    head = compressed[: int(max_chars * 0.7)]
    tail = compressed[-int(max_chars * 0.25) :]
    return f"{head}\n...[trecho omitido para preservar zona de genialidade]...\n{tail}"


def parse_critic_verdict(critic_out: str) -> tuple[bool, dict[str, Any]]:
    """Extrai veredito estruturado do Critico (APPROVE/PASS vs REJECT/FLAG)."""
    cleaned = critic_out.strip()
    data: dict[str, Any] = {}
    if "{" in cleaned and "}" in cleaned:
        try:
            start, end = cleaned.find("{"), cleaned.rfind("}") + 1
            data = json.loads(cleaned[start:end])
        except json.JSONDecodeError:
            data = {}
    verdict = str(data.get("verdict", "")).upper()
    if verdict in ("APPROVE", "PASS"):
        return True, data
    if verdict in ("REJECT", "FAIL", "FLAG"):
        return False, data
    upper = cleaned.upper()
    approved = ("[PASS]" in upper or "[APPROVE]" in upper) and "[REJECT]" not in upper and "[FLAG]" not in upper
    return approved, {
        "verdict": "APPROVE" if approved else "REJECT",
        "root_cause": cleaned[:500],
        "required_fix": "" if approved else cleaned[:1000],
    }


def _check_python_blocks_syntax(text: str) -> tuple[bool, str]:
    """Valida sintaxe de blocos Python antes de gastar tokens com Revisor/Critico."""
    blocks = re.findall(r"```python\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    for idx, block in enumerate(blocks, 1):
        try:
            compile(block, f"<block-{idx}>", "exec")
        except SyntaxError as exc:
            return False, f"SyntaxError no bloco Python #{idx} (linha {exc.lineno}): {exc.msg}"
    return True, "OK"


def build_rejection_brief(critic_out: str, critic_data: dict[str, Any], det_note: str) -> str:
    """Gera brief cirurgico e compacto para o proximo implementador com contexto zerado."""
    parts = []
    if det_note and det_note != "OK":
        parts.append(f"Checagem deterministica: {det_note[:300]}")
    if critic_data.get("root_cause"):
        parts.append(f"Causa-raiz: {str(critic_data['root_cause'])[:400]}")
    if critic_data.get("required_fix"):
        parts.append(f"Correcao exigida: {str(critic_data['required_fix'])[:700]}")
    if not parts:
        parts.append(critic_out[:1000])
    return compress_for_genius_zone("\n".join(parts), max_chars=1800)


def _record_agent_context(
    con: sqlite3.Connection,
    agent_id: str,
    task_id: str,
    parent_agent_id: str | None,
    role: str,
    cycle_num: int,
    connector: str,
    model: str,
    tokens_in: int,
    tokens_out: int,
    agent_token_cap: int,
    status: str,
) -> None:
    total = tokens_in + tokens_out
    zone = classify_genius_zone(total, agent_token_cap)
    now = now_iso()
    con.execute(
        """
        INSERT OR REPLACE INTO agent_contexts
        (id, task_id, parent_agent_id, agent_role, cycle_num, connector, model,
         tokens_in, tokens_out, context_tokens, context_limit, genius_zone, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM agent_contexts WHERE id=?), ?), ?)
        """,
        (
            agent_id, task_id, parent_agent_id, role, cycle_num, connector, model,
            tokens_in, tokens_out, total, agent_token_cap, zone, status, agent_id, now, now,
        ),
    )


def run_three_stage_loop(
    cfg: dict[str, Any],
    con: sqlite3.Connection,
    prompt: str,
    *,
    confidential: bool = False,
    max_cycles: int = 5,
    max_seconds: int = 900,
    max_agent_tokens: int = DEFAULT_MAX_AGENT_TOKENS,
    executor_override: str | None = None,
    reviewer_override: str | None = None,
    critic_override: str | None = None,
    verify_cmd: str | None = None,
    use_rag: bool = True,
    invoke_fn: Callable[..., tuple[str, int, int, str]] = invoke_connector,
    probe_fn: Callable[[dict[str, Any], str], tuple[bool, str]] = check_connector_availability,
) -> dict[str, Any]:
    """Executa loop implementador -> revisor -> critico com contexto fresco por agente."""
    import team_orchestrator as orch

    if orch.PROMPT_INJECTION_RE.search(prompt):
        raise PermissionError("Bloqueado pelo guardrail: possivel tentativa de prompt injection na entrada.")
    if SECRET_LEAK_RE.search(prompt):
        confidential = True

    agent_cap = min(int(max_agent_tokens), HARD_CONTEXT_CEILING - 1)
    tid = uuid.uuid4().hex[:10]
    orch_agent_id = f"{tid}:orchestrator"
    route_level = decision_router.classify_task_and_diff(prompt).level
    skills = orch.match_skills_for_prompt(prompt)
    implementor, reviewer = select_connectors(
        cfg, route_level, confidential, executor_override, reviewer_override, probe_fn=probe_fn
    )
    if critic_override:
        critic = critic_override
    elif not confidential and probe_fn(cfg, "gemini_app")[0]:
        critic = "gemini_app"
    else:
        critic = reviewer
    now = now_iso()

    con.execute(
        "INSERT INTO tasks (id, prompt, confidential, route_level, skills_json, status, executor, reviewer, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, 'running', ?, ?, ?, ?)",
        (tid, prompt, int(confidential), route_level, json.dumps(skills), implementor, f"{reviewer}->{critic}", now, now),
    )
    _record_agent_context(con, orch_agent_id, tid, None, "orchestrator", 0, "antigravity", "orchestrator", 0, 0, agent_cap, "running")
    con.commit()
    orch.emit_event(con, tid, "loop_started", {"implementor": implementor, "reviewer": reviewer, "critic": critic, "max_agent_tokens": agent_cap})

    rag_block = compress_for_genius_zone(orch.fetch_rag_context(prompt), max_chars=900) if use_rag else ""
    compact_goal = compress_for_genius_zone(prompt, max_chars=4000)
    goal_hash = hashlib.sha256(re.sub(r"\s+", " ", prompt.strip()).encode("utf-8", errors="ignore")).hexdigest()[:16]
    started_mono = time.monotonic()

    current_output = ""
    rejection_brief = ""
    prev_sig = ""
    stagnant = 0
    total_tokens = 0
    cycles_used = 0
    final_status = "escalated"
    escalation_reason = "Limite de ciclos atingido sem aprovacao do critico"
    history: list[dict[str, Any]] = []
    diff_cache: dict[str, dict[str, Any]] = {}

    imp_sys = (
        "Voce e o Implementador (contexto limpo, Zona de Genialidade). "
        "Siga code-minimalist e human-writer. Entregue a menor solucao completa e verificavel em portugues direto."
    )
    rev_sys = (
        "Voce e o Revisor Tecnico Adversarial. Valide minimalismo, escopo, seguranca e evidencia. "
        'Responda em JSON {"verdict":"PASS"|"FLAG","issues":[...],"not_tested":[...]} ou iniciando com [PASS]/[FLAG].'
    )
    crit_sys = (
        "Voce e o Critico Independente (Goldfish). Avalie a entrega + revisao + evidencias deterministicas. "
        'Responda EXCLUSIVAMENTE em JSON: {"verdict":"APPROVE"|"REJECT","root_cause":"...","required_fix":"..."}.'
    )

    for cycle in range(1, max(1, max_cycles) + 1):
        cycles_used = cycle
        if (time.monotonic() - started_mono) >= max_seconds:
            final_status = "paused"
            escalation_reason = f"Limite de tempo ({max_seconds}s) atingido"
            break

        # 1. NOVO IMPLEMENTADOR (janela de contexto limpa)
        imp_id = f"{tid}:c{cycle}:implementador"
        if not rejection_brief:
            imp_prompt = f"Objetivo:\n{compact_goal}{rag_block}"
        else:
            prev_snippet = compress_for_genius_zone(current_output, max_chars=3000)
            imp_prompt = (
                f"Objetivo:\n{compact_goal}\n\n"
                f"Reprovacao do Critico (ciclo anterior) a corrigir:\n{rejection_brief}\n\n"
                f"Resumo da tentativa anterior:\n{prev_snippet}"
            )
        current_output, iti, ito, i_model, implementor = invoke_with_fallback(
            cfg, implementor, imp_sys, imp_prompt, confidential, route_level, invoke_fn
        )
        imp_tokens = iti + ito
        total_tokens += imp_tokens
        con.execute(
            "INSERT OR REPLACE INTO steps (task_id, round_num, role, connector, model, status, idempotency_key, input_summary, output_text, tokens_in, tokens_out, created_at) "
            "VALUES (?, ?, 'implementador', ?, ?, 'completed', ?, ?, ?, ?, ?, ?)",
            (tid, cycle, implementor, i_model, f"{tid}:c{cycle}:imp", imp_prompt[:240], current_output, iti, ito, now_iso()),
        )
        _record_agent_context(con, imp_id, tid, orch_agent_id, "implementador", cycle, implementor, i_model, iti, ito, agent_cap, "completed")
        if imp_tokens >= agent_cap:
            orch.emit_event(con, tid, "agent_budget_exceeded", {"agent": imp_id, "tokens": imp_tokens, "cap": agent_cap})

        det_ok, det_note = orch.run_deterministic_checks(current_output, verify_cmd=verify_cmd)
        if det_ok:
            syn_ok, syn_note = _check_python_blocks_syntax(current_output)
            if not syn_ok:
                det_ok, det_note = False, syn_note
        out_hash = hashlib.sha256(re.sub(r"\s+", " ", current_output.strip()).encode("utf-8", errors="ignore")).hexdigest()[:16]
        cached = diff_cache.get(out_hash)
        if cached is None:
            row = con.execute("SELECT approved, brief FROM diff_cache WHERE goal_hash = ? AND out_hash = ?", (goal_hash, out_hash)).fetchone()
            if row is not None:
                cached = {"approved": bool(row["approved"]), "brief": row["brief"]}
        if cached is not None:
            orch.emit_event(con, tid, "loop_diff_cache_hit", {"cycle": cycle, "hash": out_hash, "approved": cached["approved"]})
            if cached["approved"] and det_ok:
                final_status = "completed"
                break
            final_status = "escalated"
            escalation_reason = "Estagnacao: implementador repetiu exatamente a mesma saida (diff cache hit)"
            break

        if not det_ok:
            rejection_brief = build_rejection_brief("", {"root_cause": det_note, "required_fix": "Corrigir falha deterministica/testes antes da revisao"}, det_note)
            diff_cache[out_hash] = {"approved": False, "brief": rejection_brief}
            con.execute(
                "INSERT OR REPLACE INTO diff_cache (goal_hash, out_hash, approved, brief, created_at) VALUES (?, ?, 0, ?, ?)",
                (goal_hash, out_hash, rejection_brief, now_iso()),
            )
            con.commit()
            history.append({"cycle": cycle, "det_ok": False, "critic": "fast_reject_deterministic"})
            continue

        # 2. REVISOR (contexto limpo)
        rev_id = f"{tid}:c{cycle}:revisor"
        rev_input = compress_for_genius_zone(current_output, max_chars=8000)
        rev_prompt = adversarial_review.build_review_prompt(
            content=rev_input, evidence_output=f"Deterministic check: {det_note}", goldfish=True, goal_block=f"\nOBJETIVO: {compact_goal[:800]}\n"
        )
        review_out, rti, rto, r_model, reviewer = invoke_with_fallback(
            cfg, reviewer, rev_sys, rev_prompt, confidential, route_level, invoke_fn
        )
        total_tokens += rti + rto
        con.execute(
            "INSERT OR REPLACE INTO steps (task_id, round_num, role, connector, model, status, idempotency_key, input_summary, output_text, tokens_in, tokens_out, created_at) "
            "VALUES (?, ?, 'revisor', ?, ?, 'completed', ?, ?, ?, ?, ?, ?)",
            (tid, cycle, reviewer, r_model, f"{tid}:c{cycle}:rev", det_note[:240], review_out, rti, rto, now_iso()),
        )
        _record_agent_context(con, rev_id, tid, imp_id, "revisor", cycle, reviewer, r_model, rti, rto, agent_cap, "completed")

        # 3. CRITICO (contexto limpo e enxuto <= 6k chars, decisor final do ciclo)
        crit_id = f"{tid}:c{cycle}:critico"
        crit_prompt = (
            f"Objetivo:\n{compact_goal[:1200]}\n\n"
            f"Entrega do Implementador:\n{compress_for_genius_zone(current_output, max_chars=3600)}\n\n"
            f"Checagem deterministica: {det_note}\n"
            f"Parecer do Revisor:\n{compress_for_genius_zone(review_out, max_chars=1500)}"
        )
        critic_out, cti, cto, c_model, critic = invoke_with_fallback(
            cfg, critic, crit_sys, crit_prompt, confidential, route_level, invoke_fn
        )
        total_tokens += cti + cto
        con.execute(
            "INSERT OR REPLACE INTO steps (task_id, round_num, role, connector, model, status, idempotency_key, input_summary, output_text, tokens_in, tokens_out, created_at) "
            "VALUES (?, ?, 'critico', ?, ?, 'completed', ?, ?, ?, ?, ?, ?)",
            (tid, cycle, critic, c_model, f"{tid}:c{cycle}:crit", det_note[:240], critic_out, cti, cto, now_iso()),
        )
        _record_agent_context(con, crit_id, tid, rev_id, "critico", cycle, critic, c_model, cti, cto, agent_cap, "completed")

        approved, critic_data = parse_critic_verdict(critic_out)
        con.execute("UPDATE tasks SET rounds_used = ?, total_tokens = ?, updated_at = ? WHERE id = ?", (cycle, total_tokens, now_iso(), tid))
        con.commit()

        if det_ok and approved:
            diff_cache[out_hash] = {"approved": True, "brief": ""}
            con.execute(
                "INSERT OR REPLACE INTO diff_cache (goal_hash, out_hash, approved, brief, created_at) VALUES (?, ?, 1, '', ?)",
                (goal_hash, out_hash, now_iso()),
            )
            final_status = "completed"
            break

        rejection_brief = build_rejection_brief(critic_out, critic_data, det_note)
        diff_cache[out_hash] = {"approved": False, "brief": rejection_brief}
        con.execute(
            "INSERT OR REPLACE INTO diff_cache (goal_hash, out_hash, approved, brief, created_at) VALUES (?, ?, 0, ?, ?)",
            (goal_hash, out_hash, rejection_brief, now_iso()),
        )
        history.append({"cycle": cycle, "det_ok": det_ok, "critic": critic_out[:300]})
        sig = hashlib.sha256(rejection_brief.encode("utf-8", errors="ignore")).hexdigest()[:12]
        stagnant = stagnant + 1 if sig == prev_sig else 0
        prev_sig = sig
        if stagnant >= 1:
            final_status = "escalated"
            escalation_reason = "Estagnacao: critico repetiu a mesma reprovacao"
            break

    _record_agent_context(con, orch_agent_id, tid, None, "orchestrator", cycles_used, "antigravity", "orchestrator", 0, total_tokens, agent_cap, final_status)
    con.execute("UPDATE tasks SET status = ?, final_output = ?, updated_at = ? WHERE id = ?", (final_status, current_output, now_iso(), tid))
    con.commit()
    orch.emit_event(con, tid, "loop_finished", {"status": final_status, "cycles": cycles_used, "total_tokens": total_tokens})
    dispatch_notification(cfg, con, tid, final_status, f"Loop {tid} ({final_status}) | ciclos={cycles_used} | tokens={total_tokens}")

    return {
        "task_id": tid,
        "status": final_status,
        "pipeline": "implementador->revisor->critico",
        "cycles_used": cycles_used,
        "implementor": implementor,
        "reviewer": reviewer,
        "critic": critic,
        "total_tokens": total_tokens,
        "max_agent_tokens": agent_cap,
        "elapsed_seconds": round(time.monotonic() - started_mono, 3),
        "cost_usd": 0.0,
        "output": current_output,
        "escalation_reason": None if final_status == "completed" else escalation_reason,
        "history": history,
    }
