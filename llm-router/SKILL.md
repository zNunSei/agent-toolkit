---
name: llm-router
description: Delegate heavy LLM reasoning, code generation, summarization, translation, or batch analysis to the local FreeLLMAPI router (http://localhost:3001/v1) enhanced with Headroom + RTK + Caveman stacked compression to save Gemini Pro quota.
---

# LLM Router (FreeLLMAPI)

Delegates heavy reasoning, code generation, and analysis to the local FreeLLMAPI router (`http://localhost:3001/v1`) with stacked token compression to save Gemini Pro quota.

## Quota-Saving Rules

- **Complexity-Aware Routing**: Use `--model fast` for short triage/extraction (`< 10k chars`) and `--model smart` for deep reasoning, code review, architecture planning, multi-file diff analysis, or large contexts (`>= 10k chars`), always with `--compress stacked`. Use `--terse` for ultra-concise Caveman/ASD-STE100 output in internal triage/extraction calls.
- **Default Delegation**: Delegate heavy reasoning, code review, drafting, refactoring plans, and long file analysis (`> 200` lines) to `call_freellmapi.py` (which auto-starts `FreeLLMAPI` `:3001` and `agx` `:18080` when logged in, falling back cleanly to cloud providers and local `Ollama`).
- **Model Reporting**: Always report which model/provider executed the task via `routed_via`.
- **Multi-Chat Safety**: Never kill or stop the shared server process automatically.

## Modular References

- **Model taxonomy and stacked compression**: [models-and-routing.md](references/models-and-routing.md)
- **Server lifecycle and multi-chat safety**: [server-lifecycle.md](references/server-lifecycle.md)
- **Orquestrador Time IA (custo zero)**: [team-ia-orchestrator.md](references/team-ia-orchestrator.md)

## Fast-Path CLI Tools

```bash
# Query FreeLLMAPI with smart model and stacked compression
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "<prompt>"

# Check server status and healthy providers
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --status

# Call a remote FreeLLMAPI gateway inside the private Tailscale tailnet
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --base-url http://<host>.tailnet.ts.net:3001 --model smart --prompt "<prompt>"

# Explicit server stop (only when user asks)
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --stop

# Index tool output in SQLite FTS5 (persistent search)
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_index.py --text "output aqui" --session "sessao-123"
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_index.py --path file.md

# Search indexed outputs via FTS5
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_search.py "query" --scope session --limit 5

# Stats: show context saving metrics
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_stats.py
```

## Integração automática (Handoffs)
- **Compressão empilhada**: usa `token-compressor` (Headroom) + `rtk` via `--compress stacked` por padrão.
- **Qualidade textual**: aplica automaticamente as regras de `human-writer` na saída (exceto com `--no-anti-slop`).
- **Skills consumidoras**: fornece inferência de cota zero para `skill-security`, `deep-research`, `code-graph`, `git-hygiene` e `civil-suite`.
