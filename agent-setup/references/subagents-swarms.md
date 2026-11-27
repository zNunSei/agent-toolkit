# Antigravity Subagents & Swarms Reference

Antigravity natively provides flexible agent orchestration through `invoke_subagent`, `define_subagent`, `swarm`, and `run_workflow`.

## Architecture Options

| Mechanism | Description | Best For |
| :--- | :--- | :--- |
| **`invoke_subagent`** | Spawns a dedicated subagent with separate context (`research`, `browser`, `self`, or custom) | Focused single tasks, background research, browser testing, isolated checks |
| **`define_subagent`** | Dynamically registers a custom subagent type with specialized tools & prompt | Creating reusable specialized personas within a session |
| **`swarm`** | Coordinates a team of workers on a shared message board with assigned tasks | Multi-file refactors, parallel code review, large-scale migrations |
| **`run_workflow`** | Python workflow script orchestrating agents via code (`parallel`, `pipeline`, `phase`) | Structured multi-stage pipelines with programmatic aggregation |

---

## Recommended Subagents by Codebase Signal

### 1. Security & Compliance Auditor (`security-auditor`)
- **Signal**: Auth modules, cryptographic functions, payment processing (Stripe), sensitive data endpoints.
- **Role**: Scans diffs and files for OWASP Top 10 vulnerabilities, hardcoded secrets, injection vectors, and broken access controls.

### 2. Performance & Query Optimizer (`db-perf-reviewer`)
- **Signal**: Heavy ORM usage, complex SQL joins, high-traffic backend endpoints.
- **Role**: Analyzes N+1 query problems, missing indexes, unindexed foreign keys, and memory bloat.

### 3. UI Accessibility & Visual Checker (`a11y-browser-tester`)
- **Signal**: Client-side UI frameworks, design system libraries.
- **Role**: Uses the `browser` subagent to navigate local dev servers, verify WCAG compliance, check keyboard navigation, and capture screenshots.

### 4. Parallel Test Suite Fixer (`swarm` team)
- **Signal**: Large monorepo or test suite (>200 unit tests) with multiple failing suites.
- **Role**: Uses `swarm` to assign each failed test suite/file to a separate worker to isolate and fix failures in parallel.
