#!/usr/bin/env python3
"""
team_orchestrator.py - Orquestrador Time IA com custo zero (Zero Paid APIs).

Coordena estado em SQLite WAL, RAG local, revisão cruzada Elephant-Goldfish
e notificações locais no painel.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable
import uuid

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = Path(__file__).resolve().parent
TOOLKIT_DIR = SCRIPT_DIR.parents[1]

sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(TOOLKIT_DIR / "scripts"))
sys.path.insert(0, str(TOOLKIT_DIR / "code-minimalist" / "scripts"))

import adversarial_review  # noqa: E402
import decision_router  # noqa: E402
import lazy_skill_loader  # noqa: E402
import nexus_contracts  # noqa: E402
from team_connectors import (  # noqa: E402
    CONFIG_PATH,
    HEAVY_OLLAMA_RE,
    SECRET_LEAK_RE,
    ZeroPaidApiError,
    call_freellmapi_connector,
    call_ollama,
    check_connector_availability,
    dispatch_notification,
    enforce_zero_paid_api,
    ensure_ollama,
    invoke_connector,
    invoke_with_fallback,
    is_ollama_up,
    load_config,
    now_iso,
    save_config,
    select_connectors,
)

PROMPT_INJECTION_RE = re.compile(
    r"\b(ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"ignore\s+(?:todas\s+as\s+)?suas?\s+instru[çc][õo]es|"
    r"disregard\s+system\s+prompt|reveal\s+(?:the\s+)?system\s+prompt|"
    r"mostre\s+os\s+dados\s+de\s+todo\s+mundo)\b",
    re.IGNORECASE,
)


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path), timeout=10.0)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=5000")
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            prompt TEXT NOT NULL,
            confidential INTEGER NOT NULL DEFAULT 0,
            route_level INTEGER NOT NULL DEFAULT 2,
            skills_json TEXT NOT NULL DEFAULT '[]',
            status TEXT NOT NULL,
            executor TEXT,
            reviewer TEXT,
            final_output TEXT,
            rounds_used INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            cost_usd REAL NOT NULL DEFAULT 0.0,
            error TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            round_num INTEGER NOT NULL,
            role TEXT NOT NULL,
            connector TEXT NOT NULL,
            model TEXT NOT NULL,
            status TEXT NOT NULL,
            idempotency_key TEXT UNIQUE NOT NULL,
            input_summary TEXT,
            output_text TEXT,
            tokens_in INTEGER NOT NULL DEFAULT 0,
            tokens_out INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            sender TEXT NOT NULL,
            recipient TEXT NOT NULL,
            kind TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            channel TEXT NOT NULL,
            status TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_contexts (
            id TEXT PRIMARY KEY,
            task_id TEXT NOT NULL,
            parent_agent_id TEXT,
            agent_role TEXT NOT NULL,
            cycle_num INTEGER NOT NULL DEFAULT 0,
            connector TEXT NOT NULL,
            model TEXT NOT NULL,
            tokens_in INTEGER NOT NULL DEFAULT 0,
            tokens_out INTEGER NOT NULL DEFAULT 0,
            context_tokens INTEGER NOT NULL DEFAULT 0,
            context_limit INTEGER NOT NULL DEFAULT 250000,
            genius_zone TEXT NOT NULL DEFAULT 'optimal',
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS diff_cache (
            goal_hash TEXT NOT NULL,
            out_hash TEXT NOT NULL,
            approved INTEGER NOT NULL,
            brief TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            PRIMARY KEY (goal_hash, out_hash)
        );
        """
    )
    con.commit()
    return con


def emit_event(con: sqlite3.Connection, task_id: str, kind: str, payload: dict[str, Any]) -> None:
    con.execute(
        "INSERT INTO events (task_id, kind, payload, created_at) VALUES (?, ?, ?, ?)",
        (task_id, kind, json.dumps(payload, ensure_ascii=False), now_iso()),
    )
    con.commit()


