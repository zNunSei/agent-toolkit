"""SQLite WAL schema and event helpers for the zero-cost Time IA orchestrator."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from team_connectors import now_iso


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
