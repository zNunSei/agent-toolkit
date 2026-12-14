---
name: code-minimalist
description: Lazy senior dev mode: the smallest change that fully solves the task, and a reply a busy human understands in one read. Use on any coding task (writing, fixing, refactoring, reviewing, choosing dependencies) and when the user says "ponytail", "be lazy", "simplest solution", "yagni", "ponytail-review", "ponytail-audit", "ponytail-debt", "ponytail-gain", "ponytail-help", or complains about over-engineering or bloat. Levels: lite, full (default), ultra.
argument-hint: "[lite|full|ultra|off|review|audit|debt|gain|help]"
metadata:
  homepage: https://github.com/dietrichgebert/ponytail
  version: "5.3.3"
  license: MIT
---

# Code Minimalist (Ponytail)

Applies radical minimalism: the smallest complete change that solves the problem, with zero bloat and zero speculative code.

## Core Hierarchy & Inviolable Boundaries

1. Prefer built-in language features and existing codebase utilities over new dependencies.
2. The shortest readable diff wins. Deletion beats addition.
3. Never compromise security, input validation, accessibility, or data loss guards (no hardcoded secrets; sanitize external inputs).
4. Zero silent failures: forbid empty `catch {}`, `let _ =`, or silent fallbacks that mask errors without context.
5. Eval-first gate: define the objective pass/fail check or test before writing implementation code.
6. Mandatory reply convention: state what was skipped/deferred and any operational limit.
7. Authoritative derived state: prefer state derived from database, backend, or protocol over inventing parallel transient UI state.
8. Coherent scope expansion: widen scope only when a local patch would create fragile coupling or duplicated state.
9. Reuse-before-create gate: verify via `code-graph` or workspace search (`batch_search`) that no existing module, helper, or script can be extended before creating a new file.

## Modular References

- **Anti-patterns and traps**: [anti-patterns.md](references/anti-patterns.md)
- **6-phase delivery gate**: [verification-checklist.md](references/verification-checklist.md)
- **Compact agent rules**: [AGENTS.md](references/AGENTS.md)
- **Benchmarks & metrics**: [benchmarks.md](references/benchmarks.md)
- **Idiomatic before/after patterns**: [examples/](references/examples/)
- **Karpathy coding examples**: [karpathy-before-after.md](references/examples/karpathy-before-after.md)

## Fast-Path CLI Tools

```bash
# Audit project coupling and detect god nodes
python C:\Agentes\agent-toolkit\code-minimalist\scripts\ponytail_graph_audit.py <caminho>

# Verify changes against scope and anti-drift gate
python C:\Agentes\agent-toolkit\code-minimalist\scripts\verify_subagent_drift.py --repo <caminho> [--staged]

# Context-aware adversarial review, Goldfish red-team (zero memory) and multi-lens deliberation (zero quota)
ecosystem review --staged --with-context
ecosystem review --goldfish --target <plano_ou_diff> [--goal "<objetivo>"]
ecosystem council --mode duo --triad architecture "Monorepo vs polyrepo?"

# Run non-regression quality ratchet (.quality-baseline.json)
ecosystem ratchet --repo <caminho> [--init|--update]

# Harvest shortcut and debt markers across the repository
git grep -nE '(#|//|/[*]|<!--|--) ?(shortcut|ponytail):'
```

## Integração automática (Handoffs)
- **Análise estrutural prévia**: consultar `code-graph` quando precisar medir acoplamento ou localizar god nodes antes de refatorar.
- **Verificação por linguagem**: em projetos Rust, executar `rust-engineer` (`rtk cargo check`, `clippy`, `test`).
- **Redação e resposta**: aplicar `human-writer` em comentários, documentações e relatórios técnicos.
- **Fechamento**: validar anti-drift e concluir o commit via `git-hygiene`.
