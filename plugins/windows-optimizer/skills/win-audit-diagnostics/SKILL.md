---
name: win-audit-diagnostics
description: Read-only Windows 10/11 system audit covering OS build, Desktop vs. Laptop hardware detection, SSD/HDD storage profile, physical RAM usage, key services, startup entries, security/gaming flags, and optional DNS latency benchmark. Always run this before applying any optimization.
---

# Windows Audit & Diagnostics (Read-Only)

This skill inspects the local Windows machine without modifying any registry keys, services, files, or policies. Use it as the mandatory first step before recommending or applying any optimization preset.

## Procedure

1. **Run the audit engine** (read-only):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Get-SystemAudit.ps1" -AsJson
   ```
   Add `-DnsBenchmark` when the user asks to check network/DNS latency.

2. **Analyze the JSON output** and present a concise, actionable summary covering:
   - **OS & Elevation**: Windows 10/11, Build/UBR, and whether the current session is elevated (Administrator).
   - **Hardware Guardrails**:
     - `IsLaptop = true` → Warn that desktop-only power/USB/core-parking tweaks will be automatically blocked.
     - `HasSSD` / `HasHDD` → Warn never to disable `SysMain` on HDD systems, and recommend TRIM only for SSD/NVMe drives.
   - **Memory Snapshot**: Total, Used, Available GB, and Load %.
   - **Current Optimization Posture**: Telemetry, Consumer Features, WPBT, HAGS, Game Mode, Game DVR, NetworkThrottlingIndex, HVCI/Memory Integrity, Active Power Plan, and key services (`DiagTrack`, `SysMain`, `WSearch`, `WerSvc`, `wuauserv`).
   - **DNS Benchmark** (if requested): Ranked providers by average RTT (ms).

3. **Recommend a Safe Next Step**:
   - Propose a Dry-Run (`-WhatIf`) of the appropriate preset (`Minimal`, `Standard`, or `Gaming`) using `Invoke-OptimizerPlan.ps1`:
     ```powershell
     powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-OptimizerPlan.ps1" -Preset Standard -AsJson
     ```
   - Never apply changes automatically during an audit.
## Integração automática (Handoffs)
- **Próximo passo de otimização**: Encaminhe os achados para win-safe-debloat, win-privacy-policy, win-performance-gaming, win-memory-storage-cleanup ou win-network-dns conforme os gargalos detectados.
- **Segurança pré-mutação**: Antes de aplicar qualquer preset, acione win-system-repair-rescue para Ponto de Restauração e snapshot.
- **Redação e terminal**: Use 
tk para comandos de terminal e human-writer para relatórios técnicos ao usuário.
