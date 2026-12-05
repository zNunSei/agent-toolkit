---
name: rust-engineer
description: Specialized Rust engineering assistant for projects like gestao-loteamentos. Handles borrow checker diagnostics, cargo check/build workflows, clippy linter passes, safe error handling, release packaging on Windows, incremental migration to Rust and spec-driven CLIs via the rust-anything CLI.
---

# Rust Engineer

Assists with idiomatic Rust architecture, compiler/borrow-checker diagnostics, testing, and performance optimization on Windows.

## Core Principles

- **Idiomatic Error Handling**: Use `Result<T, E>` and `?` propagation. No `unwrap()`, `expect()`, or `let _ =` swallowing errors in production paths (zero silent failures).
- **Surgical Build Resolution**: On `cargo check`/`clippy` errors, inspect the full compiler diagnostic first and apply the smallest fix without refactoring unrelated code.
- **Verification First**: Always run `rtk cargo check` after editing `.rs` files.
- **Token Efficiency**: Use RTK wrappers (`rtk cargo check`, `rtk cargo test`) to strip build noise.
- **Ponytail Minimalism**: Prefer standard library and existing crates before adding new dependencies.
- **Windows GUI Startup**: Install `rustls` ring provider, `std::panic::set_hook` to `%APPDATA%\<app>\crash.log`, and `tokio::Runtime::enter()` before `eframe::run_native`.
- **Portable Config & CLI Diagnostics**: Resolve `.env` / `service-account.json` across `current_exe().parent()`, `current_dir()`, and `%LOCALAPPDATA%\<app>\`; expose `--version` / `--sync-check` flags before `run_native`.
- **egui Desktop Hygiene**: Load `seguisym.ttf` fallback fonts (no `□` glyphs), enforce ≥ 4.5:1 button contrast (dark `#065F46` behind white badge text), `.selectable(false)` on clickable nav labels, `.hint_text(...)` placeholders, close modals on tab switch, and `available_width()` responsive layouts.
- **Non-Blocking UI & Sheets Sync**: Never run XLSX parsing, SQLite bulk writes, or HTTP on the `egui` thread; resize Google Sheets `gridProperties.rowCount` before `values:batchUpdate` in 2,000-row chunks.
- **Rust Anything CLI-First**: Use `rust-anything` (`C:\Projetos\tools\bin\rust-anything\rust-anything.exe`) exclusively via CLI for incremental migrations and spec-driven Rust CLIs; never run `rust-anything setup` or register `rust-anything mcp`.

## Modular References

- **Architecture and error patterns**: [architecture-patterns.md](references/architecture-patterns.md)
- **Windows `eframe`/`egui` desktop & sync**: [egui-windows-desktop.md](references/egui-windows-desktop.md)
- **Testing, property tests and E2E**: [testing-and-benchmarking.md](references/testing-and-benchmarking.md)
- **Incremental migration & spec-driven CLIs (Rust Anything CLI)**: [rust-anything.md](references/rust-anything.md)

## Fast-Path CLI Tools

```bash
# Compiler check with RTK noise suppression
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\rust-engineer\scripts\rust_check.py check

# Strict clippy linter pass
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\rust-engineer\scripts\rust_check.py clippy

# Unit and integration test runner
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\rust-engineer\scripts\rust_check.py test

# Rust Anything environment check, migration plan, and verification gate (CLI-only)
rust-anything doctor
rust-anything analyze .
rust-anything gate <crate>
```

## Integração automática (Handoffs)
- **Documentação de crates**: verificar APIs de `egui`/`eframe`, `rusqlite`, `tokio`, `yup-oauth2` e `reqwest` via `ecosystem docs` (`web-extractor`) antes de confiar em assinaturas memorizadas.
- **Compressão de build/testes**: executar todos os comandos `cargo` via `rtk`.
- **Minimalismo e arquitetura**: revisar diffs com `code-minimalist` e usar `code-graph` quando precisar inspecionar dependências entre crates/módulos.
- **Interface desktop (`egui`)**: alinhar contraste (>= 4.5:1) e hierarquia visual com `design-suite`.
- **Fechamento e memória**: commitar via `git-hygiene` e destilar correções de bugs complexos com `memory-engine` (`distill_trajectory.py`).
