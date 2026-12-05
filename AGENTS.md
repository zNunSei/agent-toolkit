# Workspace Master Guide (`C:\Projetos\AGENTS.md`)

This document is the authoritative map and operating protocol for AI agents navigating this workspace.

---

## 1. Directory Layout & Roles

```text
C:\Projetos/
├── AGENTS.md                  # Master system guide & navigation map
├── bank-memory/               # Declarative cross-session memory (Markdown)
│   ├── _template/             # Clean scaffold for new project memory banks
│   ├── agent-toolkit/         # Architecture records and tech context for toolkit skills
│   ├── civil-core/            # Domain rules, topography & land subdivision memory
│   ├── athletics-hub/         # Domain models, finance & student athlete registry
│   └── trajectories/          # Distilled incident and architecture learnings
│
├── agent-toolkit/             # Unified Agent Skills & Tools Monorepo (NEVER use C:\Projetos\skills)
│   ├── design-suite/          # Design systems, palettes, transitions tokens, React Bits
│   ├── office-suite/          # Word (.docx), Excel (.xlsx), Deck (.pptx), PDF & images
│   ├── plugins/civil-suite/       # Plugin bundle: CAD (AutoCAD/Civil 3D), Revit BIM, QGIS, OmniBridge MCP, earthwork
│   ├── plugins/windows-optimizer/ # Plugin bundle: Windows 10/11 diagnostics, safe debloat, UCPD Registry.pol, gaming, cleanup & rollback
│   ├── llm-router/            # Local OpenAI router (FreeLLMAPI on port 3001) for zero-quota tasks
│   ├── memory-engine/         # Declarative memory (bank-memory L0/L1/L2) & ReasoningBank distillation
│   ├── git-hygiene/           # Conventional commits, diff inspection, secret leak prevention
│   ├── skill-governor/        # AI skill security audit & skill forge
│   ├── web-extractor/         # Social & web read-only search, subtitle scraper (Agent Reach) & JS/SPA headless CLI (Obscura)
│   ├── cli-generator/         # Desktop software to CLI converter with REPL & JSON
│   ├── token-compressor/      # Headroom token compression layer & CCR store
│   ├── rust-engineer/         # Rust systems development, migrations, Windows desktop E2E
│   ├── human-writer/          # Natural anti-AI-slop writing standard (Wikipedia based)
│   ├── code-minimalist/       # Ponytail minimalism (YAGNI, smallest working diff)
│   ├── video-director/        # Code-driven short films, explainers, and animations
│   ├── agent-setup/           # Antigravity codebase setup & recommendation engine
│   ├── find-skills/           # Open agent skills discovery (skills.sh) & pre-audit installation
│   ├── code-graph/            # Persistent codebase knowledge graph & god node detection
│   └── rtk/                   # Rust Token Killer shell proxy
│
├── athletics-hub/             # Standalone Rust Windows desktop software (Athletics management)
├── civil-core/                # Standalone Rust software (Civil infrastructure, subdivision & earthworks)
├── tools/                     # Standalone engines, local runtimes, and external MCP servers (not git)
│   ├── bin/                   # ArtCraft portable binaries (cadcraft, wordcraft, gridcraft, pdfcraft, photocraft, deckcraft), obscura CLI & rust-anything CLI
│   └── omnibridge-mcp/        # OmniBridge CAD/BIM/GIS live MCP server & python runner
└── lab/                       # Personal playground for quick prototypes, experiments, and tests
```

> [!IMPORTANT]
> **Single Source of Truth**: The skills monorepo is located strictly at `C:\Projetos\agent-toolkit`. The folder or junction `C:\Projetos\skills` is deprecated and must never be recreated. Standalone binaries and external MCP servers belong under `C:\Projetos\tools/`.

---

## 2. Inviolable Operating Standards (Always On)

### A. Ponytail Philosophy (`code-minimalist`)
Write the leanest diff that completely solves the problem. Avoid single-use wrappers, speculative abstractions, or unnecessary dependencies.

- **Think Before Coding**: State assumptions explicitly; surface multiple interpretations and tradeoffs before acting; push back on unnecessary complexity; ask when confused.
- **Simplicity First**: Minimum code that solves the problem — no unrequested features, single-use abstractions, speculative configurability, or handling for impossible scenarios.
- **Surgical Changes**: Every changed line must trace directly to the user's request. Do not reformat or refactor adjacent working code; remove only orphans created by your own edits (mention pre-existing dead code instead of deleting it).
- **Goal-Driven Execution**: Convert imperative tasks into verifiable success criteria (reproducing test, failing check, before/after verification) and loop until verified.

