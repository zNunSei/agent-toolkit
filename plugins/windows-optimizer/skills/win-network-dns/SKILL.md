---
name: win-network-dns
description: Windows network and DNS optimization including live DNS latency benchmarking (Cloudflare, Google, Quad9, AdGuard, OpenDNS), per-adapter DNS configuration and DHCP reset, DNS cache flush, and safe hosts file inspection.
---

# Windows Network & DNS Optimization

## Procedure

1. **Benchmark DNS providers** (read-only):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-NetworkOptimizer.ps1" -Action BenchmarkDns -AsJson
   ```
   Present the ranked latency table (`AvgMs`) along with each provider's privacy/filtering profile (`cloudflare`, `cloudflare-malware`, `google`, `quad9`, `adguard`, `opendns`).

2. **Preview applying a DNS provider** (Dry-Run):
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-NetworkOptimizer.ps1" -Action SetDns -ProviderId cloudflare -AsJson
   ```
   Pass `-InterfaceAlias "<name>"` to target a specific adapter, and `-Apply` (as Administrator) after confirmation. Use `-Action ResetDns -Apply` to revert to automatic DHCP DNS.

3. **Flush DNS Cache**:
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-NetworkOptimizer.ps1" -Action FlushDns -Apply -AsJson
   ```

4. **Inspect Active `hosts` Entries (Read-Only)**:
   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Projetos\agent-toolkit\plugins\windows-optimizer\core\engine\Invoke-NetworkOptimizer.ps1" -Action InspectHosts -AsJson
   ```

5. **Multimedia Network Throttling**:
   To disable `NetworkThrottlingIndex` cleanly with rollback support, use `Invoke-OptimizerPlan.ps1 -TweakIds "perf-gaming-mmcss-netthrottle"`.
## Integração automática (Handoffs)
- **Diagnóstico inicial**: Pode ser acionada após win-audit-diagnostics quando houver alta latência ou DNS de operadora.
- **Rollback / Reparo**: Para reset profundo de rede ou reversão de políticas, encaminhe para win-system-repair-rescue.
