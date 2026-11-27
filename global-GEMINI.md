# Regras globais do ecossistema Antigravity (`~/.gemini/GEMINI.md`)

1. Checagem obrigatória de skills: antes de iniciar qualquer tarefa, verifique a lista `<skills>` disponível e leia a `SKILL.md` correspondente (ex: `civil-suite`, `office-suite`, `design-suite`, `deep-research`, `human-writer`, `code-minimalist`, `llm-router`, `gdrive`).
2. Transparência de execução: ao final de toda resposta com ações, código ou análise, inclua o bloco **Transparência de execução** informando:
   - Skills utilizadas: nomes das skills ativadas (ou `nenhuma`).
   - Modelos de IA: modelo ativo no Antigravity (nome legível), subagentes acionados e modelos chamados via `FreeLLMAPI`/`llm-router` (ou `nenhum`).
   - Economia estimada de cota: estimativa simples baseada apenas no que já rodou (`FreeLLMAPI`/`sdk_agent.py`, `rtk`, compressão `stacked`), sem executar chamadas extras para medir.
3. Higiene contínua (zero arquivos residuais): nunca deixe scripts temporários, zips, logs, `*.tmp`, `*.bak` ou pastas soltas em `C:\Projetos\` ou nos repositórios. Use o diretório `scratch` da conversa para rascunhos, limpe `C:\Projetos\lab\` e envie PDFs pesados e entregáveis para o Google Drive. Sempre informe quanto espaço/quantidade de arquivos foi limpo.
4. Economia de cota, verificação e escrita:
   - Delegue raciocínio denso, resumos e geração longa para `call_freellmapi.py --model smart --compress stacked` ou para agentes headless com `ecosystem agent` (`sdk_agent.py` via `FreeLLMAPI` com `BudgetConfig`) em varreduras e análises em lote.
   - Nunca declare código ou correção como pronto sem executar o comando de verificação/teste e ler a saída fresca no mesmo turno.
   - Siga `human-writer` (BLUF, direto, sem clichês de IA, títulos em português em sentence case) e `code-minimalist` (menor diff funcional).

## Funcionamento do ecossistema integrado e híbrido

- Skills e regras (`zNunSei/agent-toolkit` -> `C:\Projetos\agent-toolkit`): fonte única de skills (registradas em `~/.gemini/config/skills.json`, nunca em `~/.gemini/skills`), regras globais (`global-GEMINI.md` -> `~/.gemini/GEMINI.md`), `AGENTS.md` e hub `ecosystem` (`cli-generator/scripts/ecosystem.py`).
- Runtimes locais (`zNunSei/projetos-tools` -> `C:\Projetos\tools`): `freellmapi/` (porta `3001`), `omnibridge-mcp/` (AutoCAD/Civil 3D/Revit/QGIS ao vivo) e `bin/` (ArtCraft via Release `v1.0.0`). Se `tools\freellmapi\.env` faltar em um PC novo, avise o usuário imediatamente.
- Memória (`zNunSei/bank-memory` -> `C:\Projetos\bank-memory` + `claude-mem`): decisões estruturais em Markdown sincronizadas no GitHub (`ecosystem sync`), complementadas pelo histórico episódico local em `~/.claude-mem/claude-mem.db` (com backup/restore seguro no Google Drive via `ecosystem backup-mem` e `ecosystem restore-mem`).
- Documentos e entregáveis (Google Drive `Projetos`: `1hH8CvDXe1mCm4EA41xI4itt73Lh1JTeW`):
  - `civil-core` (`1QcQo4dky32NQZPKaTKKi01cBdSuVaD3c`): `01_PROJETOS_DWG`, `02_PROJETOS_PDF`, `03_ORCAMENTOS_E_RELATORIOS`, `04_DIARIOS_DE_OBRA_RDO`, `05_LICENCIAMENTO_E_MATRICULAS`, `06_BACKUPS_DATABASE`.
  - `athletics-hub` (`1i7xV66GbAqlU5FFSkdWvBLan0wt3XZeY`): `01_FINANCEIRO`, `02_ATLETAS_E_CADASTROS`, `03_EVENTOS_E_DOCUMENTOS`.
  - `antigravity-workspace` (`1cFm0HOum_iRkPIST0H5lktvd8fimM9oq`): `01_MEMORIAIS_E_RELATORIOS`, `02_PLANILHAS_E_CALCULOS`, `03_REFERENCIAS_E_NORMAS`, `04_UPLOADS_E_EXPORTS`.
- Sincronização contínua: após alterar skills, regras, ferramentas ou memórias, faça `commit` e `push` para os repositórios correspondentes e informe explicitamente o que foi atualizado.
