#!/usr/bin/env python3
"""Conectores gratuitos e guarda de custo zero para o orquestrador Time IA."""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCRIPT_DIR = Path(__file__).resolve().parent
TOOLKIT_DIR = SCRIPT_DIR.parents[1]
CONFIG_PATH = SCRIPT_DIR.parent / "team_config.json"

sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(TOOLKIT_DIR / "scripts"))

import call_freellmapi  # noqa: E402
import ensure_freellmapi  # noqa: E402
import token_logger  # noqa: E402

SECRET_LEAK_RE = re.compile(
    r"\b(sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,}|"
    r"Bearer\s+[A-Za-z0-9._-]{16,}|BEGIN\s+(?:RSA|OPENSSH|AGE)\s+PRIVATE\s+KEY)\b",
    re.IGNORECASE,
)
HEAVY_OLLAMA_RE = re.compile(r":(1[34]|[2-9]\d|7\d|1\d\d)b\b", re.IGNORECASE)


class ZeroPaidApiError(RuntimeError):
    """Raised when a paid API connector or paid billing key is requested."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_config(config_path: Path = CONFIG_PATH) -> dict[str, Any]:
    return json.loads(config_path.read_text(encoding="utf-8"))


def save_config(cfg: dict[str, Any], config_path: Path = CONFIG_PATH) -> None:
    config_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def enforce_zero_paid_api(cfg: dict[str, Any], connector_name: str) -> dict[str, Any]:
    if connector_name not in cfg.get("connectors", {}):
        raise ValueError(f"Conector desconhecido: {connector_name}")
    conn = cfg["connectors"][connector_name]
    if not conn.get("enabled", False):
        raise RuntimeError(f"Conector '{connector_name}' está desativado.")
    cost_tier = str(conn.get("cost_tier", "paid_blocked"))
    if not cfg.get("paid_apis_allowed", False) and cost_tier not in ("free", "plan_quota"):
        raise ZeroPaidApiError(
            f"Conector '{connector_name}' ({cost_tier}) bloqueado: política zero APIs pagas ativa."
        )
    return conn


def is_ollama_up(base_url: str = "http://127.0.0.1:11434/v1") -> bool:
    tags_url = base_url.rstrip("/").removesuffix("/v1") + "/api/tags"
    try:
        with urllib.request.urlopen(tags_url, timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


def ensure_ollama(base_url: str = "http://127.0.0.1:11434/v1") -> bool:
    if is_ollama_up(base_url):
        return True
    ollama_exe = shutil.which("ollama")
    if not ollama_exe:
        cand = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if cand.exists():
            ollama_exe = str(cand)
    if not ollama_exe:
        return False
    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    )
    try:
        subprocess.Popen([ollama_exe, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
    except OSError:
        return False
    for _ in range(20):
        time.sleep(0.5)
        if is_ollama_up(base_url):
            return True
    return is_ollama_up(base_url)


def check_connector_availability(cfg: dict[str, Any], name: str, auto_start: bool = False) -> tuple[bool, str]:
    conn = cfg.get("connectors", {}).get(name, {})
    if not conn.get("enabled", False):
        return False, "disabled"
    if not cfg.get("paid_apis_allowed", False) and conn.get("cost_tier") not in ("free", "plan_quota"):
        return False, "paid_blocked"
    if name == "freellmapi":
        if ensure_freellmapi.is_port_open(3001) or (auto_start and ensure_freellmapi.start_server()):
            return True, "online"
        return False, "stopped (porta 3001)"
    if name == "ollama":
        base_url = conn.get("base_url", "http://127.0.0.1:11434/v1")
        if is_ollama_up(base_url) or (auto_start and ensure_ollama(base_url)):
            return True, f"online ({conn.get('model')})"
        return False, "stopped (porta 11434)"
    if name == "antigravity":
        return True, "session_quota"
    if name == "gemini_app":
        if call_freellmapi.is_port_open("127.0.0.1", 18989) or (auto_start and call_freellmapi.ensure_gemini_app2api(18989)):
            return True, f"online ({conn.get('model', 'gemini-pro')})"
        return False, "stopped (porta 18989)"
    return False, "unsupported"


def _sanitized_env(cfg: dict[str, Any]) -> dict[str, str]:
    env = os.environ.copy()
    for key in cfg.get("blocked_env_keys", []):
        env.pop(key, None)
    return env


def call_ollama(
    cfg: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    model_override: str | None = None,
    stream: bool = False,
    on_chunk: Callable[[str], None] | None = None,
) -> tuple[str, int, int]:
    conn = enforce_zero_paid_api(cfg, "ollama")
    model = model_override or conn.get("model", "qwen2.5-coder:7b")
    if not conn.get("allow_ram_spill", False) and HEAVY_OLLAMA_RE.search(model):
        raise ValueError(f"Modelo Ollama '{model}' excede 8 GB VRAM da RTX 5050 e allow_ram_spill=false.")
    msgs = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt[: conn.get("max_context_chars", 16000)]},
    ]
    if stream:
        api_url = conn["base_url"].rstrip("/").removesuffix("/v1") + "/api/chat"
        payload = {"model": model, "messages": msgs, "stream": True, "options": {"temperature": 0.2}}
        req = urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
        chunks: list[str] = []
        ti = to = 0
        with urllib.request.urlopen(req, timeout=int(conn.get("timeout_sec", 120))) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                obj = json.loads(line)
                part = obj.get("message", {}).get("content", "")
                if part:
                    chunks.append(part)
                    if on_chunk:
                        on_chunk(part)
                if obj.get("done"):
                    ti = int(obj.get("prompt_eval_count", 0))
                    to = int(obj.get("eval_count", 0))
        return "".join(chunks).strip(), ti, to

    url = conn["base_url"].rstrip("/") + "/chat/completions"
    req = urllib.request.Request(
        url,
        data=json.dumps({"model": model, "messages": msgs, "temperature": 0.2}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=int(conn.get("timeout_sec", 120))) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    usage = data.get("usage", {})
    return str(data["choices"][0]["message"]["content"]).strip(), int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))


def call_freellmapi_connector(
    cfg: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    confidential: bool = False,
    model_tier: str = "smart",
) -> tuple[str, int, int, str]:
    conn = enforce_zero_paid_api(cfg, "freellmapi")
    if confidential and conn.get("privacy_tier") == "public_only":
        raise PermissionError("Bloqueado: tarefa confidencial não pode sair para provedores gratuitos do FreeLLMAPI.")
    if not ensure_freellmapi.is_port_open(3001) and not ensure_freellmapi.start_server():
        raise RuntimeError("FreeLLMAPI (porta 3001) indisponível.")
    compressed, _, _ = call_freellmapi.apply_compression(user_prompt[: conn.get("max_context_chars", 24000)], mode="stacked", role="user")
    cmd = [
        sys.executable,
        str(SCRIPT_DIR / "call_freellmapi.py"),
        "--model", model_tier, "--compress", "off", "--system", system_prompt, "--prompt", compressed, "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=_sanitized_env(cfg), timeout=int(conn.get("timeout_sec", 90)), check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"FreeLLMAPI falhou (code {proc.returncode})")
    res = json.loads(proc.stdout)
    usage = res.get("usage") or {}
    ti = int(usage.get("prompt_tokens", res.get("prompt_tokens", 0)) or 0)
    to = int(usage.get("completion_tokens", res.get("completion_tokens", 0)) or 0)
    return str(res.get("content", "")).strip(), ti, to, str(res.get("model", model_tier))


def rank_connectors_by_outcome(
    candidates: list[str],
    db_path: Path | None,
    min_samples: int = 3,
    lookback: int = 30,
) -> list[str]:
    """Reorder connectors by recent task completion rate, keeping default order on ties or low sample size."""
    if not db_path or not db_path.exists():
        return list(candidates)
    rates: dict[str, float] = {}
    try:
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
        try:
            rows = con.execute(
                "SELECT executor, SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END), COUNT(*) "
                "FROM (SELECT executor, status FROM tasks WHERE executor IS NOT NULL ORDER BY updated_at DESC LIMIT ?) "
                "GROUP BY executor",
                (lookback,),
            ).fetchall()
            for name, ok_cnt, total in rows:
                if total >= min_samples:
                    rates[str(name)] = float(ok_cnt) / float(total)
        finally:
            con.close()
    except sqlite3.Error:
        return list(candidates)
    if not rates:
        return list(candidates)
    indexed = list(enumerate(candidates))
    indexed.sort(key=lambda pair: (-rates.get(pair[1], 1.0), pair[0]))
    return [name for _, name in indexed]


def select_connectors(
    cfg: dict[str, Any],
    route_level: int,
    confidential: bool,
    executor_override: str | None = None,
    reviewer_override: str | None = None,
    probe_fn: Callable[..., tuple[bool, str]] | None = None,
    auto_start: bool = True,
    db_path: Path | None = None,
) -> tuple[str, str]:
    avail: dict[str, bool] = {}
    for name in ("freellmapi", "ollama", "antigravity"):
        try:
            enforce_zero_paid_api(cfg, name)
            if confidential and name == "freellmapi":
                avail[name] = False
                continue
            avail[name] = (probe_fn(cfg, name) if probe_fn is not None else check_connector_availability(cfg, name, auto_start=auto_start))[0]
        except Exception:
            avail[name] = False

    resolved_db = db_path or (Path(cfg["db_path"]) if cfg.get("db_path") else None)
    ranked = rank_connectors_by_outcome(["freellmapi", "ollama", "antigravity"], resolved_db)

    if executor_override:
        enforce_zero_paid_api(cfg, executor_override)
        executor = executor_override
    else:
        eligible = [c for c in ranked if avail.get(c) and not (confidential and c == "freellmapi")]
        if not eligible:
            raise RuntimeError("Nenhum conector gratuito disponível.")
        executor = eligible[0]

    if confidential and executor == "freellmapi":
        raise PermissionError("Política de sigilo impede selecionar FreeLLMAPI como executor.")

    if reviewer_override:
        enforce_zero_paid_api(cfg, reviewer_override)
        if confidential and reviewer_override == "freellmapi":
            raise PermissionError("Política de sigilo impede selecionar FreeLLMAPI como revisor.")
        return executor, reviewer_override

    candidates = [c for c in ranked if not (confidential and c == "freellmapi")]
    for c in candidates:
        if c != executor and avail.get(c):
            return executor, c
    return executor, executor


def call_gemini_app(
    cfg: dict[str, Any],
    system_prompt: str,
    user_prompt: str,
    model_override: str | None = None,
) -> tuple[str, int, int, str]:
    conn = enforce_zero_paid_api(cfg, "gemini_app")
    if not call_freellmapi.is_port_open("127.0.0.1", 18989) and not call_freellmapi.ensure_gemini_app2api(18989):
        raise RuntimeError("gemini-app2api (porta 18989) indisponível.")
    model = model_override or str(conn.get("model", "gemini-pro"))
    base_url = str(conn.get("base_url", "http://127.0.0.1:18989/v1")).rstrip("/")
    compressed, _, _ = call_freellmapi.apply_compression(user_prompt[: int(conn.get("max_context_chars", 32000))], mode="stacked", role="user")
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps({"model": model, "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": compressed}], "temperature": 0.2}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=int(conn.get("timeout_sec", 120))) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    usage = data.get("usage", {})
    return str(data["choices"][0]["message"]["content"]).strip(), int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)), model


def invoke_connector(
    cfg: dict[str, Any], connector: str, system_prompt: str, user_prompt: str, confidential: bool, route_level: int
) -> tuple[str, int, int, str]:
    if connector == "ollama":
        if not ensure_ollama(cfg["connectors"]["ollama"].get("base_url", "http://127.0.0.1:11434/v1")):
            raise RuntimeError("Ollama não pôde ser iniciado automaticamente na porta 11434.")
        text, ti, to = call_ollama(cfg, system_prompt, user_prompt)
        try:
            token_logger.log_usage("team-orchestrator:ollama", cfg["connectors"]["ollama"]["model"], ti, to, cost=0.0)
        except Exception as exc:
            print(f"Aviso telemetry ollama: {exc}", file=sys.stderr)
        return text, ti, to, cfg["connectors"]["ollama"]["model"]
    if connector == "freellmapi":
        tier = "fast" if route_level == 1 else "smart"
        text, ti, to, used = call_freellmapi_connector(cfg, system_prompt, user_prompt, confidential=confidential, model_tier=tier)
        try:
            token_logger.log_usage("team-orchestrator:freellmapi", used, ti, to, cost=0.0)
        except Exception as exc:
            print(f"Aviso telemetry freellmapi: {exc}", file=sys.stderr)
        return text, ti, to, used
    if connector == "gemini_app":
        text, ti, to, used = call_gemini_app(cfg, system_prompt, user_prompt)
        try:
            token_logger.log_usage("team-orchestrator:gemini_app", used, ti, to, cost=0.0)
        except Exception as exc:
            print(f"Aviso telemetry gemini_app: {exc}", file=sys.stderr)
        return text, ti, to, used
    if connector == "antigravity":
        return "[ANTIGRAVITY_SESSION_HANDOFF] Etapa reservada à sessão ativa do Antigravity (cota do plano, custo US$ 0,00).", 0, 0, "antigravity-plan"
    raise ValueError(f"Conector não executável diretamente: {connector}")


def invoke_with_fallback(
    cfg: dict[str, Any], primary: str, system_prompt: str, user_prompt: str, confidential: bool, route_level: int, invoke_fn: Callable[..., tuple[str, int, int, str]], allow_handoff_fallback: bool = True
) -> tuple[str, int, int, str, str]:
    pool = ("freellmapi", "ollama", "antigravity") if allow_handoff_fallback else ("freellmapi", "ollama")
    order = [primary] + [c for c in pool if c != primary]
    if confidential:
        order = [c for c in order if c != "freellmapi"]
    last_err: Exception | None = None
    for candidate in order:
        try:
            enforce_zero_paid_api(cfg, candidate)
            text, ti, to, model = invoke_fn(cfg, candidate, system_prompt, user_prompt, confidential, route_level)
            return text, ti, to, model, candidate
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Conector(es) falharam ({', '.join(order)}): {last_err}")


def dispatch_notification(cfg: dict[str, Any], con: sqlite3.Connection, task_id: str, status: str, summary: str) -> None:
    if SECRET_LEAK_RE.search(summary):
        summary = "[conteúdo redigido por conter padrão sensível]"
    payload = {"task_id": task_id, "status": status, "cost_usd": 0.0, "summary": summary[:600], "timestamp": now_iso()}
    con.execute(
        "INSERT INTO notifications (task_id, channel, status, payload, created_at) VALUES (?, ?, ?, ?, ?)",
        (task_id, "local_log", "logged", json.dumps(payload, ensure_ascii=False), now_iso()),
    )
    con.commit()
    log_path = Path(cfg.get("notifications_log", "C:/Agentes/monitoring/orchestrator/notifications.log"))
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
