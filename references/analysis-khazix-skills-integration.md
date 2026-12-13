# Análise de integração: context-mode, hindsight e khazix-skills

## Resumo executivo

Três repositórios abertos de alta qualidade com potencial de integração ao ecosistema **zNunSei/agent-toolkit**:

1. **context-mode** (36.8k★) - Redução drástica de tokens via sandboxing local
2. **hindsight** (70.8k★) - Sistema de memória multi-banco com embeddings
3. **khazix-skills** (23.4k★) - Skills de workflow focadas em colaboração multi-modelo e análise

---

## 1. context-mode — redução de contexto e sandboxing

### Arquitetura chave
- **Plugin gratuito local** com MCP server em Node.js (TypeScript)
- **Sandbox FTS5 SQLite** (~context.db) para indexação de saída de ferramentas
- `Code Mode`: Agent escreve script → só output no contexto
- **99.4% de redução de bytes** em benchmarks

### Ferramentas principais
```
ctx_execute    - Executa código/shell no sandbox, retorna output
ctx_batch      - Executa múltiplos comandos + busca
ctx_index      - Indexa arquivo/texto/URL
ctx_search     - Busca no índice local
ctx_resume     - Recupera estado compactado (<2KB)
ctx_stats      - Métricas de economia
ctx_doctor     - Diagnóstico de instalação
ctx_upgrade    - Atualização do plugin
ctx_purge      - Limpa dados indexados
```

### Oportunidade de integração

**Implementar `context-proxy` skill** que:

1. **Intercepta tool outputs** via FreeLLMAPI (Já existente)
2. **Indexa em SQLite FTS5** com chunking inteligente:
   - Markdown: preserva headings
   - Código: blocos completos se cabem em 4KB
3. **Oferece Code Mode** via script curto:
   ```python
   # Exemplo: busca por padrão em 10K linhas
   results = ctx_search({"queries": ["erro:", "traceback"], "scope": "session"})
   ```
4. **Métricas integradas** com `token-tracker/tokens.db`

### Blueprint técnico

```
Criar: agent-toolkit/plugins/context-proxy/
  ├── SKILL.md           # Skill para agentes
  ├── references/
  │   ├── context-proxy-pipeline.md
  │   └── integration-guide.md
  ├── scripts/
  │   ├── context_proxy.py      # Wrapper Python
  │   └── ctx_search.py         # Busca FTS5
  └── .claude-plugin/           # MCP server leve
```

**Vantagem sobre context-mode original**: Usar FreeLLMAPI + RTK + Headroom já existentes, evitando duplicação de stack.

---

## 2. hindsight — memória de longo prazo com embeddings

### Arquitetura chave
- `3 tipos de memória`: World facts, Experiences, Observations
- `Operações`: Retain, Recall, Reflect
- **Decision models próprios** (hs-decide-1-flash, hs-rerank-1, hs-embed-1)
- **Suporte a 25+ provedores LLM**
- **Bancos isolados** (por usuário, projeto, agente)
- **MCP Server integrado**

### Oportunidade de integração

**Implementar `hindsight-bridge` skill** que:

1. **Integra com FreeLLMAPI** via wrapper LiteLLM (já existe no ecosistema)
2. **Usa pgvector local** (PostgreSQL com extensão) em vez de serviço hospedado
3. **Exporta memories para bank-memory** como `.observation.md`

### Fluxo de integração

```python
# Hindsight bridge - FreeLLMAPI local
from hindsight_client import HindsightClient
from agent-toolkit.llm-router.scripts.call_freellmapi import query_free

client = HindsightClient(
    base_url="http://localhost:8888",
    decision_model_provider="freellmapi"  # <-- Bridge
)

# Retain + compress via Headroom
client.retain(
    bank_id="project-x",
    content=long_output,
    compress_via="headroom"  # Novo parâmetro
)
```

### Blueprint técnico

```
Criar: agent-toolkit/plugins/hindsight-bridge/
  ├── SKILL.md
  ├── references/
  │   ├── hindsight-memory-types.md
  │   └── pgvector-local-setup.md
  └── scripts/
      ├── hindsight_pg0.py       # In-memory DB wrapper
      └── bridge_freellmapi.py   # Integração decision model
```

**Vantagem**: Memória persistente sem custo de serviço hospedado.

---

## 3. khazix-skills — workflow multi-modelo e análise

### Skills principais de interesse

| Skill | Valor | Integração Potencial |
|---|---|---|
| **agent-cast** | Colaboração multi-modelo | Integrar com FreeLLMAPI múltiplas instâncias |
| **leader** | Goal harness | Usar como template para `agent-toolkit/goal-harness` |
| **storage-analyzer** | Limpeza de armazenamento | Expandir para `win-safe-debloat` + Linux |
| **aihot** | RSS de notícias IA | Integrar com `deep-research` para tracking |
| **neat-freak** | Sincronização docs | Expandir para `human-writer` + `memory-engine` |
| **hv-analysis** | Análise horizontal-vertical | Template para `code-graph` em projetos grandes |
| **khazix-writer** | Geração de texto estilizada | Customizar para `design-suite` |

