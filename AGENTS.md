# Workspace Master Guide (`C:\Agentes\AGENTS.md`)

This document is the authoritative map and operating protocol for AI agents navigating this workspace.

---

## 1. Directory Layout & Roles

- `C:\Agentes\AGENTS.md` — Master guide & rules (synced from `agent-toolkit\AGENTS.md` via `setup.ps1`).
- `C:\Agentes\agent-toolkit\` — Unified skills & plugins monorepo (`plugins/civil-suite`, `plugins/dev-suite`, `plugins/video-studio`, `plugins/windows-optimizer`). **Never** recreate `C:\Agentes\skills`.
- `C:\Agentes\bank-memory\` — Declarative cross-session memory (`_template/`, `agent-toolkit/`, `civil-core/`, `athletics-hub/`, `trajectories/`).
- `C:\Agentes\tools\` — Standalone runtimes (`freellmapi/` port `3001`, `omnibridge-mcp/`, `bin/` ArtCraft, `obscura`, `rust-anything`).
- `C:\Projetos\` — User projects (`civil-core/`, `athletics-hub/`, `Atletica/`, `UTFPR/`, synced `AGENTS.md`).

> [!IMPORTANT]
> **Single Source of Truth**: Skills live strictly in `C:\Agentes\agent-toolkit` (registered in `~/.gemini/config/skills.json`). Standalone binaries and external MCP servers belong under `C:\Agentes\tools/`.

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
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."
```
Native agent credits are reserved for tool orchestration and file operations.
The FreeLLMAPI process must remain running; it is a shared background daemon on port 3001 serving concurrent sessions.

### D. CLI-First Protocol for New Tools
Whenever evaluating or integrating any new engine, tool, or capability:
- Prioritize CLI execution (scripts, standalone binaries, or wrappers) over MCP servers.
- Reason: MCP servers permanently inject JSON schemas into the system prompt across every turn, wasting tens of thousands of tokens even while idle. CLI tools consume zero tokens of context until executed.
- MCP is reserved strictly for persistent live bidirectional interfaces (OmniBridge CAD/BIM).

### E. Skill Onboarding & Cross-Skill Handoff Gate
Every skill added to `C:\Agentes\agent-toolkit` (external or newly forged) must pass:
1. **Trust & Security Audit (`skill-governor`)**: Verify source reputation (`find-skills/references/evaluation-criteria.md`), minimal permissions, and run `audit_with_freellmapi.py`. Reject any `BLOCKED` verdict.
2. **Hub & Handoff Integration**: Structure with `SKILL.md` + `references/` (`human-writer` + `code-minimalist`) and include an explicit `## Integração automática (Handoffs)` section routing to upstream/downstream skills (`llm-router`, `rtk`, `human-writer`, `office-suite`, `gdrive`, `git-hygiene`, etc.).
3. **Directed Anti-Loop Handoffs**: Follow each activated skill's `Integração automática (Handoffs)` section sequentially without cycles (at most 1 round-trip for review pairs such as `code-minimalist` ↔ `code-graph` or `rust-engineer` ↔ `code-minimalist`).
4. **Sync**: Run `setup.ps1`, commit, and push `agent-toolkit`.

