---
name: win-safe-debloat
description: Safe declarative removal of Windows 10/11 Appx and Provisioned bloatware packages with strict protection for Microsoft Store, WinGet, WebView2, VCLibs, and optional Xbox/Game Pass preservation, plus WPBT OEM bloatware blocking.
---

# Windows Safe Debloat

Removes unwanted preinstalled Appx and Provisioned packages without breaking the Microsoft Store, WinGet (`DesktopAppInstaller`), WebView2, or Xbox/Game Pass.

## Procedure

1. **Always preview in Dry-Run first**:
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-SafeDebloat.ps1" -Preset Standard -AsJson
   ```
   Available presets: `Minimal`, `Standard` (recommended), `Aggressive`.
   - Xbox/Game Pass packages are **preserved by default** (`-PreserveXbox:$true`). Only pass `-PreserveXbox:$false` if the user explicitly confirms they do not use Xbox or Game Pass.

2. **Review matched packages with the user**, confirming none of the matched apps are needed.

3. **Apply removal** (requires explicit user confirmation; Administrator elevation also removes Provisioned packages so apps do not return for new users):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-SafeDebloat.ps1" -Preset Standard -Apply -AsJson
   ```

4. **Optional: Block OEM Firmware Bloatware (`WPBT`)** via the declarative engine:
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-OptimizerPlan.ps1" -TweakIds "privacy-disable-wpbt" -AsJson
   ```
## Integração automática (Handoffs)
- **Pré-requisito**: Execute win-audit-diagnostics antes de remover pacotes para validar dependências do sistema.
- **Rollback**: Em caso de remoção indesejada, encaminhe para win-system-repair-rescue.
