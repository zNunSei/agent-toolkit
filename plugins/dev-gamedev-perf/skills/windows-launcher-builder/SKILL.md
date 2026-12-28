---
name: windows-launcher-builder
description: Cria launchers PowerShell 5.1 (.ps1) e atalhos oficiais na Área de Trabalho (.lnk) com ícone .ico multi-resolução anti-serrilhado, elevação Admin, limpeza opcional de apps pesados em RAM e variáveis de ambiente isoladas.
---

# Windows Launcher Builder

Padrão para empacotar jogos, emuladores ou apps nativos com uma experiência limpa e segura no Windows.

## Checklist do Launcher (`.ps1`)

1. **Compatível com PowerShell 5.1** (`#Requires -Version 5.1`, usar `;` em vez de `&&`/`||`).
2. **Checagem opcional de RAM antes de abrir:** liste processos pesados em segundo plano (`chrome`, `msedge`, `Discord`, `Spotify`, `steamwebhelper`, `obs64`, `Code`, etc.) agrupados com **RAM em MB** e pergunte `[S/N]` (padrão `N`) se o usuário deseja encerrá-los.
3. **Ambiente isolado:** defina `HOME`/`DATA`/`CACHE` locais e flags de otimização explicitamente antes de iniciar o executável.
4. **Tratamento de erro:** se `$LASTEXITCODE -ne 0`, pause com `Read-Host` para o usuário ver o código de saída.

## Atalho `.lnk` com Admin + Ícone HD

- **Ícone `.ico` sem serrilhado:** gere a arte em **1024×1024 (supersampling)** com bordas suavizadas e salve um único `.ico` contendo **7 tamanhos nativos** (`256, 128, 64, 48, 32, 24, 16`).
- **Elevação como Administrador:** no arquivo `.lnk`, ligue o bit `SLDF_RUNAS_USER` (`$bytes[21] = $bytes[21] -bor 0x20`).
- **Execução do `.ps1`:** use `TargetPath = powershell.exe` e `Arguments = -NoProfile -ExecutionPolicy Bypass -File "C:\caminho\launcher.ps1"`.
