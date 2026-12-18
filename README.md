# Agent toolkit

Monorepo de automação, engenharia, otimização de contexto e governança para agentes de código no Google Antigravity.

## 1. Estrutura do repositório

```text
agent-toolkit/
├── plugins/
│   ├── civil-suite/       # Submódulo (zNunSei/civil-suite): 6 módulos temáticos em themes/ (inclui QA GIS/drone/BIM-GIS)
│   ├── windows-optimizer/ # Submódulo (zNunSei/windows-optimizer): diagnóstico, limpeza (/limpar) e rollback
│   ├── dev-suite/         # Submódulo (zNunSei/dev-suite): 3 nichos em themes/ (dev-arquitetura, dev-frontend, dev-seguranca-dados)
│   ├── media-studio/      # Submódulo (zNunSei/media-studio): 3 nichos em themes/ (media-artes-imagem, media-video, media-distribuicao)
│   ├── deep-research/     # Pesquisa paralela e literatura científica (scholar_cli.py)
│   ├── web-extractor/     # Agent Reach, Obscura e Context7 CLI
│   ├── office-suite/      # WordCraft, GridCraft, DeckCraft, PDFCraft e PhotoCraft
│   ├── time-ia/           # Painel UI (MCP App) do orquestrador Time IA
│   ├── memory-explorer/   # Painel UI (MCP App) de busca vetorial e L0/L1/L2
│   └── quota-watch/       # Painel UI (MCP App) de cotas, tokens e VRAM
├── llm-router/            # Orquestrador Time IA (custo zero, modos NEXUS e teto temporal), FreeLLMAPI, FTS5 ctx_* e decision_router
├── memory-engine/         # Memória L0/L1/L2 (bank-memory), recuperação pós-compactação, RAG vetorial e ReasoningBank
├── code-minimalist/       # Filosofia Ponytail (reuse-before-create), quality_ratchet.py, adversarial_review.py e council_deliberate.py
├── git-hygiene/           # Conventional commits locais e pre_commit_gate.py
├── human-writer/          # Diretriz editorial anti-slop e check_ai_slop.py
├── skill-security/        # Auditoria de segurança (SkillSpector + FreeLLMAPI) e run_skill_evals.py
├── token-compressor/      # Headroom SmartCrusher e compressão empilhada
├── rtk/                   # Rust Token Killer (compactação de stdout/stderr)
├── find-skills/           # Busca e auditoria prévia de skills externas
└── agent-setup/           # Diagnóstico de stack e recomendações de automação
```

## 2. Padrão de contexto em 3 camadas

1. **`AGENTS.md` / `SKILL.md` (guia ~120 linhas, flexível quando necessário)**: manifesto enxuto com gatilhos e roteamento.
2. **`references/`**: guias normativos e técnicos lidos sob demanda.
3. **`scripts/`**: executáveis determinísticos em Python/PowerShell (ferramenta para calcular, agente para julgar).

## 3. Instalação em máquina nova

Pré-requisitos no Windows: PowerShell, Python 3.12+, Node.js 22+, Git e `gh`.

```powershell
# 1. Clonar agent-toolkit com submódulos e registrar core + plugins
git clone --recurse-submodules https://github.com/zNunSei/agent-toolkit.git C:\Agentes\agent-toolkit
cd C:\Agentes\agent-toolkit
powershell -ExecutionPolicy Bypass -File .\setup.ps1

# 2. Clonar runtimes e CLI unificada (zNunSei/tools)
git clone https://github.com/zNunSei/tools.git C:\Agentes\tools
cd C:\Agentes\tools
powershell -ExecutionPolicy Bypass -File .\setup-tools.ps1

# 3. Clonar memória declarativa privada (opcional)
git clone https://github.com/zNunSei/bank-memory.git C:\Agentes\bank-memory

# 4. Executar manutenção inicial (auditoria, L0/L1, grafo Obsidian e semantic.db) e iniciar FreeLLMAPI
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py server start
python C:\Agentes\tools\cli-generator\scripts\ecosystem.py maintain
```

## 4. Orquestrador Time IA e painéis UI

O orquestrador `llm-router/scripts/team_orchestrator.py` roteia tarefas entre o FreeLLMAPI (`localhost:3001`, com auto-start opcional do gateway `agx` na porta `18080`), o Ollama local (`localhost:11434`, incluindo `--confidential`) e a cota do plano Antigravity. Ele aplica revisão cruzada Goldfish, checagens determinísticas, RAG vetorial e política estrita `"paid_apis_allowed": false`.

Os painéis UI nativos (MCP Apps) `time-ia`, `memory-explorer`, `quota-watch` e `civil-inspector` abrem na barra lateral do Antigravity sem consumo externo de API.

## 5. Comandos do hub `ecosystem`

`python C:\Agentes\tools\cli-generator\scripts\ecosystem.py <comando>`

| Comando | Função |
|---|---|
| `audit` / `doctor` | Scorecard de prontidão e checagem de portas/SQLite/hooks |
| `maintain [--curate]` | Rotina completa (audit, L0/L1, grafo Obsidian, links, `semantic.db` e curadoria) |
| `graph-obsidian` | Gera grafo em 3 anéis (`bank-memory/ecosystem-graph/`) sem ambiguidade |
| `team [run\|resume\|status\|connectors\|dashboard]` | Orquestrador Time IA custo zero e painel SSE |
| `recall <termo> [--semantic]` | Busca BM25 ou vetorial em `bank-memory` e DDC |
| `index-memory` / `distill` / `sync` | Índices L0/L1/L2, ReasoningBank e sync Git |
| `review [--goldfish]` / `council` | Revisão adversarial e deliberação multi-lente |
| `ratchet` / `drift` / `evals` | Não-regressão de qualidade, anti-drift e evals |
| `lint` / `commit` | Anti-slop (`human-writer`) e commit convencional local |
| `docs` / `scholar` | Context7 CLI e pesquisa acadêmica (OpenAlex/arXiv/Crossref) |
| `server` / `net` / `stats --usage` | Ciclo FreeLLMAPI, Tailscale Serve e telemetria unificada (`tokens.db` + `freeapi.db` + transcripts) |

## 6. Licença

Distribuído sob licenças MIT e Apache-2.0. Componentes de terceiros integrados (EPANET, SWMM, Headroom, Agent Reach, SkillSpector) mantêm suas licenças originais.
