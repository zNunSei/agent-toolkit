---
name: quota-watch
description: Abre o painel de Cotas, Tokens e VRAM (open_quota_watch) lendo freeapi.db, tokens.db e Ollama local.
---

# Quota Watch (`quota-watch`)

Painel de observabilidade custo zero para acompanhar consumo de tokens e saúde de provedores locais/gratuitos.

## Uso
- Chame `open_context_tracker` para abrir o rastreador recursivo de janela de contexto (Orquestrador → Workflows → Subagentes, meta `< 300k` tokens/agente).
- Chame `open_quota_watch` para exibir árvore de contexto + métricas de `freeapi.db`, `tokens.db` e modelos ativos no Ollama.

## Integração automática (Handoffs)
- **Telemetria**: consome `C:\Agentes\agent-toolkit\scripts\token_logger.py`, `team_state.db` (`agent_contexts`), transcripts em `.gemini/antigravity/brain/` e `C:\Agentes\tools\freellmapi\server\data\freeapi.db`.
