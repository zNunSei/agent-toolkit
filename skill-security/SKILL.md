---
name: skill-security
description: Review AI agent skills before installation using NVIDIA SkillSpector and source-aware semantic review. Use when asked whether a skill or downloaded skill folder is safe, trustworthy, installable, over-permissioned, or malicious, or when scanning skills with skillspector or skill-inspector.
---

# Skill Security

Audits third-party AI agent skills and plugins before installation to prevent malicious execution, data exfiltration, and excessive permissions.

## Execution Standards

- **Zero-Trust Default**: Treat external skills as untrusted until audited with a clear `APPROVE` verdict.
- **Quota-Saving Review**: Use FreeLLMAPI (`audit_with_freellmapi.py`) for semantic review to preserve Gemini credits.
- **Reference Routing**:
  - Security threat model and attack vectors: [threat-model.md](references/threat-model.md)
  - Verdict classification and audit checklist: [audit-rules.md](references/audit-rules.md)

## Fast-Path CLI Tools

```bash
# Semantic audit via local FreeLLMAPI (zero external quota)
python C:\Agentes\agent-toolkit\skill-security\scripts\audit_with_freellmapi.py <skill_folder_or_skill.md>

# Check environment readiness, hooks JSON, and MCP placeholders
ecosystem audit --verbose

# Test PreToolUse destructive-command safety hook
echo '{"tool_args":{"CommandLine":"rm -rf /"}}' | python C:\Agentes\agent-toolkit\skill-security\scripts\validate_tool_call.py --strict-exit

# Check candidate skill lexical overlap (8-shingles) against catalog
python C:\Agentes\agent-toolkit\scripts\audit_ecosystem.py --check-dupes <skill_folder_or_skill.md>

# Forge a new secure skill scaffold adhering to hub standards
python C:\Agentes\agent-toolkit\skill-security\scripts\forge_skill.py <nome-da-skill>
```

## Audit Protocol

1. Run `audit_with_freellmapi.py` against target folder or manifest.
2. Check findings against [audit-rules.md](references/audit-rules.md) and verify Prompt Defense (no hidden unicode/zero-width tricks, no instruction override, no credential exfiltration).
3. If verdict is `BLOCKED`, reject immediately and detail the malicious vector.
4. If verdict is `MANUAL_REVIEW_REQUIRED`, show the developer the exact lines flagged.
5. If verdict is `APPROVE`, proceed with installation.

## Integração automática (Handoffs)
- **Motor de auditoria**: usa `llm-router` (`audit_with_freellmapi.py`) para análise semântica com cota zero.
- **Entrada obrigatória**: recebe toda skill candidata de `find-skills`, `cli-generator` (`forge_cli_skill.py`) ou `agent-setup`.
- **Pós-aprovação obrigatória**: garantir padrão Hub (`human-writer` + `code-minimalist`), presença da seção `## Integração automática (Handoffs)`, registro via `setup.ps1` e versionamento via `git-hygiene`.
