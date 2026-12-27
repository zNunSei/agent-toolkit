---
name: git-hygiene
description: Automação de commits limpos (Conventional Commits), checagem de vazamento de segredos e higiene de diffs seguindo Ponytail e anti-slop.
---

# Git Hygiene

Automates git commits and repository hygiene with zero bloat, RTK token compression, sensitive file guards, and human-writer standards.

## Operating Principles

- **Security First**: Never stage or commit credentials, `.env` files, service account keys, `supabase/.temp/`, or heavy binaries. If a user pastes a live token in chat, use it ephemerally if needed, never persist it in `.git/config`/files, and immediately advise revocation.
- **GitHub OAuth `workflow` Scope**: If pushing `.github/workflows/*` fails with missing `workflow` scope, split it into a separate commit/file so `main` deployments (e.g. Vercel) are not blocked.
- **Anti-Slop Messages**: Direct, declarative commit titles without conversational fluff (*streamline*, *enhance*, *bolster*).
- **Atomic Changes**: One clear technical concern per commit.

## Modular References

- **Conventional commit rules and types**: [commit-standards.md](references/commit-standards.md)
- **Pre-commit security checklist**: [security-checklist.md](references/security-checklist.md)
- **Evidence hygiene & PII redaction**: [evidence-hygiene.md](references/evidence-hygiene.md)

## Fast-Path CLI Tools

```bash
# Generate AI conventional commit via local FreeLLMAPI (zero quota)
python C:\Agentes\agent-toolkit\git-hygiene\scripts\smart_commit.py

# Run pre-commit gate check on staged files
python C:\Agentes\agent-toolkit\git-hygiene\scripts\pre_commit_gate.py

# RTK-compressed git inspection & CBM blast radius
rtk git status
rtk git diff
ecosystem impact --repo .
```

## Integração automática (Handoffs)
- **Compressão e cota zero**: inspecionar diffs via `rtk` e gerar mensagens de commit via `llm-router` (`smart_commit.py`) seguindo `human-writer`.
- **Validação pré-commit**: para mudanças não triviais de código, verificar escopo e minimalismo com `code-minimalist` (`verify_subagent_drift.py`).
- **Pós-commit e memória**: após corrigir bugs complexos ou decisões arquiteturais, destilar o aprendizado com `memory-engine` (`distill_trajectory.py` / `ecosystem sync`).
