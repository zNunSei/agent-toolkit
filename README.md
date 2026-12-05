# Agent toolkit

Monorepo de ferramentas especializadas, automação de software técnico, otimização de contexto e governança para agentes autônomos de desenvolvimento (Google Antigravity, Claude Code, Cursor, Codex e OpenCode).

O repositório centraliza recursos para engenharia civil e infraestrutura, manipulação documental técnica, design de interfaces com aceleração GPU, pontes com aplicativos desktop, roteamento com cota zero de tokens e persistência de memória entre sessões.

---

## 1. Visão geral da arquitetura

A estrutura do repositório organiza as capacidades em suítes técnicas e módulos operacionais:

```text
agent-toolkit/
├── plugins/
│   ├── civil-suite/       # Submódulo Git (zNunSei/civil-suite): infraestrutura, normas ABNT/PR, orçamentos e OmniBridge CAD/BIM
│   ├── dev-suite/         # rust-engineer, code-graph (Graphify), design-suite e reverse-engineer-anything
│   ├── video-studio/      # video-director (Lemo-Opuscar 99 estilos), short-video-studio e social-distribution
│   └── windows-optimizer/ # Submódulo Git (zNunSei/windows-optimizer): diagnóstico, debloat, UCPD Registry.pol, /limpar, gaming e rollback
├── office-suite/          # WordCraft (.docx), GridCraft (.xlsx), DeckCraft (.pptx), PDFCraft e PhotoCraft
├── llm-router/            # Servidor FreeLLMAPI local (porta 3001) para roteamento com cota zero
├── token-compressor/      # Headroom (SmartCrusher, AST code compressor e cache CCR reversível)
├── rtk/                   # Rust Token Killer: proxy de terminal (<10ms) que limpa ruído de stdout/stderr
├── memory-engine/         # Memória declarativa L0/L1/L2 (bank-memory) e ReasoningBank (destilação)
├── code-minimalist/       # Filosofia Ponytail: menor diff funcional, auditoria de grafo e barreira anti-drift
├── cli-generator/         # CLI-Anything: transformação de software desktop em CLIs com modo --json e REPL
├── skill-governor/        # NVIDIA SkillSpector: auditoria de segurança de skills e scaffold via forge
├── web-extractor/         # Agent Reach e Obscura: leitura e extração estruturada sem scraping
├── git-hygiene/           # Conventional commits via IA local e barreira pre-commit contra vazamentos
├── human-writer/          # Padrão permanente de redação natural anti-slop com linter automatizado
├── find-skills/           # Catálogo aberto de skills comunitárias (skills.sh) com auditoria de segurança prévia
├── deep-research/         # Pesquisa paralela multi-subagente com verificação em fonte primária e citações
└── agent-setup/           # Analisador de projetos e gerador de recomendações de automação
```

---

## 2. Padrão arquitetural das skills: organização em três camadas

O repositório adota um modelo estrito em três camadas para eliminar inchaço de prompt de contexto (*context bloat*) e garantir respostas determinísticas:

```text
[Nome da Skill]/
├── SKILL.md              <── Camada 1: Manifesto de disparo e roteador técnico (<120 linhas)
├── references/           <── Camada 2: Conhecimento técnico e normas lidos sob demanda
│   ├── modulo_a.md
│   └── normas_tecnicas.md
└── scripts/              <── Camada 3: Automação determinística local em Python/CLI
    └── calculo_local.py
```

### Camada 1: Manifesto enxuto (`SKILL.md`)
O manifesto mantém extensão inferior a 120 linhas. O arquivo reúne o cabeçalho com termos de disparo precisos, inventário de rotinas e roteamento de comandos. Tabelas normativas extensas e deduções longas ficam fora do prompt inicial.

### Camada 2: Guias técnicos sob demanda (`references/`)
Isola procedimentos operacionais, equações, tabelas de coeficientes, parâmetros da ABNT e leis municipais. O agente lê esses documentos com a ferramenta `read_file` apenas quando o usuário solicitar o cálculo ou detalhamento correspondente.

### Camada 3: Automação executável determinística (`scripts/`)
Agrupa utilitários em Python para processamento numérico, cálculos de engenharia, extrações IFC e formatações estruturadas. A execução ocorre diretamente no terminal da máquina, sem consumo de tokens do modelo principal.