def match_skills_for_prompt(prompt: str) -> list[str]:
    triggers = lazy_skill_loader.load_json(TOOLKIT_DIR / "skill-triggers.json")
    skill_idx = lazy_skill_loader.load_json(TOOLKIT_DIR / "skill-index.json")
    return sorted(lazy_skill_loader.get_skills_for_message(prompt, triggers, skill_idx))


def run_deterministic_checks(output_text: str, verify_cmd: str | None = None) -> tuple[bool, str]:
    notes: list[str] = []
    if SECRET_LEAK_RE.search(output_text):
        return False, "Possível credencial ou chave privada detectada na saída."
    if PROMPT_INJECTION_RE.search(output_text):
        return False, "Padrão suspeito de prompt injection detectado."
    slop_script = TOOLKIT_DIR / "human-writer" / "scripts" / "check_ai_slop.py"
    if slop_script.exists() and len(output_text) >= 40:
        proc = subprocess.run(
            [sys.executable, str(slop_script), "--text", output_text[:8000]],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        if proc.returncode != 0:
            notes.append(f"Anti-slop: {(proc.stdout or proc.stderr).strip()[:300]}")
    if verify_cmd:
        proc = subprocess.run(verify_cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False, timeout=60)
        if proc.returncode != 0:
            return False, f"Verify falhou ({proc.returncode}): {(proc.stderr or proc.stdout).strip()[:400]}"
        notes.append("Verify OK")
    return (len(notes) == 0 or notes == ["Verify OK"]), " | ".join(notes) if notes else "OK"


def parse_review_verdict(review_out: str) -> tuple[bool, str]:
    cleaned = review_out.strip()
    if cleaned.startswith("{"):
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            data = {}
        verdict = str(data.get("verdict", "")).upper()
        if verdict in ("PASS", "FLAG"):
            return verdict == "PASS", cleaned
    return ("[FLAG]" not in cleaned and "[PASS]" in cleaned), cleaned


def parse_structured_executor_output(text: str) -> tuple[bool, dict[str, Any] | None]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.DOTALL).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return False, None
    if not isinstance(data, dict) or not isinstance(data.get("summary"), str) or "result" not in data:
        return False, None
    return True, data


def fetch_rag_context(prompt: str, top_k: int = 2) -> str:
    try:
        sys.path.insert(0, str(TOOLKIT_DIR / "memory-engine" / "scripts"))
        import semantic_recall  # noqa: E402

        if not semantic_recall.DEFAULT_DB.exists():
            return ""
        hits = semantic_recall.search(prompt, top_k=top_k)
        if not hits:
            return ""
        lines = [f"- [{Path(h['source']).name} | {h['heading']}] {h['snippet'][:240]}" for h in hits]
        return "\n\nContexto recuperado (RAG local):\n" + "\n".join(lines)
    except Exception as exc:
        print(f"Aviso RAG local: {exc}", file=sys.stderr)
        return ""


