<#
.SYNOPSIS
    Read-only comprehensive Windows system audit for Windows Optimizer Suite.
.DESCRIPTION
    Collects OS build, Desktop vs. Laptop status, SSD/HDD storage profile, physical memory
    snapshot (via MemoryNative.cs), security/gaming flags, key services, startup count,
    and optional DNS latency benchmark. Never mutates system state.
#>
[CmdletBinding()]
param(
    [switch]$DnsBenchmark,
    [switch]$AsJson
)

$ErrorActionPreference = 'SilentlyContinue'
$engineDir = $PSScriptRoot

# Load MemoryNative.cs if not already loaded
if (-not ([System.Management.Automation.PSTypeName]'WinOpt.Native.MemoryNative').Type) {
    $memCs = Join-Path $engineDir 'MemoryNative.cs'
    if (Test-Path $memCs) {
        Add-Type -Path $memCs -ErrorAction SilentlyContinue
    }
}

function Get-RegVal {
    param([string]$Path, [string]$Name, $Default = $null)
    if (Test-Path -LiteralPath $Path) {
        $item = Get-ItemProperty -LiteralPath $Path -Name $Name -ErrorAction SilentlyContinue
        if ($null -ne $item -and $null -ne $item.$Name) { return $item.$Name }
    }
    return $Default
}

# 1. OS & Elevation
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$cv = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$build = [int]$cv.CurrentBuildNumber
$ubr = $cv.UBR
$osFamily = if ($build -ge 22000) { 'Windows 11' } elseif ($build -ge 10240) { 'Windows 10' } else { 'Legacy Windows' }

# 2. Hardware & Form Factor
$battery = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue
$isLaptop = ($null -ne $battery)
$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1)
$gpus = @(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name })

$disks = @()
try {
    $disks = @(Get-PhysicalDisk | ForEach-Object {
        [pscustomobject]@{
            FriendlyName = $_.FriendlyName
            MediaType    = [string]$_.MediaType
            BusType      = [string]$_.BusType
            SizeGB       = [math]::Round($_.Size / 1GB, 1)
            HealthStatus = [string]$_.HealthStatus
        }
    })
} catch {
    $disks = @(Get-CimInstance Win32_DiskDrive | ForEach-Object {
        [pscustomobject]@{
            FriendlyName = $_.Model
            MediaType    = $_.MediaType
            BusType      = $_.InterfaceType
            SizeGB       = [math]::Round($_.Size / 1GB, 1)
            HealthStatus = $_.Status
        }
    })
}
$hasSsd = @($disks | Where-Object { $_.MediaType -match 'SSD|SCM' -or $_.BusType -eq 'NVMe' }).Count -gt 0
$hasHdd = @($disks | Where-Object { $_.MediaType -eq 'HDD' }).Count -gt 0

$volumes = @(Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | ForEach-Object {
    [pscustomobject]@{
        Drive       = $_.DeviceID
        TotalGB     = [math]::Round($_.Size / 1GB, 1)
        FreeGB      = [math]::Round($_.FreeSpace / 1GB, 1)
        FreePercent = if ($_.Size -gt 0) { [math]::Round(($_.FreeSpace / $_.Size) * 100, 1) } else { 0 }
    }
})

# 3. Physical Memory
$memInfo = $null
if (([System.Management.Automation.PSTypeName]'WinOpt.Native.MemoryNative').Type) {
    $snap = [WinOpt.Native.MemoryNative]::GetMemoryStatus()
    $memInfo = [pscustomobject]@{
        LoadPercent = $snap.MemoryLoadPercent
        TotalGB     = [math]::Round($snap.TotalPhysicalBytes / 1GB, 2)
        UsedGB      = [math]::Round($snap.UsedPhysicalBytes / 1GB, 2)
        AvailableGB = [math]::Round($snap.AvailablePhysicalBytes / 1GB, 2)
    }
}

# 4. Power Plan & Security/Gaming Flags
$activeSchemeRaw = (powercfg /getactivescheme 2>$null) -join ' '
$activePowerPlan = if ($activeSchemeRaw -match '\(([^)]+)\)') { $Matches[1] } else { $activeSchemeRaw.Trim() }

