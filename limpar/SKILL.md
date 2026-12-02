---
name: limpar
description: >-
  Executa auditoria prévia (Dry-Run) e limpeza completa e segura do Windows 11:
  resíduos de programas desinstalados, Lixeira, Downloads, WinSxS (DISM), drivers,
  caches de navegadores, mensageiros, nuvem, GPU, apps Electron, Rust/Python/Node e CAD.
  Ative sempre que o usuário digitar `/limpar` ou pedir uma limpeza completa do computador.
---

# Limpeza completa e segura do Windows (`/limpar`)

Runbook de engenharia de sistemas Windows para recuperar espaço em disco sem quebrar o ecossistema ativo.

## Regras invioláveis

1. **Dry-Run obrigatório:** nunca apagar, desativar ou alterar nada antes de medir os tamanhos reais (MB/GB), apresentar a tabela por grupos e receber aprovação explícita do usuário.
2. **Zona protegida (nunca tocar):**
   - Sistema: `C:\Windows\Installer`, `C:\Windows\WinSxS` (apenas via `DISM`, nunca manual), `C:\ProgramData\Package Cache`, `C:\ProgramData\Autodesk`, `C:\ProgramData\Windhawk`.
   - Ecossistema: AutoCAD/Civil 3D 2027 (`AdskLicensingService`, `AdskComponentRuntime`), Epson Connect / XP-240 / Epson Scan 2 / EpsonNet Print, Microsoft PC Manager, Windhawk, PowerToys (configurações), Filee + ExplorerMenu, Rustyfiles, Flameshot, Zed, suíte ArtCraft, `sccache` e repositórios Git em `C:\Projetos\` e `C:\Projetos\bank-memory`.
   - Saves de jogos, documentos pessoais e projetos ativos exigem confirmação individual.

## Procedimento em 3 fases

1. **Fase 1 — Auditoria somente leitura:**
   - Meça o espaço livre inicial em `C:` (`Get-PSDrive C`).
   - Consulte [references/cleanup-checklist.md](./references/cleanup-checklist.md) e inspecione os 5 blocos: resíduos de programas desinstalados, temporários/Lixeira/Downloads, sistema/drivers/VHDX, caches de apps/navegadores/nuvem/GPU e desenvolvimento/CAD.
2. **Fase 2 — Plano e aprovação:**
   - Exiba uma tabela com tamanhos reais dividida em:
     - **Grupo A (seguro limpar automaticamente):** temporários, Lixeira, logs, dumps, WinSxS via `DISM`, caches de navegadores/GPU/mensageiros e pacotes (`uv`, `pip`, `pnpm`, `bun`, `npm`).
     - **Grupo B (resíduos de programas desinstalados):** pastas órfãs, entradas mortas em `Run`/Tarefas Agendadas e apps substituídos.
     - **Grupo C (opcional — exige decisão):** `target/` Rust, `Google DriveFS`/OneDrive offline, `hiberfil.sys`, `.vhdx`, pontos de restauração antigos (mantendo sempre o mais recente), instaladores antigos em `Downloads` e pastas desconhecidas >100 MB.
   - Aguarde a confirmação do usuário sobre quais grupos ou itens executar.
3. **Fase 3 — Execução e relatório final:**
   - Execute apenas o que foi autorizado, fechando processos em segundo plano quando necessário.
   - Verifique rede, AutoCAD/Civil 3D, Epson Connect, Rustyfiles, Filee, Flameshot e ausência de scripts temporários.
   - Relate espaço livre antes vs. depois, total de GB recuperados e eventuais pastas travadas que dependam de reinício.

## Integração automática (Handoffs)

- **Compressão de saída:** delegue comandos shell ao proxy `rtk` para manter logs enxutos.
- **Redação:** aplique `human-writer` na tabela de auditoria e no relatório final.
- **Otimização avançada de sistema:** acione `windows-optimizer` (`win-memory-storage-cleanup` / `win-safe-debloat`) quando houver necessidade de ajustes de registro, políticas ou rollback estruturado.
- **Higiene de projetos:** se a limpeza incluir repositórios em `C:\Projetos\`, valide com `git-hygiene` para não afetar arquivos rastreados.
