<#
.SYNOPSIS
    Verifies Claude-Mem installation and Antigravity CLI integration status on Windows.
#>

Write-Host "=== Claude-Mem & Antigravity Setup Verification ===" -ForegroundColor Cyan

# 1. Check Node / Bun / NPX
$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
$bunCmd = Get-Command bun -ErrorAction SilentlyContinue
$npxCmd = Get-Command npx -ErrorAction SilentlyContinue

if (-not $nodeCmd -and (Test-Path "C:\Program Files\nodejs\node.exe")) {
    $env:Path += ";C:\Program Files\nodejs"
    $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
}
if (-not $bunCmd -and (Test-Path "$env:USERPROFILE\.bun\bin\bun.exe")) {
    $env:Path += ";$env:USERPROFILE\.bun\bin"
    $bunCmd = Get-Command bun -ErrorAction SilentlyContinue
}

if ($nodeCmd) {
    Write-Host "[OK] Node.js is available: $(node -v)" -ForegroundColor Green
} else {
    Write-Host "[WARN] Node.js is not found in PATH." -ForegroundColor Yellow
}

if ($bunCmd) {
    Write-Host "[OK] Bun is available: $(bun -v)" -ForegroundColor Green
} else {
    Write-Host "[WARN] Bun is not found in PATH." -ForegroundColor Yellow
}

if ($npxCmd -or (Get-Command npx -ErrorAction SilentlyContinue)) {
    Write-Host "[OK] npx is available: $(npx -v)" -ForegroundColor Green
} else {
    Write-Host "[WARN] npx is not found in PATH." -ForegroundColor Yellow
}

# 2. Check Antigravity / Gemini directories
$geminiDir = Join-Path $env:USERPROFILE ".gemini"
$hooksPath = Join-Path $geminiDir "config\hooks.json"
$mcpConfig1 = Join-Path $geminiDir "config\mcp_config.json"
$mcpConfig2 = Join-Path $geminiDir "antigravity\mcp_config.json"
$claudeMemDir = Join-Path $env:USERPROFILE ".claude-mem"
$settingsPath = Join-Path $claudeMemDir "settings.json"

Write-Host "`n--- Checking Antigravity Configuration Paths ---" -ForegroundColor Cyan

# Hooks
if (Test-Path $hooksPath) {
    $hooksContent = Get-Content $hooksPath -Raw -ErrorAction SilentlyContinue
    if ($hooksContent -match "claude-mem") {
        Write-Host "[OK] Hooks registered in $hooksPath" -ForegroundColor Green
    } else {
        Write-Host "[INFO] $hooksPath exists, but claude-mem hook is not yet registered." -ForegroundColor Yellow
    }
} else {
    Write-Host "[INFO] Hooks file not found at $hooksPath." -ForegroundColor Gray
}

# MCP configs
$mcpFound = $false
foreach ($mcpPath in @($mcpConfig1, $mcpConfig2)) {
    if (Test-Path $mcpPath) {
        $mcpContent = Get-Content $mcpPath -Raw -ErrorAction SilentlyContinue
        if ($mcpContent -match "claude-mem") {
            Write-Host "[OK] MCP server registered in $mcpPath" -ForegroundColor Green
            $mcpFound = $true
        }
    }
}
if (-not $mcpFound) {
    Write-Host "[INFO] Claude-Mem MCP server not registered in MCP configs." -ForegroundColor Gray
}

# Settings & AI Provider
Write-Host "`n--- Checking Claude-Mem Provider Configuration ---" -ForegroundColor Cyan
if (Test-Path $settingsPath) {
    Write-Host "[OK] Settings file found at $settingsPath" -ForegroundColor Green
    Get-Content $settingsPath | Write-Host -ForegroundColor DarkGray
} else {
    Write-Host "[INFO] No custom settings at $settingsPath. Default observer/provider will be used." -ForegroundColor Gray
}

# 3. Check Worker Port
$workerPort = 37775
if ($settingsContent -match '"CLAUDE_MEM_WORKER_PORT":\s*"(\d+)"') {
    $workerPort = [int]$matches[1]
}
Write-Host "`n--- Checking Claude-Mem Worker Port ($workerPort) ---" -ForegroundColor Cyan
try {
    $tcpClient = New-Object System.Net.Sockets.TcpClient
    $asyncResult = $tcpClient.BeginConnect("127.0.0.1", $workerPort, $null, $null)
    $waitHandle = $asyncResult.AsyncWaitHandle.WaitOne(800, $false)
    if ($waitHandle -and $tcpClient.Connected) {
        $tcpClient.EndConnect($asyncResult)
        Write-Host "[OK] Claude-Mem Worker is ACTIVE and listening on http://localhost:$workerPort" -ForegroundColor Green
    } else {
        Write-Host "[INFO] Worker is not currently listening on port $workerPort." -ForegroundColor Yellow
    }
    $tcpClient.Close()
} catch {
    Write-Host "[INFO] Could not probe port $workerPort." -ForegroundColor Gray
}

Write-Host "`nTo install or update Antigravity integration:" -ForegroundColor Cyan
Write-Host "  npx claude-mem install --ide antigravity" -ForegroundColor White
Write-Host "===================================================" -ForegroundColor Cyan
