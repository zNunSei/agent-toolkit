# Workspace Master Guide (`C:\Agentes\AGENTS.md`)

## 1. Layout
- `C:\Agentes\AGENTS.md` — L0 (< 4 KB, synced `setup.ps1`).
- `C:\Agentes\agent-toolkit\` — 10 core + plugins modulares + `mise.toml`. **Não** `C:\Agentes\skills`.
- `C:\Agentes\bank-memory\` — L0/L1/L2 (`_template/`, `agent-toolkit/`, `inbox/`, `trajectories/`).
- `C:\Agentes\tools\` — Runtimes (`freellmapi`:3001, `omnibridge-mcp`, `cli-generator`, `bin/`, `agy-fast`, `agy-powertools`).
- `C:\Agentes\monitoring\token-tracker\tokens.db` + `freeapi.db` — Telemetria SQLite (`token_logger.py`).
- `C:\Agentes\monitoring\orchestrator\team_state.db` — Estado do Time IA (custo zero).
- `C:\Agentes\archive\` — Artefatos preservados fora dos repos (inclui `ddc-books/`).
- `C:\Projetos\` — Projetos + `AGENTS.md` synced (zero `athletics-hub`).

> **Fonte Única**: 10 core skills em `~/.gemini/config/skills.json`; plugins em `~/.gemini/config/plugins.json`, ativados/desativados direto na UI do Antigravity. Binários/MCP em `C:\Agentes\tools/`.

## 2. Padrões Invioláveis
- **Ponytail (`code-minimalist`)**: Menor diff completo; sem single-use ou abstrações especulativas. Loop: lint → testes → smoke → ratchet → diff/cred scan.
- **Human Writer (`human-writer`)**: Enciclopédico, sem buzzwords IA, verbos copulativos, sem paralelismos negativos, sentence case PT-BR.
- **LLM Router (`llm-router`)**: Antigravity segue como **cérebro** (decisão, arquitetura, edição, verificação final); delegue ao `FreeLLMAPI` (`:3001`, que sobe `agx` `:18080` e faz fallback → nuvem → Ollama) com `--compress stacked` tarefas de **volume/apoio** (`>200` linhas, logs, revisão/2ª opinião, rascunhos longos, testes/boilerplate, traduções; evite delegação obrigatória em tarefas curtas e prefira gate final único a revisões intermediárias):
  `python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."`
  FreeLLMAPI **nunca** parado auto (daemon compartilhado). Zero APIs pagas no orquestrador (`team`).
- **CLI-First**: CLI > MCP. MCP só bidirecional persistente (`omnibridge`).
- **Skill Onboarding**: Ver `agent-toolkit/references/onboarding-and-audit.md`: `skill-security` (`audit_with_freellmapi.py`/`skillspector`) → `SKILL.md` (`✂️` se >2KB)+`references/`+handoffs → `skill-triggers.json`+`skill-index.json` → `setup.ps1`, commit, push.
- **Memória L0/L1/L2 (`memory-engine`)**: Leia `.abstract.md` (L0) e `.overview.md` (L1) antes de L2. `ecosystem index-memory` atualiza; `ecosystem ratchet` valida.
- **Postura**: Opine, desafie; direto primeiro; discrição pessoal; sem boosters artificiais (`IMPORTANT`/`MUST`); **zero edição silenciosa de `AGENTS.md`**.

## 3. Contexto Sob Demanda (3 Camadas)
| Camada | Conteúdo | Tokens | Quando |
|---|---|---|---|
| **L0** | `AGENTS.md` (< 4 KB), metadados base | ~500 | Sempre |
| **L1** | `skill-index.json`, `skill-triggers.json`, L0/L1 `bank-memory` | ~200/skill | Ativar skill |
| **L2** | `references/*.md`, `scripts/`, `MEMORY.md` | Variável | Consulta explícita |

## 4. `ecosystem` CLI & Toolchain (`mise.toml`)
- CLI (`tools/cli-generator/scripts/ecosystem.py`): `audit`, `commit`, `review`, `distill`, `index-memory`, `recall`, `ratchet`, `lint`, `drift`, `sync`, `stats --tokens`, `server`, `net`, `docs`, `scholar`, `council`, `evals`, `team`.
- Toolchain: `agent-toolkit/mise.toml` (Python 3.12, Node 22, Rust 1.82). Auditoria: `python C:\Agentes\agent-toolkit\scripts\audit_ecosystem.py --quick`.

## 5. Segurança, Cache, Git
- Secrets: SOPS + Age (`.sops.yaml` em `agent-toolkit`, `tools`, `bank-memory`). Chave privada nunca vai ao Git.
- `.githooks/pre-commit` bloqueia `.env*`, `*secret*`, `*token*`, `service-account*.json`, `.session_email`, `*.key`.
- `hooks.json`: `PreToolUse` bloqueia `rm -rf /`, formatação, `--no-verify`, shutdown FreeLLMAPI e PDF > 20 MB sem `extract_doc.py`; `SessionStart` checa porta 3001.
- Repos `zNunSei/*` sem IDs Drive, paths hardcoded antigos ou creds. `sccache` global Rust; `tailscale serve` só tailnet.

## 6. Arquitetura Híbrida
| Camada | Repo/Local | Propósito |
|---|---|---|
| Skills & Regras | `zNunSei/agent-toolkit` (público) | 10 core + plugins modulares, `AGENTS.md`, `mise.toml` |
| Submódulos | `zNunSei/civil-suite` (`themes/`: 6 módulos), `zNunSei/windows-optimizer` | `plugins/` |
| Plugins Locais | `agent-toolkit/plugins/` | `dev-suite`(5), `video-studio`, `deep-research`, `web-extractor`, `office-suite`, `time-ia`, `memory-explorer`, `quota-watch` |
| Orquestração & Contexto | `llm-router/` + `code-minimalist/` | `team_orchestrator.py` (custo zero + SSE), `ctx_*.py` (FTS5), `semantic_recall.py`, `council_deliberate.py` |
| Runtimes/Bin | `zNunSei/tools` (público) | `freellmapi`, `omnibridge-mcp`, `cli-generator`, `bin/` |
| Memória | `zNunSei/bank-memory` (privado) | ADRs, projetos, mapa Drive, trajetórias |
| Docs/Entregas | Google Drive `Projetos` | Via `gdrive`/`gdocs`/`gsheets` |

**Sync**: Push `agent-toolkit`, `tools`, `bank-memory` (sem Syncthing/Restic/Rclone). Nova máquina: `mise install` + `.\setup.ps1` + `tools\freellmapi\.env`. Mapa Drive: `bank-memory/agent-toolkit/details/drive-map.md`.
