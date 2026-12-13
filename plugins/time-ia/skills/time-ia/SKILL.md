---
name: time-ia
description: Abre o painel interativo do Time IA na barra lateral ou tela cheia do Antigravity via MCP App (open_time_ia_board) para acompanhar conectores custo zero, tarefas e revisões.
---

# Time IA (`time-ia`)

Interface nativa do orquestrador **Time IA** dentro do Antigravity (painel lateral e barra global).

## Uso

- Chame a ferramenta MCP `open_time_ia_board` (sem argumentos obrigatórios) para abrir ou atualizar o painel interativo no Side Pane.
- Para executar ou retomar tarefas via terminal, use `ecosystem team run "..."` ou `ecosystem team resume <id>`.

## Integração automática (Handoffs)
- **Motor e roteamento**: lê o estado em tempo real de `llm-router/scripts/team_orchestrator.py` e `C:\Agentes\monitoring\orchestrator\team_state.db`.
- **Custo zero**: mantém `paid_apis_allowed=false` e bloqueia conectores pagos na própria interface.
