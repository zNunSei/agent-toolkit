---
name: win-privacy-policy
description: Hardens Windows 10/11 privacy and telemetry across OS, Copilot/Recall, Bing Start Search, scheduled CEIP tasks, multi-vendor apps (Edge, Chrome, Firefox, Visual Studio), and UCPD-protected policies via native Local Group Policy (Registry.pol).
---

# Windows Privacy & Policy Hardening (UCPD-Safe)

Applies reversible privacy policies using the declarative engine (`Invoke-OptimizerPlan.ps1`) and native `Registry.pol` writes (`LocalGroupPolicy.cs`) for keys protected by Windows 11's `UCPD.sys` driver.

## Procedure

1. **Preview the `Privacy` preset in Dry-Run**:
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-OptimizerPlan.ps1" -Preset Privacy -AsJson
   ```
   This preset covers:
   - `privacy-telemetry-minimal` (AllowTelemetry=0, DiagTrack/dmwappushservice Disabled, CEIP/Appraiser tasks Disabled)
   - `privacy-consumer-features` (Consumer Features, Advertising ID, Activity History)
   - `privacy-disable-wpbt` (Blocks UEFI/ACPI OEM bloatware injection)
   - `privacy-disable-copilot-recall` (Windows Copilot & Recall AI analysis off)
   - `privacy-disable-bing-search` (Local-only Start Menu search)
   - `privacy-disable-widgets-gpo` (Writes `AllowNewsAndInterests=0` via `Registry.pol` to bypass `UCPD.sys` restrictions legitimately)
   - `privacy-multivendor-telemetry` (Edge StartupBoost/Background/Sidebar, Chrome, Firefox, Visual Studio telemetry)

2. **Show the exact diff to the user** (only items with `Status = PendingChange` will be touched).

3. **Apply with automatic transactional snapshot** (requires Administrator elevation):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-OptimizerPlan.ps1" -Preset Privacy -Apply -CreateRestorePoint -AsJson
   ```
   Always report the generated `TransactionId` so the user can roll back at any time via `win-system-repair-rescue`.
## Integração automática (Handoffs)
- **Pré-requisito**: Execute win-audit-diagnostics para mapear chaves já configuradas e versão do Windows.
- **Rollback**: Informe o TransactionId gerado e encaminhe reversões para win-system-repair-rescue.
