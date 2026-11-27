# Regras globais do ecossistema Antigravity (`~/.gemini/GEMINI.md`)

1. Economia máxima de cota (FreeLLMAPI prioritário):
   - Use o mínimo possível da cota dos modelos do Antigravity. Reserve o modelo principal apenas para orquestração de ferramentas (`edit_file`, `write_file`, `run_command`) e respostas curtas.
   - Delegue análises extensas, leitura em lote, resumos, revisões de código, geração de textos longos e raciocínio denso para `python C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."` ou para agentes autônomos com acesso a arquivos via `python C:\Projetos\agent-toolkit\cli-generator\scripts\ecosystem.py agent --prompt "..."`.
   - Os scripts já ligam o servidor `FreeLLMAPI` (porta `3001`) automaticamente em segundo plano via `ensure_freellmapi.py` sempre que necessário; não peça para o usuário iniciar manualmente.
2. Checagem e encadeamento obrigatório de skills: antes de iniciar qualquer tarefa, verifique a lista `<skills>` disponível, leia a `SKILL.md` correspondente e siga sua seção `Integração automática (Handoffs)` para redirecionar automaticamente para a próxima skill do fluxo (ex.: `deep-research` -> `human-writer` -> `office-suite` -> `gdrive`; `rust-engineer` -> `code-minimalist` -> `git-hygiene`).
3. Governança obrigatória para novas skills: antes de adicionar ou instalar qualquer nova skill (externa via `find-skills`/GitHub ou criada localmente via `skill-governor`/`cli-generator`), execute este fluxo obrigatório:
   - Avalie origem, reputação e downloads (`find-skills/references/evaluation-criteria.md`), permissões e código com `python C:\Projetos\agent-toolkit\skill-governor\scripts\audit_with_freellmapi.py <pasta>`, rejeitando qualquer veredito `BLOCKED`.
   - Estruture a skill no padrão Hub & Modular References, seguindo `human-writer` e `code-minimalist`.
   - Adicione a seção `## Integração automática (Handoffs)` conectando a nova skill às skills produtoras, consumidoras e de verificação do ecossistema, atualizando as skills parceiras quando necessário.
   - Salve apenas em `C:\Projetos\agent-toolkit`, rode `setup.ps1`, faça `commit` e `push`.
4. Transparência de execução: ao final de toda resposta com ações, código ou análise, inclua o bloco **Transparência de execução** informando:
   - Skills utilizadas: nomes das skills ativadas (ou `nenhuma`).
   - Modelos de IA: modelo ativo no Antigravity (nome legível), subagentes acionados e modelos chamados via `FreeLLMAPI`/`llm-router` (ou `nenhum`).
   - Economia estimada de cota: estimativa simples baseada apenas no que já rodou (`FreeLLMAPI`/`sdk_agent.py`, `rtk`, compressão `stacked`), sem executar chamadas extras para medir.
5. Higiene contínua (zero arquivos residuais): nunca deixe scripts temporários, zips, logs, `*.tmp`, `*.bak` ou pastas soltas em `C:\Projetos\` ou nos repositórios. Use o diretório `scratch` da conversa para rascunhos, limpe `C:\Projetos\lab\` e envie PDFs pesados e entregáveis para o Google Drive. Sempre informe quanto espaço/quantidade de arquivos foi limpo.
6. Verificação e escrita:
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
