# Compatibilização de projetos — Triagem de interferências MEP (Clash detection)

Critérios de classificação, severidade e fluxo de resolução para interferências geométricas entre disciplinas de instalações prediais (hidráulica, elétrica, incêndio, climatização) e as disciplinas de arquitetura e estruturas em ambientes BIM.

---

## 1. Matriz de severidade de interferências

Nem todo choque geométrico identificado em softwares de detecção (ex: Revit, Navisworks ou Solibri) possui a mesma relevância técnica. Classifique as interferências em três níveis:

| Nível de severidade | Descrição do conflito | Ação técnica requerida | Tolerância padrão |
| :--- | :--- | :--- | :--- |
| **Crítico (Hard Clash)** | Tubulações de esgoto/pluvial por gravidade ou dutos de ar perfurando elementos estruturais rígidos (vigas protendidas, pilares, capitéis de laje lisa). | Alteração imediata de traçado no projeto de instalações ou inclusão de furação orientada por cálculo com armadura de reforço pelo calculista estrutural. | 0 mm |
| **Moderado (Clearance Clash)** | Falta de espaço livre mínimo para manutenção de válvulas, caixas de passagem sobrepostas em forros rebaixados ou proximidade indevida entre rede elétrica e rede de água fria. | Ajuste fino de cotas de nível e remanejamento de suportes em duto ou forro técnico. | 50 mm a 100 mm |
| **Leve / Falso Positivo** | Tubulações flexíveis atravessando paredes de drywall sem corte booleano na alvenaria, conduítes embutidos em lajes com espessura compatível. | Desconsiderar no relatório executivo; marcar como "Aprovado em projeto". | Conforme norma |

---

## 2. Regras de precedência geométrica

Quando houver conflito entre duas disciplinas, a hierarquia de prevalência para definir quem cede passagem segue a ordem de rigidez física e gravidade de escoamento:

1. **Elementos estruturais:** Pilares e vigas prevalecem sobre qualquer instalação (salvo furações pré-dimensionadas na etapa de cálculo estrutural).
2. **Redes hidráulicas com escoamento por gravidade:** Tubulações de esgoto primário e águas pluviais dependem de declividade fixa ($1\%$ a $2\%$) e têm precedência sobre tubulações sob pressão.
3. **Dutos de climatização e ventilação mecânica:** Devido a grandes dimensões físicas e perdas de carga sensíveis, têm precedência sobre tubulações de pequeno diâmetro.
4. **Redes pressurizadas:** Água fria, água quente e rede de sprinklers possuem flexibilidade de curvas e desvios pontuais.
5. **Eletrocalhas e conduítes elétricos:** Têm maior capacidade de contorno de obstáculos.
