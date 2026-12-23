#!/usr/bin/env python3
"""MCP App server for FreeLLMAPI, tokens.db, Ollama VRAM, and Recursive Context Window Tracker."""

from __future__ import annotations

import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

import mcp.types as types
from mcp.server.mcpserver import MCPServer

SCRIPT_DIR = Path(__file__).resolve().parent
TOOLKIT_DIR = SCRIPT_DIR.parents[2]
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(TOOLKIT_DIR / "llm-router" / "scripts"))
sys.path.insert(0, str(TOOLKIT_DIR / "scripts"))

import context_tree  # noqa: E402
import mcp_app_common as ui  # noqa: E402
import token_logger  # noqa: E402

APP_URI = "ui://quota-watch/app.html"
APP_ONLY = {"ui": {"visibility": ["app"]}}
FREEAPI_DB = Path(r"C:\Agentes\tools\freellmapi\server\data\freeapi.db")

TREE_CSS_AND_JS = """
function zoneColor(z) {
  if (z === 'optimal') return '#8fbcbb';
  if (z === 'warning') return '#ebcb8b';
  if (z === 'critical') return '#d08770';
  return '#bf616a';
}
function renderTreeNode(n, depth) {
  const pct = Math.min(100, Math.round(((n.tokens || 0) / 300000) * 100));
  const color = zoneColor(n.zone || 'optimal');
  const pad = depth * 14;
  const compactBadge = n.compact_state === 'compact'
    ? ' <span style="color:#bf616a;font-weight:700">[USAR /compact >=150k]</span>'
    : (n.compact_state === 'near_150k' ? ' <span style="color:#ebcb8b">[~150k]</span>' : '');
  const kids = (n.children || []).map(c => renderTreeNode(c, depth + 1)).join('');
  return `
    <div style="margin-left:${pad}px;padding:5px 0;border-left:${depth ? '1px solid #3b4252' : 'none'};padding-left:${depth ? 8 : 0}px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:12px">
        <span><code>${esc(n.role)}</code> <strong>${esc(n.label)}</strong> <span class="sub">(${esc(n.status)})</span>${compactBadge}</span>
        <span style="color:${color};font-weight:600">${(n.tokens||0).toLocaleString()} / 300k (${pct}%)</span>
      </div>
      <div style="height:5px;background:#2e3440;border-radius:999px;margin-top:3px;overflow:hidden">
        <div style="height:100%;width:${pct}%;background:${color}"></div>
      </div>
      ${kids}
    </div>
  `;
}
"""

BODY_HTML = """
<div class="row" style="gap:6px;margin-bottom:10px" role="tablist">
  <button id="tabQuota" role="tab" aria-selected="true" style="font-weight:600;border-color:var(--color-accent,#8fbcbb)">Cotas &amp; VRAM</button>
  <button id="tabContext" role="tab" aria-selected="false">Contexto &amp; Agentes <span id="ctxBadge" class="sub"></span></button>
</div>
<div id="paneQuota">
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
</div>
<div id="paneContext" style="display:none">
  <div class="card">
    <h2>Resumo da Janela de Contexto (&lt; 300k/agente)</h2>
    <div id="ctxSummary" class="sub">Carregando...</div>
  </div>
  <div class="card">
    <h2>Time IA (Orquestrador → Implementador → Revisor → Crítico)</h2>
    <div id="ctxOrch">Carregando...</div>
  </div>
  <div class="card">
    <h2>Antigravity (Orquestrador → Workflows → Subagentes)</h2>
    <div id="ctxAgy">Carregando...</div>
  </div>
</div>
"""

