#!/usr/bin/env python3
"""MCP App server for Time IA sidebar/global view inside Antigravity."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import mcp.types as types
from mcp.server.mcpserver import MCPServer

LLM_SCRIPTS = Path(__file__).resolve().parents[3] / "llm-router" / "scripts"
sys.path.insert(0, str(LLM_SCRIPTS))

import team_dashboard as dash  # noqa: E402
import team_orchestrator as orch  # noqa: E402
import agent_loop  # noqa: E402

APP_URI = "ui://time-ia/board.html"

PANE_META = {
    "ui": {"resourceUri": APP_URI},
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "Time IA"},
            {"type": "global", "title": "Time IA"},
        ]
    },
}
APP_ONLY_META = {"ui": {"visibility": ["app"]}}

BOARD_HTML = """<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Time IA</title>
<style>
  *{box-sizing:border-box}
  body{
    margin:0;padding:12px;
    background:var(--color-background-primary,#141617);
    color:var(--color-text-primary,#eceff4);
    font-family:var(--font-sans,system-ui,-apple-system,sans-serif);
    font-size:13px;line-height:1.45;
  }
  .hdr{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}
  .badge{padding:2px 8px;border-radius:999px;font-size:11px;border:1px solid var(--color-border-primary,#3a3f45)}
  .ok{color:var(--color-text-success,#8fbcbb)}
  .warn{color:var(--color-text-warning,#ebcb8b)}
  .card{
    border:1px solid var(--color-border-primary,#2e3440);
    background:var(--color-background-secondary,#1b1f23);
    border-radius:8px;padding:10px;margin-bottom:10px;
  }
  h2{margin:0 0 8px 0;font-size:13px;font-weight:600}
  table{width:100%;border-collapse:collapse;font-size:12px}
  th,td{border-bottom:1px solid var(--color-border-primary,#2e3440);padding:5px 4px;text-align:left}
  button{
    cursor:pointer;padding:4px 8px;border-radius:5px;font-size:11px;
    border:1px solid var(--color-border-primary,#4c566a);
    background:var(--color-background-tertiary,#2e3440);
    color:var(--color-text-primary,#eceff4);
  }
  button:disabled{opacity:.45;cursor:not-allowed}
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <strong>Time IA — Custo Zero</strong>
      <div id="meta" style="font-size:11px;opacity:.8">Conectando...</div>
    </div>
    <button id="refreshBtn">Atualizar</button>
  </div>

  <div class="card">
    <h2>Conectores</h2>
    <div id="conns">Carregando...</div>
  </div>

  <div class="card">
    <h2>Tarefas recentes</h2>
    <div id="tasks">Carregando...</div>
  </div>

  <div class="card">
    <h2>Notificações</h2>
    <div id="notifs">Carregando...</div>
  </div>

<script>
let rpcId = 1;
const pending = new Map();

function postRpc(payload) {
  window.parent.postMessage(payload, '*');
}

function callHost(method, params) {
  const id = rpcId++;
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    postRpc({ jsonrpc: '2.0', id, method, params });
  });
}

function applyThemeVars(ctx) {
  const vars = ctx?.styles?.variables || {};
  for (const [k, v] of Object.entries(vars)) {
    document.documentElement.style.setProperty(k, v);
  }
}

function esc(v) {
  return String(v ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}

function render(data) {
  if (!data) return;
  document.getElementById('meta').textContent =
    `APIs pagas: ${data.paid_apis_allowed ? 'liberadas' : 'bloqueadas'} | Gasto: $${Number(data.total_cost_usd || 0).toFixed(2)}`;

  const conns = data.connectors || [];
  document.getElementById('conns').innerHTML = `<table>
    <tr><th>Nome</th><th>Tier</th><th>Status</th><th>Ação</th></tr>
    ${conns.map(c => {
      const paid = c.cost_tier === 'paid_blocked';
      const btn = paid
        ? `<button disabled title="Bloqueado pela política custo zero">Bloqueado</button>`
        : `<button data-conn="${esc(c.name)}" data-next="${c.enabled ? '0' : '1'}">${c.enabled ? 'Desligar' : 'Ligar'}</button>`;
      return `<tr>
        <td><code>${esc(c.name)}</code></td>
        <td>${esc(c.cost_tier)}</td>
        <td class="${c.available ? 'ok' : 'warn'}">${esc(c.detail)}</td>
        <td>${btn}</td>
      </tr>`;
    }).join('')}
  </table>`;

  const tasks = data.tasks || [];
  document.getElementById('tasks').innerHTML = tasks.length ? `<table>
    <tr><th>ID</th><th>Status</th><th>Fluxo</th><th>Rodadas</th><th>Tokens</th></tr>
    ${tasks.map(t => `<tr>
      <td><code>${esc(t.id)}</code></td>
      <td>${esc(t.status)}</td>
      <td>${esc(t.executor)} → ${esc(t.reviewer)}</td>
      <td>${esc(t.rounds_used)}</td>
      <td>${esc(t.total_tokens)}</td>
    </tr>`).join('')}
  </table>` : '<span style="opacity:.7">Nenhuma tarefa registrada ainda.</span>';

  const notifs = data.notifications || [];
  document.getElementById('notifs').innerHTML = notifs.length ? `<table>
    <tr><th>Tarefa</th><th>Canal</th><th>Status</th></tr>
    ${notifs.map(n => `<tr><td><code>${esc(n.task_id)}</code></td><td>${esc(n.channel)}</td><td>${esc(n.status)}</td></tr>`).join('')}
  </table>` : '<span style="opacity:.7">Sem notificações.</span>';
}

window.addEventListener('message', (ev) => {
  const msg = ev.data;
  if (!msg || typeof msg !== 'object') return;
  if (msg.id && pending.has(msg.id)) {
    const { resolve, reject } = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(msg.error);
    else resolve(msg.result);
    return;
  }
  if (msg.method === 'ui/notifications/tool-result') {
    render(msg.params?.structuredContent);
  } else if (msg.method === 'ui/notifications/host-context-changed') {
    applyThemeVars(msg.params);
  }
});

async function refresh() {
  try {
    const res = await callHost('tools/call', { name: 'app_get_status', arguments: {} });
    if (res?.structuredContent) render(res.structuredContent);
  } catch {}
}

document.getElementById('refreshBtn').addEventListener('click', refresh);
document.getElementById('conns').addEventListener('click', async (ev) => {
  const btn = ev.target.closest('button[data-conn]');
  if (!btn) return;
  const name = btn.getAttribute('data-conn');
  const enabled = btn.getAttribute('data-next') === '1';
  try {
    const res = await callHost('tools/call', { name: 'app_toggle_connector', arguments: { name, enabled } });
    if (res?.structuredContent) render(res.structuredContent);
  } catch {}
});

(async () => {
  try {
    const init = await callHost('ui/initialize', {
      appInfo: { name: 'Time IA', version: '1.0.0' },
      appCapabilities: {},
      protocolVersion: '2026-01-26'
    });
    if (init?.hostContext) applyThemeVars(init.hostContext);
    postRpc({ jsonrpc: '2.0', method: 'ui/notifications/initialized', params: {} });
    await refresh();
    setInterval(refresh, 4000);
  } catch {}
})();
</script>
</body>
</html>
"""

mcp = MCPServer("time-ia")


@mcp.resource(
    APP_URI,
    name="Painel Time IA",
    mime_type="text/html;profile=mcp-app",
    meta={"ui": {"prefersBorder": False}},
)
def board_html() -> str:
    return BOARD_HTML


@mcp.tool(name="open_time_ia_board", title="Time IA", meta=PANE_META)
def open_time_ia_board() -> types.CallToolResult:
    """Abre ou atualiza o painel do Time IA na barra lateral do Antigravity."""
    snap = dash.build_status_snapshot()
    active = [c["name"] for c in snap["connectors"] if c["enabled"]]
    summary = (
        f"Painel Time IA atualizado. Conectores ligados: {', '.join(active) or 'nenhum'}. "
        f"Tarefas registradas: {len(snap['tasks'])}. Gasto acumulado: $0.00."
    )
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=summary)],
        structured_content=snap,
    )


@mcp.tool(name="run_agent_loop")
def run_agent_loop(
    prompt: str,
    max_cycles: int = 5,
    max_agent_tokens: int = 250000,
    verify_cmd: str = "",
    confidential: bool = False,
) -> types.CallToolResult:
    """Delega tarefa ao loop implementador -> revisor -> critico fora da cota do Antigravity."""
    cfg = orch.load_config()
    con = orch.init_db(Path(cfg["db_path"]))
    try:
        res = agent_loop.run_three_stage_loop(
            cfg,
            con,
            prompt,
            confidential=confidential,
            max_cycles=max_cycles,
            max_agent_tokens=max_agent_tokens,
            verify_cmd=verify_cmd or None,
        )
    finally:
        con.close()
    summary = (
        f"[{res['status']}] {res['task_id']} | ciclos={res['cycles_used']} | "
        f"tokens={res['total_tokens']} | imp={res['implementor']} rev={res['reviewer']} crit={res['critic']}\n\n"
        f"{res['output']}"
    )
    return types.CallToolResult(content=[types.TextContent(type="text", text=summary)], structured_content=res)


@mcp.tool(name="app_get_status", meta=APP_ONLY_META)
def app_get_status() -> types.CallToolResult:
    """Retorna o estado atual para a interface do MCP App."""
    snap = dash.build_status_snapshot()
    return types.CallToolResult(
        content=[types.TextContent(type="text", text="ok")],
        structured_content=snap,
    )


@mcp.tool(name="app_toggle_connector", meta=APP_ONLY_META)
def app_toggle_connector(name: str, enabled: bool) -> types.CallToolResult:
    """Liga ou desliga um conector gratuito pela interface (bloqueia conectores pagos)."""
    cfg = orch.load_config()
    if name not in cfg.get("connectors", {}):
        raise ValueError(f"Conector desconhecido: {name}")
    conn = cfg["connectors"][name]
    if enabled and conn.get("cost_tier") not in ("free", "plan_quota") and not cfg.get("paid_apis_allowed", False):
        raise orch.ZeroPaidApiError(f"Conector '{name}' bloqueado pela política custo zero.")
    conn["enabled"] = bool(enabled)
    orch.save_config(cfg)
    snap = dash.build_status_snapshot()
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"{name}={enabled}")],
        structured_content=snap,
    )


if __name__ == "__main__":
    mcp.run()
