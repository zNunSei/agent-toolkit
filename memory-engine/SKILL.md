---
name: memory-engine
description: >-
  Motor de memória declarativa e destilação de heurísticas entre sessões para agentes de código (100% local e gratuito, com ranking BM25 + recência + uso, deduplicação por hash SHA-256 e frontmatter tipado em Markdown como fonte única de verdade).
  Use para resgatar histórico de decisões ("já corrigimos isso?", "como foi configurado X?"), consultar camadas L0/L1/L2
  em C:\Agentes\bank-memory, inicializar bancos de memória de projetos ou destilar trajetórias de raciocínio via FreeLLMAPI.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Memory Engine (`memory-engine`)

Motor local e gratuito de persistência declarativa entre sessões, baseado em `C:\Agentes\bank-memory` (Markdown versionado em repositório Git privado) com leitura progressiva em três camadas (L0/L1/L2) e destilação de aprendizados via `FreeLLMAPI` (cota zero).

## 1. Roteamento sob demanda (`references/memory-bank/`)

Consulte apenas o guia necessário para a operação:

| Tópico | Arquivo de referência | Quando consultar |
|---|---|---|
| Esquema e convenções | [`references/memory-bank/schema.md`](references/memory-bank/schema.md) | Estrutura padrão de `MEMORY.md` e `details/` |
| Leitura progressiva | [`references/memory-bank/reader.md`](references/memory-bank/reader.md) | Protocolo de consulta sem desperdício de tokens |
| Escrita e atualização | [`references/memory-bank/writer.md`](references/memory-bank/writer.md) | Registro incremental de decisões e progresso |
| Templates base | [`references/memory-bank/templates.md`](references/memory-bank/templates.md) | Modelos de documentos por projeto |
| Regras avançadas | [`references/memory-bank/advanced-rules.md`](references/memory-bank/advanced-rules.md) | Higiene, particionamento e limites de tamanho |
| Recuperação pós-compactação | [`references/memory-bank/compaction-recovery.md`](references/memory-bank/compaction-recovery.md) | Checkpoints em `progress.md` e Fast Track pós-`/compact` |
| Prompt de leitura | [`references/memory-bank/memory-reader-prompt.md`](references/memory-bank/memory-reader-prompt.md) | Recuperação direcionada de fatos do projeto |

---

## 3. Utilitários executáveis (`scripts/`)

### A. Busca ranqueada e indexação progressiva (L0 / L1 / L2)
```powershell
# Gerar ou atualizar índices L0 (.abstract.md) e L1 (.overview.md)
ecosystem index-memory

# Ler L0 ou L1 antes de abrir arquivos Markdown completos (L2)
ecosystem index-memory --read agent-toolkit --tier l0
ecosystem index-memory --read agent-toolkit --tier l1

# Busca ranqueada (BM25 + recência + utilidade Beta(1,1))
ecosystem recall "<termo>" --scope trajectories
ecosystem recall "<termo>" --type decision --tag memory-engine --limit 5
ecosystem recall "<termo>" --adapt --context "situação atual"
ecosystem recall --due-reviews

# Feedback de utilidade e detecção de notas para poda
ecosystem index-memory --feedback trajectories/nota.md --helpful
ecosystem index-memory --low-utility --min-uses 3

# Busca vetorial semântica local (bank-memory + DDC_2ndEdition_Portuguese.md)
ecosystem recall "<consulta semantica>" --semantic
python C:\Agentes\agent-toolkit\memory-engine\scripts\semantic_recall.py --index

# Busca somente leitura (não altera .memory-usage.json)
ecosystem index-memory --search "<termo>" --scope trajectories
```

### B. Context Proxy Functions (SQLite FTS5 para tool outputs)
```powershell
# Indexar saída de ferramenta
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_index.py --text "output aqui" --session "sessao-123"

# Buscar no índice
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_search.py "query" --scope session --limit 5

# Ver estatísticas
python C:\Agentes\agent-toolkit\llm-router\scripts\ctx_stats.py
```

### C. Destilação de aprendizado contínuo e Outcome Ledger (ReasoningBank via FreeLLMAPI)
Consolida soluções e decisões em arquivos `.md` tipados (`decision`, `error`, `pattern`, `learning`) dentro de `C:\Agentes\bank-memory\trajectories\`, com deduplicação por hash SHA-256 e rastreio opcional de proveniência (`--derived-from`, `--supersedes`) e revisão (`--prediction`, `--review-after`, `--kill-criteria`, `--outcome`):
```powershell
ecosystem distill --task "<problema>" --solution "<solucao>" --title "<slug>" --type decision --review-after 2027-01-06 --prediction "<previsao>" --kill-criteria "<criterio>" --tags "rust,borrow"

# Modo Reflexio: registrar correção direta do usuário como regra permanente e atualizar L0/L1
ecosystem distill --correction "<regra_ou_correcao>" [--no-llm]
```

### C. Gestão de bancos de memória por projeto
```powershell
# Listar bancos disponíveis
powershell -ExecutionPolicy Bypass -File C:\Agentes\agent-toolkit\memory-engine\scripts\memory-bank.ps1 list

# Inicializar banco para um novo projeto
powershell -ExecutionPolicy Bypass -File C:\Agentes\agent-toolkit\memory-engine\scripts\memory-bank.ps1 init <projeto>

# Verificar integridade dos índices e scripts locais
powershell -ExecutionPolicy Bypass -File C:\Agentes\agent-toolkit\memory-engine\scripts\memory-bank.ps1 status
```

---

## 3. Diretriz de consulta progressiva e anti-padrões
Leia primeiro `.abstract.md` (**L0**) e `.overview.md` (**L1**) antes de abrir arquivos Markdown completos (**L2**) em `C:\Agentes\bank-memory`. Após registrar decisões ou trajetórias, atualize os índices com `ecosystem index-memory` e sincronize no GitHub privado com `ecosystem sync`.
- **Anti-padrão (bancos vetoriais/gateways externos)**: evite instalar bancos vetoriais pesados ou gateways redundantes (ex.: `AmoyLab/Unla`); mantenha a busca BM25/semântica em Python stdlib + `semantic_recall.py`.

## 4. Integração automática (Handoffs)
- **Redação limpa**: aplicar `human-writer` ao registrar ADRs, resumos e trajetórias em `bank-memory`.
- **Destilação com cota zero**: `distill_trajectory.py` delega inferência para `llm-router` (`FreeLLMAPI`).
- **Backup e sincronização**: versionar alterações de `bank-memory` no GitHub privado via `git-hygiene` (`ecosystem sync`).
- **Acionamento por outras skills**: recebe destilações de `rust-engineer`, `deep-research` e `git-hygiene` após correções ou decisões arquiteturais.
