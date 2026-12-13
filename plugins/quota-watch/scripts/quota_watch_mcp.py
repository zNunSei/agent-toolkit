#!/usr/bin/env python3
"""MCP App server for FreeLLMAPI, tokens.db, and Ollama VRAM observability."""

from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

import mcp.types as types
from mcp.server.mcpserver import MCPServer

TOOLKIT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(TOOLKIT_DIR / "llm-router" / "scripts"))
sys.path.insert(0, str(TOOLKIT_DIR / "scripts"))

import mcp_app_common as ui  # noqa: E402
import token_logger  # noqa: E402

APP_URI = "ui://quota-watch/app.html"
APP_ONLY = {"ui": {"visibility": ["app"]}}
FREEAPI_DB = Path(r"C:\Agentes\tools\freellmapi\server\data\freeapi.db")

BODY_HTML = """
<div class="card">
  <h2>Resumo (últimos 30 dias — custo $0.00)</h2>
  <div id="summary">Carregando...</div>
</div>
<div class="card">
  <h2>Top Modelos no FreeLLMAPI</h2>
  <div id="models">Carregando...</div>
</div>
<div class="card">
  <h2>Ollama Local (RTX 5050)</h2>
  <div id="ollama">Carregando...</div>
</div>
"""

CLIENT_JS = """
window.onAppData = (d) => {
  if (!d) return;
  const s = d.stats || {};
  document.getElementById('summary').innerHTML = `<table>
    <tr><th>FreeLLMAPI Reqs</th><th>FreeLLMAPI Tokens</th><th>Orquestrador/Local Reqs</th><th>Custo USD</th></tr>
    <tr><td>${s.freellmapi_requests||0}</td><td>${(s.freellmapi_tokens||0).toLocaleString()}</td><td>${s.requests||0}</td><td>$0.00</td></tr>
  </table>`;
  const m = d.top_models || [];
  document.getElementById('models').innerHTML = m.length ? `<table>
    <tr><th>Provedor / Modelo</th><th>Reqs</th><th>Tokens</th></tr>
    ${m.map(r => `<tr><td><code>${esc(r.model)}</code></td><td>${r.reqs}</td><td>${(r.tokens||0).toLocaleString()}</td></tr>`).join('')}
  </table>` : 'Sem registros em freeapi.db.';
  const ol = d.ollama || {};
  document.getElementById('ollama').innerHTML = ol.online
    ? `<div>Online — instalados: ${(ol.installed||[]).map(x=>`<code>${esc(x)}</code>`).join(', ')} | em VRAM agora: ${(ol.running||[]).map(x=>`<code>${esc(x)}</code>`).join(', ') || 'nenhum'}</div>`
    : '<span class="sub">Ollama offline (sobe automaticamente quando acionado pelo Time IA).</span>';
};
async function refresh(){
  const res = await callHost('tools/call', {name:'app_get_quota_stats', arguments:{days:30}});
  window.onAppData(res?.structuredContent);
}
document.getElementById('refreshBtn').addEventListener('click', refresh);
bootApp(refresh);
"""

mcp = MCPServer("quota-watch")


def _ollama_info() -> dict:
    info = {"online": False, "installed": [], "running": []}
    try:
        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.2) as r:
            info["online"] = True
            info["installed"] = [m.get("name") for m in json.loads(r.read()).get("models", [])]
        with urllib.request.urlopen("http://127.0.0.1:11434/api/ps", timeout=1.2) as r:
            info["running"] = [m.get("name") for m in json.loads(r.read()).get("models", [])]
    except Exception as exc:
        info["error"] = str(exc)
    return info


def _snapshot(days: int = 30) -> dict:
    stats = token_logger.get_stats(days)
    top_models = []
    if FREEAPI_DB.exists():
        try:
            with sqlite3.connect(f"file:{FREEAPI_DB}?mode=ro", uri=True) as con:
                rows = con.execute(
                    "SELECT COALESCE(served_model, model_id), COUNT(*), COALESCE(SUM(input_tokens + output_tokens), 0) "
                    "FROM requests GROUP BY 1 ORDER BY 2 DESC LIMIT 8"
                ).fetchall()
                top_models = [{"model": r[0], "reqs": r[1], "tokens": r[2]} for r in rows]
        except sqlite3.Error as exc:
            top_models = [{"model": f"erro:{exc}", "reqs": 0, "tokens": 0}]
    return {"stats": stats, "top_models": top_models, "ollama": _ollama_info()}


@mcp.resource(APP_URI, name="Cotas & Tokens", mime_type="text/html;profile=mcp-app", meta={"ui": {"prefersBorder": False}})
def watch_html() -> str:
    return ui.render_mcp_app_html("Cotas & Tokens", "FreeLLMAPI, tokens.db e Ollama local", BODY_HTML, CLIENT_JS)


@mcp.tool(name="open_quota_watch", title="Cotas & Tokens", meta=ui.build_pane_meta("Cotas & Tokens", APP_URI))
def open_quota_watch() -> types.CallToolResult:
    """Abre o painel de cotas e telemetria de tokens na barra lateral."""
    snap = _snapshot(30)
    s = snap["stats"]
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"FreeLLMAPI: {s.get('freellmapi_requests',0)} reqs ({s.get('freellmapi_tokens',0)} tokens).")],
        structured_content=snap,
    )


@mcp.tool(meta=APP_ONLY)
def app_get_quota_stats(days: int = 30) -> types.CallToolResult:
    snap = _snapshot(days)
    return types.CallToolResult(content=[types.TextContent(type="text", text="ok")], structured_content=snap)


if __name__ == "__main__":
    mcp.run()
