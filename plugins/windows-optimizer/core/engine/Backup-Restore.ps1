<#
.SYNOPSIS
    Transactional snapshot, System Restore Point, and rollback helpers for Windows Optimizer Suite.
#>
$script:WinOptStoreRoot = if (([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Join-Path $env:ProgramData 'WinOptimizerSuite\Transactions'
} else {
    Join-Path $env:LOCALAPPDATA 'WinOptimizerSuite\Transactions'
}

function Get-WinOptTransactionStore {
    if (-not (Test-Path -LiteralPath $script:WinOptStoreRoot)) {
        New-Item -ItemType Directory -Path $script:WinOptStoreRoot -Force | Out-Null
    }
    return $script:WinOptStoreRoot
}

function New-WinOptRestorePoint {
    [CmdletBinding()]
    param(
        [string]$Description = ("WinOptimizerSuite_" + (Get-Date -Format 'yyyyMMdd_HHmmss'))
    )
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        return [pscustomobject]@{ Success = $false; Message = 'Administrator elevation required to create a System Restore Point.' }
    }
    try {
        $srKey = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'
        if (Test-Path $srKey) {
            Set-ItemProperty -Path $srKey -Name 'SystemRestorePointCreationFrequency' -Value 0 -Type DWord -ErrorAction SilentlyContinue
        }
        Enable-ComputerRestore -Drive "$($env:SystemDrive)\" -ErrorAction SilentlyContinue
        Checkpoint-Computer -Description $Description -RestorePointType 'MODIFY_SETTINGS' -ErrorAction Stop
        return [pscustomobject]@{ Success = $true; Description = $Description; Message = 'System Restore Point created.' }
    } catch {
        return [pscustomobject]@{ Success = $false; Description = $Description; Message = $_.Exception.Message }
    }
}

function Capture-RegistryState {
    param([string]$Path, [string]$Name)
    $keyExists = Test-Path -LiteralPath $Path
    $valExists = $false
    $val = $null
    $kind = $null

    if ($keyExists) {
        try {
            $item = Get-Item -LiteralPath $Path -ErrorAction Stop
            if ($item.GetValueNames() -contains $Name) {
                $valExists = $true
                $val = $item.GetValue($Name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
                $kind = $item.GetValueKind($Name).ToString()
            }
        } catch {}
    }

    return [pscustomobject]@{
        OpType      = 'Registry'
        Path        = $Path
        Name        = $Name
        KeyExisted  = $keyExists
        ValueExisted = $valExists
        OriginalValue = $val
        OriginalKind  = $kind
    }
}

function Capture-ServiceState {
    param([string]$Name)
    $svc = Get-Service -Name $Name -ErrorAction SilentlyContinue
    if (-not $svc) {
        return [pscustomobject]@{ OpType = 'Service'; Name = $Name; Existed = $false }
    }
    return [pscustomobject]@{
        OpType      = 'Service'
        Name        = $Name
        Existed     = $true
        StartupType = [string]$svc.StartType
        Status      = [string]$svc.Status
    }
}

function Save-WinOptTransactionSnapshot {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$TransactionId,
        [Parameter(Mandatory)][string]$Label,
        [Parameter(Mandatory)][array]$Items
    )
    $store = Get-WinOptTransactionStore
    $file = Join-Path $store "$TransactionId.json"
    $payload = [pscustomobject]@{
        TransactionId = $TransactionId
        TimestampUtc  = (Get-Date).ToUniversalTime().ToString('o')
        Label         = $Label
        Items         = $Items
    }
    $payload | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $file -Encoding UTF8
    return $file
}

function Get-WinOptTransactions {
    $store = Get-WinOptTransactionStore
    @(Get-ChildItem -LiteralPath $store -Filter '*.json' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | ForEach-Object {
        $doc = Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json
        [pscustomobject]@{
            TransactionId = $doc.TransactionId
            TimestampUtc  = $doc.TimestampUtc
            Label         = $doc.Label
            ItemCount     = @($doc.Items).Count
            Path          = $_.FullName
        }
    })
}

function Restore-WinOptTransaction {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][string]$TransactionId,
        [switch]$WhatIf
    )
    $store = Get-WinOptTransactionStore
    $file = Join-Path $store "$TransactionId.json"
    if (-not (Test-Path -LiteralPath $file)) {
        throw "Transaction snapshot not found: $file"
    }

    $doc = Get-Content -LiteralPath $file -Raw | ConvertFrom-Json
    $results = @()

    # Rollback in reverse order
    $items = @($doc.Items)
    [array]::Reverse($items)

    foreach ($item in $items) {
        if ($item.OpType -eq 'Registry') {
            $action = if ($item.ValueExisted) { "Restore $($item.Path)\$($item.Name) = $($item.OriginalValue) ($($item.OriginalKind))" }
                      else { "Remove $($item.Path)\$($item.Name)" }
            if ($WhatIf) {
                $results += [pscustomobject]@{ Op = $action; Status = 'WhatIf' }
                continue
            }
            try {
                if ($item.ValueExisted) {
                    if (-not (Test-Path -LiteralPath $item.Path)) { New-Item -Path $item.Path -Force | Out-Null }
                    New-ItemProperty -LiteralPath $item.Path -Name $item.Name -Value $item.OriginalValue -PropertyType $item.OriginalKind -Force | Out-Null
                } else {
                    if (Test-Path -LiteralPath $item.Path) {
                        Remove-ItemProperty -LiteralPath $item.Path -Name $item.Name -ErrorAction SilentlyContinue
                    }
                }
                $results += [pscustomobject]@{ Op = $action; Status = 'Reverted' }
            } catch {
                $results += [pscustomobject]@{ Op = $action; Status = "Error: $($_.Exception.Message)" }
            }
        } elseif ($item.OpType -eq 'Service' -and $item.Existed) {
            $action = "Restore service $($item.Name) StartupType=$($item.StartupType)"
            if ($WhatIf) {
                $results += [pscustomobject]@{ Op = $action; Status = 'WhatIf' }
                continue
            }
            try {
                Set-Service -Name $item.Name -StartupType $item.StartupType -ErrorAction Stop
                if ($item.Status -eq 'Running') { Start-Service -Name $item.Name -ErrorAction SilentlyContinue }
                $results += [pscustomobject]@{ Op = $action; Status = 'Reverted' }
            } catch {
                $results += [pscustomobject]@{ Op = $action; Status = "Error: $($_.Exception.Message)" }
            }
        }
    }

    return [pscustomobject]@{
        TransactionId = $TransactionId
        DryRun        = [bool]$WhatIf
        Results       = $results
    }
}
