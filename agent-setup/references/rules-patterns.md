# Antigravity Rules Patterns (`GEMINI.md` / `AGENTS.md`)

Rules are persistent instructions, constraints, and guidelines that Antigravity agents follow automatically.

## How Rules Work in Antigravity

- **Hierarchical Discovery**: Antigravity walks up from the current working directory to the repository root (e.g. folder with `.git`). It automatically loads all `GEMINI.md` or `AGENTS.md` files found along the path.
- **Dedicated Rules Directory**: Rules can also be stored under `.agents/rules/*.md`.
- **Deduplication**: Files are deduplicated by resolved canonical path — even if referenced multiple times, a rule is only injected once per conversation turn.
- **Budget / Size Limit**: Each rule file has a limit of **24 KB (24,000 bytes)**. Keep rules focused and modular.

---

## Recommended Rule Types by Codebase Signal

### 1. Project Conventions & Architecture (`GEMINI.md` at root)
**Signal**: Any codebase needing unified coding standards, forbidden packages, or specific architectural patterns.
```markdown
# Project Guidelines

## Tech Stack & Architecture
- Next.js (App Router) + TypeScript + Tailwind CSS
- Data fetching must use Server Components or React Query; no raw `useEffect` fetches.
- Server Actions must validate payloads with Zod before mutating database.

## Quality & Style
- Prefer early returns and functional programming constructs.
- Run `npm run typecheck` before finishing tasks.
- Keep components under 150 lines; extract subcomponents to `components/ui/`.
```

### 2. Security & File Protection Rules
**Signal**: Projects with sensitive files (`.env`, credentials, secret configs).
```markdown
# Security Constraints

- NEVER output or echo secrets, API keys, or private certificates.
- NEVER edit `.env.production` or production migration scripts directly without explicit user instruction.
- All SQL queries must use parameterized queries or the Prisma ORM.
```

### 3. Subdirectory / Package Rules (Monorepos)
**Signal**: Monorepos (`apps/web`, `apps/api`, `packages/ui`).
Place a `GEMINI.md` inside `apps/web/` and another in `apps/api/`:
- `apps/web/GEMINI.md`: React & Tailwind guidelines.
- `apps/api/GEMINI.md`: Fastify / Express, DB connections, schema migration guidelines.

### 4. Testing & Verification Rules
**Signal**: Projects with strict TDD or mandatory unit testing.
```markdown
# Testing Requirements

- Whenever creating or modifying service logic in `src/services/`, create or update the corresponding `.spec.ts` test.
- Verify fixes by executing the specific test command: `npm test -- <path_to_test>`.
```
