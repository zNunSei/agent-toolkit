#!/usr/bin/env python3
"""MCP App server for bank-memory & DDC vector RAG exploration."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import mcp.types as types
from mcp.server.mcpserver import MCPServer

TOOLKIT_DIR = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(TOOLKIT_DIR / "llm-router" / "scripts"))
sys.path.insert(0, str(TOOLKIT_DIR / "memory-engine" / "scripts"))

import mcp_app_common as ui  # noqa: E402
import semantic_recall  # noqa: E402

APP_URI = "ui://memory-explorer/app.html"
APP_ONLY = {"ui": {"visibility": ["app"]}}
BANK_ROOT = Path(r"C:\Agentes\bank-memory")
DISTILL_SCRIPT = TOOLKIT_DIR / "memory-engine" / "scripts" / "distill_trajectory.py"

BODY_HTML = """
<div class="card">
  <h2>Busca Vetorial (bank-memory + DDC)</h2>
  <div class="row">
    <input id="q" type="text" placeholder="Ex.: drenagem, orcamento SINAPI, FreeLLMAPI...">
    <label class="sub"><input id="rerank" type="checkbox"> Rerank Ollama</label>
    <button id="searchBtn">Buscar</button>
  </div>
  <div id="hits" class="sub">Digite uma consulta para pesquisar.</div>
</div>
<div class="card">
  <h2>Camada L0 / L1 (bank-memory)</h2>
  <pre id="l1" style="white-space:pre-wrap;font-size:11px;margin:0"></pre>
</div>
<div class="card">
  <h2>Destilar Aprendizado Rápido (sem LLM)</h2>
  <div class="row"><input id="dTitle" type="text" placeholder="slug-curto"><input id="dTask" type="text" placeholder="Problema"></div>
  <div class="row"><input id="dSol" type="text" placeholder="Solução validada"><button id="distillBtn">Salvar</button></div>
  <div id="dMsg" class="sub"></div>
</div>
"""

CLIENT_JS = """
window.onAppData = (d) => {
  if (!d) return;
  if (d.overview !== undefined) document.getElementById('l1').textContent = d.overview;
  const hits = d.hits || [];
  document.getElementById('hits').innerHTML = hits.length ? `<table>
    <tr><th>Score</th><th>Seção / Arquivo</th><th>Trecho</th></tr>
    ${hits.map(h => `<tr><td><code>${esc(h.score)}</code></td><td><b>${esc(h.heading)}</b><br><code>${esc(h.source.split(/[\\\\/]/).pop())}</code></td><td>${esc(h.snippet)}</td></tr>`).join('')}
  </table>` : (d.query ? 'Sem resultados.' : 'Pronto para busca.');
};
async function runSearch(){
  const query = document.getElementById('q').value.trim();
  const rerank = document.getElementById('rerank').checked;
  const res = await callHost('tools/call', {name:'app_search_memory', arguments:{query, rerank}});
  window.onAppData(res?.structuredContent);
}
document.getElementById('searchBtn').addEventListener('click', runSearch);
document.getElementById('refreshBtn').addEventListener('click', runSearch);
document.getElementById('distillBtn').addEventListener('click', async () => {
  const title = document.getElementById('dTitle').value.trim() || 'nota-rapida';
  const task = document.getElementById('dTask').value.trim();
  const solution = document.getElementById('dSol').value.trim();
  if (!task || !solution) { document.getElementById('dMsg').textContent = 'Preencha problema e solução.'; return; }
  const res = await callHost('tools/call', {name:'app_distill_quick', arguments:{title, task, solution}});
  document.getElementById('dMsg').textContent = res?.structuredContent?.message || 'Salvo.';
});
bootApp(() => runSearch());
"""

mcp = MCPServer("memory-explorer")


def _snapshot(query: str = "", rerank: bool = False) -> dict:
    ov = BANK_ROOT / ".overview.md"
    overview = ov.read_text(encoding="utf-8", errors="replace")[:1800] if ov.exists() else "Sem .overview.md"
    hits = semantic_recall.search(query, top_k=6, rerank=rerank) if query.strip() else []
    return {"query": query, "overview": overview, "hits": hits}


@mcp.resource(APP_URI, name="Memória & RAG", mime_type="text/html;profile=mcp-app", meta={"ui": {"prefersBorder": False}})
def explorer_html() -> str:
    return ui.render_mcp_app_html("Memória & RAG", "Busca vetorial local e camadas L0/L1", BODY_HTML, CLIENT_JS)


@mcp.tool(name="open_memory_explorer", title="Memória & RAG", meta=ui.build_pane_meta("Memória & RAG", APP_URI))
def open_memory_explorer(query: str = "") -> types.CallToolResult:
    """Abre o explorador de memória e RAG vetorial na barra lateral."""
    snap = _snapshot(query)
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=f"Memória & RAG aberto ({len(snap['hits'])} resultados).")],
        structured_content=snap,
    )


@mcp.tool(meta=APP_ONLY)
def app_search_memory(query: str = "", rerank: bool = False) -> types.CallToolResult:
    snap = _snapshot(query, rerank=rerank)
    return types.CallToolResult(content=[types.TextContent(type="text", text="ok")], structured_content=snap)


@mcp.tool(meta=APP_ONLY)
def app_distill_quick(title: str, task: str, solution: str) -> types.CallToolResult:
    proc = subprocess.run(
        [sys.executable, str(DISTILL_SCRIPT), "--title", title, "--task", task, "--solution", solution, "--no-llm"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    msg = (proc.stdout or proc.stderr).strip()[:300]
    return types.CallToolResult(content=[types.TextContent(type="text", text=msg)], structured_content={"message": msg})


if __name__ == "__main__":
    mcp.run()