### Implementação recomendada

#### 3.1 multi-model council (`multi-model-council`)

Inspiração em **agent-cast** + arquitetura do ecosistema:

```yaml
# skill-triggers.json - nova entrada
"council": [
  "multi-model-council"
],
"cast": [
  "multi-model-council"
]
```

**Feature**: Usar FreeLLMAPI para chamar múltiplos modelos simultaneamente:
- Modelo A: gpt-4o (análise conceitual)
- Modelo B: gemini-pro (detalhamento técnico)
- Modelo C: claude-3.7 (revisão e integração)

#### 3.2 goal harness (`goal-harness`)

Inspiração em **leader**:

```
/goal "Implementar caching em Rust com tokio" 
→ skill leader-like explora código existente
→ skills: rust-engineer + code-minimalist + git-hygiene trabalham
→ entrega: PR pronto + docs atualizados
```

#### 3.3 storage intelligence (`storage-intelligence`)

Expandir **storage-analyzer**:
- Windows: integrar com `limpar` já existente
- Linux: detectar snap, flatpak, apt cache
- macOS: detectar Xcode caches, pods, carthage

---

## 4. Plano de integração SUGESTO

### Fase 1: context proxy (2-3 semanas)

**Objetivo**: Reduzir tokens sem depender do context-mode npm

```
Criar: agent-toolkit/plugins/context-proxy/
```

**Tasks**:
- [ ] Analisar código `context-mode/src/core/tools/execute.ts`
- [ ] Criar wrapper Python `ctx_execute.py` usando FreeLLMAPI + RTK
- [ ] Implementar busca FTS5 em `bank-memory/context.db`
- [ ] Criar skill `context-proxy` com SKILL.md
- [ ] Testes: comparar economia vs context-mode

### Fase 2: Hindsight bridge (3-4 semanas)

**Objetivo**: Memória de longo prazo offline

```
Criar: agent-toolkit/plugins/hindsight-bridge/
```

**Tasks**:
- [ ] Evaluar `hindsight-api` em modo embutido
- [ ] Criar bridge para `FreeLLMAPI decision model`
- [ ] Migrar memórias para `bank-memory/trajectories/`
- [ ] Skill `hindsight-memory` para recall/retain

### Fase 3: multi-model council (1-2 semanas)

**Objetivo**: Colaboração multi-modelo via FreeLLMAPI

```
Criar: agent-toolkit/plugins/multi-model-council/
```

**Tasks**:
- [ ] Skill `multi-model-council` com SKILL.md
- [ ] Script `council_plan.py` para orquestração
- [ ] Integração com `l2` do `memory-engine`
- [ ] Documentação: `multi-model-workflows.md`

---

## 5. Comparativo de abordagens

| Aspecto | context-mode | hindsight | khazix-skills |
|---|---|---|---|
| **Foco** | Redução de contexto | Memória de longo prazo | Workflow multi-modelo |
| **Armazenamento** | SQLite FTS5 local | PostgreSQL/pgvector | Markdown em Git |
| **Custo** | Gratuito (plugin) | Freemium (gateway pago) | Gratuito |
| **Offline** | Sim | Sim (auto-hospedado) | Sim |
| **Escalabilidade** | 1 projeto | Multi-banco | Multi-skill |

### Recomendação de integração

**Não replicar, interoperar**:

1. **context-proxy skill** → Usa `bank-memory` como backend SQLite
2. **hindsight-bridge** → Usa `memory-engine` como perspectiva L2
3. **multi-model-council** → Orquestra via `llm-router` FreeLLMAPI

---

## 6. Próximos passos imediatos

1. **Auditar código** de `context-mode/src/core` para entender pipeline FTS5
2. **Spefe** `toolchain` para Node.js 22 → precisamos para context-proxy
3. **Criar template** de skill baseado em khazix-skills para novos plugins
4. **Documentar** processo de integração em `references/onboarding-and-audit.md`

---

## 7. Riscos e mitigações

| Risco | Mitigação |
|---|---|
| Duplicação de funcionalidade | Priorizar skills sobre reimplementação |
| Complexidade de integração | Usar padrão Agent Skills + SKILL.md |
| Custos de serviço hindsight | Focar em modo offline/local |
| Manutenção multi-modelo | Standardizar em FreeLLMAPI como roteador único |

---

## 8. Roadmap de implementação

```
2026-12-12 → 2026-12-20: context-proxy MVP
2026-12-21 → 2027-01-03: hindsight-bridge prototype  
2027-01-04 → 2027-01-10: multi-model-council MVP
2027-01-11 → 2027-01-17: Integração total + testes
```

---

## Conclusão

Os três repositórios oferecem componentes complementares para enriquecer o ecosistema zNunSei:

- **context-mode** → eficiência de tokens (já implementada via RTK/Headroom)
- **hindsight** → memória estruturada (potencial para bank-memory L3)
- **khazix-skills** → patterns de workflow (fonte de novas skills)

**Ação imediata**: Criar o primeiro prototype `context-proxy` como proof-of-concept.
