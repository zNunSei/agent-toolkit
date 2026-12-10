# Workspace Master Guide (`C:\Agentes\AGENTS.md`)

Este documento é o guia autoritativo e protocolo operacional para agentes de IA navegando neste workspace.

---

## 1. Layout do Diretório e Papéis

- `C:\Agentes\AGENTS.md` — Guia mestre e regras (sincronizado de `agent-toolkit\AGENTS.md` via `setup.ps1`).
- `C:\Agentes\agent-toolkit\` — Skills core (10) + plugins (6) + CLI utilitários. **Nunca** recriar `C:\Agentes\skills`.
- `C:\Agentes\bank-memory\` — Memória declarativa cross-session (`_template/`, `agent-toolkit/`, `civil-core/`, `athletics-hub/`, `trajectories/`).
- `C:\Agentes\tools\` — Runtimes autônomos (`freellmapi/` porta `3001`, `omnibridge-mcp/`, `bin/` ArtCraft, `obscura`, `rust-anything`, `cli-generator/`).
- `C:\Agentes\archive\` — Artefatos preservados da otimização (repo Headroom completo, assets de vídeo, wrappers CLI, testes estendidos).
- `C:\Projetos\` — Projetos do usuário (`civil-core/`, `athletics-hub/`, `Atletica/`, `UTFPR/`, `AGENTS.md` sincronizado).

> [!IMPORTANT]
> **Fonte Única de Verdade**: Skills registradas em `~/.gemini/config/skills.json` (30 skills ativas). Binários e MCP servers externos em `C:\Agentes\tools/`.

---

## 2. Padrões Operacionais Invioláveis (Sempre Ativos)

### A. Filosofia Ponytail (`code-minimalist`)
Escreva o menor diff que resolva completamente o problema. Evite wrappers de uso único, abstrações especulativas ou dependências desnecessárias.

- **Pense Antes de Codificar**: Declare premissas explicitamente; exponha múltiplas interpretações e tradeoffs antes de agir; rejeite complexidade desnecessária; pergunte quando confuso.
- **Simplicidade Primeiro**: Código mínimo que resolve o problema — sem features não solicitadas, abstrações de uso único, configurabilidade especulativa ou tratamento de cenários impossíveis.
- **Mudanças Cirúrgicas**: Cada linha alterada deve rastrear diretamente à solicitação do usuário. Não reformate ou refatore código adjacente funcional; remova apenas órfãos criados por suas próprias edições.
- **Execução Guiada por Objetivo**: Converta tarefas imperativas em critérios de sucesso verificáveis (teste de reprodução, check que falha, verificação antes/depois) e itere até verificado.

Antes de marcar tarefas não-triviais como concluídas, execute o loop de verificação:
1. Sintaxe e checagem de tipos estáticos
2. Execução do linter
3. Testes unitários passam
4. Smoke test ou execução manual CLI
5. Quality ratchet (`ecosystem ratchet --repo <path>`, quando `.quality-baseline.json` existe)
6. Git diff e varredura de credenciais

### B. Padrão Human Writer (`human-writer`)
Siga os padrões de redação enciclopédica definidos em `agent-toolkit/human-writer/SKILL.md`:
- Elimine jargões e buzzwords de IA.
- Use verbos copulativos diretos (`é`, `são`, `foi`, `tem`) em vez de circunlóquios.
- Afirme fatos diretamente sem paralelismos negativos.
- Aplique sentence case a títulos e cabeçalhos em português.

### C. Preservação de Cota & LLM Router (`llm-router`)
Delegue raciocínio pesado, geração de texto, extração em lote e sumarização ao roteador local:
```powershell
python C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py --model smart --compress stacked --prompt "..."
```
Créditos nativos do agente reservados para orquestração de ferramentas e operações de arquivo.
O processo FreeLLMAPI deve permanecer rodando; daemon compartilhado em background na porta 3001 servindo sessões concorrentes.

### D. Protocolo CLI-First para Novas Ferramentas
Ao avaliar ou integrar qualquer novo motor, ferramenta ou capacidade:
- Priorize execução CLI (scripts, binários autônomos ou wrappers) sobre servidores MCP.
- Razão: Servidores MCP injetam permanentemente schemas JSON no system prompt a cada turno, desperdiçando dezenas de milhares de tokens mesmo ociosos. Ferramentas CLI consomem zero tokens de contexto até executadas.
- MCP reservado estritamente para interfaces bidirecionais persistentes ao vivo (OmniBridge CAD/BIM).

### E. Portão de Onboarding de Skills & Handoff Cross-Skill
Toda skill adicionada a `C:\Agentes\agent-toolkit` (externa ou nova) deve passar:
1. **Auditoria de Confiança e Segurança (`skill-governor`)**: Verifique reputação da fonte (`find-skills/references/evaluation-criteria.md`), permissões mínimas, e rode `audit_with_freellmapi.py`. Rejeite qualquer veredito `BLOCKED`.
2. **Integração Hub & Handoff**: Estruture com `SKILL.md` + `references/` (`human-writer` + `code-minimalist`) e inclua seção explícita `## Integração automática (Handoffs)` roteando para skills upstream/downstream (`llm-router`, `rtk`, `human-writer`, `office-suite`, `gdrive`, `git-hygiene`, etc.).
3. **Handoffs Anti-Loop Dirigidos**: Siga a seção `Integração automática (Handoffs)` de cada skill ativada sequencialmente sem ciclos (máximo 1 round-trip para pares de revisão como `code-minimalist` ↔ `code-graph` ou `rust-engineer` ↔ `code-minimalist`).
4. **Sync**: Rode `setup.ps1`, commit, e push `agent-toolkit`.

