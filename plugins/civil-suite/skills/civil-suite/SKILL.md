---
name: civil-suite
description: >-
  Unified Civil Engineering & Infrastructure Hub. Covers land subdivision (loteamentos), earthwork (terraplenagem),
  sanitary sewer & water networks (Sanepar/NBR 9649/12218), stormwater drainage (IDF Pato Branco/SWMM), urban paving (CBUQ/Paver),
  traffic signage (CONTRAN), municipal rules (Pato Branco LC 100/2023 & 111/2024 LUPA), state regulations (Paraná IAT/CBMPR),
  ABNT standards (6118/6122/15575/9050/12721), estimating (SINAPI/TCPO/BDI TCU), CPM scheduling, RDO/RFI field management,
  and live desktop CAD/BIM (AutoCAD/Civil 3D/Revit/QGIS) via OmniBridge.
allowed-tools:
  - run_command
  - read_file
  - write_file
  - edit_file
---

# Civil Engineering & Infrastructure Suite (`civil-suite`)

Assistente técnico unificado de engenharia civil, infraestrutura de loteamentos, terraplenagem, redes de água e esgoto (Sanepar), drenagem pluvial, pavimentação, sinalização viária, legislação de Pato Branco (PR), normas do Paraná e normas ABNT.

---

## 1. Conexão ao vivo com softwares de engenharia (OmniBridge)

```powershell
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py status
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py inspect <autocad|civil3d|revit|qgis>
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py screenshot <app> -o viewport.png
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\autocad_console.py -i input.dwg --audit --purge --dxfout output.dxf
```

---

## 2. Roteador de módulos técnicos sob demanda

Carregue os arquivos de referência apenas quando a tarefa correspondente for acionada:

### A. Loteamentos e infraestrutura urbana (Projetos complementares)
- **Terraplenagem e greides viários:** `references/loteamentos/terraplenagem_vias.md`
- **Rede coletora de esgoto (Sanepar / NBR 9649):** `references/loteamentos/rede_esgoto_sanepar.md`
- **Rede de água potável (Sanepar / NBR 12218):** `references/loteamentos/rede_agua_sanepar.md`
- **Drenagem pluvial, IDF e bacias de detenção:** `references/loteamentos/drenagem_pluvial_idf.md`
- **Pavimentação urbana (CBUQ / Paver 8cm fck 35MPa):** `references/loteamentos/pavimentacao_urbana.md`
- **Pavimentação rodoviária e métodos estruturais (DNER, MeDiNa, PCA/ABCP, Rothfuchs):** `references/pavimentacao/pavimentacao_rodoviaria_e_urbana.md`
- **Sinalização viária (CONTRAN) e acessibilidade:** `references/loteamentos/sinalizacao_viaria.md`
- **Script executável:**
  ```powershell
  # Esgoto: declividade mínima por tensão trativa tau >= 1.0 Pa
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\infra_calc.py esgoto --vazao 2.0 [--dn 150]
  # Drenagem: intensidade IDF Pato Branco e vazão de pico Racional
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\infra_calc.py drenagem --area 3.5 --runoff 0.65 --tr 10 --tc 12
  # Água: perda de carga Hazen-Williams e velocidade
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\infra_calc.py agua --vazao 5.0 --dn 75
  # Pavimentação: cálculo de tráfego N e espessura total equivalente H20 (DNER)
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\infra_calc.py pavimento --v0 800 --taxa 0.03 --anos 10 --fv 2.5 --cbr 6.0
  ```

### B. Legislação municipal de Pato Branco (PR)
- **Plano Diretor (LC 100/2023) e LUPA (LC 111/2024):** `references/pato_branco/plano_diretor_lupa.md`
- **Código de Obras e Lei das Calçadas:** `references/pato_branco/codigo_obras_calcadas.md`
- **Script executável:**
  ```powershell
  # Validação de TO, CA Básico/Máximo, Outorga Onerosa (OODC) e Permeabilidade
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\pato_branco_calc.py --zona ZUM --terreno 450 --projecao 280 --construida 750 --permeavel 80
  ```

### C. Normas estaduais do Paraná
- **IAT (Licenciamento LP/LI/LO, outorga pluvial e APPs):** `references/normas_estaduais_pr/iat_ambiental_outorga.md`
- **Corpo de Bombeiros PR (CSCIP e NPTs 001 a 023):** `references/normas_estaduais_pr/cbmpr_npt_incendio.md`

### D. Normas técnicas ABNT
- **Estruturas e fundações (NBR 6118, 6122, 6120, 6123):** `references/normas_abnt/nbr_estruturas_fundacoes.md`
- **Desempenho e instalações (NBR 15575, 9050, 5626, 8160, 5410):** `references/normas_abnt/nbr_desempenho_instalacoes.md`
- **Avaliações e CUB Paraná (NBR 12721 e 14653):** `references/normas_abnt/nbr_cub_12721.md`

