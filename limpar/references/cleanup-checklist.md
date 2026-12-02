# Checklist de auditoria e limpeza (`/limpar`)

Use este roteiro na **Fase 1 (somente leitura)** antes de propor qualquer exclusão.

## 1. Arquivos residuais de programas já desinstalados
- Cruzar diretórios em `C:\Program Files`, `C:\Program Files (x86)`, `%LOCALAPPDATA%`, `%APPDATA%` e `C:\ProgramData` com os aplicativos instalados (`winget list`, chaves `Uninstall` em HKLM/WOW6432Node/HKCU e `Get-AppxPackage`).
- Inspecionar entradas órfãs de inicialização (`HKCU/HKLM\Software\Microsoft\Windows\CurrentVersion\Run`) e tarefas agendadas apontando para executáveis inexistentes.
- Identificar clientes duplicados ou substituídos (ex.: restos de Sublime Text, Lightshot, File Pilot, IObit Unlocker, Epic Games, Dorion quando substituído por Vesktop, Firefox/Mozilla quando substituído por Zen).
- Sinalizar pastas incomuns ou desconhecidas com tamanho superior a `100 MB` para decisão do usuário.

## 2. Limpeza básica e temporários
- Lixeira (`C:\$Recycle.Bin`).
- `%TEMP%`, `C:\Windows\Temp` e `%TEMP%\WinGet`.
- `Downloads`: listar apenas instaladores (`.exe`, `.msi`, `.msix`, `.appinstaller`) e compactados (`.zip`, `.7z`, `.rar`) com mais de `14 dias`. Nunca sugerir apagar documentos, PDFs, planilhas ou DWGs.

## 3. Sistema operacional, Windows Update, drivers e discos virtuais
- **WinSxS:** analisar com `DISM /Online /Cleanup-Image /AnalyzeComponentStore` e limpar apenas via `DISM /Online /Cleanup-Image /StartComponentCleanup`.
- **Windows Update e Otimização de Entrega:** `C:\Windows\SoftwareDistribution\Download` e `C:\Windows\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache`.
- **Dumps e relatórios:** `C:\Windows\MEMORY.DMP`, `C:\Windows\Minidump`, `%LOCALAPPDATA%\CrashDumps`, `C:\ProgramData\Microsoft\Windows\WER\ReportArchive` e `C:\Windows.old` (se existir).
- **Instaladores extraídos e DriverStore:** `C:\NVIDIA`, `C:\AMD`, `C:\Intel`, `C:\Autodesk` e versões obsoletas listadas via `pnputil /enum-drivers` (sem tocar nos drivers em uso).
- **Pontos de restauração:** inspecionar com `vssadmin list shadowstorage` e, se autorizado limpar sombras antigas, **manter sempre o ponto mais recente intacto**.
- **Hibernação e discos virtuais:** informar o tamanho de `C:\hiberfil.sys` (sugerir `powercfg /h off` se o usuário não usa hibernação) e localizar arquivos `.vhdx` grandes de WSL, Docker ou VMs para avaliar compactação.

## 4. Caches de navegadores, mensageiros, nuvem, GPU e apps instalados
- **Navegadores:** Zen Browser (`%LOCALAPPDATA%\zen`), Mozilla/Firefox, Edge e Chrome (`Cache`, `Code Cache`, `GPUCache` — sem apagar logins, cookies de sessão, senhas ou favoritos).
- **Mensageiros e mídia:** Discord (`%APPDATA%\discord`), Vesktop (`%APPDATA%\vesktop`), Telegram Desktop e WhatsApp Desktop.
- **Apps Electron, periféricos e jogos:** PowerToys (updates/logs antigos), Playnite (cache CEF), Heroic, Steam (`shadercache`, `downloading`, `depotcache`), Riot Client, MCHOSEHUB, MailCraft, OpenAI, GitHubDesktop (versões antigas Squirrel) e VacuumTube.
- **GPU Shaders:** `%LOCALAPPDATA%\D3DSCache`, `%LOCALAPPDATA%\NVIDIA\DXCache`, `%LOCALAPPDATA%\NVIDIA\GLCache`, `%USERPROFILE%\AppData\LocalLow\Intel\ShaderCache` e `%LOCALAPPDATA%\AMD\DxCache`.
- **Nuvem:** medir `%LOCALAPPDATA%\Google\DriveFS` e pastas offline pesadas do Google Drive / OneDrive (sugerir *Liberar espaço* / *somente online* sem apagar arquivos da nuvem).

## 5. Desenvolvimento e engenharia (Rust, Python, Node e CAD)
- **Pacotes:** `uv` (`%LOCALAPPDATA%\uv\cache` → `uv cache clean`), `pip`, `pnpm` (`pnpm store prune`), `bun` (`%USERPROFILE%\.bun\install\cache`) e `npm`.
- **Rust:** `%USERPROFILE%\.cargo\registry\cache`, `%USERPROFILE%\.cargo\registry\src` e pastas `target/` em `C:\Projetos\*` (sempre preservando o `sccache`).
- **CAD:** arquivos temporários e backups (`.sv$`, `.ac$`, `.dwl`, `.dwl2`, `.bak`) em `%TEMP%` ou pastas de projetos já entregues (sempre sob confirmação).
