# Planejamento operacional — Lookahead e análise de restrições

Metodologia de planejamento de médio prazo (janela deslizante de 3 a 6 semanas) baseada no sistema *Last Planner* para garantir que as atividades cheguem ao canteiro livres de impedimentos de projetos, materiais, mão de obra, equipamentos e segurança.

---

## 1. Categorias de restrições em obras civis

Toda atividade programada para as próximas semanas deve passar pela triagem das 7 categorias de restrições:
1. **Projeto e especificações:** Desenhos executivos liberados, RFI respondidas, detalhes construtivos em mãos.
2. **Materiais e suprimentos:** Material cotado, comprado, fabricado e entregue no canteiro de obras.
3. **Mão de obra e subempreiteiros:** Equipe contratada, qualificada, com exames médicos (ASO) e treinamentos de NR em dia.
4. **Equipamentos e ferramentas:** Maquinário mobilizado, revisado, com checklist operacional aprovado.
5. **Pré-requisitos executivos (frente liberada):** Etapa anterior concluída e aceita (ex: desforma realizada, cura atingida, impermeabilização testada com lâmina d'água).
6. **Espaço e logística:** Acesso desimpedido, canteiro organizado, ponto de içamento livre, energia e água disponíveis.
7. **Segurança e meio ambiente:** APR elaborada, permissão de trabalho em altura/espaço confinado aprovada, EPIs específicos distribuídos.

---

## 2. Matriz de controle de restrições (Lookahead)

```markdown
# Quadro de restrições — Lookahead (Semanas S+[1] a S+[4])
**Obra:** [Nome da Obra]  
**Data da análise:** [DD/MM/AAAA]  
**Coordenador de planejamento:** [Nome]  

---

| ID | Atividade programada | Semana de início | Categoria da restrição | Descrição da restrição | Ação necessária para desimpedir | Responsável | Data limite | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | Alvenaria de vedação 3º Pav. | S+2 | Projeto | Falta detalhe do vão da esquadria E-04 | Cobrar retorno da RFI-018 do arquiteto | Eng. Residente | 18/10 | Pendente |
| 02 | Alvenaria de vedação 3º Pav. | S+2 | Suprimentos | Blocos cerâmicos 14x19x29 ainda não entregues | Confirmar agendamento de entrega da 1ª carreta | Suprimentos | 16/10 | Em trânsito |
| 03 | Impermeabilização da cobertura | S+3 | Frente | Regularização com argamassa não atingiu 7 dias | Aguardar tempo de secagem da regularização | Encarregado | 22/10 | Aguardando |
| 04 | Concretagem da laje L201 | S+1 | Segurança | Linha de vida perimetral sem ponto de fixação | Instalar esperas de ancoragem certificadas | Técnico SST | 14/10 | Concluído |

---

### Indicador PPC (Percentual do Plano Concluído)
$$\text{PPC} = \frac{\text{Número de atividades concluídas}}{\text{Número de atividades programadas}} \times 100$$
- Registre o motivo de falha para toda atividade com avanço inferior a 100% da meta semanal (causa raiz: falta de projeto, clima, falta de insumo, absenteísmo).
```
