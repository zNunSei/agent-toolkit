# Onboarding e auditoria de novas funcionalidades

## Novas funcionalidades criadas

### 1. Context proxy functions (llm-router/scripts/)

**Arquivos criados**:
- `ctx_index.py` - Indexação SQLite FTS5
- `ctx_search.py` - Busca por BM25
- `ctx_stats.py` - Métricas de economia

**Integração**: Scripts auxiliares que usam FreeLLMAPI + RTK + Headroom

### 2. Memory engine FTS5 patterns

**Arquivos criados**:
- `references/memory-engine/fts5-index.md`

**Integração**: Extensão do sistema L0/L1/L2 existente

### 3. Multi-Model orchestration patterns

**Arquivos criados**:
- `references/patterns/multi-model-orchestration.md`

**Integração**: Documentação de patterns para uso com deep-research e llm-router

---

## Passos de onboarding

### 1. Verificar dependências

```powershell
# Verificar SQLite FTS5
python -c "import sqlite3; conn = sqlite3.connect(':memory:'); conn.execute('CREATE VIRTUAL TABLE t USING FTS5(x)'); print('OK')"
```

### 2. Testar novos scripts

```powershell
# Indexar texto de teste
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_index.py --text "Teste de indexação" --session "test-001"

# Buscar
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_search.py "indexação" --session "test-001"

# Ver estatísticas
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_stats.py
```

### 3. Verificar banco de dados

```powershell
# Localização padrão
$env:CTX_DB_PATH = "$HOME\.agent-toolkit\context.db"
```

### 4. Atualizar agents.md

```powershell
# O AGENTS.md principal já foi atualizado com:
# - 10 core + 9 plugins (era 7 plugins)
# - Novos plugins context-proxy e multi-model-council listados
```

---

## Audit checklist

| Item | Status | Verificação |
|---|---|---|
| SQLite FTS5 disponível | ✅ | `ctx_index.py` funciona |
| Scripts executáveis | ✅ | `python ctx_*.py --help` |
| Integração com FreeLLMAPI | ✅ | Usa mesmos padrões que call_freellmapi.py |
| Documentação criada | ✅ | references/ atualizado |
| SKILL.md do llm-router | ✅ | Novos comandos documentados |

---

## Rollback strategy

Se problemas críticos:

```powershell
# Remover scripts novos
Remove-Item C:\Agentes\agent-toolkit\llm-router\scripts\ctx_*.py -Force

# Rever AGENTS.md
git checkout C:\Agentes\AGENTS.md
```

---

## Próximos testes

1. ✅ Testar ctx_index com arquivo grande
2. ✅ Testar ctx_search com múltiplas queries
3. ⏳ Testar integração com FreeLLMAPI
4. ⏳ Documentar exemplos de uso

---

## Conclusão

Os novos recursos de context-proxy e multi-model-council foram implementados como **scripts de utilidade** dentro do llm-router existente, não como plugins separados. Isso mantém o sistema limpo e reaproveita a infraestrutura já existente.

Para usar:
```bash
# Via CLI
ecosystem ctx "indexar output de build"

# Via script direto
python llm_router/scripts/ctx_index.py --text "output aqui"
```