CLIENT_JS = TREE_CSS_AND_JS + """
function setActiveTab(name) {
  const isQuota = name === 'quota';
  document.getElementById('paneQuota').style.display = isQuota ? '' : 'none';
  document.getElementById('paneContext').style.display = isQuota ? 'none' : '';
  const bq = document.getElementById('tabQuota');
  const bc = document.getElementById('tabContext');
  bq.setAttribute('aria-selected', String(isQuota));
  bc.setAttribute('aria-selected', String(!isQuota));
  bq.style.fontWeight = isQuota ? '600' : '400';
  bc.style.fontWeight = isQuota ? '400' : '600';
  bq.style.borderColor = isQuota ? 'var(--color-accent,#8fbcbb)' : '';
  bc.style.borderColor = isQuota ? '' : 'var(--color-accent,#8fbcbb)';
}
document.getElementById('tabQuota').addEventListener('click', () => setActiveTab('quota'));
document.getElementById('tabContext').addEventListener('click', () => setActiveTab('context'));

window.onAppData = (d) => {
  if (!d) return;
  const ctx = d.context || {};
  const cs = ctx.summary || {};
  const badge = document.getElementById('ctxBadge');
  if (cs.over_300k > 0) {
    badge.innerHTML = `<span style="color:#bf616a;font-weight:700">(${cs.total_agents||0} · ${cs.over_300k}!)</span>`;
  } else if (cs.needs_compact > 0) {
    badge.innerHTML = `<span style="color:#ebcb8b">(${cs.total_agents||0} · /compact)</span>`;
  } else {
    badge.textContent = cs.total_agents ? `(${cs.total_agents})` : '';
  }

  document.getElementById('ctxSummary').innerHTML =
    `Agentes rastreados: <strong>${cs.total_agents||0}</strong> | ` +
    `<span style="color:#8fbcbb">Zona (&lt;300k): ${cs.in_genius_zone||0}</span> | ` +
    `<span style="color:#ebcb8b">Compactar (&gt;=150k): ${cs.needs_compact||0}</span> | ` +
    `<span style="color:#bf616a">Acima 300k: ${cs.over_300k||0}</span> | ` +
    `Pico: ${(cs.max_tokens||0).toLocaleString()} tokens`;

  const orch = ctx.orchestrator_trees || [];
  document.getElementById('ctxOrch').innerHTML = orch.length
    ? orch.map(n => renderTreeNode(n, 0)).join('')
    : '<span class="sub">Sem ciclos Time IA recentes.</span>';

  const agy = ctx.antigravity_trees || [];
  document.getElementById('ctxAgy').innerHTML = agy.length
    ? agy.map(n => renderTreeNode(n, 0)).join('')
    : '<span class="sub">Sem sessões Antigravity detectadas.</span>';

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
bootApp(() => { refresh(); setInterval(refresh, 3000); });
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
    return {
        "stats": stats,
        "top_models": top_models,
        "ollama": _ollama_info(),
        "context": context_tree.build_context_snapshot(),
    }


@mcp.resource(APP_URI, name="Cotas & Contexto", mime_type="text/html;profile=mcp-app", meta={"ui": {"prefersBorder": False}})
def watch_html() -> str:
    return ui.render_mcp_app_html("Cotas & Contexto", "Cotas/VRAM e Árvore de Contexto (<300k/agente)", BODY_HTML, CLIENT_JS)


@mcp.tool(name="open_quota_watch", title="Cotas & Contexto", meta=ui.build_pane_meta("Cotas & Contexto", APP_URI))
def open_quota_watch() -> types.CallToolResult:
    """Abre o painel unificado (abas: Cotas & VRAM | Contexto & Agentes) na barra lateral."""
    snap = _snapshot(30)
    s = snap["stats"]
    cs = snap["context"]["summary"]
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"Contexto: {cs['total_agents']} agentes ({cs['in_genius_zone']} <300k) | FreeLLMAPI: {s.get('freellmapi_requests',0)} reqs.")],
        structured_content=snap,
    )


@mcp.tool(meta=APP_ONLY)
def app_get_quota_stats(days: int = 30) -> types.CallToolResult:
    snap = _snapshot(days)
    return types.CallToolResult(content=[types.TextContent(type="text", text="ok")], structured_content=snap)


if __name__ == "__main__":
    mcp.run()
