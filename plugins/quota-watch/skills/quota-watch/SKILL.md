---
name: quota-watch
description: Abre o painel de Cotas, Tokens e VRAM (open_quota_watch) lendo freeapi.db, tokens.db e Ollama local.
---

# Quota Watch (`quota-watch`)

Painel de observabilidade custo zero para acompanhar consumo de tokens e saúde de provedores locais/gratuitos.

## Uso
- Chame `open_quota_watch` para exibir métricas de `freeapi.db`, `tokens.db` e modelos ativos no Ollama.

## Integração automática (Handoffs)
- **Telemetria**: consome `scripts/token_logger.py` e consulta em modo somente leitura `C:\Agentes\tools\freellmapi\server\data\freeapi.db`.
