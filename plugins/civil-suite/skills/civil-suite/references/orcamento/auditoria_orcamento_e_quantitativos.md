# Auditoria de orçamento, quantitativos e sensibilidade de produtividade

Checklist sistemático para revisar orçamentos analíticos e levantamentos de quantitativos antes de fechar proposta comercial ou entregar orçamento de licitação.

---

## 1. Revisão de quantitativos (takeoff review)

Antes de multiplicar quantidades por custos unitários, verifique os 6 desvios mais comuns:

1. **Rastreabilidade de fonte:** cada quantidade aponta para uma prancha, revisão ou modelo IFC específico? Quantidades sem origem viram risco direto de aditivo ou prejuízo.
2. **Dupla contagem e omissões de interface:** conferir encontros entre disciplinas (ex.: escavação de vala de drenagem contabilizada tanto em terraplenagem quanto em drenagem; vergas/contravergas ausentes na alvenaria; lastro de brita esquecido sob radier).
3. **Consistência de unidades:** checar conversões críticas (`m²` vs `m³` em pavimento e revestimento, `kg` vs `t` em aço, `m` vs `un` em estacas e tubulações).
4. **Fatores de perda e empolamento:** verificar se perdas de material (aço, cerâmica, argamassa) e empolamento/compactação de solo já estão embutidos na composição SINAPI/TCPO — nunca aplicar duas vezes.
5. **Escopo implícito de prancha:** itens desenhados em corte ou nota geral mas ausentes da planta baixa (impermeabilização de baldrame, dreno de muro de arrimo, proteção mecânica, escoramento de vala > 1,25 m pela NR-18).
6. **Sinalização de confiança:** classificar cada linha do levantamento como `[MEDIDO]`, `[ESTIMADO]` ou `[PENDENTE DE PROJETO]`.

---

## 2. Checagem de sanidade de preços unitários (unit rate sanity check)

Aplique esta varredura nos itens **Classe A da Curva ABC** (os 10–20% de serviços que concentram 70–80% do custo):

- **Benchmark por indicador físico:** validar custo/m² contra CUB/PR, taxa de aço (`kg/m³` de concreto: 80–120 kg/m³ em edificações), consumo de forma (`m²/m³`: 8–12 m²/m³) e custo/m linear de redes de água/esgoto/drenagem.
- **Coerência de desoneração e data-base:** todas as composições usam a mesma tabela (desonerada ou não desonerada) e o mesmo mês de referência?
- **Transporte e DMT:** materiais granulares (brita, areia, BGS, CBUQ) e bota-fora refletem a distância média de transporte (DMT) real da obra até jazida/usina/aterro licenciado?
- **Itens em verba (`vb`):** toda verba relevante precisa ser aberta em memória de cálculo ou justificada; verbas opacas escondem subavaliação.
- **Equipamentos parados e mobilização:** horas improdutivas (CHI) de máquinas pesadas em período chuvoso e frete de prancha foram previstos?

---

## 3. Teste de estresse de produtividade (margin stress test)

Quando a margem da proposta depende de produtividades assumidas (e não medidas em campo), rode a matriz de sensibilidade sobre os 5 serviços mais intensivos em mão de obra ou equipamento:

| Serviço crítico | Produtividade base | Cenário conservador (-20%) | Impacto no custo direto (R$) | Impacto no prazo (dias) |
|---|---|---|---|---|
| Exemplo: escavação de vala em solo misto | 18 m/dia | 14,4 m/dia | +R$ ... | +... dias |

### Regras de decisão
- Se uma queda de `20%` na produtividade de um único serviço consome mais de `50%` do lucro previsto no BDI, o item exige **cotação fechada por empreitada**, ajuste de composição ou cláusula de mitigação na proposta.
- Identificar fatores de campo que derrubam produtividade real frente ao TCPO/SINAPI: interferência com redes existentes (Sanepar/Copel), tráfego aberto, chuva (região Sul), acesso restrito para caminhão betoneira e retrabalho por projeto incompleto.