### Conexão com o ambiente do sistema
As skills em `C:\Projetos\agent-toolkit\<nome>` e os plugins em `C:\Projetos\agent-toolkit\plugins` são registrados pelo `setup.ps1` diretamente em `~/.gemini/config/skills.json` e `~/.gemini/config/plugins.json`.

---

## 3. Instalação e configuração em um computador novo

Este ecossistema funciona com repositórios públicos (`agent-toolkit`, `civil-suite`, `windows-optimizer` e `tools`) e um repositório privado opcional (`bank-memory`) para memória declarativa e IDs pessoais do Google Drive. Ao pedir para o Antigravity configurar uma máquina nova, execute a sequência abaixo:

### Pré-requisitos

- Windows 10/11 com PowerShell 7 (`pwsh`)
- Python 3.11+, Git e GitHub CLI (`gh auth login`)
- Node.js 20+ e Rust/Cargo (opcional, para `rtk`)

### Passo a passo de instalação

1. **Clonar e vincular as skills e submódulos (`agent-toolkit`)**:
   ```powershell
   git clone --recurse-submodules https://github.com/zNunSei/agent-toolkit.git C:\Projetos\agent-toolkit
   cd C:\Projetos\agent-toolkit
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   git config core.hooksPath .githooks
   ```
   O `setup.ps1` inicializa os submódulos (`civil-suite` e `windows-optimizer`), registra `C:\Projetos\agent-toolkit` em `~/.gemini/config/skills.json` e `plugins.json`, copia `AGENTS.md` para `C:\Projetos\AGENTS.md` e remove `~/.gemini/skills`, `~/.gemini/GEMINI.md` e `~/.gemini/config/GEMINI.md` para manter fonte única sem duplicação.

2. **Clonar e instalar os runtimes e binários (`tools`)**:
   ```powershell
   git clone https://github.com/zNunSei/tools.git C:\Projetos\tools
   cd C:\Projetos\tools
   powershell -ExecutionPolicy Bypass -File .\setup-tools.ps1
   ```
   O `setup-tools.ps1` baixa os binários ArtCraft (`tools\bin`) da Release `v1.0.0`, instala o `omnibridge-mcp` via `pip` e prepara o `freellmapi`.

3. **Clonar a memória declarativa opcional (`bank-memory`, privado)**:
   ```powershell
   git clone https://github.com/zNunSei/bank-memory.git C:\Projetos\bank-memory
   ```

4. **Configurar credenciais, plugins e Google Drive**:
   - **[AVISO AO ANTIGRAVITY]** Se o `setup.ps1` apontar plugins ausentes (`gdrive`, `gdocs`, `gsheets`, `gmail`, `gcalendar`, `gslides`, `gemini-api`, `google-antigravity-sdk`), **avise o usuário imediatamente** para instalá-los no Marketplace do Antigravity e autenticar a conta Google (lista completa em `agent-setup/templates/config.json`).
   - Se `C:\Projetos\tools\freellmapi\.env` não existir, **avise o usuário** para criá-lo com `FREELLMAPI_API_KEY=...`.

5. **Indexar memória declarativa e iniciar o roteador**:
   ```powershell
   python C:\Projetos\agent-toolkit\cli-generator\scripts\ecosystem.py index-memory
   python C:\Projetos\agent-toolkit\cli-generator\scripts\ecosystem.py server start
   python C:\Projetos\agent-toolkit\cli-generator\scripts\ecosystem.py audit
   ```

---

## 4. Engenharia civil e infraestrutura (`civil-suite`)

