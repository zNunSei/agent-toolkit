---
name: win-system-repair-rescue
description: Windows rescue, integrity repair, transactional rollback, System Restore Point creation, Windows Update/WinGet repair, Registry policy recovery, and locked-file process discovery via Restart Manager (rstrtmgr.dll).
---

# Windows System Repair & Rescue

Use this skill when the user wants to create a safety checkpoint, revert a previous optimization transaction, repair corrupted Windows components (SFC/DISM/Windows Update/WinGet), or identify which process is locking a file.

## Capabilities & Commands

### 1. Create a System Restore Point (Requires Administrator)
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ". 'C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Backup-Restore.ps1'; New-WinOptRestorePoint -Description 'Pre_Optimization' | ConvertTo-Json"
```

### 2. List & Rollback Optimization Transactions
- **List saved transactions**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ". 'C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Backup-Restore.ps1'; Get-WinOptTransactions | ConvertTo-Json"
  ```
- **Dry-Run rollback** (always preview first):
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ". 'C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Backup-Restore.ps1'; Restore-WinOptTransaction -TransactionId '<tx_id>' -WhatIf | ConvertTo-Json -Depth 4"
  ```
- **Execute rollback** (remove `-WhatIf` after user confirmation).

### 3. Identify Processes Locking a File (Read-Only via `rstrtmgr.dll`)
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -Path 'C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\FileUnlocker.cs'; [WinOpt.Native.FileUnlocker]::GetLockingProcesses(@('<full_file_path>')) | ConvertTo-Json"
```
Never kill a locking process automatically; show the PID, AppName, and ApplicationType and ask the user before terminating.

### 4. Windows Component Integrity & Repair (Requires Administrator)
Always confirm with the user before running repair commands:
- **DISM Health Check & Restore**:
  ```powershell
  DISM /Online /Cleanup-Image /CheckHealth
  DISM /Online /Cleanup-Image /RestoreHealth
  ```
- **System File Checker**:
  ```powershell
  sfc /scannow
  ```
- **WinGet Source Reset**:
  ```powershell
  winget source reset --force
  ```

### 5. Local Group Policy (`Registry.pol`) Inspection
Inspect existing machine policies managed via `Registry.pol` (read-only):
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -Path 'C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\LocalGroupPolicy.cs'; [WinOpt.Native.LocalGroupPolicy]::ListEntries() | ConvertTo-Json"
```
## Integração automática (Handoffs)
- **Pós-reparo**: Acione win-audit-diagnostics após SFC/DISM ou rollback para confirmar o estado saudável do sistema.
- **Memória operacional**: Se um incidente de sistema for resolvido, registre o aprendizado em memory-engine / ank-memory/trajectories/.
