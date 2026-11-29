<#
.SYNOPSIS
    Per-executable Windows Game Profile manager (GPU High Performance & FSO override).
.DESCRIPTION
    Configures targeted gaming optimizations per .exe instead of degrading global OS behavior.
    Manages HKCU:\Software\Microsoft\DirectX\UserGpuPreferences (GpuPreference=2) and optional
    AppCompatFlags\Layers (~ DISABLEDXMAXIMIZEDWINDOWEDMODE). Defaults to Dry-Run unless -Apply.
#>
[CmdletBinding()]
param(
    [ValidateSet('List', 'Add', 'Remove')]
    [string]$Action = 'List',
    [string]$ExePath,
    [switch]$DisableFSO,
    [switch]$Apply,
    [switch]$AsJson
)

$ErrorActionPreference = 'Stop'
$gpuKey = 'HKCU:\Software\Microsoft\DirectX\UserGpuPreferences'
$fsoKey = 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers'

if ($Action -eq 'List') {
    $profiles = @()
    if (Test-Path -LiteralPath $gpuKey) {
        $props = (Get-ItemProperty -LiteralPath $gpuKey).PSObject.Properties | Where-Object { $_.Name -notlike 'PS*' -and $_.Name -ne 'DirectXUserGlobalSettings' }
        foreach ($p in $props) {
            $fsoVal = $null
            if (Test-Path -LiteralPath $fsoKey) {
                $fsoItem = Get-ItemProperty -LiteralPath $fsoKey -Name $p.Name -ErrorAction SilentlyContinue
                if ($fsoItem) { $fsoVal = $fsoItem.($p.Name) }
            }
            $profiles += [pscustomobject]@{
                ExePath       = $p.Name
                GpuPreference = $p.Value
                CompatFlags   = $fsoVal
            }
        }
    }
    $out = [pscustomobject]@{ Action = 'List'; Count = $profiles.Count; Profiles = $profiles }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}

if (-not $ExePath -or -not ($ExePath -match '\.exe$')) {
    throw "Provide a valid full path to a .exe file via -ExePath."
}

$resolvedPath = if (Test-Path -LiteralPath $ExePath) { (Resolve-Path -LiteralPath $ExePath).Path } else { $ExePath }
$plannedOps = @()

if ($Action -eq 'Add') {
    $plannedOps += "Set $gpuKey\$resolvedPath = 'GpuPreference=2;' (High Performance GPU)"
    if ($DisableFSO) {
        $plannedOps += "Set $fsoKey\$resolvedPath = '~ DISABLEDXMAXIMIZEDWINDOWEDMODE'"
    }
    if ($Apply) {
        if (-not (Test-Path -LiteralPath $gpuKey)) { New-Item -Path $gpuKey -Force | Out-Null }
        New-ItemProperty -LiteralPath $gpuKey -Name $resolvedPath -Value 'GpuPreference=2;' -PropertyType String -Force | Out-Null
        if ($DisableFSO) {
            if (-not (Test-Path -LiteralPath $fsoKey)) { New-Item -Path $fsoKey -Force | Out-Null }
            New-ItemProperty -LiteralPath $fsoKey -Name $resolvedPath -Value '~ DISABLEDXMAXIMIZEDWINDOWEDMODE' -PropertyType String -Force | Out-Null
        }
    }
} elseif ($Action -eq 'Remove') {
    $plannedOps += "Remove $gpuKey\$resolvedPath"
    $plannedOps += "Remove $fsoKey\$resolvedPath (if present)"
    if ($Apply) {
        if (Test-Path -LiteralPath $gpuKey) { Remove-ItemProperty -LiteralPath $gpuKey -Name $resolvedPath -ErrorAction SilentlyContinue }
        if (Test-Path -LiteralPath $fsoKey) { Remove-ItemProperty -LiteralPath $fsoKey -Name $resolvedPath -ErrorAction SilentlyContinue }
    }
}

$out = [pscustomobject]@{
    Mode       = if ($Apply) { 'Apply' } else { 'DryRun' }
    Action     = $Action
    ExePath    = $resolvedPath
    Operations = $plannedOps
}
if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
