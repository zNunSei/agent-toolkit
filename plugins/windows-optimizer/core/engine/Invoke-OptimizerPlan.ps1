<#
.SYNOPSIS
    Declarative ApplyPlanBuilder and transactional Executor for Windows Optimizer Suite.
.DESCRIPTION
    Evaluates tweaks from core/catalog/tweaks.json against OS build, hardware guards
    (Laptop vs Desktop, SSD vs HDD), and RiskTier (1, 2, 3). Defaults to Dry-Run (-WhatIf).
    Use -Apply (as Administrator) to execute with automatic transaction snapshot for rollback.
#>
[CmdletBinding()]
param(
    [string]$Preset,
    [string[]]$TweakIds,
    [switch]$Apply,
    [switch]$AllowUnsafe,
    [switch]$ForceLaptopOverrides,
    [switch]$CreateRestorePoint,
    [switch]$AsJson
)

$ErrorActionPreference = 'Stop'
$engineDir  = $PSScriptRoot
$catalogDir = Join-Path (Split-Path $engineDir -Parent) 'catalog'

. (Join-Path $engineDir 'Backup-Restore.ps1')

if (-not ([System.Management.Automation.PSTypeName]'WinOpt.Native.LocalGroupPolicy').Type) {
    $gpoCs = Join-Path $engineDir 'LocalGroupPolicy.cs'
    if (Test-Path $gpoCs) { Add-Type -Path $gpoCs -ErrorAction SilentlyContinue }
}

