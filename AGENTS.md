# Workspace Master Guide (`C:\Agentes\AGENTS.md`)

## 1. Layout
- `AGENTS.md`: L0 (< 4 KB), sincronizado via `setup.ps1` para `C:\Agentes\` e `C:\Projetos\`.
- `agent-toolkit\`: 11 core skills + plugins modulares + `mise.toml`. Sem `C:\Agentes\skills`.
- `bank-memory\`: L0/L1/L2 (`_template/`, `agent-toolkit/`, `inbox/`, `trajectories/`).
- `tools\`: `freellmapi`:3001, `agx`:18080, `omnibridge-mcp`, `cli-generator`, `gemini-app2api`, `bin/`.
- Telemetria: `monitoring/{token-tracker/tokens,memory-index/semantic,orchestrator/team_state}.db`, `tools/freellmapi/server/data/freeapi.db`.
- `archive\`: `ddc-books/`, `legacy-rules/`. `C:\Projetos\`: projetos + `AGENTS.md` (zero `athletics-hub`).
- **Fonte única**: core em `~/.gemini/config/skills.json`; plugins em `plugins.json` e `plugins/`.

## 2. Padrões invioláveis
- **Strategic Mirror (`strategic-mirror`)**: Zero complacência e sem bajulação; desafie premissas, exponha pontos cegos, autoengano e custo de oportunidade. Confronte com fatos/memória, seja proativo propondo opções melhores e feche críticas com plano priorizado. Direto primeiro; discrição pessoal; zero edição silenciosa de `AGENTS.md`.
- **Ponytail (`code-minimalist`)**: Menor diff completo; sem abstrações especulativas. Loop: lint → testes → smoke → ratchet → scan.
- **Human Writer (`human-writer`)**: Direto, sem clichês de IA, verbos copulativos, sem paralelismos negativos, sentence case PT-BR.
- **LLM Router (`llm-router`)**: Antigravity decide/edita/verifica; delegue volume (`>200`L, logs, 2ª opinião, rascunhos, traduções) ao `FreeLLMAPI` (`:3001`, fallback `agx`:18080 → nuvem → Ollama):
  `python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."`
  Nunca pare `FreeLLMAPI`. Zero APIs pagas no `team`.
- **CLI-First**: Prefira CLI/scripts locais; use MCP só com ganho real (`agy-fast`, `context7`, `agy-gemini-app`, `omnibridge`).
- **Skills**: `skill-security` → `SKILL.md` + `references/` + handoffs → `skill-triggers.json` + `skill-index.json` → `setup.ps1`.
- **Memória (`memory-engine`)**: Leia `.abstract.md` e `.overview.md` antes de L2. `ecosystem index-memory` / `ratchet`.

## 3. Camadas de contexto
- **L0 (~950 tok)**: `AGENTS.md` (< 4 KB) + metadados base.
- **L1 (~200 tok/skill)**: `skill-index.json`, `skill-triggers.json`, `.abstract.md`/`.overview.md`.
- **L2 (sob demanda)**: `references/*.md`, `scripts/`, `MEMORY.md`.

## 4. `ecosystem` CLI e toolchain
- `tools/cli-generator/scripts/ecosystem.py`: `audit`, `commit`, `review`, `distill`, `index-memory`, `recall`, `ratchet`, `lint`, `drift`, `sync`, `stats --tokens`, `server`, `net`, `docs`, `scholar`, `council`, `evals`, `team`.
- Toolchain: `agent-toolkit/mise.toml`. Auditoria: `python C:\Agentes\agent-toolkit\scripts\audit_ecosystem.py --quick`.

## 5. Segurança, cache e Git
- Secrets: SOPS + Age (`.sops.yaml` em `agent-toolkit`, `tools`, `bank-memory`). Chave privada fora do Git.
- `.githooks/pre-commit`: bloqueia `.env*`, `*secret*`, `*token*`, `service-account*.json`, `.session_email`, `*.key`.
- `hooks.json`: `PreToolUse` bloqueia `rm -rf /`, formatação, `--no-verify`, stop `FreeLLMAPI` e PDF > 20 MB sem `extract_doc.py`; `SessionStart` checa `:3001`.
- Repos `zNunSei/*` sem IDs Drive, paths legados ou creds. `sccache` global Rust; `tailscale serve` só tailnet.

## 6. Arquitetura híbrida
- `zNunSei/agent-toolkit` (público): 11 core + plugins (`civil-suite`, `windows-optimizer`, `dev-suite`, `dev-qa`, `media-studio`, `media-growth`, `deep-research`, `web-extractor`, `office-suite`, `time-ia`, `memory-explorer`, `quota-watch`, `anatomy`).
- `zNunSei/tools` (público): `freellmapi`, `agx`, `omnibridge-mcp`, `cli-generator`, `gemini-app2api`, `bin/`.
- `zNunSei/bank-memory` (privado): ADRs, projetos, mapa Drive (`agent-toolkit/details/drive-map.md`), trajetórias.
- Google Drive `Projetos`: entregas via `gdrive`/`gdocs`/`gsheets`. Push sem Syncthing/Restic/Rclone.
