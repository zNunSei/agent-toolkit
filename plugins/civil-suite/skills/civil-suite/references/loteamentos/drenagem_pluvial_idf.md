# Loteamentos — Drenagem pluvial, equações IDF e bacias de detenção

Critérios de microdrenagem e macrodrenagem pluvial urbana para loteamentos no município de Pato Branco e região Sudoeste do Paraná, segundo as diretrizes municipais e DER-PR.

---

## 1. Hidrologia urbana e equação de chuvas intensas (IDF)

Para o dimensionamento de galerias, bocas de lobo e bacias de detenção, adota-se a formulação IDF calibrada para a região de Pato Branco:

$$i = \frac{K \cdot T^a}{(t_c + b)^c}$$

Onde:
- $i$: intensidade da precipitação ($\text{mm/h}$).
- $T$: tempo de recorrência / período de retorno ($\text{anos}$).
  - Microdrenagem de loteamento (sarjetas, bocas de lobo, galerias secundárias): $T = 5 \text{ a } 10 \text{ anos}$.
  - Macrodrenagem (galerias tronco, canais, travessias e bacias de amortecimento): $T = 25 \text{ a } 50 \text{ anos}$.
- $t_c$: tempo de concentração da bacia hidrográfica ($\text{minutos}$), com valor mínimo adotado de $t_c \ge 10 \text{ min}$ para microbacias urbanas de loteamento.
- Parâmetros típicos da região Sudoeste/Pato Branco (estudos IAPAR/Simepar):
  - $K \approx 1450{,}0$; $a \approx 0{,}185$; $b \approx 13{,}5$; $c \approx 0{,}840$.

---

## 2. Método Racional para microdrenagem ($A < 50\text{ ha}$)

$$Q = 0{,}278 \cdot C \cdot I \cdot A \quad [\text{m}^3/\text{s}]$$

Onde:
- $C$: coeficiente de deflúvio superficial (*runoff* ponderado).
  - Áreas pavimentadas (asfalto/concreto): $C = 0{,}85 \text{ a } 0{,}95$.
  - Telhados de edificações: $C = 0{,}90 \text{ a } 0{,}95$.
  - Lotes residenciais com ocupação média: $C = 0{,}55 \text{ a } 0{,}70$.
  - Parques, áreas verdes e praças permeáveis: $C = 0{,}15 \text{ a } 0{,}30$.
- $I$: intensidade pluviométrica ($\text{mm/h}$) calculada pela IDF para a duração $t_c$.
- $A$: área de contribuição da bacia ($\text{km}^2$) ou em hectares multiplicada pelo fator correspondente.

---

## 3. Dimensionamento de galerias de águas pluviais

- **Diâmetro mínimo de rede pública sob vias:** **DN 400 mm** em tubos de concreto armado (PA-1 ou PA-2 conforme altura de aterro).
- **Fórmula de Manning para conduto livre:**
  $$Q = \frac{1}{n} \cdot A_m \cdot R_h^{2/3} \cdot I_o^{1/2}$$
  - Rugosidade de Manning para tubos de concreto: $n = 0{,}013 \text{ a } 0{,}015$.
- **Limites de velocidade na galeria:**
  - Velocidade mínima de autolimpeza: $v \ge 0{,}75 \text{ m/s}$ (para evitar acúmulo de areia e silte).
  - Velocidade máxima admissível: $v \le 4{,}50 \text{ a } 5{,}00 \text{ m/s}$ (evita desgaste do concreto por atrito de partículas sólidas).
- **Lâmina d'água máxima de dimensionamento:** $y/D \le 0{,}85$ na vazão de pico para a chuva de projeto de 10 anos.
- **Bocas de lobo e espaçamento:**
  - Locação obrigatória a montante de cruzamentos viários e antes de rebaixamentos de calçada para pedestres.
  - Distância máxima em sarjeta contínua: $30{,}00 \text{ m}$ a $45{,}00 \text{ m}$, dependendo da declividade do greide viário.

---

## 4. Bacias de detenção e amortecimento de cheias

Em atendimento às diretrizes ambientais e de drenagem de Pato Branco, empreendimentos que alteram a permeabilidade devem neutralizar o aumento de pico hidrológico:

$$Q_{\text{saída pós-ocupação}} \le Q_{\text{pico pré-ocupação}}$$

- **Volume de armazenamento:** dimensionado pelo método das vazões acumuladas (hidrograma triangular ou método dos volumes) para chuva crítica com $T = 25 \text{ anos}$.
- **Estrutura de saída:** vertedor escalonado ou orifício afogado de descarga calibrado para liberar a vazão máxima permitida para o corpo receptor.
