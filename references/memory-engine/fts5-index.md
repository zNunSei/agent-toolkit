# FTS5 index patterns para memory engine

## Overview

O Memory Engine usa SQLite FTS5 para busca rápida em arquivos Markdown. Este documento descreve os padrões de indexação.

## Estrutura de tabelas

```
bank-memory/
├── .abstract.md  (L0 - Resumo executive ~500 tokens)
├── .overview.md  (L1 - Sumário estrutural ~2000 tokens)
└── docs/         (L2 - Documentação completa)

Cada nível tem seu próprio FTS5 index:
- L0: keywords de decisão
- L1: tópicos por projeto
- L2: todo o conteúdo completo
```

## Schema SQLite

```sql
CREATE VIRTUAL TABLE l0_fts USING FTS5(content, tokenize='porter unicode61');
CREATE VIRTUAL TABLE l1_fts USING FTS5(content, tokenize='porter unicode61');
CREATE VIRTUAL TABLE l2_fts USING FTS5(content, tokenize='porter unicode61');

CREATE INDEX idx_l0_source ON l0_fts(source);
CREATE INDEX idx_l1_topic ON l1_fts(topic);
CREATE INDEX idx_l2_path ON l2_fts(path);
```

## Busca BM25

```python
# Busca com classificação BM25
SELECT *, bm25(l0_fts, 1.0) as rank
FROM l0_fts
WHERE content MATCH "vulnerabilidade segurança"
ORDER BY bm25(l0_fts, 1.0) ASC
```

## Integration with context proxy

Para indexação de tool outputs:

```python
from llm_router.scripts.ctx_index import ctx_index

# Indexar saída de ferramenta
result = ctx_index(
    text=large_output,
    session_id="sessao-123",
    source="terraform plan"
)
```

## Multi-tier retrieval

```
User Query
    ↓
1. Search L0 (abstract) - < 100ms
2. If no match, search L1 (overview) - < 500ms  
3. If no match, search L2 (full docs) - < 2s
```

## Token budget

| Layer | Max Tokens | Purpose |
|---|---|---|
| L0 | ~500 | Decision points, ADR headlines |
| L1 | ~2000 | Project structure, key facts |
| L2 | ~1M | Full documentation |

## Reciprocal rank fusion (RRF)

Para combinar resultados de múltiplas tiers:

```python
rrf_score = 1 / (RRF_K + rank_position)
# RRF_K = 60 (configurável)
```
