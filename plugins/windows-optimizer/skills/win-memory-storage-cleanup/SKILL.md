---
name: win-memory-storage-cleanup
description: Safe storage cleanup with reclaimable space preview (Temp, Windows Update, Delivery Optimization, WER, Minidumps, DirectX Shaders, Browser Caches), SSD TRIM guidance, and legal on-demand physical memory Standby List purging via native NTAPI (NtSetSystemInformation) without redistributing RAMMap.
---

# Windows Memory & Storage Maintenance

## 1. Storage Cleanup (Always Preview Space First)
1. **Scan reclaimable space** (read-only):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-StorageAndMemory.ps1" -Mode ScanCleanup -AsJson
   ```
2. Present the breakdown in MB/GB per target (`user-temp`, `win-temp`, `wu-cache`, `delivery-opt`, `wer-reports`, `minidumps`, `dx-shaders`, `chrome-cache`, `edge-cache`).
3. **Execute cleanup** after user confirmation (pass `-TargetIds` to restrict targets):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-StorageAndMemory.ps1" -Mode RunCleanup -Apply -AsJson
   ```
4. **SSD TRIM (SSD/NVMe only, requires Administrator)**:
   Only run if `win-audit-diagnostics` confirmed `HasSSD = true`:
   ```powershell
   Optimize-Volume -DriveLetter C -ReTrim -Verbose
   ```

## 2. On-Demand Physical Memory Management (Native NTAPI)
> **Policy**: Never bundle `RAMMap.exe` (proprietary Sysinternals license) and never run continuous `EmptyWorkingSet` loops (causes page-fault thrashing).

- **Inspect current physical RAM**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-StorageAndMemory.ps1" -Mode MemoryStatus -AsJson
  ```
- **Safest on-demand purge (Priority 0 Standby List — equivalent to `RAMMap -E0`, requires Administrator)**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-StorageAndMemory.ps1" -Mode PurgeLowPriorityStandby -Apply -AsJson
  ```
- **Full Standby List purge (only when standby bloat is observed, requires Administrator)**:
  Use `-Mode PurgeStandbyList -Apply -AsJson`.
## Integração automática (Handoffs)
- **Pré-requisito**: Confirme HasSSD e uso de RAM via win-audit-diagnostics antes de sugerir TRIM ou purge de Standby List.
- **Desbloqueio de arquivos**: Se arquivos temporários estiverem travados, encaminhe para win-system-repair-rescue (FileUnlocker.cs).