$tweaksCatalog  = Get-Content -LiteralPath (Join-Path $catalogDir 'tweaks.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$presetsCatalog = Get-Content -LiteralPath (Join-Path $catalogDir 'presets.json') -Raw -Encoding UTF8 | ConvertFrom-Json

# Resolve requested tweak IDs
$requestedIds = @()
if ($Preset) {
    $presetProp = $presetsCatalog.PSObject.Properties[$Preset]
    if (-not $presetProp) {
        throw "Unknown preset '$Preset'. Available: $(($presetsCatalog.PSObject.Properties.Name) -join ', ')"
    }
    $requestedIds += @($presetProp.Value.tweaks)
}
if ($TweakIds) {
    $requestedIds += $TweakIds
}
$requestedIds = @($requestedIds | Select-Object -Unique)
if ($requestedIds.Count -eq 0) {
    throw "Specify -Preset <name> or -TweakIds <id1,id2>."
}

# Hardware & OS Context
$osBuild  = [int](Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').CurrentBuildNumber
$isLaptop = ($null -ne (Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue))
$hasSsd   = $false
try {
    $hasSsd = @(Get-PhysicalDisk -ErrorAction Stop | Where-Object { $_.MediaType -match 'SSD|SCM' -or $_.BusType -eq 'NVMe' }).Count -gt 0
} catch { $hasSsd = $true }

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

# Build ApplyPlan with live Diff
$planItems = @()
foreach ($id in $requestedIds) {
    $tweak = $tweaksCatalog.tweaks | Where-Object { $_.id -eq $id } | Select-Object -First 1
    if (-not $tweak) {
        $planItems += [pscustomobject]@{ Id = $id; Status = 'UnknownId'; Reason = 'Not found in tweaks.json'; Operations = @() }
        continue
    }

    # Guardrail checks
    if ($tweak.minBuild -and $osBuild -lt [int]$tweak.minBuild) {
        $planItems += [pscustomobject]@{ Id = $id; Title = $tweak.title; RiskTier = $tweak.riskTier; Status = 'Skipped'; Reason = "Requires OS build >= $($tweak.minBuild) (current: $osBuild)"; Operations = @() }
        continue
    }
    if ([int]$tweak.riskTier -ge 3 -and -not $AllowUnsafe) {
        $planItems += [pscustomobject]@{ Id = $id; Title = $tweak.title; RiskTier = $tweak.riskTier; Status = 'Blocked'; Reason = 'Tier 3 tweak blocked by default (pass -AllowUnsafe to override)'; Operations = @() }
        continue
    }
    if ($tweak.laptopSafe -eq $false -and $isLaptop -and -not $ForceLaptopOverrides) {
        $planItems += [pscustomobject]@{ Id = $id; Title = $tweak.title; RiskTier = $tweak.riskTier; Status = 'Blocked'; Reason = 'Not recommended for laptops (battery detected; pass -ForceLaptopOverrides to override)'; Operations = @() }
        continue
    }
    if ($tweak.ssdOnly -eq $true -and -not $hasSsd) {
        $planItems += [pscustomobject]@{ Id = $id; Title = $tweak.title; RiskTier = $tweak.riskTier; Status = 'Skipped'; Reason = 'SSD-only optimization skipped (no SSD detected)'; Operations = @() }
        continue
    }

    $ops = @()
    $needsChange = $false

    foreach ($reg in @($tweak.registry)) {
        $cur = Capture-RegistryState -Path $reg.path -Name $reg.name
        $changed = (-not $cur.ValueExisted) -or ([string]$cur.OriginalValue -ne [string]$reg.value)
        if ($changed) { $needsChange = $true }
        $ops += [pscustomobject]@{
            OpType        = 'Registry'
            Target        = "$($reg.path)\$($reg.name)"
            Path          = $reg.path
            Name          = $reg.name
            Type          = $reg.type
            CurrentValue  = if ($cur.ValueExisted) { $cur.OriginalValue } else { '<NotSet>' }
            DesiredValue  = $reg.value
            NeedsChange   = $changed
            Snapshot      = $cur
        }
    }

    foreach ($svc in @($tweak.services)) {
        $cur = Capture-ServiceState -Name $svc.name
        if (-not $cur.Existed) { continue }
        $changed = ($cur.StartupType -ne $svc.startupType)
        if ($changed) { $needsChange = $true }
        $ops += [pscustomobject]@{
            OpType        = 'Service'
            Target        = $svc.name
            Name          = $svc.name
            CurrentValue  = $cur.StartupType
            DesiredValue  = $svc.startupType
            StopService   = [bool]$svc.stop
            NeedsChange   = $changed
            Snapshot      = $cur
        }
    }

    foreach ($pol in @($tweak.localPolicy)) {
        if (-not $pol) { continue }
        $gpoEntries = if (([System.Management.Automation.PSTypeName]'WinOpt.Native.LocalGroupPolicy').Type) {
            [WinOpt.Native.LocalGroupPolicy]::ListEntries()
        } else { @() }
        $existing = $gpoEntries | Where-Object { $_.Key -eq $pol.key -and $_.ValueName -eq $pol.name } | Select-Object -First 1
        $curVal = if ($existing -and $existing.Type -eq 4 -and $existing.Data.Length -ge 4) { [BitConverter]::ToUInt32($existing.Data, 0) }
                  elseif ($existing) { '<Set>' } else { '<NotSet>' }
        $changed = ([string]$curVal -ne [string]$pol.value)
        if ($changed) { $needsChange = $true }
        $ops += [pscustomobject]@{
            OpType       = 'LocalPolicy'
            Target       = "Registry.pol::$($pol.key)\$($pol.name)"
            Key          = $pol.key
            Name         = $pol.name
            Type         = $pol.type
            CurrentValue = $curVal
            DesiredValue = $pol.value
            NeedsChange  = $changed
            Snapshot     = [pscustomobject]@{ OpType = 'LocalPolicy'; Key = $pol.key; Name = $pol.name; Existed = ($null -ne $existing); OriginalValue = $curVal }
        }
    }

    foreach ($taskPath in @($tweak.scheduledTasks)) {
        if (-not $taskPath) { continue }
        $parts = $taskPath.TrimStart('\')
        $idx = $parts.LastIndexOf('\')
        $folder = if ($idx -ge 0) { "\" + $parts.Substring(0, $idx + 1) } else { "\" }
        $tName  = if ($idx -ge 0) { $parts.Substring($idx + 1) } else { $parts }
        $tObj = Get-ScheduledTask -TaskPath $folder -TaskName $tName -ErrorAction SilentlyContinue
        if (-not $tObj) { continue }
        $curState = [string]$tObj.State
        $changed = ($curState -ne 'Disabled')
        if ($changed) { $needsChange = $true }
        $ops += [pscustomobject]@{
            OpType       = 'ScheduledTask'
            Target       = $taskPath
            TaskPath     = $folder
            TaskName     = $tName
            CurrentValue = $curState
            DesiredValue = 'Disabled'
            NeedsChange  = $changed
            Snapshot     = [pscustomobject]@{ OpType = 'ScheduledTask'; TaskPath = $folder; TaskName = $tName; OriginalState = $curState }
        }
    }

    $planItems += [pscustomobject]@{
        Id         = $id
        Title      = $tweak.title
        Category   = $tweak.category
        RiskTier   = $tweak.riskTier
        Status     = if ($needsChange) { 'PendingChange' } else { 'AlreadyCompliant' }
        Reason     = if ($needsChange) { 'Changes required' } else { 'Already matches desired state' }
        Operations = $ops
    }
}

$result = [pscustomobject]@{
    Mode          = if ($Apply) { 'Apply' } else { 'DryRun' }
    OSBuild       = $osBuild
    IsLaptop      = $isLaptop
    HasSSD        = $hasSsd
    IsAdmin       = $isAdmin
    TransactionId = $null
    SnapshotPath  = $null
    RestorePoint  = $null
    Plan          = $planItems
}

if ($Apply) {
    if (-not $isAdmin) {
        throw "Administrator privileges are required when running with -Apply."
    }

    $pendingOps = @($planItems | Where-Object { $_.Status -eq 'PendingChange' } | ForEach-Object { $_.Operations } | Where-Object { $_.NeedsChange })
    if ($pendingOps.Count -gt 0) {
        if ($CreateRestorePoint) {
            $rpLabel = if ($Preset) { $Preset } else { 'Custom' }
            $result.RestorePoint = New-WinOptRestorePoint -Description ("WinOpt_" + $rpLabel)
        }

        $txId = "tx_" + (Get-Date -Format 'yyyyMMdd_HHmmss') + "_" + ([guid]::NewGuid().ToString().Substring(0,6))
        $snapshots = @($pendingOps | ForEach-Object { $_.Snapshot })
        $txLabel = if ($Preset) { $Preset } else { ($requestedIds -join ',') }
        $result.TransactionId = $txId
        $result.SnapshotPath  = Save-WinOptTransactionSnapshot -TransactionId $txId -Label $txLabel -Items $snapshots

        foreach ($item in $planItems) {
            if ($item.Status -ne 'PendingChange') { continue }
            $errors = @()
            foreach ($op in $item.Operations) {
                if (-not $op.NeedsChange) { continue }
                try {
                    if ($op.OpType -eq 'Registry') {
                        if (-not (Test-Path -LiteralPath $op.Path)) { New-Item -Path $op.Path -Force | Out-Null }
                        New-ItemProperty -LiteralPath $op.Path -Name $op.Name -Value $op.DesiredValue -PropertyType $op.Type -Force | Out-Null
                    } elseif ($op.OpType -eq 'Service') {
                        if ($op.StopService) { Stop-Service -Name $op.Name -Force -ErrorAction SilentlyContinue }
                        Set-Service -Name $op.Name -StartupType $op.DesiredValue -ErrorAction Stop
                    } elseif ($op.OpType -eq 'LocalPolicy') {
                        if ($op.Type -eq 'DWord') {
                            [WinOpt.Native.LocalGroupPolicy]::SetDWord($op.Key, $op.Name, [uint32]$op.DesiredValue)
                        } else {
                            [WinOpt.Native.LocalGroupPolicy]::SetString($op.Key, $op.Name, [string]$op.DesiredValue)
                        }
                    } elseif ($op.OpType -eq 'ScheduledTask') {
                        Disable-ScheduledTask -TaskPath $op.TaskPath -TaskName $op.TaskName -ErrorAction Stop | Out-Null
                    }
                } catch {
                    $errors += "$($op.Target): $($_.Exception.Message)"
                }
            }
            if ($errors.Count -eq 0) {
                $item.Status = 'Applied'
                $item.Reason = 'Successfully applied'
            } else {
                $item.Status = 'PartialError'
                $item.Reason = ($errors -join '; ')
            }
        }
    }
}

if ($AsJson) {
    $result | ConvertTo-Json -Depth 6
} else {
    $result
}
