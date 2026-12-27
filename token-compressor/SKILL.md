---
name: token-compressor
description: Camada de compressão de contexto e tokens (Headroom/CCR) para saídas de ferramentas, logs, JSON e RAG, reduzindo 20-95% dos tokens de entrada.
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
python C:\Agentes\agent-toolkit\token-compressor\scripts\compress_payload.py --file data.json --json-output

# Deterministic reversible prefix-reference table compression (CBM rows_refs style)
python C:\Agentes\agent-toolkit\token-compressor\scripts\prefix_ref_table.py --file rows.json --max-output-tokens 1200

# Check proxy and engine health
headroom doctor

# Display cumulative session savings
headroom savings
```

## Stacked FreeLLMAPI Execution

```bash
# Inlines and compresses payload before querying FreeLLMAPI
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --file data.json --prompt "Analyze"
```

## Integração automática (Handoffs)
- **Camada de terminal**: atuar em conjunto com `rtk` (RTK comprime stdout/stderr; Headroom comprime JSON, código e histórico).
- **Inferência com cota zero**: enviar payloads comprimidos diretamente para `llm-router` (`--compress stacked`).
- **Consumo por skills**: suporta `office-suite` (`extract_doc.py`) e `code-graph` (`graphify_headroom.py`).
