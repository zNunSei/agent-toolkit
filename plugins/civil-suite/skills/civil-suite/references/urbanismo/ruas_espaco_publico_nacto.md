# Ruas completas (NACTO), espaço público (Gehl) e análise de sítio

Guia prático para desenho viário urbano, qualificação de calçadas e praças, e diagnóstico territorial em 12 camadas antes do projeto executivo de loteamentos ou masterplans.

---

## 1. Seção transversal viária e ruas completas (NACTO / CTB)

| Elemento da via | Dimensão mínima | Dimensão recomendada | Observação técnica |
|---|---|---|---|
| Faixa de rolamento local | 2,75 a 3,00 m | 3,00 m | Faixas mais largas elevam velocidade e risco |
| Faixa coletora / transporte coletivo | 3,25 m | 3,30 a 3,50 m | Evitar > 3,50 m em ambiente urbano |
| Faixa de estacionamento paralelo | 2,00 m | 2,20 a 2,40 m | Considerar abertura de porta junto à ciclovia |
| Ciclovia unidirecional segregada | 1,50 m | 1,80 a 2,00 m | Mais 0,50 m de faixa de segregação física |
| Ciclovia bidirecional segregada | 2,50 m | 2,80 a 3,00 m | Preferencial em eixos arteriais e parques lineares |
| Calçada — faixa de serviço (árvores/postes) | 0,70 m | 0,80 a 1,20 m | Compatibilizar com drenagem e rede elétrica |
| Calçada — faixa livre acessível (NBR 9050) | 1,20 m | 1,50 a 2,00 m | Declividade transversal máx. 3%, sem degraus |
| Raio de curvatura de meio-fio (local) | 3,00 m | 4,50 a 6,00 m | Menor raio reduz distância de travessia de pedestres |
| Raio de curvatura (ônibus/caminhão) | 7,50 m | 9,00 a 12,00 m | Verificar curva de giro de veículo de projeto |

---

## 2. Qualidade de espaço público (12 critérios de Jan Gehl)

Avaliação rápida (0 = ausente, 1 = parcial, 2 = atendido; meta >= 18/24):

### Proteção
1. **Contra tráfego e acidentes:** travessias elevadas, velocidade reduzida, calçadas contínuas.
2. **Contra crime e violência:** fachada ativa, iluminação uniforme, "olhos na rua" (CPTED).
3. **Contra clima desfavorável:** arborização contínua, marquises, barreira contra vento frio.

### Conforto
4. **Caminhar:** pavimento antiderrapante, faixa livre desobstruída, acessibilidade universal.
5. **Permanecer:** bordas convidativas, nichos de apoio e fachadas permeáveis.
6. **Sentar:** bancos com encosto, sombra e visão para a área ativa (meta: 1 assento a cada 100 m² de praça).
7. **Ver:** linhas de visão abertas, iluminação noturna de pontos focais.
8. **Conversar e ouvir:** nível de ruído viário controlado (< 65 dB em áreas de convivência).
9. **Brincar e exercitar:** equipamentos inclusivos para crianças, adultos e idosos.

### Fruição
10. **Escala humana:** relação `H:W` equilibrada e fachadas articuladas no térreo.
11. **Clima positivo:** aproveitamento de sol no inverno e sombra no verão.
12. **Experiência sensorial:** vegetação nativa, drenagem sustentável (jardins de chuva) e materiais duráveis.

---

## 3. Análise de sítio em 12 camadas (pré-projeto)

Antes de traçar quadras, vias ou fundações, levantar e sobrepor as 12 camadas abaixo:

1. **Topografia e declividade:** curvas de nível, faixas `< 8%` (ideal), `8–15%` (moderado), `15–30%` (restritivo) e `> 30%` (vedado pela Lei 6.766/79 salvo laudo específico).
2. **Hidrologia e drenagem:** talvegues, nascentes, faixas de APP (Código Florestal), cota de cheia e ponto de lançamento pluvial.
3. **Geotecnia e solo:** sondagem SPT, lençol freático, solos moles ou expansivos e potencial de infiltração.
4. **Microclima:** carta solar (insolação inverno/verão), ventos predominantes e ilhas de calor.
5. **Ecologia e vegetação:** maciços arbóreos, espécimes imunes ao corte, conectividade ecológica e licenciamento IAT.
6. **Mobilidade e acessos:** hierarquia viária do entorno, transporte coletivo (raio de 400–800 m) e polos geradores de tráfego.
7. **Infraestrutura existente:** redes de água e esgoto (Sanepar), energia (Copel), drenagem e fibra óptica disponíveis na testada.
8. **Zoneamento e restrições legais:** Plano Diretor, LUPA (TO, CA, recuos, gabarito), faixas de domínio DNIT/DER e servidões.
9. **Patrimônio e entorno construído:** gabaritos vizinhos, edificações tombadas e relação com a malha consolidada.
10. **Ruído e qualidade ambiental:** rodovias, indústrias, linhas de alta tensão e áreas contaminadas.
11. **Visuais e paisagem:** visadas privilegiadas a preservar e barreiras visuais a mitigar.
12. **Contexto socioeconômico:** equipamentos públicos no entorno (escolas, UBS, praças) e demanda habitacional/comercial.

---

## 4. Caminhabilidade e certificações urbanas

- **Walk Score (decaimento Hermite smoothstep):** distância até `400 m` pontua ~`0,90`; `800 m` pontua `0,50`; `>= 1.600 m` pontua `0,00`. Bônus de até `+10` pontos para densidade de interseções `>= 200/km²`.
- **Certificações de referência para empreendimentos sustentáveis:**
  - **LEED-ND (Neighborhood Development):** localização inteligente, conectividade, infraestrutura verde e eficiência hídrica/energética.
  - **WELL Community:** ar, água, conforto térmico, acústico, áreas ativas e saúde mental no bairro.
  - **Selo Casa Azul+ (Caixa):** referência brasileira aplicável a loteamentos e edificações financiadas.

```powershell
# Cálculo de Walk Score por distâncias (em metros) até equipamentos
python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\urban_calc.py caminhabilidade --mercado 350 --parque 250 --escola 600 --restaurante 400 --comercio 500 --intersecoes 140
```
