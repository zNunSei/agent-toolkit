# Masterplan, desenho de quadras e densidade urbana

Referência quantitativa para estudos de massa, loteamentos urbanos, parcelamento do solo e verificação de capacidade construtiva. Complementa as regras locais de Pato Branco (`references/pato_branco/plano_diretor_lupa.md`) e a Lei Federal 6.766/1979.

---

## 1. Parâmetros de quadras e parcelamento

| Parâmetro | Faixa recomendada | Limite crítico | Aplicação em loteamentos |
|---|---|---|---|
| Comprimento de quadra | 80 a 120 m | Máx. 200 m (sem passagem de pedestres) | Reduz percurso a pé e melhora permeabilidade viária |
| Largura de quadra (lote duplo) | 50 a 70 m | Mín. 40 m (lotes de 20 m) | Evita fundos excessivos e subutilização de miolo |
| Proporção viário + áreas públicas | 35% a 40% da gleba | Mín. 35% (padrão Lei 6.766/79, salvo lei municipal) | Sistema viário (~20%), áreas verdes (~10%), institucional (~5%) |
| Aproveitamento vendável (área de lotes) | 58% a 65% da gleba | < 55% compromete viabilidade | Equilibrar eficiência geométrica com topografia |
| Relação altura/largura da rua (`H:W`) | 1:1 a 1:2 (urbano) / 1:3 (residencial) | > 2:1 gera sombra excessiva; < 1:4 perde escala | Define conforto térmico, insolação e leitura espacial |
| Densidade de interseções | 100 a 200 nós/km² | < 60 nós/km² = baixa conectividade | Referência para mobilidade ativa e drenagem distribuída |

---

## 2. Classificação de densidade urbana

| Densidade líquida (UH/ha) | População estimada (hab/ha, 2,5 hab/UH) | Tipologia típica | Infraestrutura suportada |
|---|---|---|---|
| < 25 | < 62 | Unifamiliar isolado / loteamento horizontal | Transporte individual predominante |
| 25 a 74 | 62 a 185 | Casas geminadas, sobrados, vilas | Ônibus alimentador, comércio de bairro |
| 75 a 149 | 185 a 372 | Edifícios de 4 a 6 pavimentos | Corredor de ônibus, comércio contínuo |
| 150 a 299 | 372 a 747 | Verticalização média-alta (8 a 15 pav.) | Transporte de média/alta capacidade (BRT/VLT) |
| >= 300 | >= 747 | Centro metropolitano adensado | Metrô/trem e infraestrutura subterrânea dedicada |

---

## 3. Fórmulas de capacidade construtiva e densidade

- **Coeficiente de aproveitamento (CA / FAR):** `CA = Área construída computável / Área do terreno`
- **Taxa de ocupação (TO):** `TO = Projeção da edificação / Área do terreno`
- **Área útil habitável (NIA):** `NIA = Área construída residencial × Eficiência` (eficiência típica: `0,72` a `0,80` em edifícios, `0,85` a `0,90` em casas)
- **Número de unidades (UH):** `UH = floor(NIA / Área média da unidade)`
- **Densidade líquida:** `UH / (Área líquida do terreno em ha)`
- **Densidade bruta:** `UH / (Área bruta com viário em ha)`, onde `Área bruta = Área líquida / (1 - % viário)`
- **Área livre no térreo:** `Área do terreno × (1 - TO)`

---

## 4. Espaços verdes e estacionamento

### Áreas verdes
- **Meta OMS:** mínimo de `9 m²/hab` de área verde acessível (ideal: `12 a 15 m²/hab`).
- **Distância máxima:** parque ou praça de vizinhança a até `400 m` (5 min a pé); parque urbano a até `800 m`.
- **Parcelamento:** reservar áreas verdes fora de APP sempre que a legislação municipal vedar o cômputo conjunto.

### Estacionamento (redução por uso misto e transporte)
- Uso residencial padrão: `1,0` a `1,5` vaga/UH; comercial/serviços: `1` vaga a cada `35 a 50 m²`.
- Em empreendimentos de uso misto (residencial + comercial/escritório), o compartilhamento de picos horários reduz a demanda simultânea em `15% a 30%`.
- Área bruta média por vaga (incluindo circulação e rampas): `25 a 30 m²/vaga` em estacionamento em nível e `30 a 35 m²/vaga` em subsolo.

---

## 5. Calculadora CLI integrada

```powershell
# Densidade e população estimada
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py densidade --area 20000 --ca 2.5 --unidade 85

# CA efetivo e áreas por pavimento/uso
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py ca --area 10000 --to 0.60 --pavimentos 4,6,8 --bonus-ca 0.5

# Otimização de quadra e aproveitamento de loteamento
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py quadra --comprimento 100 --largura 60 --testada 12 --via 14 --altura-edif 12

# Balanço de áreas verdes vs meta OMS (9 m2/hab)
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py area-verde --area-verde 4500 --populacao 600 --gleba 40000
```
