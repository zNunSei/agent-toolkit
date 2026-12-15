---
name: agent-setup
description: Analyze a codebase and recommend tailored Google Antigravity automations (rules/GEMINI.md, skills, hooks, MCP servers, subagents/swarms, and marketplace plugins). Use when user asks for automation recommendations, wants to set up or optimize Antigravity for a project, asks what Antigravity features to use, or wants to tailor Antigravity workflows to their stack.
---

# Agent Setup

Scans project markers to configure tailored Antigravity automations, hooks, rules, and skills without unnecessary boilerplate.

## Architecture & Modular References

- **Rules configuration**: [rules-patterns.md](references/rules-patterns.md)
- **Lifecycle hooks**: [hooks-patterns.md](references/hooks-patterns.md)
- **MCP server integrations**: [mcp-servers.md](references/mcp-servers.md)
- **Skill design standards**: [skills-reference.md](references/skills-reference.md)
- **Subagents and swarms**: [subagents-swarms.md](references/subagents-swarms.md)
- **Marketplace plugins**: [plugins-marketplace.md](references/plugins-marketplace.md)
- **Automation governance**: [automation-governance.md](references/automation-governance.md)

## Fast-Path CLI Tools

```bash
# Automated codebase stack detection
python C:\Agentes\agent-toolkit\agent-setup\scripts\detect_stack.py [caminho_do_projeto]
```

## Recommended Workflow

1. Execute `detect_stack.py` to identify languages, linters, testing frameworks, and ORMs.
2. Formulate 1-2 highest-impact automations per relevant category.
3. Apply Ponytail minimalism: recommend the smallest set of automations that eliminates daily friction.
4. If proposing third-party skills, audit them with `skill-security` before configuration.
5. Keep `.agents/` out of project `.gitignore` when Antigravity must index local rules/hooks; use `.git/info/exclude` to keep it untracked without disabling discovery.
6. Before modifying `mcp_config.json`, create a timestamped backup and never overwrite existing servers without explicit confirmation.
7. Present the plan using the standardized report structure in [skills-reference.md](references/skills-reference.md).

## Integração automática (Handoffs)
- **Mapeamento estrutural**: acionar `code-graph` quando o repositório precisar de análise de dependências ou detecção de god nodes.
- **Busca e auditoria de skills**: redirecionar descoberta para `find-skills` e validação obrigatória de segurança/confiabilidade para `skill-security`.
- **Redação e enxugamento**: formatar regras e planos com `human-writer` e `code-minimalist`, e versionar via `git-hygiene`.
