#!/usr/bin/env python3
"""
Calculadora de BDI (Acordao 2622/2013 - TCU) e Curva ABC de Orcamento.
Normatizado para construcao civil no Brasil.
"""

import argparse
import json
import sys

# Faixas de referencia do Acordao 2622/2013 TCU (Edificacoes)
TCU_PRESETS = {
    "edificios_medio": {
        "AC": 0.0400, "S": 0.0080, "R": 0.0097, "G": 0.0080,
        "DF": 0.0123, "L": 0.0740, "I": 0.0565
    },
    "edificios_desonerado": {
        "AC": 0.0400, "S": 0.0080, "R": 0.0097, "G": 0.0080,
        "DF": 0.0123, "L": 0.0740, "I": 0.1015  # Inclui 4.5% CPRB
    },
    "rodovias_medio": {
        "AC": 0.0380, "S": 0.0075, "R": 0.0097, "G": 0.0075,
        "DF": 0.0102, "L": 0.0664, "I": 0.0565
    },
    "saneamento_medio": {
        "AC": 0.0410, "S": 0.0080, "R": 0.0100, "G": 0.0080,
        "DF": 0.0110, "L": 0.0730, "I": 0.0565
    }
}

def calc_bdi(ac, s, r, g, df, l, i):
    """
    Formula TCU:
    BDI = [ (1 + AC + S + R + G) * (1 + DF) * (1 + L) / (1 - I) ] - 1
    """
    numerador = (1.0 + ac + s + r + g) * (1.0 + df) * (1.0 + l)
    denominador = 1.0 - i
    if denominador <= 0:
        raise ValueError("A soma dos impostos (I) deve ser inferior a 100%.")
    return (numerador / denominador) - 1.0

def calc_curva_abc(itens):
    """
    Recebe lista de dicionarios: [{'descricao': str, 'quantidade': float, 'preco_unit': float}]
    Retorna itens ordenados com percentual individual e acumulado e classificacao A, B ou C.
    """
    total = 0.0
    for it in itens:
        it['total'] = float(it.get('quantidade', 1.0)) * float(it.get('preco_unit', 0.0))
        total += it['total']

    itens_ord = sorted(itens, key=lambda x: x['total'], reverse=True)
    acum = 0.0
    for it in itens_ord:
        it['perc_individual'] = (it['total'] / total) * 100.0 if total > 0 else 0.0
        acum += it['perc_individual']
        it['perc_acumulado'] = acum
        if acum <= 80.0:
            it['classe'] = 'A'
        elif acum <= 95.0:
            it['classe'] = 'B'
        else:
            it['classe'] = 'C'

    return {"total_geral": total, "itens": itens_ord}

def parse_args():
    parser = argparse.ArgumentParser(description="Calculadora de BDI oficial TCU e Curva ABC")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcomando bdi
    bdi_parser = subparsers.add_parser("bdi", help="Calcula taxa de BDI pela formula TCU")
    bdi_parser.add_argument("--preset", choices=list(TCU_PRESETS.keys()), help="Perfil predefinido do TCU")
    bdi_parser.add_argument("--ac", type=float, default=4.0, help="Administracao central (%%)")
    bdi_parser.add_argument("--s", type=float, default=0.8, help="Seguros (%%)")
    bdi_parser.add_argument("--r", type=float, default=0.97, help="Riscos (%%)")
    bdi_parser.add_argument("--g", type=float, default=0.8, help="Garantias (%%)")
    bdi_parser.add_argument("--df", type=float, default=1.23, help="Despesas financeiras (%%)")
    bdi_parser.add_argument("--l", type=float, default=7.4, help="Lucro bruto (%%)")
    bdi_parser.add_argument("--i", type=float, default=5.65, help="Tributos PIS/COFINS/ISS (%%)")
    bdi_parser.add_argument("--custo-direto", type=float, default=0.0, help="Custo direto opcional para calcular preco final")

    # Subcomando abc
    abc_parser = subparsers.add_parser("abc", help="Calcula curva ABC a partir de arquivo JSON de itens")
    abc_parser.add_argument("-i", "--input", required=True, help="Arquivo JSON de entrada com lista de itens")

    return parser.parse_args()

def main():
    args = parse_args()
    if args.command == "bdi":
        if args.preset:
            p = TCU_PRESETS[args.preset]
            ac, s, r, g, df, l, i = p['AC'], p['S'], p['R'], p['G'], p['DF'], p['L'], p['I']
            nome_preset = args.preset
        else:
            ac = args.ac / 100.0
            s = args.s / 100.0
            r = args.r / 100.0
            g = args.g / 100.0
            df = args.df / 100.0
            l = args.l / 100.0
            i = args.i / 100.0
            nome_preset = "Personalizado"

        bdi_val = calc_bdi(ac, s, r, g, df, l, i)
        print(f"=== Cálculo de BDI Oficial (Acórdão 2622/2013 TCU) ===")
        print(f"Perfil: {nome_preset}")
        print(f"Administração Central (AC): {ac*100:.2f}%")
        print(f"Seguros (S):                {s*100:.2f}%")
        print(f"Riscos (R):                  {r*100:.2f}%")
        print(f"Garantias (G):               {g*100:.2f}%")
        print(f"Despesas Financeiras (DF):   {df*100:.2f}%")
        print(f"Lucro Bruto (L):             {l*100:.2f}%")
        print(f"Tributos (I):                {i*100:.2f}%")
        print(f"--------------------------------------------------")
        print(f"TAXA DE BDI RESULTANTE:      {bdi_val*100:.2f}%")
        print(f"Multiplicador de venda:      {(1.0 + bdi_val):.4f}")

        if args.custo_direto > 0:
            preco_venda = args.custo_direto * (1.0 + bdi_val)
            print(f"Custo Direto:                R$ {args.custo_direto:,.2f}")
            print(f"Preço de Venda Final:        R$ {preco_venda:,.2f}")

    elif args.command == "abc":
        with open(args.input, "r", encoding="utf-8") as f:
            itens = json.load(f)
        res = calc_curva_abc(itens)
        print(f"=== Curva ABC de Orçamento ({len(res['itens'])} itens) ===")
        print(f"Custo Direto Total: R$ {res['total_geral']:,.2f}\n")
        print(f"{'Classe':<6} | {'Descrição':<40} | {'Total (R$)':<15} | {'Part. (%)':<10} | {'Acum. (%)':<10}")
        print("-" * 90)
        for it in res['itens']:
            desc = (it['descricao'][:37] + '...') if len(it['descricao']) > 40 else it['descricao']
            print(f"{it['classe']:<6} | {desc:<40} | R$ {it['total']:>12,.2f} | {it['perc_individual']:>8.2f}% | {it['perc_acumulado']:>8.2f}%")

if __name__ == "__main__":
    main()
