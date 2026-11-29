#!/usr/bin/env python3
"""
Validador de Parametros Urbanisticos de Pato Branco (PR).
Baseado na Lei Complementar 100/2023 (Plano Diretor) e LC 111/2024 (LUPA).
"""

import argparse
import json
import sys

# Parametros tipicos por zona em Pato Branco (LUPA)
ZONAS_PB = {
    "ZUM": {
        "nome": "Zona de Uso Misto",
        "to_max": 0.70,
        "ca_basico": 2.0,
        "ca_maximo": 3.5,
        "tp_min": 0.15,
        "recuo_frontal": 4.0
    },
    "ZC": {
        "nome": "Zona Central",
        "to_max": 0.80,
        "ca_basico": 2.5,
        "ca_maximo": 4.5,
        "tp_min": 0.10,
        "recuo_frontal": 4.0
    },
    "ZR1": {
        "nome": "Zona Residencial 1 (Baixa Densidade)",
        "to_max": 0.50,
        "ca_basico": 1.0,
        "ca_maximo": 1.5,
        "tp_min": 0.25,
        "recuo_frontal": 5.0
    },
    "ZR2": {
        "nome": "Zona Residencial 2 (Media Densidade)",
        "to_max": 0.60,
        "ca_basico": 1.5,
        "ca_maximo": 2.5,
        "tp_min": 0.20,
        "recuo_frontal": 4.0
    },
    "ZI": {
        "nome": "Zona Industrial",
        "to_max": 0.65,
        "ca_basico": 1.0,
        "ca_maximo": 1.5,
        "tp_min": 0.20,
        "recuo_frontal": 5.0
    }
}

def parse_args():
    parser = argparse.ArgumentParser(description="Calculador e validador urbanistico de Pato Branco (PR)")
    parser.add_argument("--zona", choices=list(ZONAS_PB.keys()), required=True, help="Sigla da zona urbanistica")
    parser.add_argument("--terreno", type=float, required=True, help="Area total do lote em m2")
    parser.add_argument("--projecao", type=float, required=True, help="Area de projecao horizontal no solo em m2")
    parser.add_argument("--construida", type=float, required=True, help="Area total construida computavel em m2")
    parser.add_argument("--permeavel", type=float, default=0.0, help="Area permeavel em solo natural em m2")
    parser.add_argument("--json", action="store_true", help="Retorna resultado em formato JSON")
    return parser.parse_args()

def main():
    args = parse_args()
    z = ZONAS_PB[args.zona]

    to_calculada = (args.projecao / args.terreno) * 100.0
    to_max_perc = z["to_max"] * 100.0
    to_ok = to_calculada <= (to_max_perc + 0.01)

    ca_calculado = args.construida / args.terreno
    ca_basico_area = args.terreno * z["ca_basico"]
    ca_maximo_area = args.terreno * z["ca_maximo"]
    ca_ok = ca_calculado <= (z["ca_maximo"] + 0.001)

    # Verifica Outorga Onerosa (OODC)
    precisa_oodc = ca_calculado > z["ca_basico"]
    area_oodc = max(0.0, args.construida - ca_basico_area)

    tp_calculada = (args.permeavel / args.terreno) * 100.0 if args.permeavel > 0 else 0.0
    tp_min_perc = z["tp_min"] * 100.0
    tp_ok = tp_calculada >= (tp_min_perc - 0.01) if args.permeavel > 0 else None

    resultado = {
        "municipio": "Pato Branco - PR",
        "legislacao": "LC 100/2023 (Plano Diretor) e LC 111/2024 (LUPA)",
        "zona": f"{args.zona} - {z['nome']}",
        "area_terreno_m2": args.terreno,
        "taxa_ocupacao": {
            "calculada_perc": round(to_calculada, 2),
            "maxima_permitida_perc": to_max_perc,
            "status": "APROVADO" if to_ok else "REPROVADO"
        },
        "coeficiente_aproveitamento": {
            "calculado": round(ca_calculado, 3),
            "basico": z["ca_basico"],
            "maximo": z["ca_maximo"],
            "status": "APROVADO" if ca_ok else "REPROVADO (Excede CA Maximo)",
            "requer_outorga_onerosa": precisa_oodc,
            "area_excedente_oodc_m2": round(area_oodc, 2)
        },
        "taxa_permeabilidade": {
            "calculada_perc": round(tp_calculada, 2) if args.permeavel > 0 else "Nao informado",
            "minima_exigida_perc": tp_min_perc,
            "status": "APROVADO" if tp_ok is True else ("REPROVADO" if tp_ok is False else "Pendente medicao")
        },
        "recuo_frontal_minimo_m": z["recuo_frontal"]
    }

    if args.json:
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        return

    print("=== Auditoria Urbanística — Pato Branco (PR) ===")
    print(f"Zona: {resultado['zona']}")
    print(f"Área do lote: {args.terreno:,.2f} m²\n")

    print(f"1. Taxa de Ocupação (TO):")
    print(f"   Calculada: {to_calculada:.2f}% | Limite da zona: {to_max_perc:.2f}% -> [{resultado['taxa_ocupacao']['status']}]")

    print(f"\n2. Coeficiente de Aproveitamento (CA):")
    print(f"   Calculado: {ca_calculado:.3f} | Básico: {z['ca_basico']} | Máximo: {z['ca_maximo']}")
    print(f"   Área construída total: {args.construida:,.2f} m²")
    print(f"   Limite com CA Básico:  {ca_basico_area:,.2f} m²")
    print(f"   Potencial com CA Máx:  {ca_maximo_area:,.2f} m²")
    if precisa_oodc:
        print(f"   -> REQUER OUTORGA ONEROSA (OODC) para {area_oodc:,.2f} m² excedentes.")
    else:
        print(f"   -> Enquadrado no potencial gratuito (CA Básico).")

    print(f"\n3. Taxa de Permeabilidade (TP):")
    if args.permeavel > 0:
        print(f"   Calculada: {tp_calculada:.2f}% | Mínimo da zona: {tp_min_perc:.2f}% -> [{resultado['taxa_permeabilidade']['status']}]")
    else:
        print(f"   Mínimo obrigatório: {tp_min_perc:.2f}% ({args.terreno * z['tp_min']:,.2f} m² de solo natural)")

    print(f"\n4. Recuo frontal obrigatório: {z['recuo_frontal']:.2f} m")

if __name__ == "__main__":
    main()
