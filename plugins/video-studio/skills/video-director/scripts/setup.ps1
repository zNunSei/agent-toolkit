# PowerShell setup script for Lemo-Opuscar on Windows
[CmdletBinding()]
param (
    [Parameter(Position = 0)]
    [ValidateSet("status", "deps", "demo")]
    [string]$Action = "status",

    [Parameter(Position = 1, ValueFromRemainingArguments = $true)]
    [string[]]$ArgsList
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LibDir = Split-Path -Parent $ScriptDir
Set-Location $LibDir

Write-Host "=== Lemo-Opuscar Environment Check & Setup ===" -ForegroundColor Cyan
Write-Host "Library directory: $LibDir"

# 1. Check prerequisites
$missing = @()

# Node.js
$nodeCmd = Get-Command node -ErrorAction SilentlyContinue
if ($nodeCmd) {
    $nodeVer = & node -v
    Write-Host "[OK] Node.js found: $nodeVer" -ForegroundColor Green
} else {
    $missing += "Node.js 20+ (Install: winget install OpenJS.NodeJS.LTS)"
    Write-Host "[MISSING] Node.js is not in PATH." -ForegroundColor Yellow
}

# FFmpeg
$ffmpegCmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ffmpegCmd) {
    $ffVer = & ffmpeg -version 2>$null | Select-Object -First 1
    Write-Host "[OK] FFmpeg found: $ffVer" -ForegroundColor Green
} else {
    $missing += "FFmpeg (Install: winget install Gyan.FFmpeg)"
    Write-Host "[MISSING] FFmpeg is not in PATH." -ForegroundColor Yellow
}

# Python
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCmd) {
    $pyVer = & python --version 2>$null
    Write-Host "[OK] Python found: $pyVer" -ForegroundColor Green
} else {
    $missing += "Python 3.11+ (Install: winget install Python.Python.3.12)"
    Write-Host "[MISSING] Python is not in PATH." -ForegroundColor Yellow
}

# Git
$gitCmd = Get-Command git -ErrorAction SilentlyContinue
if ($gitCmd) {
    Write-Host "[OK] Git found." -ForegroundColor Green
} else {
    $missing += "Git (Install: winget install Git.Git)"
}

Write-Host "`n--- Status Summary ---"
if ($missing.Count -gt 0) {
    Write-Host "Missing system tools required for rendering:" -ForegroundColor Red
    foreach ($m in $missing) {
        Write-Host "  * $m" -ForegroundColor Red
    }
} else {
    Write-Host "All core system binaries (Node, FFmpeg, Python, Git) are detected!" -ForegroundColor Green
}

# 2. Check installed package tiers
$nodeModulesOk = Test-Path "$LibDir\node_modules"
$venvOk = Test-Path "$LibDir\.venv\Scripts\python.exe"
$voiceOk = (Test-Path "$LibDir\core\tts\kokoro-v1.0.onnx") -and (Test-Path "$LibDir\core\tts\voices-v1.0.bin")

Write-Host "Package tiers status:"
Write-Host "  * Node modules: $(if ($nodeModulesOk) { '[INSTALLED]' } else { '[NOT INSTALLED]' })"
Write-Host "  * Python .venv: $(if ($venvOk) { '[INSTALLED]' } else { '[NOT INSTALLED]' })"
Write-Host "  * Voice (Kokoro models): $(if ($voiceOk) { '[READY]' } else { '[NOT READY]' })"

# 3. Action: deps
if ($Action -eq "deps") {
    Write-Host "`nStarting dependency installation..." -ForegroundColor Cyan
    if (-not $nodeCmd) {
        Write-Error "Cannot install npm packages without Node.js. Please install Node.js first."
        exit 1
    }

    Write-Host "Installing npm packages..."
    & npm install --no-audit --no-fund --loglevel=error
    if ($LASTEXITCODE -ne 0) { Write-Error "npm install failed"; exit 1 }

    Write-Host "Installing Playwright headless shell browser..."
    & node node_modules/playwright-core/cli.js install chromium-headless-shell
    if ($LASTEXITCODE -ne 0) { Write-Error "Playwright browser installation failed"; exit 1 }

    Write-Host "Setting up Python virtual environment (.venv)..."
    if (-not (Test-Path "$LibDir\.venv")) {
        & python -m venv "$LibDir\.venv"
    }

    $venvPy = "$LibDir\.venv\Scripts\python.exe"
    Write-Host "Installing Python core dependencies..."
    & $venvPy -m pip install --quiet --disable-pip-version-check -r "$LibDir\requirements.txt"

    if ($ArgsList -contains "voice") {
        Write-Host "Installing Python voice dependencies..."
        & $venvPy -m pip install --quiet --disable-pip-version-check -r "$LibDir\requirements-voice.txt"
        if (-not $voiceOk) {
            Write-Host "Note: Voice models can be fetched using Git Bash 'sh tools/fetch.sh voice' or manual download."
        }
    }

    if ($ArgsList -contains "music") {
        Write-Host "Installing Python music dependencies..."
        & $venvPy -m pip install --quiet --disable-pip-version-check -r "$LibDir\requirements-music.txt"
    }

    Write-Host "`n[SUCCESS] Dependencies installed successfully!" -ForegroundColor Green
}

Write-Host "`nLIB=$LibDir"