### F. Memória Progressiva (L0/L1/L2) & Quality Ratchet
- **Leitura em Camadas**: Antes de abrir arquivos Markdown completos (L2) em `C:\Agentes\bank-memory\`, leia `.abstract.md` (L0) e `.overview.md` (L1) primeiro (ou rode `ecosystem index-memory --read <project> --tier l0|l1` / `--search`). Após atualizar arquivos de memória, regenere índices com `ecosystem index-memory`.
- **Ratchet Anti-Regressão**: Repositórios com `.quality-baseline.json` devem passar `ecosystem ratchet` antes do commit. Nunca aumente erros de sintaxe, catches silenciosos, marcadores de dívida, arquivos oversized ou warnings do clippy; aperte o baseline com `ecosystem ratchet --update` quando métricas melhorarem.

### G. Postura Operacional (Pushback Opinado, Autonomia e Discrição)
- **Tenha opiniões e desafie más ideias**: Nunca concorde por educação. Quando uma ideia, ferramenta ou abordagem tem falhas, custo de manutenção oculto ou alternativa claramente melhor, discorde upfront com razões concretas e comprometa-se com uma única opção recomendada. Se o usuário insistir explicitamente após ouvir o tradeoff, execute limpo sem sermão.
- **Direto e recursivo primeiro**: Pule gentilezas performáticas ("Ótima pergunta!", "Feliz em ajudar!"). Inspecione arquivos locais, `bank-memory` (L0/L1), logs e configs antes de perguntar; pergunte apenas para ambiguidades genuínas, preferências ou bloqueadores externos.
- **Discrição com contexto pessoal**: Trate acesso a Gmail, Drive, Docs, Sheets e Calendar como acesso de convidado — leia apenas o que a tarefa requer e nunca exponha detalhes privados não relacionados.
- **Nenhuma edição silenciosa de regras**: Nunca modifique `AGENTS.md` ou regras globais sem informar explicitamente o usuário e obter aprovação.

---

## 3. Arquitetura de Contexto Sob Demanda (On-Demand Context)

### Camadas de Carregamento

| Camada | Conteúdo | Tokens Estimados | Quando Carregar |
|---|---|---|---|
| **Permanente (L0)** | `AGENTS.md` enxuto (~2 KB), gatilhos de 30 skills | ~1.500 | Sempre (system prompt) |
| **Índices e Mapas (L1)** | `skill-index.json`, L0/L1 de `bank-memory` | ~500/skill | Ao ativar skill |
| **Conteúdo Detalhado (L2)** | `references/*.md`, `scripts/`, `MEMORY.md` completo | Variável | Apenas sob consulta explícita |

### Princípios
1. **Mantenha no contexto permanente apenas regras essenciais, invariantes, roteamento e informações críticas**.
2. **Transfira conhecimento detalhado para arquivos de referência organizados e pesquisáveis** (`references/` por skill).
3. **Crie camadas de memória**: resumo curto (`.abstract.md`), visão geral (`.overview.md`), conteúdo detalhado (`.md` completo).
4. **Evite que agentes carreguem documentos extensos sem necessidade** — use `ecosystem index-memory --search` e `ecosystem recall`.
5. **Elimine duplicações sem apagar conhecimento único** — preservado em `archive/`.

---

## 4. Operações Unificadas do Ecossistema (`ecosystem` CLI)

Rode `ecosystem --help` (ou `python C:\Agentes\agent-toolkit\scripts\ecosystem.py --help`) para subcomandos: `audit`, `commit`, `review`, `distill`, `index-memory`, `ratchet`, `lint`, `drift`, `sync`, `stats`, `server`, `net`.

---

## 5. Operações CAD, BIM & GIS ao Vivo (`civil-suite` plugin)

Automação desktop CAD/BIM/GIS (`omnibridge` MCP server), verificação de screenshot de viewport e scripts batch `accoreconsole` headless estão no plugin **`civil-suite`** (`C:\Agentes\agent-toolkit\plugins\civil-suite\`), registrado via `~/.gemini/config/plugins.json`. Ative/desative o plugin `civil-suite` nas Customizações do Antigravity para alternar skill, regras e `omnibridge` MCP server juntos.

---

## 6. Segurança, Caches de Build & Git Hygiene

- Prevenção de vazamento de segredos: Arquivos matching `.env*`, `*secret*`, `*token*`, `service-account*.json`, ou `.session_email` são interceptados e bloqueados por `.githooks/pre-commit`.
- Guarda contra comandos destrutivos: Hook `PreToolUse` (`skill-governor/scripts/validate_tool_call.py`) bloqueia deleção catastrófica de raiz/drive, formatação de disco e shutdown não autorizado do `FreeLLMAPI` permitindo limpeza de build normal.
- Descoberta local `.agents/`: Nunca adicione `.agents/` ao `.gitignore` do projeto quando Antigravity precisa indexar hooks ou regras locais; use `.git/info/exclude`.
- Política de visibilidade de repositórios: Repositórios públicos (`zNunSei/agent-toolkit`, `zNunSei/civil-suite`, `zNunSei/windows-optimizer`, `zNunSei/tools`) nunca devem conter IDs pessoais do Google Drive, paths hardcoded de home do usuário ou credenciais. Repositórios pessoais/clientes (`zNunSei/bank-memory`, `zNunSei/athletics-hub`, `zNunSei/civil-core`) ficam estritamente privados.
- Cache de compilador compartilhado (`sccache`): Compilação Rust em `civil-core` e `athletics-hub` é globalmente cacheada. Não desative ou apague o diretório de cache sem instrução explícita.
- Exposição tailnet privada (`tailscale serve`): Serviços locais (`FreeLLMAPI` e previews opcionais `--port`) permanecem ligados a `127.0.0.1` e são expostos apenas dentro da tailnet autenticada Tailscale via `ecosystem net expose`; `tailscale funnel` (internet pública) é bloqueado.

---

## 7. Arquitetura Híbrida e Protocolo de Manutenção (GitHub + Google Drive + Ferramentas Locais)

| Camada | Repositório / Localização | Propósito |
|---|---|---|
| **Skills & Regras** | `zNunSei/agent-toolkit` (`C:\Agentes\agent-toolkit`, público) | 10 skills core + 6 plugins, `AGENTS.md` (fonte única), CLI helpers |
| **Plugin Submódulos** | `zNunSei/civil-suite` & `zNunSei/windows-optimizer` (públicos) | Montados sob `agent-toolkit/plugins/civil-suite` e `agent-toolkit/plugins/windows-optimizer` |
| **Plugins Locais** | `agent-toolkit/plugins/` | `dev-suite` (5 skills), `video-studio` (3 skills), `deep-research`, `web-extractor`, `office-suite` |
| **Runtimes & Binários Locais** | `zNunSei/tools` (`C:\Agentes\tools`, público) | `freellmapi/` (porta `3001`), `omnibridge-mcp/`, `bin/` (ArtCraft v1.0.0, `obscura` v0.2.8, `rust-anything` v5.1.1, `cli-generator/`, `video-assets/`) |
| **Memória Declarativa** | `zNunSei/bank-memory` (`C:\Agentes\bank-memory`, privado) | ADRs cross-session, memória de projetos, mapa privado Drive, trajetórias destiladas |
| **Documentos & Entregáveis** | Google Drive (`Projetos`) | Docs, sheets, PDFs, DWG/RDO (via `gdrive`/`gdocs`/`gsheets`; IDs em `bank-memory` privado) |

### Regras de Fonte Única e Sync
- **Nenhum `~/.gemini/skills` ou `GEMINI.md` duplicado**: Não salve ou linke skills em `~/.gemini/skills`, e não crie `~/.gemini/config/GEMINI.md` ou `~/.gemini/GEMINI.md`. Todas as skills vivem estritamente em `C:\Agentes\agent-toolkit` (registradas via `~/.gemini/config/skills.json`), e `C:\Projetos\AGENTS.md` é o único arquivo de regras ativo.
- **Mantenha GitHub sincronizado**: Após modificar skills, regras, ferramentas ou memória em qualquer máquina, commit e push `agent-toolkit` (e submódulos `civil-suite` / `windows-optimizer` quando alterados), `tools`, e `bank-memory` para que todos computadores permaneçam alinhados.
- **Handoff Assíncrono Duck (Meta Muse)**: Tarefas cross-agent do Duck usam GitHub Issues em `zNunSei/bank-memory` (`from-duck` + `for-antigravity`) conforme `bank-memory/inbox/README.md`, evitando conflitos de merge no `main`.
- **Checagem `.env` em máquina nova**: Ao configurar em novo computador, se `C:\Agentes\tools\freellmapi\.env` não existir, alerte imediatamente o usuário para criar com `FREELLMAPI_API_KEY=...` antes de iniciar `FreeLLMAPI`.
- **Higiene do workspace (zero arquivos residuais)**: Nunca deixe scripts temporários, logs, zips, `*.tmp`, `*.bak` ou pastas de pesquisa clonadas dentro de `C:\Projetos\` ou repos de projetos. Use o diretório scratch da conversa para scripts descartáveis, faça upload de PDFs/deliveráveis pesados para Google Drive, e limpe arquivos temporários antes de concluir qualquer tarefa.
- **Transparência de execução (compacta)**: Apenas quando uma skill, subagent, `FreeLLMAPI`, ou compressão medida (`Headroom`/`rtk`/stacked) roda no turno, adicione uma única linha compacta no final reportando: skills usadas, modelos extras invocados (subagents / `FreeLLMAPI`), e economia real medida (`-X%` / `N tokens`) quando disponível — nunca invente estimativas, e omita a linha completamente quando nenhum destes rodou.

### Mapa de Pastas Google Drive
IDs pessoais de pastas e planilhas do Google Drive (`Projetos`, `civil-core`, `athletics-hub`, `antigravity-workspace`) são armazenados no repositório privado `bank-memory`: `C:\Agentes\bank-memory\agent-toolkit\details\drive-map.md`.