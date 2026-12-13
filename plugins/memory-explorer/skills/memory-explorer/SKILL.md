---
name: memory-explorer
description: Abre o painel interativo de Memória e RAG vetorial (open_memory_explorer) para consultar bank-memory, DDC e destilar aprendizados.
---

# Memory Explorer (`memory-explorer`)

Painel UI nativo para busca semântica (`semantic_recall.py`), leitura de camadas L0/L1 em `C:\Agentes\bank-memory` e registro rápido via `distill_trajectory.py`.

## Uso
- Chame `open_memory_explorer` (com `query` opcional) para abrir ou atualizar o painel lateral.

## Integração automática (Handoffs)
- **Motor semântico**: reutiliza `memory-engine/scripts/semantic_recall.py` e `distill_trajectory.py --no-llm`.
