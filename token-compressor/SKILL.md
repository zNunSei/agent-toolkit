---
name: token-compressor
description: Context optimization and token compression layer for LLMs and AI coding agents. Intercepts tool outputs, logs, JSON, code, RAG chunks, and long chat histories to cut 20-95% of input tokens while preserving critical data, errors, and reversibility via local CCR store. Provides in-process Python SDK, HTTP reverse proxy, CLI tools, and MCP server for Antigravity/Claude Code/Cursor.
---

# Token Compressor (Headroom)

Local-first context optimization and token compression engine sitting between AI agents and LLM providers.

## Key Capabilities & Dual Tier

- **Two-Tier Compression**: RTK handles shell stdout/stderr (<10ms Rust); Headroom handles structured JSON, code, and chat history.
- **Reversible Compression (CCR)**: Compressed payloads are cached locally with content hashes, retrievable via `headroom_retrieve`.
- **Zero-Network Execution**: Operates completely offline with `HEADROOM_OFFLINE=1`.

## Modular References

- **Pipeline architecture & metrics**: [compression-pipeline.md](references/compression-pipeline.md)
- **Reverse proxy, MCP & environment setup**: [proxy-and-env.md](references/proxy-and-env.md)

## Fast-Path CLI Tools

```bash
# Compress a file or JSON payload with metrics
python C:\Projetos\agent-toolkit\token-compressor\scripts\compress_payload.py --file data.json --json-output

# Check proxy and engine health
headroom doctor

# Display cumulative session savings
headroom savings
```

## Stacked FreeLLMAPI Execution

```bash
# Inlines and compresses payload before querying FreeLLMAPI
python C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --file data.json --prompt "Analyze"
```

## Integração automática (Handoffs)
- **Camada de terminal**: atuar em conjunto com `rtk` (RTK comprime stdout/stderr; Headroom comprime JSON, código e histórico).
- **Inferência com cota zero**: enviar payloads comprimidos diretamente para `llm-router` (`--compress stacked`).
- **Consumo por skills**: suporta `office-suite` (`extract_doc.py`) e `code-graph` (`graphify_headroom.py`).
