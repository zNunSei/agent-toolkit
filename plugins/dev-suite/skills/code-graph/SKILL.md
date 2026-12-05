---
name: code-graph
description: >-
  Grafo de conhecimento de código, arquitetura e análise de dependências com Graphify. Use para mapear repositórios,
  rastrear fluxo de chamadas, detectar god nodes, consultar acoplamento entre módulos ou responder perguntas estruturais
  sobre projetos quando graphify-out/ existir.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Code Graph (`code-graph`)

Mapeamento de bases de código em grafos de conhecimento navegáveis, com detecção de comunidades topológicas, identificação de god nodes e consultas estruturais de arquitetura.

## 1. Roteamento sob demanda (`references/`)

Não carregue todos os manuais no contexto. Consulte apenas o módulo necessário para a operação solicitada:

| Tópico / Especialidade | Arquivo de referência | Quando consultar |
|---|---|---|
| Pipeline completo (9 passos) | [`references/pipeline.md`](references/pipeline.md) | Construção inicial do grafo do zero |
| Consultas, BFS/DFS e caminhos | [`references/query.md`](references/query.md) | Perguntas em grafos já construídos (`graphify-out/`) |
| Atualização incremental | [`references/update.md`](references/update.md) | Alterações recentes de código (`--update`) |
| Especificação de extração | [`references/extraction-spec.md`](references/extraction-spec.md) | Extração semântica em documentos e imagens |
| Exportações e integrações | [`references/exports.md`](references/exports.md) | Obsidian, Neo4j, FalkorDB, SVG e MCP |
| Clonagem de repositórios | [`references/github-and-merge.md`](references/github-and-merge.md) | Análise de repositórios GitHub e monorepos |
| Transcrição de áudio/vídeo | [`references/transcribe.md`](references/transcribe.md) | Processamento de mídia audiovisual no corpus |
| Automação de commits | [`references/hooks.md`](references/hooks.md) | Hooks pós-commit para reconstrução contínua |

---

## 2. Utilitários executáveis (`scripts/`)

Execute as rotinas técnicas diretamente via terminal sem injetar blocos longos de código inline:

### A. Construção e auditoria rápida do grafo
```powershell
# 1. Detectar arquivos e calcular escopo
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_runner.py detect [caminho]

# 2. Extração determinística AST de código (Tree-sitter)
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_runner.py ast [caminho]

# 3. Construir grafo, comunidades e relatório
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_runner.py build [caminho] [--directed] [--force]

# 4. Auditoria de integridade do grafo
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_runner.py health [caminho]

# 5. Resumo de god nodes e conexões surpreendentes
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_runner.py summary [caminho]
```

### B. Rotulação semântica com FreeLLMAPI (cota zero)
Rotula comunidades topológicas sem gastar créditos externos:
```powershell
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_freellm.py label [caminho]
```

### C. Consultas estruturais compactadas (Headroom)
Executa consultas com compressão semântica de tokens:
```powershell
python C:\Projetos\agent-toolkit\plugins\dev-suite\skills\code-graph\scripts\graphify_headroom.py query "<pergunta>"
```

---

## 3. Diretriz de execução rápida (Fast-Path)
Se o diretório `graphify-out/graph.json` já existir no projeto e o usuário fizer uma pergunta arquitetural sobre o sistema, não reconstrua o grafo:
1. Execute `graphify query "<pergunta>"` ou use o script de consulta compactada.
2. Responda fundamentando-se nas conexões e nós estruturais retornados.

## 4. Integração automática (Handoffs)
- **Execução com cota zero**: rotulação semântica usa `llm-router` (`graphify_freellm.py`) e consultas usam `token-compressor` (`graphify_headroom.py`).
- **Acoplamento e god nodes**: ao detectar god nodes ou ciclos, redirecionar para `code-minimalist` (ou `rust-engineer` em projetos Rust) para refatoração mínima.
- **Automação contínua**: configurar hooks pós-commit em conjunto com `git-hygiene`.
