# Windows Optimizer Suite — Safety & Execution Rules

1. **Audit Before Mutating**: Before applying any optimization, always run `win-audit-diagnostics` (read-only) to inspect OS build, Desktop vs. Laptop status, SSD vs. HDD storage, and current state.
2. **Dry-Run First**: Always run `Invoke-OptimizerPlan.ps1` with `-WhatIf` first and present the exact diff/plan to the user before executing with `-Apply`.
3. **Transactional Backup**: Never mutate registry keys, services, or policies without generating a transaction snapshot (`Backup-Restore.ps1`). Offer a System Restore Point before multi-tweak presets.
4. **Strict Risk Tiers**:
   - **Tier 1 (Safe)**: Allowed in `Minimal` and `Standard` presets.
   - **Tier 2 (Contextual)**: Enforce hardware guards (`LaptopSafe`, `SsdOnly`, `MinBuild`) automatically.
   - **Tier 3 (Unsafe / Security-Reducing)**: Blocked by default (VBS/HVCI, SmartScreen, Defender, Windows Update disable, HPET, Edge/WebView2 removal, continuous `EmptyWorkingSet` loops). Only allow if the user explicitly requests it and passes `-AllowUnsafe`.
5. **Prefer `Manual` Over `Disabled` for Services**: Follow the principle of setting non-essential services to `Manual` rather than `Disabled` unless strictly required (e.g., `DiagTrack`).
6. **No Proprietary Binary Redistribution**: Never bundle or redistribute `RAMMap.exe` or other Sysinternals executables; use `core/engine/MemoryNative.cs` (`NtSetSystemInformation`) for on-demand Standby List purging.
