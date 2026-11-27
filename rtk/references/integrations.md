# RTK Cross-Skill Integrations Guide

This document details how **RTK (Rust Token Killer)** integrates with and amplifies the existing skills in the monorepo (`C:\Projetos\agent-toolkit`).

---

## 1. RTK + Headroom (Two-Tier Compression Pipeline)

### The Complementary Roles:
- **RTK operates at the Shell Execution Layer**: Intercepts `stdout` and `stderr` before text ever reaches the LLM context. It runs natively in Rust in <10ms, requiring zero LLM inference.
- **Headroom operates at the LLM Payload / Context Layer**: Optimizes JSON payloads (SmartCrusher), AST-aware code blocks, conversation histories, and RAG chunks before making API calls.

### Unified CCR Architecture:
Both tools share the same lossless recovery philosophy:
- **RTK**: `[full output: rtk recall <hash>]`
- **Headroom**: `headroom_retrieve(key)` via local content-addressed cache.

**Synergy in Practice**:
1. Agent runs shell commands (e.g. `rtk cargo test`, `rtk git diff`) -> RTK trims 70–90% of raw terminal output.
2. Agent queries structured APIs, database dumps, or complex JSON -> Headroom SmartCrusher compresses schema by 60–95%.
3. Total session input tokens are slashed without sacrificing fidelity.

---

## 2. RTK + FreeLLMAPI Router

### Overview:
`freellmapi-router` offloads generation and reasoning to the local FreeLLMAPI router (`http://localhost:3001/v1`) using stacked compression (`Headroom + Caveman`).

### Integration Points:
1. **Pre-filtered Context Ingestion**:
   When preparing prompts containing log files or build output for FreeLLMAPI analysis, pipe them through RTK first:
   ```powershell
   Get-Content build.log | rtk pipe cargo | python C:\Projetos\agent-toolkit\freellmapi-router\scripts\call_freellmapi.py --model smart --prompt "Analyze these compilation errors:"
   ```
2. **JSON Compact Mode**:
   For large API JSON responses:
   ```powershell
   rtk json response.json --keys-only
   ```
   This generates a compact structural preview before asking FreeLLMAPI to generate TypeScript interfaces or Rust structs.

---

## 3. RTK + Rust Pilot (`rust-pilot`)

### Overview:
`rust-pilot` is the specialized engineering assistant for Rust codebases (such as `gestao-loteamentos`).

### Integration Points:
1. **Zero-Noise Cargo Diagnostics**:
   Replace raw `cargo check` and `cargo test` with RTK equivalents:
   - `rtk cargo check`: Drops "Compiling foo v0.1.0..." lines across dozens of dependency crates; prints only final compiler warnings and errors grouped cleanly by file.
   - `rtk cargo clippy`: Suppresses repetitive linter boilerplate.
   - `rtk cargo test`: Suppresses passing tests (`test result: ok. 45 passed; 0 failed`) and prints only failed assertions with file and line locations.
2. **Recovery of Raw Compiler Output**:
   If a complex lifetime or borrow checker diagnostic is partially collapsed, `rust-pilot` can execute `rtk recall <hash>` to inspect the complete compiler trace.

---

## 4. RTK + Git Flow Keeper (`git-flow-keeper`)

### Overview:
`git-flow-keeper` automates Conventional Commits, inspects git diffs, and checks for sensitive leaks.

### Integration Points:
1. **Ultra-Compact Commit Review**:
   Instead of running `git diff HEAD~1` which might produce thousands of lines of code into agent memory:
   ```powershell
   rtk git diff
   ```
   RTK emits an ultra-condensed diff showing only actual modified lines, preserving essential hunk headers and trimming unchanged context lines.
2. **Clean Status Audits**:
   `rtk git status` eliminates verbose branch synchronization tips and tracking hints, keeping only the actual file status list.

---

## 5. RTK + Claude-Mem & Bank-Memory

### Overview:
`claude-mem` and `bank-memory` persist cross-session context, decisions, and system patterns into markdown memory banks.

### Integration Points:
1. **Lean Observation Traces**:
   When storing tool execution outcomes into memory banks (`C:\Projetos\bank-memory\<project>`), capturing RTK-compressed outputs ensures memory files don't bloat.
2. **Context Window Rehydration**:
   During session rehydration (`session_start_context`), smaller stored logs translate to faster re-priming and lower initial token consumption.

---

## 6. RTK + Deep Doc Extractor (`deep-doc-extractor`)

### Overview:
Extracts, converts, and summarizes technical documentation and codebases into compact cheat-sheets.

### Integration Points:
1. **Codebase Structural Discovery**:
   - `rtk tree`: Prints an indent-optimized directory tree dropping common build artifacts (`target/`, `node_modules/`, `.git/`).
   - `rtk deps`: Generates an instant high-level overview of dependencies across languages (Cargo, npm, pip).
   - `rtk read <file>`: Reads files with smart filtering to strip boilerplate headers.

---

## 7. RTK + Ponytail (`ponytail`)

### Alignment:
RTK is the quintessential **Ponytail** tool:
- **Zero bloat**: Written in Rust, single binary, sub-millisecond execution.
- **No speculative LLM calls**: Heuristic and rule-based rather than invoking another LLM to summarize terminal output.
- **Smallest complete change**: Intercepts at the shell hook level, requiring zero changes to your existing workflow scripts.
