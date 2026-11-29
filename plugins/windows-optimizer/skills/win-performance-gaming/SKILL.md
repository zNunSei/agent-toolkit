---
name: win-performance-gaming
description: Evidence-based Windows 10/11 performance and gaming optimization (Game Mode, HAGS, Windowed Optimizations, MMCSS, NetworkThrottlingIndex, 1:1 mouse precision, Game DVR off) plus per-executable game profiles and automatic laptop/Tier-3 safety guardrails.
---

# Windows Performance & Gaming Optimization

Applies proven, low-risk gaming and responsiveness optimizations while automatically protecting laptops (blocking desktop-only power/throttling overrides) and blocking Tier 3 security-reducing tweaks (such as disabling VBS/HVCI).

## Procedure

### 1. System Gaming & Responsiveness Preset (Dry-Run First)
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-OptimizerPlan.ps1" -Preset Gaming -AsJson
```
- On laptops (`IsLaptop = true`), `perf-power-throttling-off` is automatically marked `Blocked` to preserve battery life and thermals.
- Tier 3 tweaks (`unsafe-disable-hvci`) are never included in presets and remain blocked unless explicitly requested with `-AllowUnsafe`.
- After user approval, apply with `-Apply -CreateRestorePoint` (as Administrator).

### 2. Per-Executable Game Profiles (Recommended Over Global Hacks)
Instead of forcing risky global overrides, configure high-performance GPU preference (`GpuPreference=2`) and optional Fullscreen Optimization override per game `.exe`:
- **List existing game profiles**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Set-GameProfile.ps1" -Action List -AsJson
  ```
- **Preview adding a game profile**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Set-GameProfile.ps1" -Action Add -ExePath "C:\Path\To\Game.exe" -AsJson
  ```
  Add `-DisableFSO` only if the user reports stuttering with Fullscreen Optimizations in that specific title, and pass `-Apply` after confirmation.
- **Remove a game profile**: use `-Action Remove -ExePath "..." -Apply`.
## Integração automática (Handoffs)
- **Pré-requisito**: Execute win-audit-diagnostics para validar IsLaptop, GPU e HasSSD antes de sugerir tweaks.
- **Memória/Rede complementar**: Encaminhe limpeza de Standby List para win-memory-storage-cleanup e latência de DNS para win-network-dns.
- **Rollback**: Encaminhe reversões pelo TransactionId para win-system-repair-rescue.
