<#
.SYNOPSIS
    Gerenciador local do Memory Bank (C:\Projetos\bank-memory) para o Antigravity.
.DESCRIPTION
    Permite listar, inicializar e ler os Bancos de Memória em C:\Projetos\bank-memory.
#>

param(
    [Parameter(Position=0)]
    [ValidateSet("list", "init", "read", "status")]
    [string]$Command = "list",

    [Parameter(Position=1)]
    [string]$ProjectName,

    [Parameter(Position=2)]
    [string]$Section
)

$BankRoot = "C:\Projetos\bank-memory"
$TemplateDir = Join-Path $BankRoot "_template"

function Show-Header {
    Write-Host "===================================================" -ForegroundColor Cyan
    Write-Host "      Antigravity Central Memory Bank CLI          " -ForegroundColor Cyan
    Write-Host "===================================================" -ForegroundColor Cyan
}

switch ($Command) {
    "list" {
        Show-Header
        Write-Host "Bancos de Memória disponíveis em $BankRoot :`n" -ForegroundColor Yellow
        $folders = Get-ChildItem -Path $BankRoot -Directory | Where-Object { $_.Name -ne "_template" }
        foreach ($f in $folders) {
            $memFile = Join-Path $f.FullName "MEMORY.md"
            $hasMem = Test-Path $memFile
            $status = if ($hasMem) { "[ATIVO]" } else { "[INCOMPLETO]" }
            $color = if ($hasMem) { "Green" } else { "Red" }
            $lastWrite = if ($hasMem) { (Get-Item $memFile).LastWriteTime.ToString("yyyy-MM-dd HH:mm") } else { "N/A" }
            Write-Host ("  {0,-20} {1,-14} Ultima alteracao: {2}" -f $f.Name, $status, $lastWrite) -ForegroundColor $color
        }
        Write-Host "`nUse 'memory-bank.ps1 read <projeto>' para ler o índice." -ForegroundColor Gray
    }

    "init" {
        Show-Header
        if (-not $ProjectName) {
            Write-Host "[ERRO] Informe o nome do projeto: memory-bank.ps1 init <nome-do-projeto>" -ForegroundColor Red
            exit 1
        }
        $targetDir = Join-Path $BankRoot $ProjectName
        if (Test-Path $targetDir) {
            Write-Host "[WARN] O projeto '$ProjectName' ja possui uma pasta em $targetDir." -ForegroundColor Yellow
            exit 0
        }
        Copy-Item -Path $TemplateDir -Destination $targetDir -Recurse -Force
        
        # Substitui ${PROJECT_NAME} nos arquivos
        $files = Get-ChildItem -Path $targetDir -Recurse -Filter "*.md"
        foreach ($file in $files) {
            $content = Get-Content -Path $file.FullName -Raw
            $content = $content.Replace('${PROJECT_NAME}', $ProjectName)
            Set-Content -Path $file.FullName -Value $content -Encoding utf8
        }
        Write-Host "[OK] Memory Bank para '$ProjectName' criado com sucesso em: $targetDir" -ForegroundColor Green
    }

    "read" {
        if (-not $ProjectName) {
            Write-Host "[ERRO] Informe o nome do projeto: memory-bank.ps1 read <nome-do-projeto> [secao]" -ForegroundColor Red
            exit 1
        }
        $targetDir = Join-Path $BankRoot $ProjectName
        if (-not (Test-Path $targetDir)) {
            Write-Host "[ERRO] Projeto '$ProjectName' nao encontrado em $BankRoot" -ForegroundColor Red
            exit 1
        }
        $fileToRead = if ($Section) {
            Join-Path $targetDir "details\$Section.md"
        } else {
            Join-Path $targetDir "MEMORY.md"
        }
        if (Test-Path $fileToRead) {
            Get-Content -Path $fileToRead
        } else {
            Write-Host "[ERRO] Arquivo nao encontrado: $fileToRead" -ForegroundColor Red
        }
    }

    "status" {
        Show-Header
        Write-Host "Verificando integridade do Memory Bank (L0/L1/L2)..." -ForegroundColor Yellow

        # 1. Bank Root
        if (Test-Path $BankRoot) {
            Write-Host "[OK] Central Bank Root: $BankRoot" -ForegroundColor Green
        } else {
            Write-Host "[ERRO] Central Bank Root nao existe." -ForegroundColor Red
        }

        # 2. L0/L1 Indexes
        $l0 = Join-Path $BankRoot ".abstract.md"
        $l1 = Join-Path $BankRoot ".overview.md"
        if ((Test-Path $l0) -and (Test-Path $l1)) {
            Write-Host "[OK] Indices progressivos L0/L1 presentes (.abstract.md / .overview.md)" -ForegroundColor Green
        } else {
            Write-Host "[WARN] Indices L0/L1 ausentes. Rode 'ecosystem index-memory'." -ForegroundColor Yellow
        }

        # 3. Scripts locais
        $scriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
        $idxScript = Join-Path $scriptsDir "index_memory_tiers.py"
        $distScript = Join-Path $scriptsDir "distill_trajectory.py"
        if ((Test-Path $idxScript) -and (Test-Path $distScript)) {
            Write-Host "[OK] Scripts locais ativos (index_memory_tiers.py, distill_trajectory.py)" -ForegroundColor Green
        } else {
            Write-Host "[ERRO] Scripts locais do memory-engine ausentes em $scriptsDir" -ForegroundColor Red
        }
    }
}
