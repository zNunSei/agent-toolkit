# Engenharia orientada a dados (Data-Driven Construction - DDC)

Guia técnico de integração do paradigma DDC (baseado na metodologia de Artem Boiko, 2ª edição) ao ecossistema da `civil-suite`. Foco na conversão de modelos CAD/BIM e arquivos de campo em bancos de dados relacionais e tabulares para quantificação (QTO), validação de conformidade (IDS), orçamentação e cálculo de carbono incorporado.

Referência completa do livro: [DDC_2ndEdition_Portuguese.pdf](file:///C:/Projetos/agent-toolkit/civil-suite/references/ddc/DDC_2ndEdition_Portuguese.pdf)

---

## 1. Princípio fundamental: desintermediação e dados abertos

Projetos tradicionais de construção sofrem com silos de informação fechados em formatos binários e proprietários (`.dwg`, `.rvt`, `.ifc`, `.dgn`). A metodologia DDC baseia-se em:
1. **Extração sistemática (ETL):** converter entidades gráficas em registros tabulares (`.parquet`, `.sqlite`, `.xlsx`, `.csv`).
2. **Normalização de atributos:** estruturar propriedades geométricas (área líquida, volume, comprimento, espessura) e de classificação (pavimento, disciplina, subsistema).
3. **Análise direta sem interface gráfica:** agentes de código e scripts processam milhares de elementos em segundos, sem necessidade de licenças de software desktop para consultas e auditorias.

---

## 2. Quantificação automatizada (IFC / BIM QTO)

O levantamento de quantitativos (QTO) automatizado lê instâncias de `IfcProduct` vinculadas a seus conjuntos de quantidades (`IfcElementQuantity` ou propriedades paramétricas):

| Entidade IFC | Quantidade primária | Unidade | Atributos de agrupamento |
|---|---|---|---|
| `IfcWall` / `IfcWallStandardCase` | Volume bruto / líquido, Área | m³, m² | Pavimento (`IfcBuildingStorey`), Tipo, Material |
| `IfcSlab` | Área, Espessura, Volume | m², m³ | Pavimento, Função estrutural |
| `IfcColumn` / `IfcBeam` | Comprimento, Volume, Seção | m, m³ | Pavimento, Perfil metálico/concreto |
| `IfcDoor` / `IfcWindow` | Quantidade (unid), Vão (L x H) | un, m² | Pavimento, Tipo de esquadria, Resistência ao fogo |
| `IfcPipeSegment` / `IfcDuctSegment` | Comprimento, Diâmetro nominal | m, mm | Pavimento, Sistema MEP (água, esgoto, pluvial) |

A ferramenta CLI `scripts/ddc_pipeline.py ifc-qto` realiza essa extração diretamente via `ifcopenshell`.

---

## 3. Classificação internacional e integração com SINAPI

Para orçamentação paramétrica, os elementos modelados devem receber códigos padronizados:

- **UniFormat (ASTM E1557):** classificação por sistemas funcionais (ex.: `A1010` - Fundações padrão; `B2010` - Paredes externas). Ideal para estimativas em fases preliminares.
- **MasterFormat (CSI):** classificação por materiais e métodos de trabalho (ex.: `03 30 00` - Concreto moldado in loco; `09 22 00` - Suportes de gesso).
- **OmniClass:** classificação facetada (Tabela 21 para Elementos, Tabela 22 para Produtos de Construção).
- **CWICR (Construction Work Item & Cost Rates):** taxonomia do DDC com 55.719 itens mapeados em 31 idiomas.
- **Mapeamento SINAPI (Brasil):** cada item classificado no IFC deve associar o código de composição analítica da Caixa Econômica Federal (ex.: `89985` - Concreto fck 25 MPa; `87529` - Alvenaria de vedação com bloco cerâmico).

---

## 4. Validação de requisitos de informação (IDS)

O padrão IDS (*Information Delivery Specification*) da buildingSMART define as propriedades mínimas obrigatórias que cada elemento deve possuir antes de ser aceito para orçamento ou fabricação:

1. **Parâmetros estruturais:** `LoadBearing` (booleano), `FireRating` (minutos), `AcousticRating` (dB).
2. **Parâmetros de canteiro:** `IsExternal` (interno vs externo), `Status` (novo, existente, a demolir).
3. **Parâmetros de custo:** código de composição (`CostCode` / `SINAPI`), código de material.

A validação automatizada (`ddc_pipeline.py ids-check`) varre os elementos IFC e aponta desconformidades antes de iniciar a orçamentação.

---

## 5. Cálculo de carbono incorporado (Embodied CO2)

A pegada de carbono incorporado (estágios A1 a A3 do ciclo de vida: extração, transporte e fabricação) é calculada multiplicando o volume ou massa de cada material pelo seu fator de emissão médio:

| Material | Densidade média | Fator de emissão (A1-A3) | Unidade de emissão |
|---|---|---|---|
| Concreto armado C25 | 2.400 kg/m³ | 320 a 380 | kg CO2e / m³ |
| Concreto armado C35 | 2.400 kg/m³ | 410 a 480 | kg CO2e / m³ |
| Aço estrutural / vergalhão CA-50 | 7.850 kg/m³ | 1,80 a 2,20 | kg CO2e / kg |
| Bloco cerâmico de vedação | 1.100 kg/m³ | 180 a 220 | kg CO2e / m³ de alvenaria |
| Bloco de concreto estrutural | 1.400 kg/m³ | 250 a 300 | kg CO2e / m³ de alvenaria |
| Argamassa de assentamento/reboco | 1.800 kg/m³ | 0,22 a 0,28 | kg CO2e / kg |
| Pavimento asfáltico (CBUQ) | 2.400 kg/m³ | 65 a 85 | kg CO2e / tonelada |

O cálculo em lote é executado por `ddc_pipeline.py co2-calc`.

---

## 6. KPIs de canteiro e controle de produção

Para acompanhar a produtividade real comparada ao planejamento (EVM / RDO):
- **Índice de Desempenho de Prazo (SPI):** $\text{SPI} = \frac{\text{Valor Agregado (EV)}}{\text{Valor Planejado (PV)}}$
- **Índice de Desempenho de Custo (CPI):** $\text{CPI} = \frac{\text{Valor Agregado (EV)}}{\text{Custo Real (AC)}}$
- **Produtividade homem-hora (Hh):** $\text{Rendimento} = \frac{\text{Homens-hora consumidos}}{\text{Quantidade produzida (m², m³, m)}}$
