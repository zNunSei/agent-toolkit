<#
.SYNOPSIS
    Safe Storage Cleanup (with size preview) and On-Demand Physical Memory Standby List Manager.
.DESCRIPTION
    - Scan/Clean mode: Previews reclaimable space (MB) across Temp, WU Cache, Delivery Optimization,
      WER, Minidumps, DirectX Shader Cache, and Browser Caches. Deletes only when -Apply is passed.
    - Memory mode: Uses WinOpt.Native.MemoryNative (NtSetSystemInformation) to inspect RAM or purge
      Low-Priority / Standby List on demand (never continuous loops, never redistributes RAMMap.exe).
#>
[CmdletBinding()]
param(
    [ValidateSet('ScanCleanup', 'RunCleanup', 'MemoryStatus', 'PurgeLowPriorityStandby', 'PurgeStandbyList')]
    [string]$Mode = 'ScanCleanup',
    [string[]]$TargetIds,
    [switch]$Apply,
    [switch]$AsJson
)

$ErrorActionPreference = 'SilentlyContinue'
$engineDir = $PSScriptRoot

if (-not ([System.Management.Automation.PSTypeName]'WinOpt.Native.MemoryNative').Type) {
    Add-Type -Path (Join-Path $engineDir 'MemoryNative.cs') -ErrorAction SilentlyContinue
}

if ($Mode -in @('MemoryStatus', 'PurgeLowPriorityStandby', 'PurgeStandbyList')) {
    if ($Mode -eq 'MemoryStatus' -or -not $Apply) {
        $snap = [WinOpt.Native.MemoryNative]::GetMemoryStatus()
        $out = [pscustomobject]@{
            Mode        = if ($Mode -eq 'MemoryStatus') { 'ReadOnly' } else { 'DryRun' }
            RequestedOp = $Mode
            Memory      = [pscustomobject]@{
                LoadPercent = $snap.MemoryLoadPercent
                TotalGB     = [math]::Round($snap.TotalPhysicalBytes / 1GB, 2)
                UsedGB      = [math]::Round($snap.UsedPhysicalBytes / 1GB, 2)
                AvailableGB = [math]::Round($snap.AvailablePhysicalBytes / 1GB, 2)
            }
        }
        if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
        return
    }

    $cmd = if ($Mode -eq 'PurgeLowPriorityStandby') { [WinOpt.Native.MemoryListCommand]::PurgeLowPriorityStandbyList }
           else { [WinOpt.Native.MemoryListCommand]::PurgeStandbyList }
    $res = [WinOpt.Native.MemoryNative]::ExecuteMemoryListCommand($cmd)
    $out = [pscustomobject]@{
        Mode               = 'Apply'
        Command            = $res.Command
        Success            = $res.Success
        Message            = $res.Message
        FreedMBEstimate    = [math]::Round($res.FreedBytesEstimate / 1MB, 1)
        BeforeAvailableGB  = [math]::Round($res.Before.AvailablePhysicalBytes / 1GB, 2)
        AfterAvailableGB   = [math]::Round($res.After.AvailablePhysicalBytes / 1GB, 2)
    }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}

# Storage Cleanup Targets
$allTargets = @(
    [pscustomobject]@{ Id = 'user-temp';       Name = 'Temporários do usuário';      Paths = @($env:TEMP); NeedsAdmin = $false },
    [pscustomobject]@{ Id = 'win-temp';        Name = 'Temporários do Windows';      Paths = @("$env:SystemRoot\Temp"); NeedsAdmin = $true },
    [pscustomobject]@{ Id = 'wu-cache';        Name = 'Cache do Windows Update';     Paths = @("$env:SystemRoot\SoftwareDistribution\Download"); NeedsAdmin = $true },
    [pscustomobject]@{ Id = 'delivery-opt';    Name = 'Delivery Optimization Cache'; Paths = @("$env:SystemRoot\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache"); NeedsAdmin = $true },
    [pscustomobject]@{ Id = 'wer-reports';     Name = 'Relatórios de Erro (WER)';    Paths = @("$env:ProgramData\Microsoft\Windows\WER\ReportArchive", "$env:ProgramData\Microsoft\Windows\WER\ReportQueue"); NeedsAdmin = $true },
    [pscustomobject]@{ Id = 'minidumps';       Name = 'Dumps de memória (BSOD)';     Paths = @("$env:SystemRoot\Minidump"); NeedsAdmin = $true },
    [pscustomobject]@{ Id = 'dx-shaders';      Name = 'Cache de Shaders DirectX';    Paths = @("$env:LOCALAPPDATA\D3DSCache"); NeedsAdmin = $false },
    [pscustomobject]@{ Id = 'chrome-cache';    Name = 'Cache do Google Chrome';      Paths = @("$env:LOCALAPPDATA\Google\Chrome\User Data\Default\Cache\Cache_Data"); NeedsAdmin = $false },
    [pscustomobject]@{ Id = 'edge-cache';      Name = 'Cache do Microsoft Edge';     Paths = @("$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default\Cache\Cache_Data"); NeedsAdmin = $false }
)

$selected = if ($TargetIds) { @($allTargets | Where-Object { $TargetIds -contains $_.Id }) } else { $allTargets }

function Measure-PathsBytes {
    param([string[]]$Paths)
    $sum = [int64]0
    foreach ($p in $Paths) {
        if (Test-Path -LiteralPath $p) {
            $m = Get-ChildItem -LiteralPath $p -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum
            if ($m -and $m.Sum) { $sum += [int64]$m.Sum }
        }
    }
    return $sum
}

$results = @()
$totalBytes = [int64]0
$doDelete = ($Mode -eq 'RunCleanup' -and $Apply)

foreach ($t in $selected) {
    $bytes = Measure-PathsBytes -Paths $t.Paths
    $totalBytes += $bytes
    $status = if ($doDelete) { 'Cleaned' } else { 'Preview' }

    if ($doDelete -and $bytes -gt 0) {
        $stoppedWu = $false
        if ($t.Id -eq 'wu-cache') {
            $wu = Get-Service -Name wuauserv -ErrorAction SilentlyContinue
            if ($wu -and $wu.Status -eq 'Running') { Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue; $stoppedWu = $true }
        }
        foreach ($p in $t.Paths) {
            if (Test-Path -LiteralPath $p) {
                Get-ChildItem -LiteralPath $p -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
        if ($stoppedWu) { Start-Service -Name wuauserv -ErrorAction SilentlyContinue }
    }

    $results += [pscustomobject]@{
        Id         = $t.Id
        Name       = $t.Name
        SizeMB     = [math]::Round($bytes / 1MB, 2)
        NeedsAdmin = $t.NeedsAdmin
        Status     = $status
    }
}

$out = [pscustomobject]@{
    Mode        = if ($doDelete) { 'Apply' } else { 'Preview' }
    TotalSizeMB = [math]::Round($totalBytes / 1MB, 2)
    TotalSizeGB = [math]::Round($totalBytes / 1GB, 2)
    Targets     = $results
}

if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
