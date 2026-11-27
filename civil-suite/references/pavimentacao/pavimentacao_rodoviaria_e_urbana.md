# Pavimentação Rodoviária e Urbana — Métodos Estruturais e Normas

Diretrizes técnicas consolidadas a partir do acervo acadêmico e normativo do DNIT, DER-PR e ABCP para projeto, dosagem e dimensionamento de pavimentos asfálticos e de concreto.

---

## 1. Tráfego Rodoviário e Eixo Padrão (Método DNER / AASHTO)

### Parâmetros de cálculo do Número N:
O tráfego de projeto é expresso pelo número equivalente de operações do eixo simples de rodas duplas de $8{,}2 \text{ tf}$ ($80 \text{ kN}$):
$$N = 365 \cdot P \cdot V_m \cdot FV \cdot F_p \cdot F_s$$

* **$P$**: período de projeto em anos (geralmente 10 a 20 anos).
* **$V_m$**: volume médio diário de veículos comerciais no período de projeto:
  * Projeção linear: $V_m = V_0 \cdot \left(1 + \frac{t \cdot P}{2}\right)$
  * Projeção geométrica: $V_m = V_0 \cdot \frac{(1 + t)^P - 1}{P \cdot \ln(1 + t)}$
* **$FV$**: Fator de Veículo, calculado pela soma ponderada dos Fatores de Eixo ($FE$) e Fatores de Carga ($FC$):
  * Eixo simples de rodagem simples ($ESRS$): $(P / 6{,}0)^4$
  * Eixo simples de rodagem dupla ($ESRD$): $(P / 8{,}2)^4$
  * Eixo tandem duplo ($ETD$): $(P / 14{,}0)^4$
  * Eixo tandem triplo ($ETT$): $(P / 21{,}0)^4$
* **$F_p$**: fator de distribuição por pista (pista simples com sentido duplo: $0{,}50$; pista dupla 2 faixas por sentido: $0{,}80$ a $0{,}90$ na faixa da direita).
* **$F_s$**: fator climático regional (adotado $1{,}0$ no Paraná e regiões úmidas do Sul).

---

## 2. Dimensionamento Empírico de Pavimentos Flexíveis (Método DNER)

### Equação de espessura total equivalente ($H_{20}$):
A espessura total necessária sobre o subleito de CBR característico ($CBR_{sub}$) é dada por:
$$H_{20} = 77 \cdot N^{0{,}0482} \cdot (CBR_{sub})^{-0{,}598}$$

### Coeficientes de equivalência estrutural ($K$):
* Concreto Betuminoso Usinado a Quente (CBUQ): $K_R = 2{,}00$
* Base de Brita Graduada Simples (BGS) ou Macadame: $K_B = 1{,}00$
* Sub-base granular ou solo arenoso ($CBR \ge 20\%$): $K_{sub} = 0{,}77$
* Reforço do subleito ($CBR > CBR_{sub}$): $K_{ref} = 0{,}71$

### Inequações estruturais do método:
1. $R \cdot K_R \ge h_{min}$ (espessura mínima de CBUQ por faixa de tráfego $N$):
   * $N \le 10^6$: tratamento superficial ou CBUQ $5{,}0\text{ cm}$
   * $10^6 < N \le 5 \times 10^6$: CBUQ $5{,}0\text{ cm}$ a $7{,}5\text{ cm}$
   * $5 \times 10^6 < N \le 5 \times 10^7$: CBUQ $7{,}5\text{ cm}$ a $10{,}0\text{ cm}$
   * $N > 5 \times 10^7$: CBUQ $\ge 12{,}5\text{ cm}$
2. $R \cdot K_R + B \cdot K_B \ge H_n$ (proteção da sub-base com $CBR_n$)
3. $R \cdot K_R + B \cdot K_B + h_{sub} \cdot K_{sub} \ge H_{ref}$ (proteção do reforço)
4. $R \cdot K_R + B \cdot K_B + h_{sub} \cdot K_{sub} + h_{ref} \cdot K_{ref} \ge H_{20}$ (proteção do subleito)

---

## 3. Método Mecanístico-Empírico Nacional (MeDiNa / DNIT)

Substitui progressivamente o método empírico do DNER. Baseia-se na teoria da elasticidade em multicamadas lineares:
* **Parâmetros de entrada dos materiais**:
  * Módulo de Resiliência ($MR$) obtido em ensaio triaxial dinâmico cíclico (solos, britas e misturas asfálticas).
  * Coeficiente de Poisson ($\nu$): $0{,}30$ a $0{,}35$ para CBUQ; $0{,}35$ para britas; $0{,}40$ a $0{,}45$ para subleito argiloso.
  * Curvas de dano por fadiga em laboratório ($\epsilon_t$ na tração na fibra inferior do CBUQ).
  * Ensaios de deformação permanente (afundamento na trilha de roda - ATR) por ensaios uniaxiais/triaxiais de fluxo plástico.
