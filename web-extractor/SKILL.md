---
name: web-extractor
description: Read-only access to platform content via the Agent Reach CLI. Search, read posts, view comments, fetch subtitles, transcribe audio, stock quotes, and job listings from 14 platforms without write actions.
---

# Web Extractor (Agent Reach)

Read-only retrieval across 14 web platforms via the `agent-reach` unified CLI tool.

## Execution Rules & Safety Boundaries

- **Strictly Read-Only**: Never post, like, comment, message, or alter accounts.
- **Zero Credential Handling**: Never request or store user passwords. User performs login directly in dedicated browser window if required.
- **Built-in First**: If MCP tools (`search`, `read`) are available, use them directly before calling CLI commands.

## Modular References

- **Platform capabilities and field mappings**: [capabilities.md](references/capabilities.md)
- **Session management and browser authentication**: [sessions.md](references/sessions.md)
- **Diagnostics, updates and maintenance**: [maintenance.md](references/maintenance.md)

## Fast-Path CLI Tools

```bash
# Read content from supported URL (auto-selects channel)
agent-reach read <url>

# Channel search query
agent-reach <channel> search "<query>"

# Channel and account diagnostics
agent-reach doctor --text
```

## Supported Platforms

`github`, `youtube`, `web`, `v2ex`, `bilibili`, `reddit`, `linkedin`, `xiaohongshu`, `xueqiu`, `boss`, `xiaoyuzhou`, `twitter`, `facebook`, `instagram`.

## Integração automática (Handoffs)
- **Investigação multi-fonte**: se a extração fizer parte de pesquisa ampla ou comparativa, escalar para `deep-research`.
- **Vídeos curtos e tendências**: ao caçar pautas, transcrições ou referências de Reels/TikTok/Shorts, redirecionar para `short-video-studio`.
- **Síntese e economia de cota**: resumir transcrições ou threads longas via `llm-router` (`--compress stacked`) e formatar com `human-writer`.
- **Arquivamento**: exportar relatórios ou transcrições consolidadas via `office-suite` -> `gdrive`.
