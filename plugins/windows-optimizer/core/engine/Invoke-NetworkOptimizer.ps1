<#
.SYNOPSIS
    Network & DNS Optimizer (Benchmark, DNS switching, Flush/Reset, and safe Hosts inspection).
#>
[CmdletBinding()]
param(
    [ValidateSet('BenchmarkDns', 'SetDns', 'ResetDns', 'FlushDns', 'InspectHosts')]
    [string]$Action = 'BenchmarkDns',
    [string]$ProviderId = 'cloudflare',
    [string]$InterfaceAlias,
    [switch]$Apply,
    [switch]$AsJson
)

$ErrorActionPreference = 'Stop'
$catalogPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'catalog\dns-providers.json'
$dnsCatalog  = Get-Content -LiteralPath $catalogPath -Raw -Encoding UTF8 | ConvertFrom-Json

if ($Action -eq 'BenchmarkDns') {
    $ping = New-Object System.Net.NetworkInformation.Ping
    $bench = @()
    foreach ($p in $dnsCatalog.providers) {
        $ip = $p.ipv4[0]
        $times = @()
        for ($i = 0; $i -lt 3; $i++) {
            try {
                $r = $ping.Send($ip, 1500)
                if ($r.Status -eq 'Success') { $times += $r.RoundtripTime }
            } catch {}
        }
        $avg = if ($times.Count -gt 0) { [math]::Round(($times | Measure-Object -Average).Average, 1) } else { -1 }
        $bench += [pscustomobject]@{
            Id          = $p.id
            Name        = $p.name
            PrimaryIPv4 = $ip
            AvgMs       = $avg
            Description = $p.description
        }
    }
    $ranked = @($bench | Sort-Object { if ($_.AvgMs -lt 0) { 99999 } else { $_.AvgMs } })
    $out = [pscustomobject]@{ Action = 'BenchmarkDns'; RankedProviders = $ranked }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}

if ($Action -eq 'InspectHosts') {
    $hostsPath = "$env:SystemRoot\System32\drivers\etc\hosts"
    $entries = @(Get-Content -LiteralPath $hostsPath -ErrorAction SilentlyContinue | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith('#') })
    $out = [pscustomobject]@{ Action = 'InspectHosts'; Path = $hostsPath; ActiveEntryCount = $entries.Count; Entries = $entries }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}

if ($Action -eq 'FlushDns') {
    if ($Apply) { ipconfig /flushdns | Out-Null }
    $out = [pscustomobject]@{ Mode = if ($Apply) { 'Apply' } else { 'DryRun' }; Action = 'FlushDns'; Command = 'ipconfig /flushdns' }
    if ($AsJson) { $out | ConvertTo-Json -Depth 3 } else { $out }
    return
}

# Active adapters for SetDns / ResetDns
$adapters = @(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' -and (-not $InterfaceAlias -or $_.Name -eq $InterfaceAlias) })

if ($Action -eq 'SetDns') {
    $prov = $dnsCatalog.providers | Where-Object { $_.id -eq $ProviderId } | Select-Object -First 1
    if (-not $prov) { throw "Unknown DNS provider '$ProviderId'." }
    $ops = @()
    foreach ($a in $adapters) {
        $ops += "Set DNS on '$($a.Name)' to $($prov.name) ($($prov.ipv4 -join ', '))"
        if ($Apply) {
            Set-DnsClientServerAddress -InterfaceAlias $a.Name -ServerAddresses $prov.ipv4 -ErrorAction Stop
        }
    }
    $out = [pscustomobject]@{ Mode = if ($Apply) { 'Apply' } else { 'DryRun' }; Action = 'SetDns'; Provider = $prov.name; Operations = $ops }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}

if ($Action -eq 'ResetDns') {
    $ops = @()
    foreach ($a in $adapters) {
        $ops += "Reset DNS on '$($a.Name)' to DHCP automatic"
        if ($Apply) {
            Set-DnsClientServerAddress -InterfaceAlias $a.Name -ResetServerAddresses -ErrorAction Stop
        }
    }
    $out = [pscustomobject]@{ Mode = if ($Apply) { 'Apply' } else { 'DryRun' }; Action = 'ResetDns'; Operations = $ops }
    if ($AsJson) { $out | ConvertTo-Json -Depth 4 } else { $out }
    return
}
