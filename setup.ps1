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

# 2. Registrar APENAS as core skills em ~/.gemini/config/skills.json (UTF-8 sem BOM)
# Skills de plugins são carregadas via plugins.json para permitir ativar/desativar direto na UI do Antigravity.
$Utf8NoBom = New-Object System.Text.UTF8Encoding $false
$SkillsJsonPath = Join-Path $ConfigDir "skills.json"

# Core skills (diretamente em agent-toolkit/)
$CoreSkills = Get-ChildItem -Path $ToolkitDir -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } |
    Sort-Object Name |
    ForEach-Object { @{ path = ($_.FullName -replace "\\", "/") } }

$SkillsConfig = @{ entries = @($CoreSkills) } | ConvertTo-Json -Depth 3
[System.IO.File]::WriteAllText($SkillsJsonPath, $SkillsConfig, $Utf8NoBom)
Write-Host "  [REGISTRADO] $($CoreSkills.Count) core skills em $SkillsJsonPath (plugins gerenciados via plugins.json/UI)" -ForegroundColor Green

# 2b. Inicializar submódulos e registrar plugins locais de agent-toolkit/plugins em ~/.gemini/config/plugins.json (UTF-8 sem BOM)
if (Test-Path (Join-Path $ToolkitDir ".gitmodules")) {
    git -C $ToolkitDir submodule update --init --recursive
}
$ToolkitPluginsDir = Join-Path $ToolkitDir "plugins"
$PluginsJsonPath = Join-Path $ConfigDir "plugins.json"
$LocalPluginCount = 0
$PluginEntries = @()
$ThemeDirs = @()
if (Test-Path $ToolkitPluginsDir) {
    $LocalPlugins = @(Get-ChildItem -Path $ToolkitPluginsDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "plugin.json") })
    $LocalPluginCount += $LocalPlugins.Count
    if ($LocalPlugins.Count -gt 0) {
        $PluginEntries += @{ path = ($ToolkitPluginsDir -replace "\\", "/") }
    }
    $ThemeDirs = @(Get-ChildItem -Path $ToolkitPluginsDir -Directory | ForEach-Object { Join-Path $_.FullName "themes" } | Where-Object { Test-Path $_ })
    foreach ($ThemeDir in $ThemeDirs) {
        $ThemePlugins = @(Get-ChildItem -Path $ThemeDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "plugin.json") })
        $LocalPluginCount += $ThemePlugins.Count
        if ($ThemePlugins.Count -gt 0) {
            $PluginEntries += @{ path = ($ThemeDir -replace "\\", "/") }
        }
    }
}
if ($PluginEntries.Count -gt 0) {
    # Preservar entradas externas válidas já presentes em plugins.json (exceto duplicatas de ~/.gemini/config/plugins)
    $UserPluginsDir = Join-Path $ConfigDir "plugins"
    $ToolkitPrefix = ($ToolkitPluginsDir -replace "\\", "/").TrimEnd("/")
    if (Test-Path $PluginsJsonPath) {
        try {
            $Existing = Get-Content $PluginsJsonPath -Raw | ConvertFrom-Json
            foreach ($E in @($Existing.entries)) {
                $Ep = ($E.path -replace "\\", "/").TrimEnd("/")
                if (-not $Ep -or $Ep.StartsWith($ToolkitPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { continue }
                if (-not (Test-Path $Ep)) { continue }
                $ExtPj = Join-Path $Ep "plugin.json"
                if (Test-Path $ExtPj) {
                    $ExtName = (Get-Content $ExtPj -Raw | ConvertFrom-Json).name
                    if ($ExtName -and (Test-Path (Join-Path $UserPluginsDir $ExtName))) { continue }
                }
                if (-not ($PluginEntries | Where-Object { $_.path -ieq $Ep })) {
                    $PluginEntries += @{ path = $Ep }
                }
            }
        } catch { }
    }
    $PluginsConfig = @{ entries = $PluginEntries } | ConvertTo-Json -Depth 3
    [System.IO.File]::WriteAllText($PluginsJsonPath, $PluginsConfig, $Utf8NoBom)
    Write-Host "  [REGISTRADO] $LocalPluginCount plugin(s) locais em $PluginsJsonPath" -ForegroundColor Green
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

# 6. Verificar plugins do Google Workspace instalados no Antigravity (opcional)
$PluginsDir = Join-Path $ConfigDir "plugins"
$WorkspacePlugins = @("gdrive", "gdocs", "gsheets", "gmail", "gslides")
$MissingPlugins = $WorkspacePlugins | Where-Object { -not (Test-Path (Join-Path $PluginsDir $_)) }
if ($MissingPlugins.Count -gt 0) {
    Write-Host "  [INFO] Plugins Google Workspace opcionais ausentes: $($MissingPlugins -join ', ')" -ForegroundColor Yellow
} else {
    Write-Host "  [OK] Plugins Google Workspace presentes em $PluginsDir." -ForegroundColor Green
}

$CoreCount = (Get-ChildItem -Path $ToolkitDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
$PluginCount = 0
$PluginsDir = Join-Path $ToolkitDir "plugins"
$PluginDirsToScan = @($PluginsDir) + @($ThemeDirs)
foreach ($ScanDir in $PluginDirsToScan) {
    if (Test-Path $ScanDir) {
        $PluginCount += (Get-ChildItem -Path $ScanDir -Directory | ForEach-Object {
            $PluginSkillDir = Join-Path $_.FullName "skills"
            if (Test-Path $PluginSkillDir) {
                (Get-ChildItem -Path $PluginSkillDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
            } else { 0 }
        } | Measure-Object -Sum).Sum
        $PluginCount += (Get-ChildItem -Path $ScanDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }).Count
    }
}
$TotalCount = $CoreCount + $PluginCount
Write-Host "`nSetup concluído com sucesso: $TotalCount skills ativas (core: $CoreCount, plugins: $PluginCount) direto de $ToolkitDir." -ForegroundColor Cyan