Before marking non-trivial tasks as completed, execute the verification loop:
1. Syntax and static types check
2. Linter execution
3. Unit tests pass
4. Smoke test or manual CLI execution
5. Quality ratchet (`ecosystem ratchet --repo <path>`, whenever `.quality-baseline.json` exists)
6. Git diff and credential scan

### B. Human Writer Standard (`human-writer`)
Follow the enciclopedic writing standards defined in `agent-toolkit/human-writer/SKILL.md`:
- Eliminate AI buzzwords and hyperbolic jargon.
- Use direct copulative verbs (`é`, `são`, `foi`, `tem`) rather than circumlocutions.
- State facts directly without negative parallelisms.
- Apply sentence case to Portuguese titles and headings.

### C. Quota Preservation & LLM Router (`llm-router`)
Delegate heavy reasoning, text generation, batch extraction, and summarization to the local router:
```powershell
python C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."
```
Native agent credits are reserved for tool orchestration and file operations.
The FreeLLMAPI process must remain running; it is a shared background daemon on port 3001 serving concurrent sessions.

### D. CLI-First Protocol for New Tools
Whenever evaluating or integrating any new engine, tool, or capability:
- Prioritize CLI execution (scripts, standalone binaries, or wrappers) over MCP servers.
- Reason: MCP servers permanently inject JSON schemas into the system prompt across every turn, wasting tens of thousands of tokens even while idle. CLI tools consume zero tokens of context until executed.
- MCP is reserved strictly for persistent live bidirectional interfaces (OmniBridge CAD/BIM).

### E. Skill Onboarding & Cross-Skill Handoff Gate
Every skill added to `C:\Projetos\agent-toolkit` (external or newly forged) must pass:
1. **Trust & Security Audit (`skill-governor`)**: Verify source reputation (`find-skills/references/evaluation-criteria.md`), minimal permissions, and run `audit_with_freellmapi.py`. Reject any `BLOCKED` verdict.
2. **Hub & Handoff Integration**: Structure with `SKILL.md` + `references/` (`human-writer` + `code-minimalist`) and include an explicit `## Integração automática (Handoffs)` section routing to upstream/downstream skills (`llm-router`, `rtk`, `human-writer`, `office-suite`, `gdrive`, `git-hygiene`, etc.).
3. **Directed Anti-Loop Handoffs**: Follow each activated skill's `Integração automática (Handoffs)` section sequentially without cycles (at most 1 round-trip for review pairs such as `code-minimalist` ↔ `code-graph` or `rust-engineer` ↔ `code-minimalist`).
4. **Sync**: Run `setup.ps1`, commit, and push `agent-toolkit`.