A [`civil-suite`](https://github.com/zNunSei/civil-suite) (integrada como submódulo em `plugins/civil-suite/`) atende às demandas de projetos de loteamento, infraestrutura viária, redes de saneamento, estruturas, rodovias, orçamentação de obras e interoperabilidade com softwares técnicos. Ela opera em duas modalidades: integração desktop em tempo real via OmniBridge e processamento técnico determinístico por scripts de linha de comando (`infra_calc.py`, `estruturas_calc.py`, `rodovias_calc.py`, `pav_calc.py`, `sinapi_calc.py`, `pato_branco_calc.py`, `urban_calc.py`, `dxf_inspector.py`, `rdo_generator.py`, `ifc_extractor.py`, `ddc_pipeline.py`).

```mermaid
flowchart TD
    CS[civil-suite Hub] --> LOT[Loteamentos e Urbanismo]
    CS --> SAN[Saneamento e Drenagem]
    CS --> REG[Regulatório e Normas]
    CS --> ORC[Orçamento e Planejamento]
    CS --> OMNI[OmniBridge CAD / BIM]

    LOT --> L1[Terraplenagem e greides]
    LOT --> L2[Pavimentação CBUQ e Paver]
    LOT --> L3[Sinalização CONTRAN]

    SAN --> S1[Rede de esgoto NBR 9649 / Sanepar]
    SAN --> S2[Rede de água NBR 12218 / EPANET]
    SAN --> S3[Drenagem pluvial IDF / SWMM]

    REG --> R1[Pato Branco LC 100/2023 e 111/2024]
    REG --> R2[IAT outorgas e CBMPR NPT]
    REG --> R3[ABNT NBR 6118, 6122, 15575 e 12721]

    ORC --> O1[SINAPI, TCPO e BDI analítico TCU]
    ORC --> O2[Curva ABC e cronograma CPM]
    ORC --> O3[RDO, RFI e diário de obra]

    OMNI --> M1[AutoCAD 2027 ao vivo]
    OMNI --> M2[Civil 3D superfícies e perfis]
    OMNI --> M3[Revit e QGIS Desktop]
```

### Loteamentos e urbanismo
- Terraplenagem de vias: cálculo de volumes de corte e aterro pelo método das áreas médias, fatores de empolamento e contração e definição de greides com o utilitário `infra_calc.py earthwork`.
- Pavimentação urbana: cálculo de espessuras para pavimentos flexíveis em CBUQ com base no número N e índice de suporte Califórnia (CBR/ISC); projetos de pavimentação em blocos intertravados de concreto (paver) conforme detalhado no memorial `pavimentacao_urbana.md`.
- Sinalização viária: elaboração de esquemas de sinalização horizontal e vertical de acordo com as resoluções vigentes do CONTRAN.

### Saneamento e drenagem urbana
- Redes coletoras de esgoto sanitário: dimensionamento segundo a ABNT NBR 9649 e critérios da Sanepar, com controle de lâmina d'água máxima ($y/D \le 0{,}75$), tensão trativa mínima ($\tau \ge 1{,}0\text{ Pa}$) e velocidade crítica via `infra_calc.py sewer`.
- Redes de distribuição de água: análise de redes malhadas e ramificadas conforme ABNT NBR 12218, mantendo pressões estáticas e dinâmicas nos limites regulamentares com o motor EPANET 2.2.
- Drenagem pluvial urbana: equações IDF locais (incluindo parâmetros de Pato Branco), método racional para bacias urbanas, cálculo de capacidade de sarjetas e bocas de lobo conforme `drenagem_pluvial_idf.md` e simulações hidrológicas de macrodrenagem via EPA SWMM.

### Normas técnicas e regulatório
- Legislação municipal de Pato Branco (PR): conferência com o Plano Diretor Municipal (LC 100/2023), Lei de Uso e Ocupação do Solo / LUPA (LC 111/2024), Código de Obras e diretrizes de calçadas acessíveis via `pato_branco_calc.py`.
- Normas estaduais do Paraná: diretrizes do Instituto Água e Terra (IAT) para outorga de recursos hídricos e licenciamento ambiental; normas do Corpo de Bombeiros da PMPR (CBMPR / NPTs) para prevenção e combate a incêndios.
- Normas ABNT: ABNT NBR 6118 (concreto armado), ABNT NBR 6122 (fundações), ABNT NBR 15575 (desempenho acústico, térmico e estanqueidade), ABNT NBR 9050 (acessibilidade) e ABNT NBR 12721 (avaliação de custos unitários e CUB).

### Orçamento, planejamento e gestão de campo
- Orçamentos de obras: apuração de BDI analítico com a fórmula do acórdão 2622/2013 do TCU, aplicação de composições do SINAPI desonerado e não desonerado, TCPO e extração de curva ABC por meio de `sinapi_calc.py`.
- Planejamento executivo: elaboração de cronograma físico-financeiro com determinação do caminho crítico (método CPM) e acompanhamento de restrições em janela móvel (*lookahead*).
- Gestão diária de obra: emissão de Relatórios Diários de Obra (RDO) estruturados em markdown ou docx, Solicitações de Esclarecimento Técnico (RFI) e registros de segurança no trabalho com `rdo_generator.py`.
- Contratos e pleitos: matriz Go/No-Go para triagem de editais e redação de notificações formais para reequilíbrio econômico-financeiro de contratos de engenharia.

### Interoperabilidade CAD, BIM, GIS e DDC (`OmniBridge` e `ddc_pipeline.py`)
A suíte conecta agentes a softwares de engenharia ativos na sessão do usuário e pipelines Data-Driven Construction:
- AutoCAD 2027: consulta de camadas, inserção de primitivas geométricas, blocos e alinhamentos por scripts AutoLISP, com conferência visual de viewport por captura de tela antes de confirmar a entrega.
- Autodesk Civil 3D: manipulação de superfícies TIN, alinhamentos horizontais, perfis de terreno e seções transversais.
- Autodesk Revit: leitura de famílias, auditoria de modelos e triagem de interferências entre disciplinas (clash detection).
- QGIS Desktop: processamento vetorial, delimitação de microbacias e checagem de faixas de preservação permanente (APPs).
- Extração IFC e DDC: extração de quantitativos e metadados geométricos de arquivos IFC em lote com `ifc_extractor.py`, além de pipelines Data-Driven Construction (`ddc_pipeline.py` e `references/ddc/`) para QTO, classificação de custos e análise 4D/5D.

Exemplos de execução da suíte civil:
```powershell
# Cálculo de trecho de rede de esgoto com NBR 9649 / Sanepar
python plugins/civil-suite/skills/civil-suite/scripts/infra_calc.py esgoto --vazao 2.0 --dn 150

# Cálculo de viga e flambagem de colunas
python plugins/civil-suite/skills/civil-suite/scripts/estruturas_calc.py viga --tipo continua-2vaos --L 6 --L1 4 --P 12@2 --E 200 --I 20 --x 2

# Curva horizontal e diagrama de Bruckner (DNIT)
python plugins/civil-suite/skills/civil-suite/scripts/rodovias_calc.py curva-simples --raio 1000 --ac 27.508 --vp 70 --pi-s 689.13 --estaca 50

# Orçamento analítico, BDI TCU e auditoria de aditivos
python plugins/civil-suite/skills/civil-suite/scripts/sinapi_calc.py bdi --preset edificios_medio

# Geração de diário de obra (RDO) estruturado
python plugins/civil-suite/skills/civil-suite/scripts/rdo_generator.py --data 2026-11-25 --obra "Residencial Sul" --clima bom

# Inspeção e verificação visual do AutoCAD via OmniBridge
python plugins/civil-suite/skills/civil-suite/scripts/omnibridge_civil.py inspect autocad
python plugins/civil-suite/skills/civil-suite/scripts/omnibridge_civil.py screenshot autocad -o viewport.png
```

---

## 5. Demais suítes especializadas

### Documentos e mídia (`office-suite`)
Manipulação direta de formatos comuns de escritório sem recorrer a pacotes proprietários:
- WordCraft (`.docx`): montagem e leitura de laudos técnicos, contratos e relatórios estruturados.
- GridCraft (`.xlsx`): consulta tabular, extração de intervalos e recálculo de planilhas orçamentárias.
- DeckCraft (`.pptx`): geração e conferência visual de slides de apresentação.
- PDFCraft (`.pdf`): junção de memoriais, conversão, extração via OCR e divisão de pranchas.

```powershell
python cli-generator/scripts/artcraft_bridge.py word info laudo.docx --json
python cli-generator/scripts/artcraft_bridge.py pdf combine memorial.pdf pranchas.pdf -o final.pdf
```

### Otimização e diagnóstico Windows (`windows-optimizer`)
Plugin declarativo mantido em [zNunSei/windows-optimizer](https://github.com/zNunSei/windows-optimizer) e montado como submódulo em `plugins/windows-optimizer/`: auditoria de sistema, debloat seguro, políticas UCPD (`Registry.pol`), perfis de jogo, limpeza de Standby List via NTAPI, limpeza completa de disco (`/limpar`) e rollback por `TransactionId`.

### Suítes de desenvolvimento e vídeo (`dev-suite` e `video-studio`)
- `plugins/dev-suite/`: engenharia Rust (`rust-engineer`), grafo AST (`code-graph`), design system (`design-suite`) e engenharia reversa (`reverse-engineer-anything`).
- `plugins/video-studio/`: animação em código (`video-director`), produção vertical 9:16 (`short-video-studio`) e distribuição (`social-distribution`).

### Roteamento local com cota zero (`llm-router` e `google-antigravity` SDK)
Roteador local executando na porta 3001 compatível com a API da OpenAI, integrado ao `google-antigravity` Python SDK (`LocalOpenAIAgentConfig`) para rodar agentes completos com ferramentas, skills e controle de orçamento sem gastar cota da nuvem:
```powershell
python llm-router/scripts/call_freellmapi.py --model smart --compress stacked --prompt "..."
python llm-router/scripts/sdk_agent.py --prompt "..." --skill civil-suite
python civil-suite/scripts/sdk_civil_pipeline.py <arquivo> --task "extrair quantitativos"
```

### Compressão de contexto (`token-compressor` e `rtk`)
- RTK (Rust Token Killer): intercepta saídas de terminal em comandos como `cargo`, `git`, `npm` e `test`, suprimindo mensagens de progresso repetitivas em menos de 10ms.
- Headroom: utilitário SmartCrusher para reestruturação colunar de arquivos JSON extensos e recuperação por cache CCR (Compress-Cache-Retrieve).

### Memória persistente entre sessões (`memory-engine`)
- Memory Engine: índices L0/L1/L2 sobre `C:\Projetos\bank-memory` e destilação de trajetórias (`ReasoningBank`) via `FreeLLMAPI`.
- ReasoningBank: registro e reutilização de heurísticas consolidadas para soluções de engenharia e problemas de compilação.

### Código minimalista, revisão adversarial e anti-drift (`code-minimalist` e `git-hygiene`)
- Princípio Ponytail: implementação da menor alteração funcional viável, sem intermediários de uso único ou dependências especulativas.
- Auditoria estrutural: rastreamento de acoplamento via grafos AST para prevenir o surgimento de arquivos sobrecarregados.
- Revisão adversarial e barreira anti-drift: `adversarial_review.py` para consenso multi-modelo e checagem de escopo antes de integrar ramificações, junto com `git-hygiene/references/evidence-hygiene.md`.

### Padrão de redação humana natural (`human-writer`)
Diretriz de escrita técnica baseada no catálogo enciclopédico de sinais de modelos de linguagem:
- Frases diretas com verbos copulativos explícitos (*é*, *são*, *foi*, *tem*).
- Proibição de circunlóquios, adjetivação inflada e falsos contrastes.
- Comunicação executiva de alto sinal (`references/executive-communication.md`) e títulos em português em sentence case.
- Validação disponível com o utilitário local: `python human-writer/scripts/check_ai_slop.py <arquivo>`.

---

## 6. Comandos unificados do ecossistema (`ecosystem`)

O utilitário `ecosystem` organiza as rotinas frequentes de desenvolvimento:

| Comando | Descrição |
| :--- | :--- |
| `ecosystem setup` | Inicializa submódulos, registra `skills.json`/`plugins.json` e sincroniza `AGENTS.md` |
| `ecosystem audit` | Executa o scorecard de prontidão do ambiente (0 a 100) |
| `ecosystem commit` | Gera conventional commit semântico via IA local com cota zero |
| `ecosystem review [--staged]` | Executa revisão adversarial multi-modelo antes de merges |
| `ecosystem lint <arquivo>` | Valida o texto com o linter anti-slop do `human-writer` |
| `ecosystem drift --staged` | Valida conformidade de escopo e código enxuto antes de merges |
| `ecosystem ratchet [--repo <p>]` | Verifica métricas de não-regressão contra `.quality-baseline.json` |
| `ecosystem distill -t "..." -s "..."` | Registra heurística técnica resolvida no ReasoningBank |
| `ecosystem index-memory` | Gera ou consulta índices progressivos L0/L1/L2 no `bank-memory` |
| `ecosystem recall <consulta>` | Busca memórias com ranking BM25, recência e uso |
| `ecosystem sync` | Sincroniza e faz backup do banco de memórias declarativas |
| `ecosystem stats` | Exibe estatísticas de aceleração do cache `sccache` |
| `ecosystem server [start\|stop\|status]` | Controla o ciclo de vida do servidor local FreeLLMAPI |
| `ecosystem net [cmd]` | Gerencia exposição privada na tailnet via Tailscale Serve e Taildrop |

---

## 7. Licença e integridade

Distribuído sob licenças MIT e Apache-2.0. Os motores e módulos de terceiros integrados (como EPANET, SWMM, Headroom, Agent Reach e SkillSpector) mantêm os termos de licença originais descritos em seus subdiretórios.
