# Install or update Agent Reach on Windows via uv
$ErrorActionPreference = "Stop"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv..."
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "User") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "Machine")
}

if (Get-Command agent-reach -ErrorAction SilentlyContinue) {
    Write-Host "agent-reach is already installed. Checking version..."
    agent-reach version
} else {
    Write-Host "Installing Agent Reach from GitHub release..."
    uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip
    agent-reach setup
}
