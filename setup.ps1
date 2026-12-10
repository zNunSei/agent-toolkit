<#
.SYNOPSIS
    Inicialização e vinculação portável do ecossistema agent-toolkit no Antigravity.
.DESCRIPTION
    Registra C:\Agentes\agent-toolkit em ~/.gemini/config/skills.json, copia AGENTS.md
    para a raiz do workspace (C:\Agentes\AGENTS.md e C:\Projetos\AGENTS.md) e remove duplicatas antigas em ~/.gemini/skills e ~/.gemini/GEMINI.md.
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

# 2. Registrar todas as skills de agent-toolkit (core + plugins) em ~/.gemini/config/skills.json (UTF-8 sem BOM)
$Utf8NoBom = New-Object System.Text.UTF8Encoding $false
$SkillsJsonPath = Join-Path $ConfigDir "skills.json"

# Core skills (diretamente em agent-toolkit/)
$CoreSkills = Get-ChildItem -Path $ToolkitDir -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
    Sort-Object Name |
    ForEach-Object { @{ path = ($_.FullName -replace "\\", "/") } }

# Plugin skills (em agent-toolkit/plugins/*/skills/*/ E agent-toolkit/plugins/*/ com SKILL.md direto)
$PluginSkills = @()
$PluginsDir = Join-Path $ToolkitDir "plugins"
if (Test-Path $PluginsDir) {
    # 2a. Skills em subdiretório skills/ (padrão civil-suite, dev-suite, video-studio, windows-optimizer)
    $PluginSkills += Get-ChildItem -Path $PluginsDir -Directory | ForEach-Object {
        $PluginSkillDir = Join-Path $_.FullName "skills"
        if (Test-Path $PluginSkillDir) {
            Get-ChildItem -Path $PluginSkillDir -Directory |
                Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
                Sort-Object Name |
                ForEach-Object { @{ path = ($_.FullName -replace "\\", "/") } }
        }
    }
    # 2b. Skills com SKILL.md direto na raiz do plugin (deep-research, web-extractor, office-suite)
    $PluginSkills += Get-ChildItem -Path $PluginsDir -Directory |
        Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
        Sort-Object Name |
        ForEach-Object { @{ path = ($_.FullName -replace "\\", "/") } }
}

$AllSkills = $CoreSkills + $PluginSkills
$SkillsConfig = @{ entries = @($AllSkills) } | ConvertTo-Json -Depth 3
[System.IO.File]::WriteAllText($SkillsJsonPath, $SkillsConfig, $Utf8NoBom)
Write-Host "  [REGISTRADO] $($AllSkills.Count) skills em $SkillsJsonPath (core: $($CoreSkills.Count), plugins: $($PluginSkills.Count))" -ForegroundColor Green

# 2b. Inicializar submódulos e registrar plugins locais de agent-toolkit/plugins em ~/.gemini/config/plugins.json (UTF-8 sem BOM)
if (Test-Path (Join-Path $ToolkitDir ".gitmodules")) {
    git -C $ToolkitDir submodule update --init --recursive
}
$ToolkitPluginsDir = Join-Path $ToolkitDir "plugins"
$PluginsJsonPath = Join-Path $ConfigDir "plugins.json"
$LocalPluginCount = 0
if (Test-Path $ToolkitPluginsDir) {
    $LocalPlugins = @(Get-ChildItem -Path $ToolkitPluginsDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "plugin.json") })
    $LocalPluginCount = $LocalPlugins.Count
    if ($LocalPluginCount -gt 0) {
        $PluginsConfig = @{ entries = @(@{ path = ($ToolkitPluginsDir -replace "\\", "/") }) } | ConvertTo-Json -Depth 3
        [System.IO.File]::WriteAllText($PluginsJsonPath, $PluginsConfig, $Utf8NoBom)
        Write-Host "  [REGISTRADO] $LocalPluginCount plugin(s) locais em $PluginsJsonPath" -ForegroundColor Green
    }
}

# 3. Copiar AGENTS.md para o diretório pai (C:\Agentes\AGENTS.md) e espelhar em C:\Projetos\AGENTS.md
$SourceAgents = Join-Path $ToolkitDir "AGENTS.md"
$WorkspaceRoot = Split-Path $ToolkitDir -Parent
$TargetAgents = Join-Path $WorkspaceRoot "AGENTS.md"

if (Test-Path $SourceAgents) {
    Copy-Item -Path $SourceAgents -Destination $TargetAgents -Force
    Write-Host "  [SINCRONIZADO] AGENTS.md copiado para $TargetAgents" -ForegroundColor Green
    $ProjectsRoot = "C:\Projetos"
    if ((Test-Path $ProjectsRoot) -and ($ProjectsRoot -ne $WorkspaceRoot)) {
        $ProjectsAgents = Join-Path $ProjectsRoot "AGENTS.md"
        Copy-Item -Path $SourceAgents -Destination $ProjectsAgents -Force
        Write-Host "  [SINCRONIZADO] AGENTS.md espelhado para $ProjectsAgents" -ForegroundColor Green
    }
}

# 3b. Atualizar hooks.json se apontar para caminho antigo do agent-toolkit
$HooksJsonPath = Join-Path $ConfigDir "hooks.json"
if (Test-Path $HooksJsonPath) {
    $HooksRaw = [System.IO.File]::ReadAllText($HooksJsonPath)
    $ToolkitSlash = ($ToolkitDir -replace "\\", "/")
    $HooksUpdated = $HooksRaw -replace "C:/Agentes/agent-toolkit", $ToolkitSlash
    if ($HooksUpdated -ne $HooksRaw) {
        [System.IO.File]::WriteAllText($HooksJsonPath, $HooksUpdated, $Utf8NoBom)
        Write-Host "  [ATUALIZADO] hooks.json atualizado para $ToolkitSlash" -ForegroundColor Green
    }
}

# 4. Remover GEMINI.md duplicados (regra única vem de C:\Agentes\AGENTS.md)
foreach ($ObsoleteGemini in @((Join-Path $GeminiHome "GEMINI.md"), (Join-Path $ConfigDir "GEMINI.md"))) {
    if (Test-Path $ObsoleteGemini) {
        Remove-Item $ObsoleteGemini -Force
        Write-Host "  [LIMPO] Regra duplicada removida: $ObsoleteGemini" -ForegroundColor DarkGray
    }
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
    Write-Host "Peça ao usuário para instalar/ativar esses plugins no Marketplace do Antigravity e autenticar a conta Google para usar as integrações do Google Workspace." -ForegroundColor Yellow
} else {
    Write-Host "  [OK] Plugins Google Workspace e SDK presentes." -ForegroundColor Green
}

$CoreCount = (Get-ChildItem -Path $ToolkitDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
$PluginCount = 0
$PluginsDir = Join-Path $ToolkitDir "plugins"
if (Test-Path $PluginsDir) {
    # Count skills in skills/ subdirs
    $PluginCount += (Get-ChildItem -Path $PluginsDir -Directory | ForEach-Object {
        $PluginSkillDir = Join-Path $_.FullName "skills"
        if (Test-Path $PluginSkillDir) {
            (Get-ChildItem -Path $PluginSkillDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
        } else { 0 }
    } | Measure-Object -Sum).Sum
    # Count skills with SKILL.md at plugin root
    $PluginCount += (Get-ChildItem -Path $PluginsDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
}
$TotalCount = $CoreCount + $PluginCount
Write-Host "`nSetup concluído com sucesso: $TotalCount skills ativas (core: $CoreCount, plugins: $PluginCount) direto de $ToolkitDir." -ForegroundColor Cyan