### E. Orçamento, custos, campo e contratos
- **Orçamento SINAPI / TCPO e BDI TCU:** `references/orcamento/` e `scripts/sinapi_calc.py`
- **Importação SINAPI/SICRO, composições analíticas e GED:** `references/orcamento/sinapi_sicro_import.md`
- **Auditoria de orçamento, quantitativos e estresse de produtividade:** `references/orcamento/auditoria_orcamento_e_quantitativos.md`
- **Planejamento e controle (CPM/EVM/Curva S/Lookahead):** `references/planejamento/`
- **Opções de sequenciamento e narrativa executiva de cronograma:** `references/planejamento/sequenciamento_e_narrativa.md`
- **Canteiro e campo (RDO, RFI, Segurança NR-18):** `references/campo/` e `scripts/rdo_generator.py`
- **Projetos, memoriais e BIM (IfcOpenShell / Clashes MEP):** `references/projetos_bim/` e `scripts/ifc_extractor.py`
- **Auditoria determinística de DXF, diff de revisões, zonas e CRS:** `references/projetos_bim/dxf_auditoria_e_diff.md` e `scripts/dxf_inspector.py`
- **CAD paramétrico 3D (`build123d`), FEA linear (CalculiX) e pranchas ISO:** `references/projetos_bim/cad_parametrico_e_fea.md`
- **Contratos, construtibilidade, risco contratual e aditivos (Lei 14.133 / Go-No-Go):** `references/contratos/` (`risco_contratual_e_aditivos.md`, `matriz_go_no_go.md`, `notificacao_pleito.md`)

### F. Urbanismo quantitativo, masterplan e ruas completas
- **Masterplan, desenho de quadras, densidade, CA/FAR e áreas verdes:** `references/urbanismo/masterplan_e_quadras.md`
- **Ruas completas (NACTO), espaço público (Gehl) e análise de sítio (12 camadas):** `references/urbanismo/ruas_espaco_publico_nacto.md`
- **Scripts executáveis:**
  ```powershell
  # Densidade urbana, CA efetivo, otimização de quadra, área verde (OMS) e Walk Score
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py densidade --area 20000 --ca 2.5 --unidade 85
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py quadra --comprimento 100 --largura 60 --testada 12 --via 14
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py caminhabilidade --mercado 350 --parque 250 --escola 600 --intersecoes 140
  # Auditoria DXF (saúde, diff de revisões, detecção de zonas/áreas e CRS fail-closed)
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py health projeto.dxf
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py diff rev00.dxf rev01.dxf
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py zones loteamento.dxf --min-area 100
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\dxf_inspector.py crs topografia.dxf --crs EPSG:31982
  ```

### G. Engenharia orientada a dados (Data-Driven Construction - DDC)
- **Metodologia DDC, QTO, IDS e carbono:** `references/ddc/ddc_data_driven_construction.md`
- **Livro de referência (2ª edição em português):** `references/ddc/DDC_2ndEdition_Portuguese.pdf`
- **Script executável:**
  ```powershell
  # Quantitativos (QTO) de modelo IFC para planilha e JSON
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\ddc_pipeline.py ifc-qto modelo.ifc -o quantitativo.xlsx
  # Extração de blocos e extensões lineares de CAD/DXF
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\ddc_pipeline.py dwg-qto desenho.dxf -o quantitativo.json
  # Auditoria de integridade e requisitos de informação (IDS check)
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\ddc_pipeline.py ids-check modelo.ifc
  # Pegada de carbono incorporado (LCA A1-A3) por volume de materiais
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\ddc_pipeline.py co2-calc --concreto 350 --alvenaria 120 --asfalto 50
  # Índices de prazo e custo de canteiro (EVM: SPI, CPI, SV, CV)
  python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\ddc_pipeline.py kpi-calc --pv 500000 --ev 480000 --ac 495000
  ```

---

## 3. Padrão redacional
Todas as minutas, memoriais e especificações seguem o padrão `human-writer`: dados métricos objetivos, verbo copulativo direto, eliminação de clichês e títulos em sentence case.

## 4. Integração automática (Handoffs)
- **Análise extensa**: delegar leitura de editais, contratos e normas longas para `llm-router` (`--compress stacked`).
- **Redação e revisão**: passar memoriais, RDOs e laudos por `human-writer` (`check_ai_slop.py`).
- **Documentos e entregáveis**: gerar `.docx`, `.xlsx`, `.pptx` ou `.pdf` finais com `office-suite` e enviar automaticamente para o Google Drive (`gdrive`, pasta `civil-core`).
- **Código e scripts**: alterações em calculadoras ou pipelines passam por `code-minimalist` e `git-hygiene`.