* **Critérios de parada e limites normativos**:
  * Área trincada superficial máxima ($FC$): $\le 30\%$ aos 10 anos.
  * Afundamento máximo em trilha de roda ($ATR$): $\le 10{,}0 \text{ mm}$ a $13{,}0 \text{ mm}$.
* **Retroanálise deflectométrica**:
  * Bacia de deflexões por Falling Weight Deflectometer (FWD) ou Viga Benkelman.
  * Determinação do raio de curvatura ($R$) e retrocálculo dos módulos das camadas existentes para projetos de restauração e reforço.

---

## 4. Dimensionamento de Pavimentos Rígidos de Concreto (Método PCA/ABCP)

Utilizado para placas de concreto simples de cimento Portland com juntas (JPCP) e tráfego canalizado pesado.

### Parâmetros fundamentais:
* **Espessura da placa de concreto ($h$)**: tentativa inicial (normalmente 18 a 28 cm).
* **Módulo de reação do sistema sub-base/subleito ($k$)**: expresso em $\text{MPa/m}$, obtido em prova de carga com placa de $\phi = 76\text{ cm}$ ou tabelas em função do CBR e tipo de sub-base (brita simples ou tratada com cimento).
* **Resistência característica do concreto à tração na flexão ($f_{ct,k}$)**: ensaios aos 28 dias em corpos de prova prismáticos (típico $4{,}5$ a $4{,}8\text{ MPa}$).
* **Fator de Segurança de Cargas (FSC)**:
  * Rodovias com alto volume e autoestradas: $\text{FSC} = 1{,}2$
  * Vias arteriais e coletoras: $\text{FSC} = 1{,}1$
  * Vias locais e tráfego leve: $\text{FSC} = 1{,}0$
* **Dispositivos de transferência**:
  * Barras de transferência (BT) em juntas transversais de dilatação/contração ($\phi 20$ a $32\text{ mm}$ lisas a cada $30\text{ cm}$).
  * Barras de amarração em juntas longitudinais ($\phi 10$ a $12{,}5\text{ mm}$ nervuradas a cada $50$ a $70\text{ cm}$).
  * Acostamento de concreto integrado: reduz significativamente a tensão de borda e o consumo por erosão.

### Roteiro de verificação estrutural (Critério duplo):
1. **Determinação das solicitações**:
   * Tensão equivalente ($\sigma_e$) por tipo de eixo (simples, duplo, triplo) a partir de $h$ e $k$.
   * Fator de Fadiga: $FF = \sigma_e / f_{ct,k}$.
   * Fator de Erosão ($FE$) a partir de $h$, $k$ e presença de acostamento/barras de transferência.
2. **Leitura nos nomogramas PCA/ABCP**:
   * Repetições admissíveis por Fadiga ($N_{adm,fad}$): Nomograma da Figura 27.
   * Repetições admissíveis por Erosão ($N_{adm,ero}$): Nomograma da Figura 28 (sem acostamento) ou Figura 29 (com acostamento).
3. **Cálculo dos consumos acumulados (Regra de Miner)**:
   $$\text{Consumo de Fadiga} = \sum \left(\frac{N_{previsto}}{N_{adm,fad}}\right) \times 100 \le 100\%$$
   $$\text{Consumo de Erosão} = \sum \left(\frac{N_{previsto}}{N_{adm,ero}}\right) \times 100 \le 100\%$$
   A espessura adotada $h$ é aprovada se ambos os consumos resultarem inferiores a $100\%$.

---

## 5. Dosagem Granulométrica pelo Método de Rothfuchs

Procedimento gráfico para enquadramento de agregados em faixas granulométricas normativas (DNIT 031/2024 para CBUQ e DNIT 412/2025 para agregados):
1. Traça-se a reta média da faixa de especificação desejada (ordenadas em porcentagem passante acumulada $0$ a $100\%$).
2. Determina-se a escala deformada das aberturas das peneiras ligando cada porcentagem da faixa à reta de $45^\circ$.
3. Plota-se a curva granulométrica de cada material disponível (areia, pedrisco, brita 1, brita 2, fíler) no sistema deformado.
4. Ajustam-se as retas médias de cada material para obter a proporção percentual da mistura ótima pelo método das diferenças mínimas.
