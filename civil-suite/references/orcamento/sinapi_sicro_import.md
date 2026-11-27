# Importação SINAPI/SICRO, Composições Analíticas e GED

Regras práticas extraídas da implementação do `civil-core` para softwares de engenharia civil e orçamentação.

---

## 1. Parsing de Planilhas SINAPI e SICRO (`.xlsx`)

1. **Separação de regime tributário (`ISD`/`CSD` vs `ICD`/`CCD`)**:
   - Planilhas unificadas do SINAPI trazem abas *Sem Desoneração* (`ISD`, `CSD`, `ISE`, `CSE`) e *Com Desoneração* (`ICD`, `CCD`) no mesmo arquivo. Nunca importe as duas versões simultaneamente; selecione apenas o regime escolhido pelo usuário no modal de importação.
2. **Filtro de abas auxiliares**:
   - Ignore abas de índice, capa, menu, legenda, informações e busca (`BUSCA`, `CAPA`, `INDICE`, `MENU`, `LEGENDA`, `INFORMA`).
   - Reserve a aba `Analítico` / `Analitico` para uma **segunda passada** após carregar todos os insumos e composições principais.
3. **Cabeçalhos em duas linhas (UF acima ou abaixo do custo)**:
   - Em planilhas SINAPI recentes (ex.: 2026), a coluna da UF (`PR`, `PR (R$)`, `CUSTO PR`) pode estar uma linha **acima** (`idx - 1`) ou **abaixo** (`idx + 1`) da linha de cabeçalho principal (`Código`, `Descrição`, `Unidade`, `Custo (R$)`). Escaneie até as primeiras 40 linhas verificando `idx - 1` e `idx + 1`.
4. **Códigos encapsulados em fórmulas Excel**:
   - Algumas planilhas SINAPI gravam o código do item dentro de fórmulas (ex.: `=HYPERLINK(..., "98459")`). Quando o valor em cache da célula vier vazio ou `"0"`, extraia o último token entre aspas da fórmula (`worksheet_formula`).
5. **Descarte de zeros e upsert idempotente**:
   - Descarte linhas com preço unitário `<= 0` e linhas de resumo (`TOTAL*`).
   - Deduplique e faça upsert pela chave composta `(origem, codigo)` para que reimportações mensais atualizem preços sem duplicar registros.

---

## 2. Vinculação Analítica e Propagação de Preços (Padrão Mais Controle)

- **Duas passadas**:
  1. **1ª passada**: Carregar `INSUMO` e `COMPOSICAO` (sintético).
  2. **2ª passada (`Analítico`)**: Ler `Código Composição`, `Tipo Item` (`INSUMO` ou `COMPOSICAO`), `Código Item` e `Coeficiente` (precisão de 6 casas decimais) e vincular os filhos à composição pai.
- **Cálculo e recálculo automático**:
  - Cada item filho calcula `custo = (coeficiente * preco_unitario).round_dp(2)`.
  - Ao editar o preço de um insumo no catálogo (ou reimportar uma tabela), propague a atualização automaticamente para as composições pai e disponibilize ação explícita de atualização de preços no orçamento do empreendimento.

---

## 3. Orçamento por Empreendimento e GED de Pranchas

- **Estrutura EAP**: Organize cada empreendimento com seu próprio orçamento em `Fase -> Subfase -> Item EAP`, suporte a modelos reutilizáveis (`ModelosOrcamento`) e **trava de orçamento** (cadeado para impedir edições acidentais após aprovação, com desbloqueio controlado).
- **GED com versionamento no Drive**: Ao enviar nova revisão de uma prancha (`R01`, `R02`), mova automaticamente as revisões anteriores para uma subpasta de obsoletos, mantendo apenas a revisão vigente na pasta ativa.