### F. Progressive Memory (L0/L1/L2) & Quality Ratchet
- **Tiered Memory Reading**: Before opening full Markdown files (L2) in `C:\Agentes\bank-memory\`, read `.abstract.md` (L0) and `.overview.md` (L1) first (or run `ecosystem index-memory --read <project> --tier l0|l1` / `--search`). After updating memory files, regenerate indexes with `ecosystem index-memory`.
- **Non-Regression Ratchet**: Repositories with `.quality-baseline.json` must pass `ecosystem ratchet` before commit. Never increase syntax errors, silent catches, debt markers, oversized files, or clippy warnings; tighten the baseline with `ecosystem ratchet --update` when metrics improve.

### G. Operating Posture (Opinionated Pushback, Autonomy & Discretion)
- **Have opinions & challenge bad ideas**: Never default to agreement out of politeness. When an idea, tool, or approach has flaws, hidden maintenance cost, or a clearly better alternative, disagree upfront with concrete reasons and commit to a single recommended option. If the user explicitly insists after hearing the tradeoff, execute cleanly without nagging or preaching.
- **Direct & resourceful first**: Skip performative pleasantries ("Great question!", "Happy to help!"). Inspect local files, `bank-memory` (L0/L1), logs, and configs before asking; ask only for genuine ambiguity, preferences, or external blockers.
- **Discretion with personal context**: Treat Gmail, Drive, Docs, Sheets, and Calendar access as guest access — read only what the task requires and never expose unrelated private details.
- **No silent rule edits**: Never modify `AGENTS.md` or global rules without explicitly informing the user and getting approval.

---

## 3. Unified Ecosystem Operations (`ecosystem` CLI)

Run `ecosystem --help` (or `python C:\Agentes\agent-toolkit\cli-generator\scripts\ecosystem.py --help`) for subcommands: `audit`, `commit`, `review`, `distill`, `index-memory`, `ratchet`, `lint`, `drift`, `sync`, `stats`, `server`, `net`.

---

## 4. Live CAD, BIM & GIS Operations (`civil-suite` plugin)

Live desktop CAD/BIM/GIS automation (`omnibridge` MCP server), viewport screenshot verification rules, and headless `accoreconsole` batch scripts are bundled in the **`civil-suite` plugin** (`C:\Agentes\agent-toolkit\plugins\civil-suite\`), registered via `~/.gemini/config/plugins.json`. Enable or disable the `civil-suite` plugin in Antigravity Customizations to toggle its skill, rules, and `omnibridge` MCP server together.

---

## 5. Security, Build Caches & Git Hygiene

- Secret leak prevention: Files matching `.env*`, `*secret*`, `*token*`, `service-account*.json`, or `.session_email` are intercepted and blocked by `.githooks/pre-commit`.
- Destructive command guard: `PreToolUse` hook (`skill-governor/scripts/validate_tool_call.py`) blocks catastrophic root/drive deletion, disk formatting, and unauthorized `FreeLLMAPI` shutdown while allowing normal build cleanup.
- Local `.agents/` discovery: Never add `.agents/` to a project's `.gitignore` when Antigravity needs to index local hooks or rules; use `.git/info/exclude` instead.
- Repository visibility policy: Public repositories (`zNunSei/agent-toolkit`, `zNunSei/civil-suite`, `zNunSei/windows-optimizer`, `zNunSei/tools`) must never contain personal Google Drive IDs, hardcoded user home paths, or credentials. Personal/client repositories (`zNunSei/bank-memory`, `zNunSei/athletics-hub`, `zNunSei/civil-core`) stay strictly private.
- Shared compiler cache (`sccache`): Rust compilation in `civil-core` and `athletics-hub` is globally cached. Do not disable or wipe the cache directory without explicit instruction.
- Private tailnet exposure (`tailscale serve`): Local services (`FreeLLMAPI` and optional `--port` previews) remain bound to `127.0.0.1` and are exposed only inside the authenticated Tailscale tailnet via `ecosystem net expose`; `tailscale funnel` (public internet) is blocked.

---

## 6. Hybrid Architecture & Maintenance Protocol (GitHub + Google Drive + Local Tools)

| Layer | Repository / Location | Purpose |
|---|---|---|
| **Skills & Rules** | `zNunSei/agent-toolkit` (`C:\Agentes\agent-toolkit`, public) | Skills, `AGENTS.md` (single rules source, mirrored to `C:\Projetos\AGENTS.md` by `setup.ps1`), CLI helpers |
| **Plugin Submodules** | `zNunSei/civil-suite` & `zNunSei/windows-optimizer` (public) | Mounted under `agent-toolkit/plugins/civil-suite` and `agent-toolkit/plugins/windows-optimizer` |
| **Local Runtimes & Binaries** | `zNunSei/tools` (`C:\Agentes\tools`, public) | `freellmapi/` (port `3001`), `omnibridge-mcp/`, `bin/` (ArtCraft via Release `v1.0.0`, `obscura` `v0.2.8` official release, `rust-anything` `v5.1.1` official release) |
| **Declarative Memory** | `zNunSei/bank-memory` (`C:\Agentes\bank-memory`, private) | Cross-session ADRs, project memory, private Drive folder map, and distilled trajectories |
| **Documents & Deliverables** | Google Drive (`Projetos`) | Docs, sheets, PDFs, DWG/RDO deliverables (via `gdrive`/`gdocs`/`gsheets`; IDs in private `bank-memory`) |

### Single Source of Truth & Sync Rules
- **No `~/.gemini/skills` or duplicate `GEMINI.md`**: Do NOT save or link skills in `~/.gemini/skills`, and do NOT create `~/.gemini/config/GEMINI.md` or `~/.gemini/GEMINI.md`. All skills live strictly in `C:\Agentes\agent-toolkit` (registered via `~/.gemini/config/skills.json`), and `C:\Projetos\AGENTS.md` is the single active rules file.
- **Keep GitHub synchronized**: After modifying skills, rules, tools, or memory on any machine, commit and push `agent-toolkit` (and submodules `civil-suite` / `windows-optimizer` when changed), `tools`, and `bank-memory` so every computer stays aligned.
- **Async Duck (Meta Muse) handoff**: Cross-agent tasks from Duck use GitHub Issues on `zNunSei/bank-memory` (`from-duck` + `for-antigravity`) per `bank-memory/inbox/README.md`, avoiding `main` branch merge conflicts.
- **New machine `.env` check**: When setting up on a new computer, if `C:\Agentes\tools\freellmapi\.env` does not exist, immediately alert the user to create it with `FREELLMAPI_API_KEY=...` before starting `FreeLLMAPI`.
- **Workspace hygiene (zero residual files)**: Never leave temporary scripts, logs, zips, `*.tmp`, `*.bak`, or cloned research folders inside `C:\Projetos\` or project repos. Use the conversation scratch directory for throwaway scripts, upload heavy reference PDFs/deliverables to Google Drive, and clean temporary files before concluding any task.
- **Execution transparency (compact)**: Only when a skill, subagent, `FreeLLMAPI`, or measured compression (`Headroom`/`rtk`/stacked) runs in the turn, append a single compact line at the end reporting: skills used, extra models invoked (subagents / `FreeLLMAPI`), and real measured savings (`-X%` / `N tokens`) when available — never invent estimates, and omit the line completely when none of these ran.

### Google Drive Folder Map
Personal Google Drive folder and spreadsheet IDs (`Projetos`, `civil-core`, `athletics-hub`, `antigravity-workspace`) are stored in the private `bank-memory` repository: `C:\Agentes\bank-memory\agent-toolkit\details\drive-map.md`.
