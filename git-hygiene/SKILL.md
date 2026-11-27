---
name: git-hygiene
description: Automate git commits and hygiene following Conventional Commits, RTK token compression, Ponytail minimalism, and human-writer anti-slop principles. Inspects git diffs, detects accidental leaks of sensitive files, and creates clean, single-purpose commits.
---

# Git Hygiene

Automates git commits and repository hygiene with zero bloat, RTK token compression, sensitive file guards, and human-writer standards.

## Operating Principles

- **Security First**: Never stage or commit credentials, `.env` files, service account keys, or heavy binaries.
- **Anti-Slop Messages**: Direct, declarative commit titles without conversational fluff (*streamline*, *enhance*, *bolster*).
- **Atomic Changes**: One clear technical concern per commit.

## Modular References

- **Conventional commit rules and types**: [commit-standards.md](references/commit-standards.md)
- **Pre-commit security checklist**: [security-checklist.md](references/security-checklist.md)
- **Evidence hygiene & PII redaction**: [evidence-hygiene.md](references/evidence-hygiene.md)

## Fast-Path CLI Tools

```bash
# Generate AI conventional commit via local FreeLLMAPI (zero quota)
python C:\Projetos\agent-toolkit\git-hygiene\scripts\smart_commit.py

# Run pre-commit gate check on staged files
python C:\Projetos\agent-toolkit\git-hygiene\scripts\pre_commit_gate.py

# RTK-compressed git inspection
rtk git status
rtk git diff
```

## Integração automática (Handoffs)
- **Compressão e cota zero**: inspecionar diffs via `rtk` e gerar mensagens de commit via `llm-router` (`smart_commit.py`) seguindo `human-writer`.
- **Validação pré-commit**: para mudanças não triviais de código, verificar escopo e minimalismo com `code-minimalist` (`verify_subagent_drift.py`).
- **Pós-commit e memória**: após corrigir bugs complexos ou decisões arquiteturais, destilar o aprendizado com `memory-engine` (`distill_trajectory.py` / `ecosystem sync`).
