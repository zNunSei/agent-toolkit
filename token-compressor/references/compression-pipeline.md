# Compression Pipeline Architecture

Headroom operates as a local-first context optimization layer sitting between AI agents and model inference endpoints.

## Two-Tier Pipeline (RTK + Headroom)

1. **Layer 1: Shell Execution (RTK)**
   - Operates on raw tool output from CLI commands (`cargo`, `git`, `test`, `npm`).
   - Uses compiled Rust regex and AST filters (<10ms).
   - Eliminates build noise, progress spinners, and passing tests.
   - Cache recovery: `rtk recall <hash>`.

2. **Layer 2: Payload & Context (Headroom)**
   - Operates on structured JSON, AST-aware code, RAG chunks, and conversation histories.
   - SmartCrusher converts repeated JSON arrays and objects into compact columnar schemas.
   - Reversible compression via Compress-Cache-Retrieve (CCR).
   - Cache recovery: `headroom_retrieve(key)`.

## Savings Breakdown

- **JSON / Structured Data**: 60% to 95% token reduction.
- **Tool Outputs & Logs**: 40% to 80% token reduction.
- **Agent Multi-Turn Workflows**: 20% to 57% cumulative input reduction.
