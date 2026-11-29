# Loteamentos — Rede de distribuição de água potável (Sanepar e NBR 12218)

Diretrizes para modelagem hidráulica, dimensionamento de condutos forçados e aprovação de redes públicas de abastecimento de água junto à Sanepar e NBR 12218.

---

## 1. Parâmetros de vazão e consumo

- **Consumo médio per capita ($q$):** $150 \text{ a } 200 \text{ L/hab.dia}$.
- **Fatores de pico:**
  - Coeficiente do dia de maior consumo ($K_1$): $1{,}20$.
  - Coeficiente da hora de maior consumo ($K_2$): $1{,}50$.
- **Vazão de distribuição ($Q_d$):**
  $$Q_d = K_1 \times K_2 \times \frac{\text{Pop} \times q}{86400} \quad [\text{L/s}]$$
- **Vazão distribuída em marcha ($q_m$):** vazão por metro linear de rede ao longo dos trechos com lotes lindeiros.

---

## 2. Limites de pressão e velocidades normativas

- **Pressão estática máxima (sem consumo):** $P_{\text{est}} \le 50 \text{ mca}$ (evita rompimento de ramais e sobrepressão em cavaletes). Em terrenos acidentados, instalar Válvulas Redutoras de Pressão (VRP).
- **Pressão dinâmica mínima (na hora de maior consumo):** $P_{\text{din}} \ge 10 \text{ mca}$ em qualquer nó de lote abastecido.
- **Velocidade de escoamento nos condutos:**
  - Velocidade mínima recomendada: $0{,}60 \text{ m/s}$ (para evitar deposição e estagnação).
  - Velocidade máxima admissível: $2{,}00 \text{ m/s}$ (limita perda de carga contínua e mitiga choque por golpe de aríete).

---

## 3. Materiais e singularidades (Sanepar)

- **Diâmetro nominal mínimo:**
  - Redes secundárias / pontas de rede: **DN 50 mm** ou **DN 75 mm** em PVC Defofo, PVC PBA classe 12/15 ou PEAD PE-80/PE-100.
  - Redes principais / anéis de distribuição: **DN 100 mm** ou superior.
- **Cálculo de perda de carga contínua (Fórmula de Hazen-Williams):**
  $$J = 10{,}65 \times \frac{Q^{1{,}852}}{C^{1{,}852} \times D^{4{,}87}}$$
  - Coeficiente de rugosidade ($C$): $C = 140$ para PVC e PEAD novos; adotar $C = 130$ para condição operacional contínua.
- **Dispositivos obrigatórios na rede:**
  - **Ventosas de tríplice efeito:** nos pontos altos do perfil para purga automática de ar acumulado.
  - **Descargas de rede:** nos pontos baixos e fins de linha com registro de gaveta ou esfera para limpeza periódica e lavagem de tubulações.
  - **Válvulas de manobra / Registros de paragem:** dispostos para isolar pequenos setores de no máximo 200 a 300 lotes durante manutenções.
  - **Blocos de ancoragem em concreto:** em todas as curvas, tês, reduções e caps para absorção dos empuxos hidrostáticos gerados pela pressão interna.
