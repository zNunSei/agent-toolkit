# Relatório diário de obra (RDO)

Procedimento técnico para elaboração, conferência e consolidação do Relatório diário de obra (RDO), instrumento comprobatório da evolução dos serviços em canteiro, ocorrências climáticas e controle de equipes.

## 1. Variáveis de entrada obrigatórias

Antes de gerar o relatório, colete os dados factuais do dia. Não invente números ou condições ausentes:
- `data_relatorio`: data da medição diária (DD/MM/AAAA).
- `condicoes_climaticas`: estado do tempo por período (manhã e tarde: sol, nublado, chuva leve, chuva forte, impraticável).
- `efetivo_canteiro`: número de colaboradores próprios e terceirizados por função (mestre, encarregado, pedreiro, servente, carpinteiro, armador, eletricista, encanador).
- `equipamentos_principais`: equipamentos no canteiro, discriminando status operacional (ativo, ocioso, em manutenção).
- `servicos_executados`: frentes de serviço ativas com localização física exata (bloco, pavimento, estaqueamento, trecho de rede).
- `entregas_materiais`: notas fiscais e materiais descarregados no canteiro.
- `ocorrencias_interferencias`: paralisações, atrasos de projetos, falta de energia, acidentes ou visitas de fiscalização.

## 2. Estrutura do documento técnico

O documento gerado segue o padrão de registro com valor pericial:

```markdown
# Relatório diário de obra — RDO nº [Número]
**Obra:** [Nome da Obra / Contrato]
**Data:** [DD/MM/AAAA] — [Dia da Semana]
**Horário de trabalho:** [Início] às [Término]
**Responsável técnico:** [Nome do Engenheiro / RT] — CREA/CAU: [Número]

---

### 1. Condições climáticas e praticabilidade
| Período | Condição | Impacto no canteiro |
| :--- | :--- | :--- |
| Manhã | [Sol / Nublado / Chuva] | [Praticável / Parcial / Impraticável] |
| Tarde | [Sol / Nublado / Chuva] | [Praticável / Parcial / Impraticável] |

*Observação climática:* [Impacto direto em serviços a céu aberto, como terraplenagem ou concretagem].

---

### 2. Mão de obra presente
| Função | Próprios | Terceirizados | Subempreiteiro / Empresa | Total |
| :--- | :--- | :--- | :--- | :--- |
| Engenheiro / Mestre | [Qtd] | [Qtd] | [Empresa] | [Soma] |
| Oficiais (Pedreiro/Armador/Carpinteiro) | [Qtd] | [Qtd] | [Empresa] | [Soma] |
| Ajudantes e serventes | [Qtd] | [Qtd] | [Empresa] | [Soma] |
| Instalações (Elétrica / Hidráulica) | [Qtd] | [Qtd] | [Empresa] | [Soma] |
| **Total de colaboradores** | **[Soma]** | **[Soma]** | — | **[Total geral]** |

---

### 3. Equipamentos mecânicos
| Equipamento | Quantidade | Horas ativas | Horas paradas | Motivo da ociosidade |
| :--- | :--- | :--- | :--- | :--- |
| Escavadeira hidráulica | [Qtd] | [h] | [h] | [Operação / Manutenção / Chuva] |
| Betoneira / Caminhão betoneira | [Qtd] | [h] | [h] | [Operação / Aguardando fôrma] |
| Caminhão basculante | [Qtd] | [h] | [h] | [Bota-fora / Carregamento] |

---

### 4. Atividades executadas no dia
1. **[Disciplina / Macroetapa] — [Localização física]:**
   - Descrição objetiva da atividade realizada.
   - Avanço quantitativo estimado (m², m³, m linear ou unidades).
   - Equipe alocada e método executivo adotado.

2. **[Disciplina / Macroetapa] — [Localização física]:**
   - Descrição objetiva da atividade realizada.

---

### 5. Entregas e controle tecnológico
- **Recebimento de materiais:** [Material, fornecedor, quantidade e número da NF].
- **Ensaios tecnológicos:** [Ruptura de corpos de prova aos 7/28 dias com fck obtido; ensaio de abatimento/slump test; ensaios de compactação de solo].

---

### 6. Ocorrências, restrições e vistorias
- [Registro de interferências com projetos, indefinições técnicas ou solicitações à fiscalização].
- [Horários exatos de interrupção por intempérie ou falta de insumo].
- [Registros de segurança do trabalho ou diálogos de segurança realizados].

---

### 7. Assinaturas
________________________________________          ________________________________________
Engenheiro residente / Contratada                  Fiscalização / Contratante
CREA:                                              CREA:
```

## 3. Critérios de validação técnica
- Diferencie horas ativas de horas paradas para cada equipamento (base para pleitos de paralisação por intempérie).
- Registre o impacto da chuva diretamente nas frentes de terraplenagem, fundações e alvenarias expostas.
- Exclua termos vagos como "serviços diversos adiantados"; indique o trecho exato e o elemento trabalhado.
