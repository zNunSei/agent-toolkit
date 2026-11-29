<#
.SYNOPSIS
    Safe declarative Appx/Provisioned bloatware scanner and remover.
.DESCRIPTION
    Evaluates installed Appx packages against core/catalog/appx-catalog.json while strictly
    protecting Microsoft Store, WinGet, WebView2, VCLibs, and (by default) Xbox/Game Pass.
    Defaults to Dry-Run; pass -Apply to uninstall.
#>
[CmdletBinding()]
param(
    [ValidateSet('Minimal', 'Standard', 'Aggressive')]
    [string]$Preset = 'Standard',
    [string[]]$ExtraPatterns,
    [bool]$PreserveXbox = $true,
    [switch]$Apply,
    [switch]$AsJson
)

$ErrorActionPreference = 'SilentlyContinue'
$catalogPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'catalog\appx-catalog.json'
$catalog = Get-Content -LiteralPath $catalogPath -Raw -Encoding UTF8 | ConvertFrom-Json

$protected = @($catalog.protectedPatterns)
if ($PreserveXbox) {
    $protected += @($catalog.xboxProtectedPatterns)
}

$targets = @($catalog.presets.$Preset)
if ($ExtraPatterns) { $targets += $ExtraPatterns }
$targets = @($targets | Select-Object -Unique)

function Test-IsProtected {
    param([string]$PkgName)
    foreach ($p in $protected) {
        if ($PkgName -like "*$p*") { return $true }
    }
    return $false
}

$installed = @(Get-AppxPackage)
$matched = @()

foreach ($pkg in $installed) {
    if (Test-IsProtected -PkgName $pkg.Name) { continue }
    foreach ($pat in $targets) {
        if ($pkg.Name -eq $pat -or $pkg.Name -like "*$pat*") {
            $matched += [pscustomobject]@{
                Name            = $pkg.Name
                PackageFullName = $pkg.PackageFullName
                Version         = $pkg.Version
                Status          = 'PendingRemoval'
            }
            break
        }
    }
}

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if ($Apply -and $matched.Count -gt 0) {
    foreach ($m in $matched) {
        try {
            Remove-AppxPackage -Package $m.PackageFullName -ErrorAction Stop
            if ($isAdmin) {
                $prov = Get-AppxProvisionedPackage -Online | Where-Object { $_.DisplayName -eq $m.Name }
                foreach ($pp in $prov) {
                    Remove-AppxProvisionedPackage -Online -PackageName $pp.PackageName -ErrorAction SilentlyContinue | Out-Null
                }
            }
            $m.Status = 'Removed'
        } catch {
            $m.Status = "Error: $($_.Exception.Message)"
        }
    }
}

$out = [pscustomobject]@{
    Mode            = if ($Apply) { 'Apply' } else { 'DryRun' }
    Preset          = $Preset
    PreserveXbox    = $PreserveXbox
    IsAdmin         = $isAdmin
    MatchedCount    = $matched.Count
    Packages        = $matched
}

if ($AsJson) { $out | ConvertTo-Json -Depth 5 } else { $out }
