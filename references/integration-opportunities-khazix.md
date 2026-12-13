# Oportunidades de integração: context-mode, hindsight, khazix-skills

## Análise pós-removal dos novos plugins

Como os conceitos de `context-proxy` e `multi-model-council` podem ser integrados nativamente ao ecosistema existente?

---

## 1. context-mode → integração com `llm-router` + `token-compressor`

### Problema atual

O `llm-router` já possui:
- FreeLLMAPI (roteamento de modelos)
- RTK (compressão de stdout/stderr)
- Headroom (compressão de JSON/código)

**Mas falta**: SQLite FTS5 para indexação persistente de tool outputs.

### Solução: scripts auxiliares no `llm-router/scripts/`

Criar scripts de uso interno que NÃO são plugins, mas utilizam o stack existente:

```python
# C:\Agentes\agent-toolkit\llm-router\scripts\ctx_search.py
# CLI para busca FTS5 em ~/.agent-toolkit/context.db
```

**Vantagem**: Não polui o sistema de plugins, reaproveita infraestrutura.

---

## 2. hindsight → extensão de `memory-engine`

### O que hindsight oferece que falta?

- **Bancos isolados** (por usuário/projeto)
- **Decision models** próprios (hs-decide-1-flash, hs-rerank-1)
- **MCP Server** para integrar a outros agentes
- **Observações consolidadas** (memória estruturada)

### Integração com `memory-engine`

O `memory-engine` já tem:
- Estrutura L0/L1/L2
- `bank-memory` como fonte
- Integração com FreeLLMAPI

**O que falta**:
- SQLite FTS5 para busca rápida (já tem o índice de memory-engine)
- Bancos isolados por sessão
- Síntese de observações

### Solução: extensão do `memory-engine`

Adicionar ao `references/memory-engine/`:
- `references/memory-engine/fts5-index.md` - Busca avançada
- `references/memory-engine/isolated-banks.md` - Isolamento por sessão

---

## 3. khazix-skills → patterns para `deep-research` + `llm-router`

### O que khazix-skills oferece de valioso?

| Skill khazix-skills | Equivalente no Ecosistema | Ação |
|---|---|---|
| **agent-cast** | `llm-router` | Documentar padrão de multi-model |
| **leader** | `llm-router` | Template para goal harness |
| **storage-analyzer** | `limpar` (parcial) | Expandir para Linux/macOS |
| **aihot** | `deep-research` | Integrar RSS feeds |
| **neat-freak** | `human-writer` | Documentar padrão de sincronização |
| **hv-analysis** | `code-graph` | Template para análise de projetos |
| **khazix-writer** | `design-suite` | Customizações de estilo |

### Solução: documentação de patterns

Criar referências que mostram como mapear skills para o ecosistema:

```
agent-toolkit/
├── references/
│   ├── patterns/
│   │   ├── multi-model-orchestration.md
│   │   ├── goal-harness.md
│   │   ├── storage-intelligence.md
│   │   └── style-based-writing.md
```

---

## Blueprint de implementação

### A. llm-router → context proxy functions

**Arquivos a criar**:

```python
# C:\Agentes\agent-toolkit\llm-router\scripts\ctx_index.py
#!/usr/bin/env python3
"""Index tool output in SQLite FTS5 for persistent search."""

import sqlite3
import json
from pathlib import Path

def ctx_index(text: str, session_id: str = None) -> dict:
    # Reusar lógica de context-proxy mas como script interno
    pass
```

```python
# C:\Agentes\agent-toolkit\llm-router\scripts\ctx_search.py
#!/usr/bin/env python3
"""Search indexed tool outputs via SQLite FTS5."""

def ctx_search(query: str, scope: str = "session") -> dict:
    # Busca usando BM25 + RRF
    pass
```

### B. memory-engine → hindsight-like memory

**Arquivos a criar**:

```
agent-toolkit/
├── references/
│   ├── memory-engine/
│   │   ├── fts5-index.md (novo)
│   │   ├── isolated-banks.md (novo)
│   │   └── memory-types.md (novo - world, experiences, observations)
```

### C. deep-research → multi-model council pattern

**Arquivos a criar**:

```
agent-toolkit/
└── references/
    ├── patterns/
    │   ├── multi-model-orchestration.md (novo)
    │   ├── divide-and-conquer.md (novo)
    │   └── consensus-strategies.md (novo)
```

---

## Plano de implementação recomendado

### Sprint 1: context proxy functions (llm-router)

1. Criar `ctx_index.py` e `ctx_search.py` em `llm-router/scripts/`
2. Atualizar documentação em `llm-router/references/`
3. Testes: indexar 100 linhas, buscar por padrão

### Sprint 2: memory enhancements (memory-engine)

1. Documentar FTS5 index patterns
2. Documentar isolated bank patterns
3. Template para observations consolidation

### Sprint 3: multi-model patterns (references/)

1. Criar `patterns/multi-model-orchestration.md`
2. Template para `divide-and-conquer` workflow
3. Integração com `deep-research`

---

## Arquivos modificados/criados

```
✅ agent-toolkit/AGENTS.md (atualizado)
✅ agent-toolkit/skill-index.json (revertido)
✅ agent-toolkit/skill-triggers.json (revertido)

➕ agent-toolkit/references/integration-opportunities-khazix.md (este arquivo)
➕ agent-toolkit/llm-router/scripts/ctx_search.py (novo)
➕ agent-toolkit/llm-router/scripts/ctx_index.py (novo)
⚪ agent-toolkit/references/memory-engine/fts5-index.md (a criar)
⚪ agent-toolkit/references/patterns/multi-model-orchestration.md (a criar)
```

---

## Próximos passos imediatos

1. Criar `ctx_index.py` e `ctx_search.py` em `llm-router/scripts/`
2. Atualizar `llm-router/SKILL.md` com novos comandos
3. Documentar patterns em `references/patterns/`
4. Testar integração com FreeLLMAPI

---

## Conclusão

**Melhor abordagem**: Integrar as funcionalidades como ferramentas/script auxiliares **sem criar novos plugins**. Isso:

- Mantém o sistema de plugins limpo
- Reaproveita a infraestrutura existente
- Evita duplicação de código
- Segue o padrão "CLI-First" do ecosistema

Os conceitos de context-mode, hindsight e khazix-skills são valiosos, mas devem ser implementados como **scripts de utilidade** ou **documentação de patterns**, não como plugins independentes.