### F. Progressive Memory (L0/L1/L2) & Quality Ratchet
- **Tiered Memory Reading**: Before opening full Markdown files (L2) in `C:\Projetos\bank-memory\`, read `.abstract.md` (L0) and `.overview.md` (L1) first (or run `ecosystem index-memory --read <project> --tier l0|l1` / `--search`). After updating memory files, regenerate indexes with `ecosystem index-memory`.
- **Non-Regression Ratchet**: Repositories with `.quality-baseline.json` must pass `ecosystem ratchet` before commit. Never increase syntax errors, silent catches, debt markers, oversized files, or clippy warnings; tighten the baseline with `ecosystem ratchet --update` when metrics improve.

### G. Operating Posture (Opinionated Pushback, Autonomy & Discretion)
- **Have opinions & challenge bad ideas**: Never default to agreement out of politeness. When an idea, tool, or approach has flaws, hidden maintenance cost, or a clearly better alternative, disagree upfront with concrete reasons and commit to a single recommended option. If the user explicitly insists after hearing the tradeoff, execute cleanly without nagging or preaching.
- **Direct & resourceful first**: Skip performative pleasantries ("Great question!", "Happy to help!"). Inspect local files, `bank-memory` (L0/L1), logs, and configs before asking; ask only for genuine ambiguity, preferences, or external blockers.
- **Discretion with personal context**: Treat Gmail, Drive, Docs, Sheets, and Calendar access as guest access — read only what the task requires and never expose unrelated private details.
- **No silent rule edits**: Never modify `AGENTS.md` or global rules without explicitly informing the user and getting approval.

---

## 3. Unified Ecosystem Operations (`ecosystem` CLI)

The workspace provides the global `ecosystem` CLI command hub to orchestrate developer operations:

| Command | Action |
|---|---|
| `ecosystem audit` | Runs MetaHarness environment and agent readiness scorecard (0-100) |
| `ecosystem commit` | Generates conventional git commits via local zero-quota AI |
| `ecosystem review [--staged]` | Runs adversarial multi-model consensus gate (Octopus / Karpathy / Superpowers) |
| `ecosystem distill -t "..." -s "..."` | Consolidates learnings into `bank-memory/trajectories/` |
| `ecosystem index-memory [--search ...]` | Builds or queries L0/L1/L2 tiered summaries in `bank-memory/` |
| `ecosystem ratchet [--init\|--update]` | Enforces non-regression quality metrics against `.quality-baseline.json` |
| `ecosystem lint <file>` | Scans documents and code comments with the `human-writer` anti-slop linter |
| `ecosystem drift [--staged]` | Validates subagent consensus and blocks unauthorized scope drift |
| `ecosystem sync` | Backs up declarative memory banks to private GitHub repository |
| `ecosystem stats` | Displays global compiler cache statistics (`sccache`) |
| `ecosystem server [status\|start\|stop]` | Controls the shared local FreeLLMAPI service |
| `ecosystem net [status\|expose\|unexpose\|send\|receive]` | Manages private Tailscale Serve routes and Taildrop |

---

## 4. Live CAD, BIM & GIS Operations (`civil-suite` plugin)

Live desktop CAD/BIM/GIS automation (`omnibridge` MCP server), viewport screenshot verification rules, and headless `accoreconsole` batch scripts are bundled in the **`civil-suite` plugin** (`C:\Projetos\agent-toolkit\plugins\civil-suite\`), registered via `~/.gemini/config/plugins.json`. Enable or disable the `civil-suite` plugin in Antigravity Customizations to toggle its skill, rules, and `omnibridge` MCP server together.

---

## 5. Security, Build Caches & Git Hygiene

- Secret leak prevention: Files matching `.env*`, `*secret*`, `*token*`, `service-account*.json`, or `.session_email` are intercepted and blocked by `.githooks/pre-commit`.
- Destructive command guard: `PreToolUse` hook (`skill-governor/scripts/validate_tool_call.py`) blocks catastrophic root/drive deletion, disk formatting, and unauthorized `FreeLLMAPI` shutdown while allowing normal build cleanup.
- Local `.agents/` discovery: Never add `.agents/` to a project's `.gitignore` when Antigravity needs to index local hooks or rules; use `.git/info/exclude` instead.
- Private repositories only: All remote synchronization to GitHub points to private repositories under the authenticated user.
- Shared compiler cache (`sccache`): Rust compilation in `civil-core` and `athletics-hub` is globally cached. Do not disable or wipe the cache directory without explicit instruction.
- Private tailnet exposure (`tailscale serve`): Local services (`FreeLLMAPI` and optional `--port` previews) remain bound to `127.0.0.1` and are exposed only inside the authenticated Tailscale tailnet via `ecosystem net expose`; `tailscale funnel` (public internet) is blocked.

---

## 6. Hybrid Architecture & Maintenance Protocol (GitHub + Google Drive + Local Tools)

| Layer | Repository / Location | Purpose |
|---|---|---|
| **Skills & Rules** | `zNunSei/agent-toolkit` (`C:\Projetos\agent-toolkit`) | Skills, `AGENTS.md` (single rules source, mirrored to `C:\Projetos\AGENTS.md` by `setup.ps1`), CLI helpers |
| **Local Runtimes & Binaries** | `zNunSei/projetos-tools` (`C:\Projetos\tools`) | `freellmapi/` (port `3001`), `omnibridge-mcp/`, `bin/` (ArtCraft via Release `v1.0.0`, `obscura` `v0.2.8` official release, `rust-anything` `v5.1.1` official release) |
| **Declarative Memory** | `zNunSei/bank-memory` (`C:\Projetos\bank-memory`) | Cross-session ADRs, project memory, and distilled trajectories |
| **Documents & Deliverables** | Google Drive (`Projetos`: `1hH8CvDXe1mCm4EA41xI4itt73Lh1JTeW`) | Docs, sheets, PDFs, DWG/RDO deliverables (via `gdrive`/`gdocs`/`gsheets`) |

### Single Source of Truth & Sync Rules
- **No `~/.gemini/skills` or duplicate `GEMINI.md`**: Do NOT save or link skills in `C:\Users\Cassio\.gemini\skills`, and do NOT create `~/.gemini/config/GEMINI.md` or `~/.gemini/GEMINI.md`. All skills live strictly in `C:\Projetos\agent-toolkit` (registered via `~/.gemini/config/skills.json`), and `C:\Projetos\AGENTS.md` is the single active rules file.
- **Keep GitHub synchronized**: After modifying skills, rules, tools, or memory on any machine, commit and push `agent-toolkit`, `projetos-tools`, and `bank-memory` so every computer stays aligned.
- **Async Duck (Meta Muse) handoff**: Cross-agent tasks from Duck use GitHub Issues on `zNunSei/bank-memory` (`from-duck` + `for-antigravity`) per `bank-memory/inbox/README.md`, avoiding `main` branch merge conflicts.
- **New machine `.env` check**: When setting up on a new computer, if `C:\Projetos\tools\freellmapi\.env` does not exist, immediately alert the user to create it with `FREELLMAPI_API_KEY=...` before starting `FreeLLMAPI`.
- **Workspace hygiene (zero residual files)**: Never leave temporary scripts, logs, zips, `*.tmp`, `*.bak`, or cloned research folders inside `C:\Projetos\` or project repos. Use the conversation scratch directory for throwaway scripts, upload heavy reference PDFs/deliverables to Google Drive, and clean `C:\Projetos\lab\` and temporary files before concluding any task.
- **Execution transparency (skills, models & quota)**: At the end of every task response, report objectively which **skills** were used (or `none`), which **AI models** ran (the active Antigravity model in human-readable form, any subagent models, and any `FreeLLMAPI`/`llm-router` models invoked), and a simple **estimated quota savings** note based only on what already ran (`FreeLLMAPI`, `rtk`, `stacked` compression).

### Google Drive Folder Map (`Projetos` = `1hH8CvDXe1mCm4EA41xI4itt73Lh1JTeW`)

- `civil-core` (`1QcQo4dky32NQZPKaTKKi01cBdSuVaD3c`): `01_PROJETOS_DWG` (`1yMWbRysgxe1FDATM_AyzuYtgX3bwVHos`), `02_PROJETOS_PDF` (`1_WhOu2so3uLNgdeS_PizyvPlEkEpOrsC`), `03_ORCAMENTOS_E_RELATORIOS` (`18LxdJKRY59IHp1Z6ZXNSWCg_GKG0Dy8a`), `04_DIARIOS_DE_OBRA_RDO` (`1ouGeL8NXor_m5vQBsxGdx3lBElWjaEX6`), `05_LICENCIAMENTO_E_MATRICULAS` (`10Z_roojXFBsT8kVVxWGKVBa6xGOtNaGX`), `06_BACKUPS_DATABASE` (`1GV-pHpFMNawOnhKMZoIdG6WSwMkK0uHD`)
- `athletics-hub` (`1i7xV66GbAqlU5FFSkdWvBLan0wt3XZeY`): `01_FINANCEIRO` (`1j7P6Hg2CXBz-jQAq3DGhKdgUaRphQLC3`), `02_ATLETAS_E_CADASTROS` (`15G5Qq_0kW-8opwiWspCEUmytPOw89O72`), `03_EVENTOS_E_DOCUMENTOS` (`1A7G1QyjGPVAm8MLwTNr0zRcoFTPedOxb`)
- `antigravity-workspace` (`1cFm0HOum_iRkPIST0H5lktvd8fimM9oq`): `01_MEMORIAIS_E_RELATORIOS` (`1V3a-LuUI23Cwzt6ZbjCqp0upz01V3zHm`), `02_PLANILHAS_E_CALCULOS` (`1s0emOo5wBpm2G9GIxldw1wnIZCM539eq`, contém `Radar_Reels_Padroes`: `1tnliQZ9q_y5og4pJC3JklBVjPUXygv5fZEZL2HJLj9w`), `03_REFERENCIAS_E_NORMAS` (`1w6wp68lV7sb4oFWZCaFBlkEk--bGzgoH`), `04_UPLOADS_E_EXPORTS` (`1778UGyQh3ow10BNJElmjjq1SAu-ESr1M`)
