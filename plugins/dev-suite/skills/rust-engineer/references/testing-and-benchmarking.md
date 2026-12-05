# Testing, Benchmarking & E2E Validation

Quality gate standards for Rust crates and Windows desktop applications.

## 1. Test Suite Structure
- Fast Unit Tests: Colocated in `src/` inside `mod tests` with `#[cfg(test)]`.
- Integration Tests: Dedicated files in `tests/` exercising public module APIs.
- Property-Based Tests: Use `proptest` for invariant validation in geometric calculations and financial math (e.g. polygon closure, slope thresholds, balance sum preservation).

## 2. Microbenchmarking (`criterion`)
- Implement performance benchmarks under `benches/`.
- Track throughput and latency for geometric algorithms, spatial indexing, and serialization.

## 3. Windows Native Desktop Automation (Pywinauto / UIA)
- Automate desktop executables (e.g. `gestao-atletica.exe`, CAD viewers) without pixel coordinates.
- Use `backend="uia"` (Windows UI Automation) targeting `auto_id` and `control_type`.
- Inspect UI hierarchy:
  ```powershell
  python -c "from pywinauto import Desktop; Desktop(backend='uia').windows()[0].print_control_identifiers(depth=2)"
  ```
