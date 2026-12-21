#!/usr/bin/env python3
"""Rastreador recursivo de janela de contexto para Orquestrador, Workflows e Subagentes."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

BRAIN_DIR = Path(os.environ.get("ANTIGRAVITY_BRAIN_DIR", str(Path.home() / ".gemini" / "antigravity" / "brain")))
SUMMARIES_DB = Path(os.environ.get("ANTIGRAVITY_SUMMARIES_DB", str(Path.home() / ".gemini" / "antigravity" / "conversation_summaries.db")))
TEAM_DB = Path(os.environ.get("TIME_IA_DB_PATH", r"C:\Agentes\monitoring\orchestrator\team_state.db"))
HARD_CEILING = 300_000
COMPACT_THRESHOLD = 150_000
COMPACT_WARN_THRESHOLD = 120_000
GENIUS_ZONE = 80_000

CONV_ID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)


def classify_zone(tokens: int, limit: int = 250_000) -> str:
    if tokens >= HARD_CEILING or tokens >= limit:
        return "exceeded"
    if tokens >= int(limit * 0.8):
        return "critical"
    if tokens > GENIUS_ZONE:
        return "warning"
    return "optimal"


def _extract_title(entry: dict[str, Any]) -> str:
    if entry.get("source") == "USER_EXPLICIT" and entry.get("type") == "USER_INPUT":
        raw = str(entry.get("content", ""))
        raw = re.sub(r"</?USER_REQUEST>", " ", raw)
        raw = re.sub(r"\s+", " ", raw).strip()
        if raw:
            return raw[:52] + ("..." if len(raw) > 52 else "")
    return ""


def _parse_transcript(transcript_path: Path) -> dict[str, Any]:
    total_chars = 0
    steps = 0
    title = ""
    subagent_refs: list[dict[str, str]] = []
    workflows: list[str] = []
    seen_children: set[str] = set()

    try:
        with transcript_path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.strip():
                    continue
                steps += 1
                total_chars += len(line)
                if not title:
                    try:
                        title = _extract_title(json.loads(line))
                    except json.JSONDecodeError:
                        title = ""
                if "invoke_subagent" in line or "conversationId" in line:
                    for cid in CONV_ID_RE.findall(line):
                        if cid not in seen_children and cid != transcript_path.parents[2].name:
                            seen_children.add(cid)
                            subagent_refs.append({"id": cid, "kind": "subagent"})
                if "run_workflow" in line and '"TOOL_CALL"' in line:
                    workflows.append(f"workflow@step-{steps}")
    except OSError:
        return {"title": title, "steps": steps, "tokens": max(1, total_chars // 4) if total_chars else 0, "subagent_refs": subagent_refs, "workflows": workflows[:10]}

    tokens_est = max(1, total_chars // 4) if total_chars else 0
    return {
        "title": title,
        "steps": steps,
        "tokens": tokens_est,
        "subagent_refs": subagent_refs,
        "workflows": workflows[:10],
    }


def _load_chat_titles(summaries_db: Path = SUMMARIES_DB) -> dict[str, str]:
    if not summaries_db.exists():
        return {}
    try:
        con = sqlite3.connect(f"file:{summaries_db}?mode=ro", uri=True, timeout=1.5)
        try:
            rows = con.execute("SELECT conversation_id, title FROM conversation_summaries WHERE title != ''").fetchall()
            return {str(r[0]): str(r[1]) for r in rows}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def _build_antigravity_node(
    conv_id: str,
    depth: int,
    visited: set[str],
    brain_dir: Path,
    is_active: bool = False,
    titles: dict[str, str] | None = None,
) -> dict[str, Any] | None:
    if conv_id in visited or depth > 6:
        return None
    visited.add(conv_id)
    tpath = brain_dir / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    if not tpath.exists():
        return None

    info = _parse_transcript(tpath)
    children: list[dict[str, Any]] = []
    for wf in info["workflows"]:
        children.append({
            "id": f"{conv_id}:{wf}",
            "role": "workflow",
            "label": wf,
            "tokens": 0,
            "limit": 250_000,
            "zone": "optimal",
            "source": "antigravity",
            "status": "recorded",
            "children": [],
        })
    for ref in info["subagent_refs"]:
        child = _build_antigravity_node(ref["id"], depth + 1, visited, brain_dir, False, titles)
        if child:
            child["role"] = "subagent"
            children.append(child)
        else:
            children.append({
                "id": ref["id"],
                "role": "subagent",
                "label": f"subagent:{ref['id'][:8]}",
                "tokens": 0,
                "limit": 250_000,
                "zone": "optimal",
                "source": "antigravity",
                "status": "external",
                "children": [],
            })

    active_tag = "[ATIVO] " if is_active and depth == 0 else ""
    chat_title = (titles or {}).get(conv_id) or info.get("title") or ""
    title_part = f'"{chat_title}" ' if chat_title else ""
    role_name = "Orquestrador" if depth == 0 else "Subagente"
    return {
        "id": conv_id,
        "role": "orchestrator" if depth == 0 else "subagent",
        "label": f"{active_tag}{role_name} {title_part}({conv_id[:8]})",
        "tokens": info["tokens"],
        "limit": 250_000,
        "zone": classify_zone(info["tokens"], 250_000),
        "source": "antigravity",
        "status": f"{info['steps']} steps",
        "children": children,
    }


def _collect_antigravity_trees(brain_dir: Path = BRAIN_DIR, max_roots: int = 5) -> list[dict[str, Any]]:
    if not brain_dir.exists():
        return []
    dirs = sorted(
        [d for d in brain_dir.iterdir() if d.is_dir() and (d / ".system_generated" / "logs" / "transcript.jsonl").exists()],
        key=lambda d: (d / ".system_generated" / "logs" / "transcript.jsonl").stat().st_mtime,
        reverse=True,
    )
    titles = _load_chat_titles()
    trees: list[dict[str, Any]] = []
    for idx, d in enumerate(dirs[:max_roots]):
        node = _build_antigravity_node(d.name, 0, set(), brain_dir, is_active=(idx == 0), titles=titles)
        if node:
            trees.append(node)
    child_ids: set[str] = set()

    def _collect_children(n: dict[str, Any]) -> None:
        for c in n.get("children", []):
            child_ids.add(c["id"])
            _collect_children(c)

    for t in trees:
        _collect_children(t)
    return [t for t in trees if t["id"] not in child_ids]


def _collect_orchestrator_trees(db_path: Path = TEAM_DB, limit_tasks: int = 8) -> list[dict[str, Any]]:
    if not db_path.exists():
        return []
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            con.row_factory = sqlite3.Row
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "agent_contexts" not in tables:
                return []
            task_ids = [r[0] for r in con.execute("SELECT id FROM tasks ORDER BY updated_at DESC LIMIT ?", (limit_tasks,)).fetchall()]
            if not task_ids:
                return []
            placeholders = ",".join("?" for _ in task_ids)
            rows = [
                dict(r)
                for r in con.execute(
                    f"SELECT * FROM agent_contexts WHERE task_id IN ({placeholders}) ORDER BY cycle_num, created_at",
                    task_ids,
                ).fetchall()
            ]
        finally:
            con.close()
    except sqlite3.Error:
        return []

    nodes: dict[str, dict[str, Any]] = {}
    for r in rows:
        nodes[r["id"]] = {
            "id": r["id"],
            "role": r["agent_role"],
            "label": f"{r['agent_role']} (c{r['cycle_num']} | {r['model']})" if r["cycle_num"] else f"Orquestrador {r['task_id']}",
            "tokens": int(r["context_tokens"] or 0),
            "limit": int(r["context_limit"] or 250_000),
            "zone": r["genius_zone"] or classify_zone(int(r["context_tokens"] or 0)),
            "source": "time-ia",
            "status": r["status"],
            "children": [],
            "_parent": r["parent_agent_id"],
        }

    roots: list[dict[str, Any]] = []
    for n in nodes.values():
        pid = n.pop("_parent", None)
        if pid and pid in nodes:
            nodes[pid]["children"].append(n)
        else:
            roots.append(n)
    return roots


def _summarize_trees(trees: list[dict[str, Any]]) -> dict[str, Any]:
    total_agents = 0
    in_genius_zone = 0
    over_300k = 0
    needs_compact = 0
    max_tokens = 0

    def walk(node: dict[str, Any]) -> None:
        nonlocal total_agents, in_genius_zone, over_300k, needs_compact, max_tokens
        total_agents += 1
        t = int(node.get("tokens", 0))
        node["compact_state"] = "compact" if t >= COMPACT_THRESHOLD else ("near_150k" if t >= COMPACT_WARN_THRESHOLD else "ok")
        if t >= COMPACT_THRESHOLD:
            needs_compact += 1
        if t > max_tokens:
            max_tokens = t
        if t < HARD_CEILING:
            in_genius_zone += 1
        else:
            over_300k += 1
        for c in node.get("children", []):
            walk(c)

    for root in trees:
        walk(root)

    return {
        "total_agents": total_agents,
        "in_genius_zone": in_genius_zone,
        "needs_compact": needs_compact,
        "over_300k": over_300k,
        "max_tokens": max_tokens,
    }


def build_context_snapshot(brain_dir: Path = BRAIN_DIR, db_path: Path = TEAM_DB) -> dict[str, Any]:
    orch_trees = _collect_orchestrator_trees(db_path)
    agy_trees = _collect_antigravity_trees(brain_dir)
    all_trees = orch_trees + agy_trees
    return {
        "summary": _summarize_trees(all_trees),
        "orchestrator_trees": orch_trees,
        "antigravity_trees": agy_trees,
    }
