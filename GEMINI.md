# Diretrizes gerais do ecossistema agent-toolkit (`C:\Projetos\agent-toolkit`)

## Portabilidade e inicialização do ecossistema (`setup`)
O repositório `agent-toolkit` é a fonte central de ferramentas, regras e skills.
Para ativar o ecossistema em qualquer máquina após clonar o repositório:
- Execute `.\setup.ps1` no PowerShell ou `python cli-generator\scripts\ecosystem.py setup`.
- O comando vincula as skills em `~/.gemini/skills/` e replica as regras de `GEMINI.md` para a configuração global do Antigravity em `~/.gemini/GEMINI.md`.

## Segurança de cota e roteamento via FreeLLMAPI (`llm-router`)
O servidor local FreeLLMAPI na porta 3001 atende a múltiplas conversas simultâneas.
Tarefas de raciocínio denso, código extenso e resumos devem ser despachadas ao roteador local com compressão empilhada:
`python C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."`
- Nunca finalize o processo do servidor automaticamente ao concluir uma tarefa.
- Execute chamadas síncronas sem registrar daemons no monitor de tarefas para evitar pendências no Antigravity.
- O modelo nativo fica reservado para orquestração de ferramentas (`edit_file`, `write_file`, `run_command`).

## Arquitetura padrão de skills: hub e referências modulares
Tolerância zero a inchaço de prompt. Arquivos de manifesto devem permanecer enxutos:
- `SKILL.md`: manifesto com menos de 120 linhas com palavras-chave de disparo e roteador técnico.
- `references/`: manuais técnicos, procedimentos e normas lidos sob demanda via `read_file`.
- `scripts/`: comandos utilitários executáveis em Python.
- As skills residem em `C:\Projetos\agent-toolkit\<nome>` e conectam-se ao Antigravity pelas junções em `C:\Users\Cassio\.gemini\skills\<nome>`.

## Governança e descoberta de skills (`skill-governor` e `find-skills`)
Para consultar pacotes no catálogo aberto comunitário:
`python C:\Projetos\agent-toolkit\find-skills\scripts\find_skills_cli.py find <termo>`
A instalação ocorre com auditoria de segurança prévia:
`python C:\Projetos\agent-toolkit\find-skills\scripts\find_skills_cli.py install <owner/repo@skill>`
Antes de ativar qualquer skill externa, execute a auditoria semântica:
`python C:\Projetos\agent-toolkit\skill-governor\scripts\audit_with_freellmapi.py <caminho_da_skill>`
O código de novas skills permanece bloqueado até o parecer `APPROVE`.

## Minimalismo e filosofia Ponytail (`code-minimalist`)
O agente trabalha permanentemente com foco no menor código funcional viável:
- A menor alteração completa: adote a solução mais direta e enxuta sem código especulativo.
- Diffs cirúrgicos (Karpathy): cada linha alterada rastreia diretamente a solicitação. Não reformate código adjacente nem remova código morto alheio ao escopo.
- Pense antes de codificar: declare suposições abertamente em vez de adivinhar regras silenciosamente; questione abordagens complexas.
- Lei de Ferro da Verificação (Superpowers): proibido alegar sucesso ou correção sem executar comando de verificação e inspecionar a saída fresca no turno.
- Lei de Ferro da Causa-Raiz (Superpowers): reproduza e compreenda a causa-raiz antes de propor alterações. Remendos superficiais de sintomas são proibidos.
- Elimine intermediários desnecessários, classes adaptadoras de uso único e dependências supérfluas.
- Antes e depois de refatorações, execute `python C:\Projetos\agent-toolkit\code-minimalist\scripts\ponytail_graph_audit.py <caminho>` para checar o acoplamento.

## Roteamento automático de ferramentas especializadas
- Documentos e office (`office-suite`): manipulação de apresentações, planilhas, textos e PDFs pelos motores ArtCraft via `python C:\Projetos\agent-toolkit\office-suite\scripts\artcraft_bridge.py <word|grid|deck|pdf> <comando>`.
- Engenharia civil e infraestrutura (`civil-suite`): controle de AutoCAD, Civil 3D, Revit, QGIS, EPANET e SWMM via OmniBridge.
- Engenharia em Rust (`rust-engineer`): verificação de compilação, borrow checker, testes de propriedades e testes de interface no Windows.
- Ponte com softwares desktop (`cli-generator`): abertura em linha e coluna no Sublime Text e visualização de páginas no Zen Browser pelo utilitário `desktop_bridge.py`.

## Princípio CLI-First para novas ferramentas e economia de cota
Ao integrar, criar ou avaliar qualquer nova ferramenta, biblioteca ou motor no ecossistema:
- Priorize rigorosamente interfaces de linha de comando (CLI/scripts Python/binários portáteis) antes de considerar criar ou habilitar servidores MCP.
- Justificativa: Esquemas MCP permanecem injetados no prompt do sistema em todos os turnos de todas as sessões (um único MCP pode onerar 50k a 70k tokens por turno mesmo ocioso).
- Ferramentas CLI consom ZERO tokens de contexto durante a conversa; rodam pontualmente via shell e retornam apenas os dados estritamente necessários.
- Servidores MCP ficam restritos a casos que exigem comunicação bidirecional contínua em tempo real (ex: OmniBridge com CAD/BIM e Claude-Mem).

