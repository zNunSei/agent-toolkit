#!/usr/bin/env python3
"""Painel local enxuto do orquestrador Time IA (stdlib http.server)."""

from __future__ import annotations

import json
import sqlite3
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import team_orchestrator as orch  # noqa: E402

HTML_PAGE = """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<title>Time IA — Painel</title>
<style>
body{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;background:#fff;color:#111}
table{width:100%;border-collapse:collapse;margin:12px 0;font-size:14px}
th,td{border:1px solid #d4d4d8;padding:6px 8px;text-align:left}
th{background:#f4f4f5}
code{background:#f4f4f5;padding:2px 4px;border-radius:3px}
</style>
</head>
<body>
<h1>Time IA — Orquestrador custo zero</h1>
<p id="meta">Carregando...</p>
<h2>Conectores</h2><div id="conns"></div>
<h2>Tarefas recentes</h2><div id="tasks"></div>
<h2>Notificações</h2><div id="notifs"></div>
<script>
const renderData = (d) => {
  document.getElementById('meta').textContent =
    `APIs pagas liberadas: ${d.paid_apis_allowed} | Gasto acumulado: $${d.total_cost_usd.toFixed(2)}`;
  const mkTable = (cols, rows) => '<table><tr>' + cols.map(c=>`<th>${c}</th>`).join('') + '</tr>' +
    rows.map(r=>'<tr>'+cols.map(c=>`<td>${r[c]??''}</td>`).join('')+'</tr>').join('') + '</table>';
  document.getElementById('conns').innerHTML = mkTable(['name','enabled','cost_tier','available','detail'], d.connectors);
  document.getElementById('tasks').innerHTML = mkTable(['id','status','executor','reviewer','rounds_used','total_tokens','cost_usd','updated_at'], d.tasks);
  document.getElementById('notifs').innerHTML = mkTable(['task_id','channel','status','created_at'], d.notifications);
};
fetch('/api/status').then(r=>r.json()).then(renderData);
const es = new EventSource('/api/stream');
es.addEventListener('status', (ev) => { try { renderData(JSON.parse(ev.data)); } catch {} });
</script>
</body>
</html>
"""


def build_status_snapshot(config_path: Path = orch.CONFIG_PATH) -> dict:
    cfg = orch.load_config(config_path)
    con = orch.init_db(Path(cfg["db_path"]))
    try:
        connectors = []
        for name, c in cfg.get("connectors", {}).items():
            ok, detail = orch.check_connector_availability(cfg, name)
            connectors.append({
                "name": name,
                "enabled": bool(c.get("enabled", False)),
                "cost_tier": c.get("cost_tier"),
                "available": ok,
                "detail": detail,
            })
        tasks = [
            dict(r)
            for r in con.execute(
                "SELECT id, status, executor, reviewer, rounds_used, total_tokens, cost_usd, updated_at "
                "FROM tasks ORDER BY updated_at DESC LIMIT 20"
            ).fetchall()
        ]
        notifs = [
            dict(r)
            for r in con.execute(
                "SELECT task_id, channel, status, created_at FROM notifications ORDER BY id DESC LIMIT 10"
            ).fetchall()
        ]
    finally:
        con.close()
    total_cost = sum(float(t.get("cost_usd", 0.0) or 0.0) for t in tasks)
    return {
        "paid_apis_allowed": bool(cfg.get("paid_apis_allowed", False)),
        "total_cost_usd": total_cost,
        "connectors": connectors,
        "tasks": tasks,
        "notifications": notifs,
    }


def make_handler(config_path: Path = orch.CONFIG_PATH):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            if self.path == "/api/status":
                body = json.dumps(build_status_snapshot(config_path), ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/api/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                last_payload = ""
                try:
                    for _ in range(120):
                        payload = json.dumps(build_status_snapshot(config_path), ensure_ascii=False)
                        if payload != last_payload:
                            self.wfile.write(f"event: status\ndata: {payload}\n\n".encode("utf-8"))
                            self.wfile.flush()
                            last_payload = payload
                        time.sleep(0.8)
                except OSError:
                    return
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))

        def log_message(self, format, *args):  # noqa: A002
            return

    return Handler


class _DashboardServer(ThreadingHTTPServer):
    daemon_threads = True


def serve(port: int = 3002, config_path: Path = orch.CONFIG_PATH) -> None:
    server = _DashboardServer(("127.0.0.1", port), make_handler(config_path))
    print(f"Painel Time IA em http://127.0.0.1:{port} (Ctrl+C para sair)")
    server.serve_forever()


if __name__ == "__main__":
    serve()
