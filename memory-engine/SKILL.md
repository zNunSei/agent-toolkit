---
name: memory-engine
description: >-
  Motor de persistência de contexto e memória entre sessões para agentes de código (Antigravity CLI, Claude Code).
  Use para resgatar histórico de decisões ("já corrigimos isso?", "como foi configurado X?"), pesquisar observações
  passadas, gerenciar o worker daemon local, configurar provedores de IA ou destilar trajetórias de raciocínio.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Memory Engine (`memory-engine`)

Motor de memória contínua, compressão de contexto e recuperação histórica cross-session para agentes de desenvolvimento.

## 1. Roteamento sob demanda (`references/`)

Consulte apenas o módulo de referência relevante para a operação solicitada:

| Tópico / Especialidade | Arquivo de referência | Quando consultar |
|---|---|---|
| Busca progressiva em 3 etapas | [`references/progressive-search.md`](references/progressive-search.md) | Consulta a decisões, histórico e ferramentas passadas |
| Ciclo de hooks e worker daemon | [`references/antigravity-hooks.md`](references/antigravity-hooks.md) | Configuração do `hooks.json` e serviço Bun em background |
| Provedores de IA e privacidade | [`references/providers-and-privacy.md`](references/providers-and-privacy.md) | Configuração do FreeLLMAPI/Gemini e tags `<private>` |
| Simbiose de memória e destilação | [`references/memory-symbiosis.md`](references/memory-symbiosis.md) | Integração Claude-Mem + `bank-memory` + ReasoningBank |

---

## 2. Utilitários executáveis (`scripts/`)

Comandos operacionais de terminal:

### A. Gerenciamento do serviço de memória
```powershell
# Verificar status do worker e integridade do banco SQLite
npx claude-mem status

# Reiniciar serviço em segundo plano
npx claude-mem restart

# Inspecionar logs de execução do worker
npx claude-mem logs
```

### B. Destilação de aprendizado contínuo (ReasoningBank)
Consolida soluções de problemas complexos em heurísticas permanentes no `bank-memory`, separando **instincts globais** (padrões de ferramenta/estilo reutilizáveis) de **instincts de projeto** (regras específicas de `civil-core`, `athletics-hub`, etc.):
```powershell
python C:\Projetos\agent-toolkit\memory-engine\scripts\distill_trajectory.py --task "<problema>" --solution "<solucao>" --title "<slug>"
```

### C. Gestão do banco de memória declarativo (camadas L0/L1/L2)
```powershell
# Listar bancos de memória de projetos
powershell -ExecutionPolicy Bypass -File C:\Projetos\agent-toolkit\memory-engine\scripts\memory-bank.ps1 list

# Gerar/atualizar índices L0 (.abstract.md) e L1 (.overview.md)
ecosystem index-memory

# Ler L0 ou L1 antes de abrir arquivos L2 completos
ecosystem index-memory --read agent-toolkit --tier l0
ecosystem index-memory --read agent-toolkit --tier l1

# Busca com escopo de subárvore priorizando L0/L1
ecosystem index-memory --search "<termo>" --scope trajectories
```

---

## 3. Diretriz de consulta progressiva
Nunca execute despejos brutos de dados. Siga sempre o protocolo:
- **Claude-Mem**: `search` (~50 tokens/item) → `timeline` → `get_observations` apenas nos IDs escolhidos.
- **Bank-Memory (`C:\Projetos\bank-memory`)**: ler `.abstract.md` (**L0**) e `.overview.md` (**L1**) antes de carregar arquivos Markdown completos (**L2**). Após alterar memórias, rodar `ecosystem index-memory`.

## 4. Integração automática (Handoffs)
- **Redação de memórias**: seguir `human-writer` ao gravar ADRs e trajetórias em `bank-memory`.
- **Backup e sincronização**: após destilar aprendizados, versionar `bank-memory` via `git-hygiene` (`ecosystem sync`) e enviar snapshot SQLite para `gdrive` (`ecosystem backup-mem`).
- **Acionamento por outras skills**: recebe destilações de `rust-engineer`, `deep-research` e `git-hygiene` após bugs ou decisões estruturais.
