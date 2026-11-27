# Windows Desktop (`eframe` / `egui`) & Cloud Sync Patterns

Lessons distilled from building `athletics-hub` and `civil-core` (Rust + `eframe 0.29` + `tokio` + `rusqlite` WAL + `calamine` + `reqwest`/`yup-oauth2` on Windows).

## 1. Silent Crash Prevention & Startup Order (`windows_subsystem = "windows"`)

Release builds with `#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]` hide the console, making panics invisible unless captured.

1. **Install `rustls` crypto provider first**: When using `reqwest` (`rustls-tls`) or `yup-oauth2` with `rustls` (`ring` feature), call `let _ = rustls::crypto::ring::default_provider().install_default();` at the start of `main()`.
2. **Capture panics to `%APPDATA%`**: Install `std::panic::set_hook` writing panic info and backtrace to `%APPDATA%\<app>\crash.log` before initializing Tokio, SQLite, or `eframe`.
3. **Enter Tokio runtime before `eframe::run_native`**: Create `Runtime::new()` and hold `let _guard = rt.enter();` across `run_native` so `tokio::spawn` inside app initialization or UI callbacks never panics.
4. **Keep `.exe` directory clean & resolve config portably**: Store SQLite (`*.db`, `*.db-wal`, `*.db-shm`), `crash.log`, and `session.json` in `%LOCALAPPDATA%\<app>\` (or `%APPDATA%\<app>\`). Resolve `.env` and `service-account.json` in order: `current_exe().parent()` -> `current_dir()` -> `%LOCALAPPDATA%\<app>\` so desktop shortcuts work from any working directory.
5. **Headless CLI diagnostic flags**: Handle `--version` and `--sync-check` in `main()` before `eframe::run_native` so CI or scripts can verify Drive/Sheets/SQLite connectivity without opening a GUI window.

## 2. `egui` / `eframe` UI & Font Pitfalls on Windows

- **Unicode glyph fallbacks (`□` squares)**: Embed the primary font (`include_bytes!`) and append `C:\Windows\Fonts\seguisym.ttf` to `FontFamily::Proportional` in `FontDefinitions` so symbols and icons never render as missing-glyph boxes (`□`).
- **Button & badge text contrast**: Never place white text (`Color32::WHITE`) on bright accent fills (e.g., emerald `#10B981`). Use dark text (`#0D1117`) on bright accents or use a darkened fill (`#065F46` for WCAG AAA > 7:1). Ensure selected dark-mode tab labels maintain high contrast against active fills.
- **Clickable sidebar / card hover**: Disable text selection (`.selectable(false)`) on labels inside custom clickable rows/cards so dragging the pointer does not switch to an I-beam cursor or swallow clicks.
- **Modal & tab hygiene**: Automatically close open transient modals/popups when the user switches main navigation tabs, and keep action-specific toggles (e.g., *Desonerado* during spreadsheet import) inside the action modal rather than cluttering the main toolbar.
- **Input placeholders**: Use `.hint_text("Ex: ...")` on all `TextEdit` fields instead of pre-filling editable default strings that users have to erase.
- **Non-blocking UI & lock safety**: Never run XLSX parsing (`calamine`), bulk SQLite transactions, or HTTP calls on the `egui` UI thread, and never acquire a `Mutex<Connection>` while holding another lock; offload to background `tokio` tasks/threads and return results via `mpsc` channels.
- **Responsive layout**: Compute grid/card widths from `ui.available_width()` inside `ScrollArea::vertical()`. Never hardcode horizontal widths that exceed `with_min_inner_size(...)`.
- **Input + trailing button alignment** (e.g., show/hide password eye button): Inside `ui.horizontal(...)`, set `TextEdit::desired_width(total_w - btn_w - ui.spacing().item_spacing.x)` so the combined row matches sibling full-width inputs.

## 3. High-DPI Icons & `.exe` Branding

- **Windows `.exe` resource**: Use `build.rs` with `winres::WindowsResource::new().set_icon("assets/icon.ico")` and `println!("cargo:rerun-if-changed=assets/icon.ico");`.
- **Window taskbar/titlebar icon**: Embed a 256×256 RGBA buffer (`include_bytes!("../assets/icon_256.rgba")`) into `eframe::egui::IconData`.
- **In-app logo**: Embed a high-resolution PNG (`256×256` or larger) and upload once into `TextureHandle` with `TextureOptions::LINEAR`.

## 4. Security, Cloud Sync & Build Hygiene

- **No one-click admin autofill**: Never ship a "fill default admin" button in login UIs. Seed/ensure the initial admin idempotently in code/database startup instead.
- **Immutable admin role**: Lock `Administrador` permissions against edits/deletion and separate internal privilege flags from public role display when needed.
- **Credential & secret hygiene**: Never commit `service-account.json` (provide `service-account.example.json`, `.gitignore`, and `.githooks/pre-commit`). Hash user passwords (`sha2` or stronger) before storing in SQLite or syncing to Drive.
- **Google Sheets API v4 grid limits & chunking**: Default sheets cap at 1,000–2,000 rows (`400 Bad Request: Range ... exceeds grid limits`). Before `values:batchUpdate`, query `fields=sheets.properties(sheetId,title,gridProperties.rowCount)` and issue `updateSheetProperties` (`rowCount = rows.len() + 100`) or `addSheet` with explicit `rowCount`. Call `values:batchClear` before writing so deletions propagate, chunk large catalogs into `chunks(2000)` with `valueInputOption: "RAW"`, and delete localized default tabs (`Página1`, `Sheet1`) once structured tabs exist.
- **Build cache hygiene**: Keep `sccache` (`RUSTC_WRAPPER`) enabled across projects; when reclaiming disk space, delete `target/` (or `.pdb` files) without wiping the shared `sccache` directory or the root `.exe`.