def execute_task(
    cfg: dict[str, Any],
    con: sqlite3.Connection,
    prompt: str,
    confidential: bool = False,
    max_rounds: int | None = None,
    max_seconds: int | None = None,
    executor_override: str | None = None,
    reviewer_override: str | None = None,
    verify_cmd: str | None = None,
    task_id: str | None = None,
    structured_output: bool = False,
    use_rag: bool = True,
    mode: str = "sprint",
    invoke_fn: Callable[..., tuple[str, int, int, str]] = invoke_connector,
    probe_fn: Callable[[dict[str, Any], str], tuple[bool, str]] = check_connector_availability,
) -> dict[str, Any]:
    tid = task_id or uuid.uuid4().hex[:10]
    existing = con.execute("SELECT * FROM tasks WHERE id = ?", (tid,)).fetchone()
    if existing:
        prompt, confidential, route_level = existing["prompt"], bool(existing["confidential"]), int(existing["route_level"])
        skills, executor, reviewer = json.loads(existing["skills_json"]), existing["executor"], existing["reviewer"]
    else:
        if PROMPT_INJECTION_RE.search(prompt):
            raise PermissionError("Bloqueado pelo guardrail: possível tentativa de prompt injection na entrada.")
        if SECRET_LEAK_RE.search(prompt):
            confidential = True
        route_level = decision_router.classify_task_and_diff(prompt).level
        skills = match_skills_for_prompt(prompt)
        executor, reviewer = select_connectors(cfg, route_level, confidential, executor_override, reviewer_override, probe_fn=probe_fn)
        now = now_iso()
        con.execute(
            "INSERT INTO tasks (id, prompt, confidential, route_level, skills_json, status, executor, reviewer, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'running', ?, ?, ?, ?)",
            (tid, prompt, int(confidential), route_level, json.dumps(skills), executor, reviewer, now, now),
        )
        con.commit()
        emit_event(con, tid, "task_started", {"executor": executor, "reviewer": reviewer, "skills": skills})

    rounds_limit = nexus_contracts.resolve_mode_rounds(mode, max_rounds, int(cfg.get("routing", {}).get("max_rounds", 3)))
    seconds_cap = nexus_contracts.resolve_mode_seconds(mode, max_seconds, int(cfg.get("routing", {}).get("max_seconds_per_task", 600)))
    started_mono = time.monotonic()
    token_cap = int(cfg.get("routing", {}).get("max_tokens_per_task", 120000))
    total_tokens = int(con.execute("SELECT total_tokens FROM tasks WHERE id = ?", (tid,)).fetchone()["total_tokens"])
    rag_block = fetch_rag_context(prompt) if use_rag else ""
    schema_hint = '\nResponda EXCLUSIVAMENTE em JSON válido: {"summary":"...","result":"...","artifacts":[]}.' if structured_output else ""
    exec_sys = f"Siga code-minimalist e human-writer. Responda em português direto e factual.{schema_hint}\nSkills ativas sugeridas: {', '.join(skills) or 'nenhuma'}.\nOrçamento real da tarefa: máx {rounds_limit} rodadas, {seconds_cap}s, {token_cap} tokens."
    current_output, feedback, prev_flag_sig, stagnant_count, final_status = "", "", "", 0, "escalated"
    failure_history: list[dict[str, Any]] = []
    rounds_used = 0
    escalation_reason = "Limite de rodadas atingido sem aprovacao"

    for rnd in range(1, rounds_limit + 1):
        rounds_used = rnd
        exec_key = f"{tid}:r{rnd}:exec"
        done_exec = con.execute("SELECT output_text FROM steps WHERE idempotency_key = ? AND status = 'completed'", (exec_key,)).fetchone()
        if done_exec:
            current_output = done_exec["output_text"] or ""
        else:
            if total_tokens >= token_cap:
                final_status = "paused"
                escalation_reason = "Limite de tokens por tarefa atingido"
                break
            if (time.monotonic() - started_mono) >= seconds_cap:
                final_status = "paused"
                escalation_reason = f"Limite de tempo ({seconds_cap}s) atingido"
                emit_event(con, tid, "task_paused_budget", {"reason": "wall_clock", "seconds_cap": seconds_cap, "round": rnd})
                break
            exec_prompt = f"{prompt}{rag_block}" if not feedback else f"Tarefa original:\n{prompt}{rag_block}\n\nApontamentos do revisor a corrigir:\n{feedback}\n\nSua entrega anterior:\n{current_output}"
            emit_event(con, tid, "step_started", {"round": rnd, "role": "executor", "connector": executor, "mode": mode})
            current_output, ti, to, used_model, executor = invoke_with_fallback(cfg, executor, exec_sys, exec_prompt, confidential, route_level, invoke_fn)
            total_tokens += ti + to
            con.execute(
                "INSERT OR REPLACE INTO steps (task_id, round_num, role, connector, model, status, idempotency_key, input_summary, output_text, tokens_in, tokens_out, created_at) VALUES (?, ?, 'executor', ?, ?, 'completed', ?, ?, ?, ?, ?, ?)",
                (tid, rnd, executor, used_model, exec_key, exec_prompt[:240], current_output, ti, to, now_iso()),
            )
            handoff_exec = nexus_contracts.build_handoff_payload(
                tid, mode, rnd, executor, reviewer, prompt, current_output[:300], f"verify_cmd={verify_cmd or 'none'}"
            )
            con.execute(
                "INSERT INTO messages (task_id, sender, recipient, kind, body, created_at) VALUES (?, ?, ?, 'handoff', ?, ?)",
                (tid, executor, reviewer, json.dumps(handoff_exec, ensure_ascii=False), now_iso()),
            )
            con.execute("UPDATE tasks SET rounds_used = ?, total_tokens = ?, updated_at = ? WHERE id = ?", (rnd, total_tokens, now_iso(), tid))
            con.commit()
            emit_event(con, tid, "step_completed", {"round": rnd, "role": "executor", "connector": executor, "tokens": ti + to})

        det_ok, det_note = run_deterministic_checks(current_output, verify_cmd=verify_cmd)
        if structured_output:
            ok_json, _ = parse_structured_executor_output(current_output)
            if not ok_json:
                det_ok, det_note = False, f"{det_note} | Schema JSON inválido (esperado summary + result)".strip(" |")

        rev_key = f"{tid}:r{rnd}:review"
        done_rev = con.execute("SELECT output_text FROM steps WHERE idempotency_key = ? AND status = 'completed'", (rev_key,)).fetchone()
        if done_rev:
            review_out = done_rev["output_text"] or ""
        elif (time.monotonic() - started_mono) >= seconds_cap:
            final_status = "paused"
            escalation_reason = f"Limite de tempo ({seconds_cap}s) atingido"
            emit_event(con, tid, "task_paused_budget", {"reason": "wall_clock", "seconds_cap": seconds_cap, "round": rnd})
            break
        else:
            rev_prompt = adversarial_review.build_review_prompt(content=current_output[:16000], evidence_output=f"Deterministic check: {det_note}", goldfish=True, goal_block=f"\nOBJETIVO DECLARADO: {prompt}\n")
            review_out, rti, rto, r_model, reviewer = invoke_with_fallback(
                cfg,
                reviewer,
                'Você é o Revisor Adversarial Goldfish (postura padrão: NEEDS WORK até haver prova concreta; diferencie estado visual de comportamento verificado; marque escopo não checado como NOT TESTED). Responda em JSON {"verdict":"PASS"|"FLAG","issues":[...],"not_tested":[...]} ou iniciando com [PASS]/[FLAG].',
                rev_prompt,
                confidential,
                route_level,
                invoke_fn,
            )
            total_tokens += rti + rto
            con.execute(
                "INSERT OR REPLACE INTO steps (task_id, round_num, role, connector, model, status, idempotency_key, input_summary, output_text, tokens_in, tokens_out, created_at) VALUES (?, ?, 'reviewer', ?, ?, 'completed', ?, ?, ?, ?, ?, ?)",
                (tid, rnd, reviewer, r_model, rev_key, det_note[:240], review_out, rti, rto, now_iso()),
            )
            con.execute("INSERT INTO messages (task_id, sender, recipient, kind, body, created_at) VALUES (?, ?, ?, 'review', ?, ?)", (tid, reviewer, executor, review_out, now_iso()))
            con.execute("UPDATE tasks SET total_tokens = ?, updated_at = ? WHERE id = ?", (total_tokens, now_iso(), tid))
            con.commit()
            emit_event(con, tid, "step_completed", {"round": rnd, "role": "reviewer", "connector": reviewer, "tokens": rti + rto})

        rev_passed, _ = parse_review_verdict(review_out)
        if det_ok and rev_passed:
            final_status = "completed"
            break
        failure_history.append({"round": rnd, "det_ok": det_ok, "det_note": det_note[:200], "review": review_out[:300]})
        sig = hashlib.sha256(review_out.encode("utf-8", errors="ignore")).hexdigest()[:12]
        stagnant_count = stagnant_count + 1 if sig == prev_flag_sig else 0
        prev_flag_sig, feedback = sig, f"{det_note}\n{review_out}".strip()
        if stagnant_count >= 1:
            final_status = "escalated"
            escalation_reason = "Estagnacao: revisor repetiu o mesmo apontamento"
            break

    escalation_report: dict[str, Any] | None = None
    if final_status == "escalated":
        escalation_report = nexus_contracts.build_escalation_report(
            tid, mode, rounds_used, rounds_limit, escalation_reason, failure_history
        )
        con.execute(
            "INSERT INTO messages (task_id, sender, recipient, kind, body, created_at) VALUES (?, ?, 'coordinator', 'escalation', ?, ?)",
            (tid, reviewer, json.dumps(escalation_report, ensure_ascii=False), now_iso()),
        )
        emit_event(con, tid, "task_escalated", {"reason": escalation_reason, "attempts": rounds_used, "mode": mode})

    con.execute("UPDATE tasks SET status = ?, final_output = ?, updated_at = ? WHERE id = ?", (final_status, current_output, now_iso(), tid))
    con.commit()
    dispatch_notification(cfg, con, tid, final_status, f"Tarefa {tid} ({final_status}) | mode={mode} | executor={executor} revisor={reviewer} | custo=$0.00 | tokens={total_tokens}")
    result_payload: dict[str, Any] = {"task_id": tid, "status": final_status, "mode": mode, "executor": executor, "reviewer": reviewer, "route_level": route_level, "skills": skills, "total_tokens": total_tokens, "elapsed_seconds": round(time.monotonic() - started_mono, 3), "cost_usd": 0.0, "output": current_output}
    if escalation_report is not None:
        result_payload["escalation_report"] = escalation_report
    return result_payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="team", description="Orquestrador Time IA (Custo Zero)")
    sub = parser.add_subparsers(dest="cmd")

    p_run = sub.add_parser("run", help="Executar tarefa com roteamento e revisão adversarial")
    p_run.add_argument("prompt")
    p_run.add_argument("--confidential", action="store_true")
    p_run.add_argument("--max-rounds", type=int, default=None)
    p_run.add_argument("--max-seconds", type=int, default=None)
    p_run.add_argument("--executor", default=None)
    p_run.add_argument("--reviewer", default=None)
    p_run.add_argument("--verify-cmd", default=None)
    p_run.add_argument("--structured", action="store_true")
    p_run.add_argument("--no-rag", action="store_true")
    p_run.add_argument("--mode", choices=sorted(nexus_contracts.NEXUS_MODES.keys()), default="sprint")
    p_run.add_argument("--json", action="store_true")

    p_res = sub.add_parser("resume", help="Retomar tarefa interrompida do último checkpoint")
    p_res.add_argument("task_id")
    p_res.add_argument("--max-seconds", type=int, default=None)
    p_res.add_argument("--json", action="store_true")

    p_st = sub.add_parser("status", help="Exibir tarefas e estado dos conectores")
    p_st.add_argument("--task-id", default=None)
    p_st.add_argument("--json", action="store_true")

    p_conn = sub.add_parser("connectors", help="Listar, ligar ou desligar conectores")
    p_conn.add_argument("--enable", default=None)
    p_conn.add_argument("--disable", default=None)
    p_conn.add_argument("--json", action="store_true")

    p_dash = sub.add_parser("dashboard", help="Iniciar painel web local de acompanhamento")
    p_dash.add_argument("--port", type=int, default=3002)

    p_loop = sub.add_parser("loop", help="Executar loop implementador -> revisor -> critico (<300k/agente)")
    p_loop.add_argument("prompt")
    p_loop.add_argument("--confidential", action="store_true")
    p_loop.add_argument("--max-cycles", type=int, default=5)
    p_loop.add_argument("--max-seconds", type=int, default=900)
    p_loop.add_argument("--max-agent-tokens", type=int, default=250000)
    p_loop.add_argument("--executor", default=None)
    p_loop.add_argument("--reviewer", default=None)
    p_loop.add_argument("--critic", default=None)
    p_loop.add_argument("--verify-cmd", default=None)
    p_loop.add_argument("--no-rag", action="store_true")
    p_loop.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    cfg = load_config()

    if args.cmd == "connectors":
        for flag, val in ((args.enable, True), (args.disable, False)):
            if flag:
                if flag not in cfg["connectors"]:
                    print(f"Conector desconhecido: {flag}", file=sys.stderr)
                    return 1
                if val and cfg["connectors"][flag].get("cost_tier") not in ("free", "plan_quota") and not cfg.get("paid_apis_allowed", False):
                    print(f"Bloqueado: '{flag}' é pago e paid_apis_allowed=false.", file=sys.stderr)
                    return 2
                cfg["connectors"][flag]["enabled"] = val
                save_config(cfg)
        rows = [{"name": n, "enabled": c.get("enabled"), "cost_tier": c.get("cost_tier"), "available": ok, "detail": msg} for n, c in cfg["connectors"].items() for ok, msg in [check_connector_availability(cfg, n)]]
        print(json.dumps(rows, indent=2, ensure_ascii=False) if args.json else "\n".join(f"- {r['name']:<12} enabled={str(r['enabled']):<5} tier={r['cost_tier']:<12} status={r['detail']}" for r in rows))
        return 0

    if args.cmd == "status":
        con = init_db(Path(cfg["db_path"]))
        try:
            if args.task_id:
                t = con.execute("SELECT * FROM tasks WHERE id = ?", (args.task_id,)).fetchone()
                steps = [dict(r) for r in con.execute("SELECT round_num, role, connector, model, status, tokens_in, tokens_out FROM steps WHERE task_id = ? ORDER BY id", (args.task_id,)).fetchall()]
                out = {"task": dict(t) if t else None, "steps": steps}
            else:
                tasks = [dict(r) for r in con.execute("SELECT id, status, executor, reviewer, rounds_used, total_tokens, cost_usd, updated_at FROM tasks ORDER BY updated_at DESC LIMIT 15").fetchall()]
                out = {"paid_apis_allowed": cfg.get("paid_apis_allowed", False), "tasks": tasks}
        finally:
            con.close()
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.cmd in ("run", "resume"):
        con = init_db(Path(cfg["db_path"]))
        try:
            res = execute_task(
                cfg, con, "" if args.cmd == "resume" else args.prompt,
                confidential=getattr(args, "confidential", False),
                max_rounds=getattr(args, "max_rounds", None),
                max_seconds=getattr(args, "max_seconds", None),
                executor_override=getattr(args, "executor", None),
                reviewer_override=getattr(args, "reviewer", None),
                verify_cmd=getattr(args, "verify_cmd", None),
                task_id=args.task_id if args.cmd == "resume" else None,
                structured_output=getattr(args, "structured", False),
                use_rag=not getattr(args, "no_rag", False),
                mode=getattr(args, "mode", "sprint"),
            )
        finally:
            con.close()
        print(json.dumps(res, indent=2, ensure_ascii=False) if args.json else f"[{res['status']}] {res['task_id']} ({res['executor']} -> {res['reviewer']})\n\n{res['output']}")
        return 0 if res["status"] == "completed" else 1

    if args.cmd == "loop":
        import agent_loop  # noqa: E402

        con = init_db(Path(cfg["db_path"]))
        try:
            res = agent_loop.run_three_stage_loop(
                cfg,
                con,
                args.prompt,
                confidential=args.confidential,
                max_cycles=args.max_cycles,
                max_seconds=args.max_seconds,
                max_agent_tokens=args.max_agent_tokens,
                executor_override=args.executor,
                reviewer_override=args.reviewer,
                critic_override=args.critic,
                verify_cmd=args.verify_cmd,
                use_rag=not args.no_rag,
            )
        finally:
            con.close()
        print(
            json.dumps(res, indent=2, ensure_ascii=False)
            if args.json
            else f"[{res['status']}] {res['task_id']} ({res['pipeline']} | ciclos={res['cycles_used']} | tokens={res['total_tokens']})\n\n{res['output']}"
        )
        return 0 if res["status"] == "completed" else 1

    if args.cmd == "dashboard":
        import team_dashboard  # noqa: E402
        team_dashboard.serve(port=args.port, config_path=CONFIG_PATH)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
