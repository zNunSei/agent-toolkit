#!/usr/bin/env python3
"""
Calculadora tecnica de infraestrutura de loteamentos:
1. Esgoto sanitario: tensao trativa e declividade minima (Sanepar e NBR 9649).
2. Drenagem pluvial: intensidade de chuva IDF Pato Branco e vazao pelo Metodo Racional.
3. Abastecimento de agua: perda de carga Hazen-Williams e velocidade em condutos forcados.
"""

import argparse
import math
import sys

# Parametros da equacao IDF de Pato Branco e regiao (IAPAR / Simepar):
# i = K * (T^a) / ((t_c + b)^c)
IDF_PB = {
    "K": 1450.0,
    "a": 0.185,
    "b": 13.5,
    "c": 0.840
}

def idf_pato_branco(tr_anos, tc_min):
    """Calcula intensidade de chuva em mm/h para Pato Branco."""
    k, a, b, c = IDF_PB["K"], IDF_PB["a"], IDF_PB["b"], IDF_PB["c"]
    i = (k * (tr_anos ** a)) / ((tc_min + b) ** c)
    return i

def metodo_racional(c_runoff, i_mmh, area_ha):
    """
    Q = 0.278 * C * I * A  (m3/s)
    com A em km2 ou (C * I * Area_ha) / 360
    """
    return (c_runoff * i_mmh * area_ha) / 360.0

def declividade_min_esgoto(vazao_ls):
    """
    Formula NBR 9649 / Sanepar para tensao trativa minima tau >= 1.0 Pa:
    I_min = 0.0055 * Q^(-0.47)  (m/m)
    """
    if vazao_ls <= 0:
        vazao_ls = 1.5  # vazao minima normativa
    return 0.0055 * (vazao_ls ** (-0.47))

def hazen_williams(vazao_ls, diam_mm, c_hw=130.0):
    """
    Calcula perda de carga unitaria J (m/m) e velocidade v (m/s).
    J = 10.65 * Q^1.852 / (C^1.852 * D^4.87)
    com Q em m3/s e D em m.
    """
    q_m3s = vazao_ls / 1000.0
    d_m = diam_mm / 1000.0
    j = 10.65 * (q_m3s ** 1.852) / ((c_hw ** 1.852) * (d_m ** 4.87))
    area = math.pi * (d_m ** 2) / 4.0
    v = q_m3s / area
    return j, v

def calc_trafego_n(v0, taxa_anual, anos, fv, fp=0.5, fs=1.0):
    """Calcula volume medio diario e numero N de operacoes do eixo padrao de 8.2 tf (DNER)."""
    vm = v0 * (1.0 + (taxa_anual * anos) / 2.0)
    n = 365.0 * anos * vm * fv * fp * fs
    return vm, n

def espessura_dner_h20(n, cbr_subleito):
    """Calcula espessura total equivalente H20 sobre o subleito pelo metodo DNER."""
    cbr_val = max(cbr_subleito, 1.5)
    h20 = 77.0 * (n ** 0.0482) * (cbr_val ** -0.598)
    if n <= 1e6:
        rev_min, tipo_rev = 5.0, "Tratamento Superficial Duplo ou CBUQ 5,0 cm"
    elif n <= 5e6:
        rev_min, tipo_rev = 5.0, "CBUQ 5,0 cm"
    elif n <= 5e7:
        rev_min, tipo_rev = 7.5, "CBUQ 7,5 a 10,0 cm"
    else:
        rev_min, tipo_rev = 12.5, "CBUQ >= 12,5 cm"
    return h20, rev_min, tipo_rev

def parse_args():
    parser = argparse.ArgumentParser(description="Calculadora de infraestrutura de loteamentos")
    subparsers = parser.add_subparsers(dest="modulo", required=True)

    # Subcomando esgoto
    esgoto = subparsers.add_parser("esgoto", help="Calcula declividade minima por tensao trativa (Sanepar / NBR 9649)")
    esgoto.add_argument("--vazao", type=float, default=1.5, help="Vazao inicial do trecho em L/s (padrao 1.5 L/s)")
    esgoto.add_argument("--dn", type=int, default=150, help="Diametro nominal em mm (padrao Sanepar 150 mm)")

    # Subcomando drenagem
    drenagem = subparsers.add_parser("drenagem", help="Calcula chuva intensa IDF Pato Branco e vazao Racional")
    drenagem.add_argument("--tr", type=float, default=10.0, help="Periodo de retorno em anos (padrao 10 anos)")
    drenagem.add_argument("--tc", type=float, default=10.0, help="Tempo de concentracao em minutos (padrao 10 min)")
    drenagem.add_argument("--area", type=float, required=True, help="Area de contribuicao da bacia em hectares (ha)")
    drenagem.add_argument("-c", "--runoff", type=float, default=0.65, help="Coeficiente de defluvio C (ex: 0.65)")

    # Subcomando agua
    agua = subparsers.add_parser("agua", help="Calcula perda de carga e velocidade na rede de agua (Sanepar / NBR 12218)")
    agua.add_argument("--vazao", type=float, required=True, help="Vazao do trecho em L/s")
    agua.add_argument("--dn", type=float, default=75.0, help="Diametro interno aproximado em mm (ex: 50, 75, 100)")
    agua.add_argument("-c", "--coef-hw", type=float, default=130.0, help="Coeficiente de rugosidade C Hazen-Williams")

    # Subcomando pavimento
    pav = subparsers.add_parser("pavimento", help="Calcula numero N de trafego e espessura equivalente H20 (DNER)")
    pav.add_argument("--v0", type=float, required=True, help="Volume medio diario inicial de veiculos comerciais (V0)")
    pav.add_argument("--taxa", type=float, default=0.03, help="Taxa anual de crescimento do trafego (ex: 0.03 para 3%%)")
    pav.add_argument("--anos", type=float, default=10.0, help="Periodo de projeto em anos (padrao 10 anos)")
    pav.add_argument("--fv", type=float, default=2.5, help="Fator de Veiculo FV medio ponderado")
    pav.add_argument("--fp", type=float, default=0.5, help="Fator de distribuicao por pista Fp (padrao 0.5)")
    pav.add_argument("--cbr", type=float, default=6.0, help="CBR do subleito em %% (padrao 6.0%%)")

    return parser.parse_args()

