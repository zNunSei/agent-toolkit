# Workspace Master Guide (`C:\Agentes\AGENTS.md`)

## 1. Layout
- `C:\Agentes\AGENTS.md` — Regras (synced `setup.ps1`).
- `C:\Agentes\agent-toolkit\` — 10 core + 6 plugins (20 skills) + CLI. **Não** `C:\Agentes\skills`.
- `C:\Agentes\bank-memory\` — L0/L1/L2 (`_template/`, `agent-toolkit/`, `civil-core/`, `trajectories/`).
- `C:\Agentes\tools\` — Runtimes (`freellmapi`:3001, `omnibridge-mcp`, `bin/` ArtCraft, `obscura`, `rust-anything`, `cli-generator`, `video-assets`).
- `C:\Agentes\archive\` — Artefatos preservados.
- `C:\Projetos\` — Projetos + `AGENTS.md` synced.

> **Fonte Única**: Skills `~/.gemini/config/skills.json` (30). Binários/MCP em `C:\Agentes\tools/`.

---

## 2. Padrões Invioláveis

**A. Ponytail (`code-minimalist`)** — Menor diff completo. Sem single-use, abstrações especulativas. Loop: syntax/lint → testes → smoke → ratchet → git diff/cred scan.

**B. Human Writer (`human-writer`)** — Enciclopédico: sem buzzwords IA; verbos copulativos (`é/são/foi/tem`); sem paralelismos negativos; sentence case PT-BR.

**C. LLM Router (`llm-router`)** — Pesado → FreeLLMAPI (3001) + stacked:
```powershell
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."
```
FreeLLMAPI **nunca** parado auto (daemon compartilhado).

**D. CLI-First** — CLI > MCP. MCP só bidirecional persistente (OmniBridge).

**E. Skill Onboarding** — 1) `skill-governor` audit (rejeite `BLOCKED`); 2) Hub `SKILL.md` + `references/` + `## Integração automática (Handoffs)`; 3) Handoffs anti-loop; 4) `setup.ps1`, commit, push.

**F. Memória L0/L1/L2 (`memory-engine`)** — Leia `.abstract.md` (L0) e `.overview.md` (L1) antes de L2. `ecosystem index-memory` atualiza. Ratchet via `ecosystem ratchet`.

**G. Postura** — Opine, desafie; direto primeiro; discrição pessoal; **zero edição silenciosa de `AGENTS.md`**.

---

## 3. Contexto Sob Demanda (3 Camadas)

| Camada | Conteúdo | Tokens | Quando |
|---|---|---|---|
| **L0** | `AGENTS.md` enxuto, gatilhos 30 skills | ~500 | Sempre |
| **L1** | `skill-index.json`, L0/L1 `bank-memory` | ~200/skill | Ativar skill |
| **L2** | `references/*.md`, `scripts/`, `MEMORY.md` | Variável | Consulta explícita |

Princípios: Mínimo permanente; detalhe em refs; camadas memória; evite docs extensos; elimine dups (`archive/`).

---

## 4. `ecosystem` CLI
`audit`, `commit`, `review`, `distill`, `index-memory`, `recall`, `ratchet`, `lint`, `drift`, `sync`, `stats`, `server`, `net`, `docs`, `scholar`, `council`, `evals`.

---

## 5. CAD/BIM/GIS (`civil-suite` plugin)
`omnibridge` MCP desktop. Ative/desative nas Customizações Antigravity.

---

## 6. Segurança, Cache, Git
- Secrets: `.githooks/pre-commit` bloqueia `.env*`, `*secret*`, `*token*`, `service-account*.json`, `.session_email`.
- `PreToolUse` hook bloqueia `rm -rf /`, formatação, shutdown FreeLLMAPI.
- `.agents/` via `.git/info/exclude`.
- Repos `zNunSei/*` sem IDs Drive, paths hardcoded, creds.
- `sccache` global Rust. `tailscale serve` só tailnet autenticada.

---

## 7. Arquitetura Híbrida

| Camada | Repo/Local | Propósito |
|---|---|---|
| Skills & Regras | `zNunSei/agent-toolkit` (público) | 10 core + 6 plugins, `AGENTS.md`, CLI |
| Submódulos | `zNunSei/civil-suite`, `zNunSei/windows-optimizer` | `plugins/` |
| Plugins Locais | `agent-toolkit/plugins/` | `dev-suite`(5), `video-studio`(3), `deep-research`, `web-extractor`, `office-suite` |
| Runtimes/Bin | `zNunSei/tools` (público) | `freellmapi`, `omnibridge-mcp`, `bin/` |
| Memória | `zNunSei/bank-memory` (privado) | ADRs, projetos, mapa Drive, trajetórias |
| Docs/Entregas | Google Drive `Projetos` | Via `gdrive`/`gdocs`/`gsheets` |

**Sync**: Push `agent-toolkit`, `tools`, `bank-memory`. Duck → Issues `zNunSei/bank-memory`. Nova máquina: `tools\freellmapi\.env` com `FREELLMAPI_API_KEY`. Zero resíduos em `C:\Projetos\`. Log compacto: 1 linha/turno se skill/llm/rtk rodou.

**Mapa Drive**: `bank-memory/agent-toolkit/details/drive-map.md`.