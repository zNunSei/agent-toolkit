---
name: rtk
description: Rust Token Killer (RTK) - Ultra-fast CLI proxy and Antigravity hook that intercepts and compresses shell command outputs (git, cargo, test, json, logs) by 60-90% to save LLM tokens and context window.
---

# Rust Token Killer (RTK)

Compiled Rust CLI proxy (<10ms overhead) that intercepts terminal outputs to eliminate build noise, repetitive logs, and passing test results.

## Operating Principles

- **Deterministic Filtering**: Zero LLM overhead. Filters via fast native Rust regex and AST parsers.
- **Lossless Recovery**: Truncated commands emit an addressable hash: `[full output: rtk recall <hash>]`.
- **Safety Fallback**: If output appears garbled, re-run with `rtk bypass <command>`.

## Modular References

- **Command catalog and syntax**: [command-catalog.md](references/command-catalog.md)
- **Antigravity hook integration**: [integrations.md](references/integrations.md)

## Fast-Path CLI Tools

```bash
# Cargo build, test, and linting
rtk cargo check
rtk cargo test
rtk cargo clippy

# Git inspection
rtk git status
rtk git diff

# JSON compaction & diagnostics
rtk json <file_or_url>
rtk gain                  # Cumulative token savings scorecard
```

## Integração automática (Handoffs)
- **Payload estruturado**: quando a saída for JSON denso, código ou histórico longo de chat, combinar com `token-compressor` (Headroom).
- **Uso automático por skills**: alimenta `rust-engineer` (`rtk cargo`), `git-hygiene` (`rtk git`), `office-suite` (`extract_doc.py`) e `llm-router` (`--compress stacked`).
