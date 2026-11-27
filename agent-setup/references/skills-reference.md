# Antigravity Skills Recommendations

Skills teach Antigravity specific workflows, procedures, domain knowledge, and script automations using **progressive disclosure**.

## Skill Structure

A skill is a directory containing at least `SKILL.md`:
```text
.agents/skills/<skill-name>/
├── SKILL.md              # Required: frontmatter + workflow documentation
├── scripts/              # Optional: helper executables or scripts
├── references/           # Optional: in-depth sub-guides, checklists, schemas
└── examples/             # Optional: sample code and expected outputs
```

### Discovery Paths:
1. Workspace: `.agents/skills/<skill_name>/SKILL.md` (or root `skills/<skill_name>/SKILL.md`)
2. Global: `~/.gemini/config/plugins/<plugin>/skills/` or `~/.gemini/config/skills/`

### Frontmatter Schema:
```yaml
---
name: my-skill
description: Concise, high-signal description explaining what the skill does and when Antigravity should activate it.
---
```

---

## High-Value Skills Tailored by Codebase

### 1. Database Migration Manager (`create-migration`)
**Signal**: Prisma, Drizzle, Alembic, Flyway, Knex, or TypeORM in dependencies.
- **Workflow**: Reads pending model changes, generates migration files, runs dry-run checks, updates schema documentation.
- **Supporting files**: Helper script to run migration tests or format SQL.

### 2. API Contract & Endpoint Tester (`api-endpoints`)
**Signal**: FastAPI, Express, NestJS, Go Gin, Spring Boot, or Next.js API routes.
- **Workflow**: Reads controller definitions, generates curl/http test cases, validates input schemas (Zod/Pydantic), and drafts OpenAPI updates.

### 3. Component Generator (`new-component`)
**Signal**: Design systems, React, Vue, Svelte, or Angular component libraries.
- **Workflow**: Scaffolds component, Storybook story, unit test (`.test.tsx`), and export index adhering to local project conventions.

### 4. PR Review & Pre-flight Checklist (`pr-check`)
**Signal**: Git repositories with CI workflows (GitHub Actions, GitLab CI).
- **Workflow**: Inspects `git diff origin/main`, runs linters, verifies tests, checks for uncommitted files, and formats a GitHub PR summary.

### 5. Automated E2E Test Generator (`gen-e2e`)
**Signal**: Playwright, Cypress, or Selenium detected.
- **Workflow**: Reads user flow descriptions, identifies UI selectors, generates reliable resilient test files following Page Object Model.
