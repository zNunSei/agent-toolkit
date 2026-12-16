# Anti-Patterns & Over-Engineering Traps

The goal of minimalist engineering is preventing premature complexity before it enters the codebase.

## Critical Anti-Patterns

### 1. Speculative Generality (YAGNI Violation)
- Building pluggable abstraction layers for components with only one implementation.
- Adding unused method parameters, config toggles, or extension hooks "just in case".
- Creating multi-layered inheritance trees where a single pure function suffices.

### 2. Bloated Dependencies
- Importing heavy NPM/Python packages for trivial operations (e.g. `left-pad`, `is-odd`, `moment.js` when native `Date` works).
- Pulling in full UI component frameworks when 30 lines of CSS solve the requirement.

### 3. Wrapper Proliferation
- Encapsulating native SDK calls in two or three intermediate adapter layers that merely pass arguments through.
- Creating repetitive boilerplate DTOs without domain logic.

### 4. Premature Optimization
- Implementing complex multi-tiered caching systems before identifying actual database bottlenecks.
- Asynchronous queuing mechanisms when synchronous execution finishes in milliseconds.

### 5. Harness Over-Scaffolding (Unhobbling)
- Redundant verification rituals (e.g., forcing re-reads after every edit) or per-tool-call reviewer agents; prefer a single final completion gate.
- Rigid step-by-step scripts or mandatory subagent delegation when a single capable agent with general tools (`shell`, `git`, `SQL`) solves it faster and cheaper.
- Spamming `IMPORTANT`/`MUST`/`CRITICAL` boosters or hiding real time/token limits instead of exposing them.

### 6. Code-First Without Spec (Spec-First)
- Jumping into multi-file edits on ambiguous features without a short written contract (goal, non-goals, acceptance check) causes drift and rework.