def main():
    args = parse_args()
    if args.modulo == "esgoto":
        i_min_mm = declividade_min_esgoto(args.vazao)
        i_min_perc = i_min_mm * 100.0
        print("=== Rede de Esgoto Sanitário (Sanepar & NBR 9649) ===")
        print(f"Diâmetro Nominal:       DN {args.dn} mm")
        print(f"Vazão de Início de Plano: {args.vazao:.2f} L/s")
        print(f"Critério de Autolimpeza: Tensão Trativa tau >= 1.0 Pa")
        print(f"--------------------------------------------------")
        print(f"Declividade Mínima:     {i_min_mm:.5f} m/m  ({i_min_perc:.3f}%)")
        print(f"Desnível mínimo a cada 100m: {i_min_mm * 100.0:.2f} metros")

    elif args.modulo == "drenagem":
        i_chuva = idf_pato_branco(args.tr, args.tc)
        vazao_pico = metodo_racional(args.runoff, i_chuva, args.area)
        vazao_ls = vazao_pico * 1000.0
        print("=== Drenagem Pluvial — IDF Pato Branco & Método Racional ===")
        print(f"Local:                   Pato Branco - PR")
        print(f"Período de Retorno (TR): {args.tr:.0f} anos")
        print(f"Tempo Concentração (tc): {args.tc:.1f} minutos")
        print(f"Intensidade Pluvial (I): {i_chuva:.2f} mm/h")
        print(f"Área da Bacia:           {args.area:.2f} ha ({args.area * 10000:,.0f} m²)")
        print(f"Coeficiente Runoff (C):  {args.runoff:.2f}")
        print(f"--------------------------------------------------")
        print(f"VAZÃO DE PICO (Q):       {vazao_pico:.4f} m³/s  ({vazao_ls:.1f} L/s)")

    elif args.modulo == "agua":
        j, v = hazen_williams(args.vazao, args.dn, args.coef_hw)
        print("=== Rede de Água Potável (Sanepar & NBR 12218) ===")
        print(f"Vazão de Trecho:         {args.vazao:.2f} L/s")
        print(f"Diâmetro Adotado:        DN {args.dn:.0f} mm")
        print(f"Coeficiente C (HW):      {args.coef_hw:.0f}")
        print(f"--------------------------------------------------")
        print(f"Velocidade de Escoamento:{v:.2f} m/s ({'Adequada (0.6 a 2.0 m/s)' if 0.6 <= v <= 2.0 else 'ATENÇÃO: Fora da faixa recomendada'})")
        print(f"Perda de Carga Unitária: {j:.5f} m/m  ({j * 1000.0:.2f} mca / km)")

    elif args.modulo == "pavimento":
        vm, n = calc_trafego_n(args.v0, args.taxa, args.anos, args.fv, args.fp)
        h20, rev_min, tipo_rev = espessura_dner_h20(n, args.cbr)
        print("=== Dimensionamento de Pavimentos — Método DNER / DNIT ===")
        print(f"Volume Inicial (V0):     {args.v0:,.0f} veíc/dia")
        print(f"Período de Projeto (P):  {args.anos:.0f} anos")
        print(f"Taxa de Crescimento:     {args.taxa * 100.0:.1f}% a.a.")
        print(f"Volume Médio (Vm):       {vm:,.0f} veíc/dia")
        print(f"Fator de Veículo (FV):   {args.fv:.2f}")
        print(f"Fator de Pista (Fp):     {args.fp:.2f}")
        print(f"--------------------------------------------------")
        print(f"NÚMERO N (Eixo 8,2 tf):  {n:.2e}  ({n:,.0f} solicitações)")
        print(f"CBR do Subleito:         {args.cbr:.1f}%")
        print(f"Espessura Total Eq. H20: {h20:.1f} cm (Granular equivalente)")
        print(f"Revestimento Mínimo:     {rev_min:.1f} cm — {tipo_rev}")

if __name__ == "__main__":
    main()