$flags = [pscustomobject]@{
    AllowTelemetry           = Get-RegVal 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\DataCollection' 'AllowTelemetry' 'NotSet'
    ConsumerFeaturesDisabled = Get-RegVal 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent' 'DisableWindowsConsumerFeatures' 'NotSet'
    WPBTDisabled             = Get-RegVal 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager' 'DisableWpbtExecution' 'NotSet'
    HAGS_HwSchMode           = Get-RegVal 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' 'HwSchMode' 'NotSet'
    GameModeEnabled          = Get-RegVal 'HKCU:\Software\Microsoft\GameBar' 'AutoGameModeEnabled' 'NotSet'
    GameDVREnabled           = Get-RegVal 'HKCU:\System\GameConfigStore' 'GameDVR_Enabled' 'NotSet'
    NetworkThrottlingIndex   = Get-RegVal 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile' 'NetworkThrottlingIndex' 'Default(10)'
    HVCI_MemoryIntegrity     = Get-RegVal 'HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity' 'Enabled' 'NotSet'
    ActivePowerPlan          = $activePowerPlan
}

# 5. Key Services State
$keySvcNames = @('DiagTrack', 'dmwappushservice', 'SysMain', 'WSearch', 'WerSvc', 'wuauserv', 'DoSvc', 'Spooler', 'Fax')
$services = @(foreach ($sn in $keySvcNames) {
    $s = Get-Service -Name $sn -ErrorAction SilentlyContinue
    if ($s) {
        [pscustomobject]@{
            Name        = $s.Name
            Status      = [string]$s.Status
            StartupType = [string]$s.StartType
        }
    }
})

# 6. Startup Entries Count
$startupCount = 0
foreach ($rp in @(
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run',
    'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run'
)) {
    if (Test-Path $rp) {
        $props = (Get-ItemProperty $rp).PSObject.Properties | Where-Object { $_.Name -notlike 'PS*' }
        $startupCount += @($props).Count
    }
}

# 7. Optional DNS Benchmark
$dnsResults = @()
if ($DnsBenchmark) {
    $providers = @(
        @{ Name = 'Cloudflare'; IP = '1.1.1.1' },
        @{ Name = 'Google';     IP = '8.8.8.8' },
        @{ Name = 'Quad9';      IP = '9.9.9.9' },
        @{ Name = 'AdGuard';    IP = '94.140.14.14' },
        @{ Name = 'OpenDNS';    IP = '208.67.222.222' }
    )
    $ping = New-Object System.Net.NetworkInformation.Ping
    foreach ($p in $providers) {
        $times = @()
        for ($i = 0; $i -lt 3; $i++) {
            try {
                $r = $ping.Send($p.IP, 1500)
                if ($r.Status -eq 'Success') { $times += $r.RoundtripTime }
            } catch {}
        }
        $avg = if ($times.Count -gt 0) { [math]::Round(($times | Measure-Object -Average).Average, 1) } else { -1 }
        $dnsResults += [pscustomobject]@{ Provider = $p.Name; IP = $p.IP; AvgMs = $avg }
    }
    $dnsResults = @($dnsResults | Sort-Object { if ($_.AvgMs -lt 0) { 99999 } else { $_.AvgMs } })
}

$report = [pscustomobject]@{
    TimestampUtc = (Get-Date).ToUniversalTime().ToString('o')
    OS           = [pscustomobject]@{
        Family       = $osFamily
        ProductName  = $cv.ProductName
        DisplayVer   = $cv.DisplayVersion
        Build        = $build
        UBR          = $ubr
        IsAdmin      = $isAdmin
    }
    Hardware     = [pscustomobject]@{
        DeviceType = if ($isLaptop) { 'Laptop' } else { 'Desktop' }
        IsLaptop   = $isLaptop
        CPU        = $cpu.Name.Trim()
        Cores      = $cpu.NumberOfCores
        Threads    = $cpu.NumberOfLogicalProcessors
        GPUs       = $gpus
        HasSSD     = $hasSsd
        HasHDD     = $hasHdd
        Disks      = $disks
        Volumes    = $volumes
    }
    Memory       = $memInfo
    StateFlags   = $flags
    Services     = $services
    StartupCount = $startupCount
    DnsBenchmark = $dnsResults
}

if ($AsJson) {
    $report | ConvertTo-Json -Depth 6
} else {
    $report
}