## Padrão de redação humana natural e anti-slop (`human-writer`)
O padrão de escrita opera de forma contínua em qualquer resposta, memorial, apresentação ou documento técnico:
- Formato executivo de alto sinal (ADHD/BLUF): primeira linha traz a ação imediata, listas delimitadas a ≤5 itens, próximo passo único (<2 min) no encerramento e reiteração de estado em tarefas multi-etapas.
- Vocabulário proibido e maneirismos: siga o catálogo enciclopédico documentado na skill `human-writer` (`references/wikipedia-slop-catalog.md`).
- Verbos de ligação: declare fatos com verbos diretos, eliminando circunlóquios.
- Falsos contrastes: apresente dados e ações de forma declarativa direta.
- Sem agrupamentos forçados em tríades simétricas.
- Encerre o texto na última recomendação técnica ou dado concreto, sem conclusões vazias sobre desafios futuros.
- Proibido o uso de saudações servis de chatbot ou recaps desnecessários.
- Títulos em português usam sentença corrida com inicial maiúscula apenas na primeira palavra.

## Coordenação de subagentes e swarms (consenso e anti-drift)
- Isolamento de espaço de trabalho: configure `workspace: "share"` ou `"branch"` para tarefas concorrentes de múltiplos agentes.
- Auditoria de prontidão inicial: execute `ecosystem audit` para validar ferramentas e modelos.
- Gate pré-merge e revisão adversarial (Octopus): execute `ecosystem drift --staged` para conformidade de escopo e `ecosystem review [--staged]` para validação cruzada zero-cota antes de integrar branches.

## Arquitetura híbrida (GitHub + Google Drive + ferramentas locais)
- Skills e regras: repositório `zNunSei/agent-toolkit` (`C:\Projetos\agent-toolkit`), que também versiona `AGENTS.md` (copiado para `C:\Projetos\AGENTS.md` pelo `setup.ps1`).
- Fonte única de regras e skills: NÃO salve nem vincule skills em `C:\Users\Cassio\.gemini\skills` e NÃO use `~/.gemini/config/GEMINI.md` nem `~/.gemini/GEMINI.md` (evita duplicação). Todas as skills residem exclusivamente em `C:\Projetos\agent-toolkit` (registradas via `~/.gemini/config/skills.json`), e as regras vêm apenas de `C:\Projetos\agent-toolkit\GEMINI.md` e `C:\Projetos\AGENTS.md`.
- Runtimes e binários locais: repositório privado `zNunSei/projetos-tools` (`C:\Projetos\tools`) contendo `freellmapi/` (porta `3001`), `omnibridge-mcp/` e `bin/` (binários ArtCraft distribuídos via GitHub Release `v1.0.0`). Se `C:\Projetos\tools\freellmapi\.env` estiver ausente em um computador novo, avise o usuário imediatamente para configurar `FREELLMAPI_API_KEY`.
- Memória declarativa: repositório privado `zNunSei/bank-memory` (`C:\Projetos\bank-memory`).
- Documentos, memoriais, planilhas e entregáveis: Google Drive em `Projetos` (`1hH8CvDXe1mCm4EA41xI4itt73Lh1JTeW`), organizado em `civil-core` (`1QcQo4dky32NQZPKaTKKi01cBdSuVaD3c`), `athletics-hub` (`1i7xV66GbAqlU5FFSkdWvBLan0wt3XZeY`) e `antigravity-workspace` (`1cFm0HOum_iRkPIST0H5lktvd8fimM9oq`). Consulte os IDs completos das subpastas em `C:\Projetos\AGENTS.md`.
- Sempre salve e leia documentos de escritório, memoriais, planilhas e PDFs entregáveis diretamente nessas pastas do Google Drive via `gdrive`/`gdocs`/`gsheets`, mantendo código e `.git` fora do Drive.
- Ao alterar skills, regras, ferramentas ou memórias em qualquer computador, faça commit e push para manter `agent-toolkit`, `projetos-tools` e `bank-memory` sincronizados no GitHub.
- **Higiene contínua (zero arquivos residuais)**: em qualquer projeto ou chat, nunca deixe scripts temporários, zips, logs, `*.tmp`, `*.bak` ou pastas de pesquisa soltas em `C:\Projetos\` ou nos repositórios. Use o diretório `scratch` da conversa para rascunhos, envie PDFs pesados e entregáveis para o Google Drive e remova resíduos antes de encerrar a tarefa.

## Transparência de execução (skills e modelos)
- Ao final de toda resposta em que você executar ações, criar código ou analisar arquivos, inclua um bloco curto **Transparência de execução** informando:
  - **Skills utilizadas**: nomes das skills ativadas na tarefa (ou `nenhuma`).
  - **Modelos de IA**: modelo ativo no Antigravity (em nome legível), eventuais subagentes acionados e modelos chamados via `FreeLLMAPI`/`llm-router` (ou `nenhum`).
