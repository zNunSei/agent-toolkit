---
name: deep-research
description: Conduct deep, multi-agent research on complex topics by spawning parallel subagents that independently search, analyze, and synthesize information, plus academic literature search and citation verification (OpenAlex, arXiv, Crossref via `ecosystem scholar`). Use for broad surveys, multi-angle investigations, academic/UTFPR reviews, or exhaustive comparisons. Do not use for simple factual lookups.
license: Apache-2.0
metadata:
  author: Google Gemini (demolab)
  origin: gemini-original
  version: "1.0.0"
---

# Deep Research

Act as a lead researcher orchestrating parallel subagents to investigate a complex topic, then synthesize a grounded report.

## Workflow

1. **Orient first**: clarify scope only if genuinely ambiguous. If the topic is unfamiliar, run one quick search to map the landscape. For narrow or single-fact lookups, answer directly or use at most 2 subagents; for broad topics, decompose into 3 to 5 non-overlapping sub-questions (cap at 2 to 3 on slow or high-thinking models).
2. **Gather in parallel**: spawn concurrent `research` subagents (use `browser` when a sub-question needs full-page reads of live or authenticated pages). If subagent tools are unavailable, execute the search tracks directly. Give each subagent a distinct angle, time frame, source scope, and a budget of at most 8 to 12 web searches or tool steps.
3. **Keep evidence primary**: tell subagents to verify claims against primary sources rather than search snippets, detect circular citations (repeated echoes of one origin count as one source), include exact quotes or raw outputs for key numbers, and return partial verified findings plus remaining gaps when they hit their search budget instead of looping.
4. **Resolve gaps and avoid straggler stalls**: read findings as they arrive. If most subagents finish and one track stalls, cancel the stalled worker and move on. Run one targeted follow-up pass only if important gaps remain, and spawn a fresh verification subagent only for high-stakes or data-heavy reports.
5. **Synthesize**: organize findings using the 4-block map and confidence-ceiling discipline in [evidence-synthesis.md](references/evidence-synthesis.md) (*Well-established*, *Contested*, *Single-study only*, *Evidence gap*), disclose search boundaries, and write the final report to the session Artifact Directory Path when available (or reply directly in headless runs) with inline clickable citations, a 2-sentence top-line summary, and an Unresolved section. For architectural or strategic comparisons, label key claims with `FACT`, `INFERENCE`, `ASSUMPTION`, or `UNKNOWN` and state explicit `kill criteria`. When writing an artifact, keep chat output to a short pointer and key decisions.

## Pesquisa científica e verificação de citações (Scholar-First)

Para levantamentos acadêmicos, preprints e checagem de referências (OpenAlex, arXiv e Crossref), priorize `ecosystem scholar` (CLI-first via `scholar_cli.py`) em vez de servidores MCP acadêmicos pesados (detalhes em [scientific-literature.md](references/scientific-literature.md)):

```powershell
ecosystem scholar openalex "asphalt pavement rutting" --limit 5
ecosystem scholar arxiv "traffic flow simulation" --limit 5
ecosystem scholar cite "10.1016/j.trd.2022.103395" --format abnt
```

## Integração automática (Handoffs)
- **Documentação de bibliotecas e SDKs**: quando a pesquisa envolver APIs, crates ou frameworks de software, consultar `web-extractor` (`ecosystem docs`).
- **Coleta especializada**: acionar `web-extractor` (`agent-reach`) para ler YouTube, redes sociais, Reddit, GitHub ou páginas que exijam sessão.
- **Tendências para vídeos curtos**: ao pesquisar nichos ou formatos virais para Reels/TikTok/Shorts, encaminhar para `short-video-studio`.
- **Economia de cota**: delegar sínteses de grande volume para `llm-router` (`--compress stacked`).
- **Redação e entrega**: aplicar `human-writer` no relatório final; quando o usuário precisar de arquivo formal, converter via `office-suite` e salvar no `gdrive`.
- **Memória técnica**: destilar descobertas arquiteturais recorrentes com `memory-engine` (`distill_trajectory.py`).

✂️
