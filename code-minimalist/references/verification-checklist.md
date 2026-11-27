# Verification Checklist & Delivery Gate

Before declaring any implementation or refactoring complete, run through the verification protocol.

## The Iron Laws of Engineering (Superpowers & Karpathy)

### 1. Iron Law of Verification
```
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```
- Never state that code passes or a bug is fixed without running the verification command in the current turn.
- Inspect complete output and exit code. State the claim accompanied by the actual command output.

### 2. Iron Law of Debugging (Root Cause First)
```
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```
- Symptom patches are failures.
- Reproduce the failure with a minimal test or assertion before modifying production code.
- Understand exactly *why* the failure occurs before touching any line.

### 3. Surgical Diff Rule (Karpathy Principle)
```
EVERY CHANGED LINE MUST TRACE DIRECTLY TO THE REQUEST
```
- Do not reformat adjacent lines, comments, or whitespace.
- Do not refactor code that is not broken.
- Match existing repository style, even if you prefer an alternative.
- Remove only the imports, functions, or variables made obsolete by your own change. Do not touch pre-existing dead code unless explicitly requested.

---

## 6-Phase Delivery Gate

1. **Syntax & Compiling**:
   - Run typechecker/compiler (`cargo check`, `tsc --noEmit`, etc.). Zero errors allowed.
2. **Linter Cleanliness**:
   - Run project linters with strict warnings (`cargo clippy -- -D warnings`, `ruff check`).
3. **Automated Testing**:
   - Run unit and integration tests (`cargo test`, `pytest`). Must pass 100%.
4. **Smoke Check**:
   - Verify CLI entrypoint, server startup, or application run.
5. **Diff & Secret Inspection**:
   - Inspect `git diff` for stray print/debug statements and ensure zero `.env` or credential leaks.
6. **Anti-Drift Verification**:
   - Run `python C:\Projetos\agent-toolkit\code-minimalist\scripts\verify_subagent_drift.py --repo "<caminho>"`.
   - Verify compliance with human-writer standards and scope boundaries.
