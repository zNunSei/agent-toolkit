<#
.SYNOPSIS
    Inicialização e vinculação portável do ecossistema agent-toolkit no Antigravity.
.DESCRIPTION
    Registra C:\Projetos\agent-toolkit em ~/.gemini/config/skills.json, copia AGENTS.md
    para a raiz do workspace e remove duplicatas antigas em ~/.gemini/skills e ~/.gemini/GEMINI.md.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$ToolkitDir = $PSScriptRoot
$GeminiHome = Join-Path $HOME ".gemini"
$ConfigDir = Join-Path $GeminiHome "config"
$LegacySkillsDir = Join-Path $GeminiHome "skills"

Write-Host "Inicializando ecossistema Antigravity..." -ForegroundColor Cyan
Write-Host "Origem: $ToolkitDir"

if (-not (Test-Path $ConfigDir)) {
    New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null
}

# 1. Remover ~/.gemini/skills (regra: nunca salvar ou vincular skills lá)
if (Test-Path $LegacySkillsDir) {
    Get-ChildItem $LegacySkillsDir -Force | ForEach-Object {
        if ($_.Attributes.HasFlag([System.IO.FileAttributes]::ReparsePoint)) {
            cmd /c rmdir "$($_.FullName)"
        }
    }
    if ((Get-ChildItem $LegacySkillsDir -Force | Measure-Object).Count -eq 0) {
        Remove-Item $LegacySkillsDir -Force
        Write-Host "  [LIMPO] Pasta legada removida: $LegacySkillsDir" -ForegroundColor DarkGray
    }
}

# 2. Registrar agent-toolkit em ~/.gemini/config/skills.json
$SkillsJsonPath = Join-Path $ConfigDir "skills.json"
$ToolkitPosix = $ToolkitDir -replace "\\", "/"
$SkillsConfig = @{ entries = @(@{ path = $ToolkitPosix }) } | ConvertTo-Json -Depth 3
Set-Content -Path $SkillsJsonPath -Value $SkillsConfig -Encoding UTF8
Write-Host "  [REGISTRADO] $ToolkitPosix em $SkillsJsonPath" -ForegroundColor Green

# 3. Copiar AGENTS.md para o diretório pai (ex: C:\Projetos\AGENTS.md)
$SourceAgents = Join-Path $ToolkitDir "AGENTS.md"
$WorkspaceRoot = Split-Path $ToolkitDir -Parent
$TargetAgents = Join-Path $WorkspaceRoot "AGENTS.md"

if (Test-Path $SourceAgents) {
    Copy-Item -Path $SourceAgents -Destination $TargetAgents -Force
    Write-Host "  [SINCRONIZADO] AGENTS.md copiado para $TargetAgents" -ForegroundColor Green
}

# 4. Instalar regra global única em ~/.gemini/GEMINI.md e remover duplicata em config/GEMINI.md
$SourceGlobalGemini = Join-Path $ToolkitDir "global-GEMINI.md"
$TargetGlobalGemini = Join-Path $GeminiHome "GEMINI.md"
if (Test-Path $SourceGlobalGemini) {
    Copy-Item -Path $SourceGlobalGemini -Destination $TargetGlobalGemini -Force
    Write-Host "  [SINCRONIZADO] Regra global instalada em $TargetGlobalGemini" -ForegroundColor Green
}

$ObsoleteConfigGemini = Join-Path $ConfigDir "GEMINI.md"
if (Test-Path $ObsoleteConfigGemini) {
    Remove-Item -Path $ObsoleteConfigGemini -Force
    Write-Host "  [LIMPO] Removido arquivo duplicado: $ObsoleteConfigGemini" -ForegroundColor DarkGray
}

# 5. Ativar githooks anti-vazamento no repositório
git -C $ToolkitDir config core.hooksPath .githooks
Write-Host "  [SEGURO] core.hooksPath configurado para .githooks" -ForegroundColor Green

# 6. Verificar plugins essenciais do Google Workspace e SDK no Antigravity
$PluginsDir = Join-Path $ConfigDir "plugins"
$RequiredPlugins = @("gdrive", "gdocs", "gsheets", "gmail", "gcalendar", "gslides", "gemini-api", "google-antigravity-sdk")
$MissingPlugins = $RequiredPlugins | Where-Object { -not (Test-Path (Join-Path $PluginsDir $_)) }
if ($MissingPlugins.Count -gt 0) {
    Write-Host "`n[AÇÃO NECESSÁRIA / AVISO AO ANTIGRAVITY]" -ForegroundColor Red
    Write-Host "Plugins ausentes no Antigravity: $($MissingPlugins -join ', ')" -ForegroundColor Yellow
    Write-Host "Peça ao usuário para instalar/ativar esses plugins no Marketplace do Antigravity e autenticar a conta Google antes de rodar 'ecosystem restore-mem'." -ForegroundColor Yellow
} else {
    Write-Host "  [OK] Plugins Google Workspace e SDK presentes." -ForegroundColor Green
}

$SkillCount = (Get-ChildItem -Path $ToolkitDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
Write-Host "`nSetup concluído com sucesso: $SkillCount skills ativas direto de $ToolkitDir." -ForegroundColor Cyan
