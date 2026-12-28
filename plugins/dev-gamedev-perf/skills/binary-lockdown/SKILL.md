---
name: binary-lockdown
description: Proteção local de executáveis e DLLs no Windows contra atualizações automáticas ou modificações indevidas (ACL Read & Execute via SIDs independentes de idioma, attrib +R, manifesto SHA-256 e bloqueio de saída no Firewall).
---

# Binary Lockdown (Windows PT-BR & EN)

Use quando o usuário quiser blindar binários compilados localmente (`.exe` / `.dll`) contra sobrescrita por updaters automáticos ou tráfego de rede não autorizado.

## Regras Críticas no Windows

- **Nunca use nomes localizados no `icacls`** (ex.: `"Administrators"` falha no Windows PT-BR). Use sempre **SIDs universais**:
  - `SYSTEM`: `*S-1-5-18`
  - `Administrators/Administradores`: `*S-1-5-32-544`
- **Sempre atualize o manifesto SHA-256** ao substituir um binário autorizado.

## Receita de Travamento (`Lock`)

```powershell
# PowerShell 5.1 (use `;` em vez de `&&`)
$targets = @("C:\caminho\app.exe", "C:\caminho\lib.dll")
$manifest = "C:\caminho\exe-sha256-locked.txt"

foreach ($p in $targets) {
    & icacls $p /inheritance:r /grant:r '*S-1-5-18:(RX)' '*S-1-5-32-544:(RX)' "$($env:USERNAME):(RX)" | Out-Null
    & attrib +R $p
    $h = (Get-FileHash $p -Algorithm SHA256).Hash
    "$h  $p" | Add-Content -Path $manifest
}
& attrib +R $manifest

# Bloquear tráfego de saída no Firewall (requer Admin)
New-NetFirewallRule -DisplayName 'App-Block-Outbound' -Direction Outbound -Program $targets[0] -Action Block -Profile Any
```

## Receita de Destravamento (para atualização auditada)

```powershell
& icacls $p /grant:r "$($env:USERNAME):(F)" '*S-1-5-32-544:(F)' | Out-Null
& attrib -R $p
```

Após atualizar o binário, trave novamente e revalide os hashes com `Get-FileHash`.
