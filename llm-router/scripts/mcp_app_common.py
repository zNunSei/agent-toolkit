#!/usr/bin/env python3
"""Shared single-file SEP-1865 MCP App HTML builder for Antigravity UI panels."""

from __future__ import annotations

import json


def build_pane_meta(title: str, resource_uri: str) -> dict:
    return {
        "ui": {"resourceUri": resource_uri},
        "com.google.antigravity/ui": {
            "entrypoints": [
                {"type": "aux_pane", "title": title},
                {"type": "global", "title": title},
            ]
        },
    }


def render_mcp_app_html(title: str, subtitle: str, body_html: str, client_js: str) -> str:
    return f"""<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
  *{{box-sizing:border-box}}
  body{{
    margin:0;padding:12px;
    background:var(--color-background-primary,#141617);
    color:var(--color-text-primary,#eceff4);
    font-family:var(--font-sans,system-ui,-apple-system,sans-serif);
    font-size:13px;line-height:1.45;
  }}
  .hdr{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}}
  .sub{{font-size:11px;opacity:.8}}
  .card{{
    border:1px solid var(--color-border-primary,#2e3440);
    background:var(--color-background-secondary,#1b1f23);
    border-radius:8px;padding:10px;margin-bottom:10px;
  }}
  .row{{display:flex;gap:6px;align-items:center;margin-bottom:8px;flex-wrap:wrap}}
  h2{{margin:0 0 8px 0;font-size:13px;font-weight:600}}
  table{{width:100%;border-collapse:collapse;font-size:12px}}
  th,td{{border-bottom:1px solid var(--color-border-primary,#2e3440);padding:5px 4px;text-align:left;vertical-align:top}}
  input,select,textarea{{
    padding:5px 7px;border-radius:5px;font-size:12px;
    border:1px solid var(--color-border-primary,#4c566a);
    background:var(--color-background-primary,#141617);
    color:var(--color-text-primary,#eceff4);
  }}
  input[type=text]{{flex:1;min-width:140px}}
  button{{
    cursor:pointer;padding:5px 9px;border-radius:5px;font-size:11px;
    border:1px solid var(--color-border-primary,#4c566a);
    background:var(--color-background-tertiary,#2e3440);
    color:var(--color-text-primary,#eceff4);
  }}
  button:disabled{{opacity:.45;cursor:not-allowed}}
  code{{font-size:11px;opacity:.9}}
</style>
</head>
<body>
  <div class="hdr">
    <div><strong>{title}</strong><div class="sub">{subtitle}</div></div>
    <button id="refreshBtn">Atualizar</button>
  </div>
  {body_html}
<script>
let rpcId = 1;
const pending = new Map();
function postRpc(p){{ window.parent.postMessage(p, '*'); }}
function callHost(method, params){{
  const id = rpcId++;
  return new Promise((resolve, reject) => {{
    pending.set(id, {{resolve, reject}});
    postRpc({{jsonrpc:'2.0', id, method, params}});
  }});
}}
function esc(v){{
  return String(v ?? '').replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));
}}
function applyTheme(ctx){{
  const vars = ctx?.styles?.variables || {{}};
  for (const [k, v] of Object.entries(vars)) document.documentElement.style.setProperty(k, v);
}}
window.addEventListener('message', (ev) => {{
  const m = ev.data;
  if (!m || typeof m !== 'object') return;
  if (m.id && pending.has(m.id)) {{
    const {{resolve, reject}} = pending.get(m.id);
    pending.delete(m.id);
    if (m.error) reject(m.error); else resolve(m.result);
    return;
  }}
  if (m.method === 'ui/notifications/tool-result' && typeof window.onAppData === 'function') {{
    window.onAppData(m.params?.structuredContent);
  }} else if (m.method === 'ui/notifications/host-context-changed') {{
    applyTheme(m.params);
  }}
}});
async function bootApp(onReady){{
  try {{
    const init = await callHost('ui/initialize', {{
      appInfo: {{name: {json.dumps(title)}, version: '1.0.0'}},
      appCapabilities: {{}},
      protocolVersion: '2026-01-26'
    }});
    if (init?.hostContext) applyTheme(init.hostContext);
    postRpc({{jsonrpc:'2.0', method:'ui/notifications/initialized', params:{{}}}});
    if (typeof onReady === 'function') await onReady();
  }} catch {{}}
}}
{client_js}
</script>
</body>
</html>"""
