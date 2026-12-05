# Rust Architecture & Idiomatic Patterns

Standards for production Rust systems on Windows.

## 1. Error Handling Discipline
- Domain Libraries: Use `thiserror` to define explicit, strongly typed error enums. Avoid stringly typed errors or `.unwrap()`.
- Applications/CLIs: Use `anyhow::Result` with `.context("...")` at entrypoints.
- Production code must never crash on malformed inputs or unhandled options.

## 2. Memory & Zero-Copy Discipline
- Prefer borrowed references (`&str`, `&[T]`) and `std::borrow::Cow` over premature `.clone()` or `.to_string()`.
- Use `SmallVec` or stack arrays for fixed-size coordinate tuples and small geometric bounds.
- Use `parking_lot::RwLock` or `parking_lot::Mutex` for synchronization without lock poisoning.

## 3. Concurrency Patterns
- CPU-heavy processing: Use `rayon` (`par_iter()`) for point cloud filtering, TIN mesh generation, and DXF parsing.
- Asynchronous I/O: Use `tokio` strictly for network and file I/O. Never block the async runtime with CPU-heavy loops; use `tokio::task::spawn_blocking`.
