# Windows Optimizer Suite

Plugin de diagnóstico, otimização, privacidade, manutenção e resgate para Windows 10 (19045+) e Windows 11 (22H2–25H2+).

## Arquitetura

O motor opera a partir de catálogos declarativos em `core/catalog/`, onde cada ajuste define nível de risco (`1`, `2`, `3`), build mínima do sistema, segurança em notebooks e suporte a reversão.

Por padrão, `Invoke-OptimizerPlan.ps1` executa em modo dry-run para exibir o diff entre o estado atual e o estado desejado antes de alterar o sistema. Toda aplicação grava um snapshot JSON com `TransactionId` em `Backup-Restore.ps1` para reversão posterior.

O motor detecta automaticamente se a máquina é notebook ou desktop (`Win32_Battery`) e se utiliza SSD/NVMe ou HDD (`MSFT_PhysicalDisk`). Políticas protegidas pelo driver `UCPD.sys` no Windows 11 são escritas via `LocalGroupPolicy.cs` (`Registry.pol` + `gpt.ini`). A limpeza sob demanda de Standby List usa a NTAPI nativa (`NtSetSystemInformation` em `MemoryNative.cs`), sem redistribuir binários proprietários do Sysinternals.

## Estrutura do plugin

- `core/engine/`: motor declarativo (`Invoke-OptimizerPlan.ps1`), auditoria (`Get-SystemAudit.ps1`), snapshot e rollback (`Backup-Restore.ps1`), debloat (`Invoke-SafeDebloat.ps1`), perfil por executável (`Set-GameProfile.ps1`), limpeza e memória (`Invoke-StorageAndMemory.ps1`), rede e DNS (`Invoke-NetworkOptimizer.ps1`) e helpers C# (`LocalGroupPolicy.cs`, `MemoryNative.cs`, `FileUnlocker.cs`).
- `core/catalog/`: catálogos JSON (`tweaks.json`, `presets.json`, `appx-catalog.json`, `dns-providers.json`).
- `skills/`: sete skills (`win-audit-diagnostics`, `win-safe-debloat`, `win-privacy-policy`, `win-performance-gaming`, `win-memory-storage-cleanup`, `win-network-dns`, `win-system-repair-rescue`).
