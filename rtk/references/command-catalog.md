# Command Catalog & Filtering Rules

RTK filters output deterministically using compiled regex patterns and AST awareness.

## Supported Commands

### 1. Build, Test & Linting
- `rtk cargo check` / `clippy`: Strips compilation progress lines; groups errors and warnings by crate/file.
- `rtk cargo test`: Hides passing tests; prints only failed assertions and final summary.
- `rtk test <cmd>`: Universal test runner wrapper for pytest, vitest, and go test.
- `rtk err <cmd>`: Isolates and returns exclusively stderr/error lines from arbitrary commands.
- `rtk ruff check` / `format`: Groups Python linting issues compactly.
- `rtk tsc`: Groups TypeScript errors by file with column counts.

### 2. Git & Version Control
- `rtk git status`: Strips tracking advice; compacts modified and untracked file tables.
- `rtk git diff`: Condensed diff preserving altered lines and essential headers.
- `rtk git log`: Single-line commit summaries with shortened hashes.
- `rtk gh <cmd>`: Compact issue and pull request listings.

### 3. Data & Diagnostics
- `rtk json <file|curl>`: Compacts JSON structures (or `--keys-only` for high-level schema).
- `rtk log <cmd>`: Deduplicates repeated log lines with repetition counters.
- `rtk read <file>`: Reads code with doc/comment noise suppression.
- `rtk deps`: Summarizes project dependency trees across package managers.
