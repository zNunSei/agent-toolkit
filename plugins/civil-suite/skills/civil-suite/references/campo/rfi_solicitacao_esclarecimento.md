# Solicitação de esclarecimento técnico (RFI)

Procedimento para emissão de RFI (*Request for Information*), formalizando dúvidas técnicas de canteiro perante projetistas, clientes ou gerenciadoras de obras.

## 1. Variáveis de entrada obrigatórias
- `rfi_numero`: código sequencial e identificador da obra.
- `disciplina_alvo`: arquitetura, estruturas de concreto, estruturas metálicas, hidrossanitário, elétrico, climatização ou terraplenagem.
- `documentos_referencia`: números de pranchas, revisões, memoriais descritivos ou notas de cálculo conflitantes.
- `localizacao_exata`: eixo, pavimento, ambiente ou estaqueamento do problema.
- `descricao_conflito`: explicação direta do erro geométrico, falta de cota, interferência física ou especificação omissa.
- `solucao_proposta`: proposta técnica formulada pela equipe de campo.
- `impacto_prazo_custo`: estimativa de dias de atraso no caminho crítico e custos adicionais caso a resposta atrase.
- `data_limite_resposta`: data máxima para retorno sem paralisação da equipe em canteiro.

## 2. Estrutura da RFI técnica

```markdown
# Pedido de esclarecimento técnico — RFI nº [000]
**Obra:** [Nome da Obra]  
**Data de emissão:** [DD/MM/AAAA]  
**Data limite de resposta:** [DD/MM/AAAA]  
**Emissor:** [Nome e cargo] — [Empresa executora]  
**Destinatário:** [Projetista responsável / Gerenciadora / Fiscalização]  
**Disciplina:** [Estruturas / Instalações / Arquitetura]  
**Pranchas afetadas:** [Ex: PR-EST-012 Rev. 03; PR-HID-005 Rev. 01]  
**Localização:** [Ex: Pavimento Tipo, Eixos 4-B, poço dos elevadores]  

---

### 1. Descrição da dúvida ou divergência
[Descrição objetiva do conflito encontrado em campo ou durante a conferência de projetos. Exemplo: A viga V104 possui largura de 20 cm conforme prancha PR-EST-012, enquanto a prancha de fôrmas PR-EST-005 indica 15 cm. A prancha hidráulica PR-HID-005 prevê a passagem de prumada de esgoto de DN 100 mm exatamente no eixo de apoio da viga.]

---

### 2. Solução técnica sugerida pelo canteiro
[Proposta prática da execução. Exemplo: Manter a largura de 20 cm da viga V104 e desviar a prumada de esgoto em 15 cm para o interior do duto técnico de alvenaria, evitando furo em viga armada.]

---

### 3. Impacto no cronograma e custo
- **Impacto no caminho crítico:** A concretagem do setor está programada para [Data]. A ausência de resposta até [Data limite] paralisará a armação da laje L102 e a equipe de armadores (6 profissionais).
- **Impacto de custo estimado:** [Nulo caso solucionado até a data limite / Adicional de retrabalho se a decisão for tardia].

---

### 4. Parecer e deliberação do projetista / fiscalização
*(Campo reservado para preenchimento pelo destinatário)*

- [ ] Aprovada a solução proposta pela contratada
- [ ] Aprovada com as seguintes alterações técnicas: _______________________________
- [ ] Rejeitada. Adotar o seguinte procedimento: ___________________________________

**Nome do responsável:** ____________________________________  
**CREA/CAU:** _______________________  **Data:** [DD/MM/AAAA]  
**Assinatura:** _____________________________________________
```

## 3. Diretrizes de preenchimento
- Inclua sempre uma proposta técnica inicial; isso acelera a aprovação pelo projetista.
- Aponte a prancha com número e índice de revisão exato.
- Declare a data limite calculada a partir do cronograma de suprimentos ou da concretagem.
