#!/usr/bin/env python3
"""Calculadora quantitativa de urbanismo e loteamentos (civil-suite).

Subcomandos:
  densidade       Calcula GFA, NIA, unidades, populacao e densidades liquida/bruta.
  ca              Calcula CA (FAR) efetivo multi-zona, TO e area livre no terreo.
  quadra          Analisa geometria de quadra, numero de lotes, % viario e relacao H:W.
  area-verde      Avalia m2 de area verde por habitante (meta OMS 9 m2/hab) e % gleba.
  estacionamento  Dimensiona vagas com reducao de uso misto e area de garagem.
  caminhabilidade Calcula Walk Score (decaimento Hermite smoothstep + intersecoes).
"""

from __future__ import annotations

import argparse
import json
import math
import sys


def _emit(payload: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    for k, v in payload.items():
        if isinstance(v, dict):
            print(f"{k}:")
            for sk, sv in v.items():
                print(f"  {sk}: {sv}")
        else:
            print(f"{k}: {v}")


def cmd_densidade(args: argparse.Namespace) -> dict:
    area_m2 = args.area
    gfa_total = area_m2 * args.ca
    gfa_res = gfa_total * (args.pct_res / 100.0)
    nia = gfa_res * args.eficiencia
    unidades = math.floor(nia / args.unidade) if args.unidade > 0 else 0
    populacao = round(unidades * args.hab_unidade)
    ha_liquido = area_m2 / 10_000.0
    ha_bruto = (area_m2 / (1.0 - args.pct_viario / 100.0)) / 10_000.0
    dens_liq = unidades / ha_liquido if ha_liquido > 0 else 0.0
    dens_bruta = unidades / ha_bruto if ha_bruto > 0 else 0.0
    pop_ha = populacao / ha_liquido if ha_liquido > 0 else 0.0

    if dens_liq < 25:
        classe = "Baixa densidade (unifamiliar/suburbana)"
    elif dens_liq < 75:
        classe = "Media-baixa densidade"
    elif dens_liq < 150:
        classe = "Media densidade urbana"
    elif dens_liq < 300:
        classe = "Alta densidade urbana"
    else:
        classe = "Muito alta densidade (centro metropolitano)"

    return {
        "area_liquida_m2": round(area_m2, 2),
        "ca": args.ca,
        "area_construida_total_m2": round(gfa_total, 2),
        "area_residencial_bruta_m2": round(gfa_res, 2),
        "area_util_nia_m2": round(nia, 2),
        "unidades_habitacionais": unidades,
        "populacao_estimada": populacao,
        "densidade_liquida_uh_ha": round(dens_liq, 2),
        "densidade_bruta_uh_ha": round(dens_bruta, 2),
        "densidade_populacional_hab_ha": round(pop_ha, 2),
        "classificacao": classe,
    }


def cmd_ca(args: argparse.Namespace) -> dict:
    pavs = [int(x.strip()) for x in args.pavimentos.split(",") if x.strip()]
    if not pavs or any(p <= 0 for p in pavs):
        raise ValueError("Informe pavimentos positivos separados por virgula (ex: 4,6,8).")
    projecao_total = args.area * args.to
    projecao_zona = projecao_total / len(pavs)
    gfa_base = sum(projecao_zona * p for p in pavs)
    ca_base = gfa_base / args.area
    gfa_bonus = args.bonus_ca * args.area
    gfa_total = gfa_base + gfa_bonus
    ca_efetivo = ca_base + args.bonus_ca
    area_livre = args.area - projecao_total

    return {
        "area_terreno_m2": round(args.area, 2),
        "taxa_ocupacao_pct": round(args.to * 100, 2),
        "projecao_total_m2": round(projecao_total, 2),
        "area_livre_terreo_m2": round(area_livre, 2),
        "area_livre_pct": round((area_livre / args.area) * 100, 2),
        "pavimentos_por_zona": pavs,
        "gfa_base_m2": round(gfa_base, 2),
        "ca_base": round(ca_base, 3),
        "gfa_bonus_m2": round(gfa_bonus, 2),
        "gfa_total_m2": round(gfa_total, 2),
        "ca_efetivo": round(ca_efetivo, 3),
    }


def cmd_quadra(args: argparse.Namespace) -> dict:
    area_quadra = args.comprimento * args.largura
    profundidade_lote = args.largura / 2.0
    lotes_por_face = math.floor(args.comprimento / args.testada)
    total_lotes = lotes_por_face * 2
    area_lote = args.testada * profundidade_lote

    # Meia caixa viaria no entorno da quadra para calculo de eficiencia de malha
    area_bruta_modulo = (args.comprimento + args.via) * (args.largura + args.via)
    area_viaria = area_bruta_modulo - area_quadra
    pct_viario = (area_viaria / area_bruta_modulo) * 100.0
    pct_vendavel = (area_quadra / area_bruta_modulo) * 100.0
    perimetro_rede_m = 2.0 * (args.comprimento + args.largura)
    relacao_hw = args.altura_edif / args.via if args.via > 0 else 0.0

    alertas = []
    if args.comprimento > 200:
        alertas.append("Comprimento > 200m: prever passagem de pedestres intermediaria.")
    if area_lote < 125:
        alertas.append("Area de lote < 125m2: abaixo do minimo federal da Lei 6.766/79.")
    if args.testada < 5:
        alertas.append("Testada < 5m: abaixo do minimo federal da Lei 6.766/79.")

    return {
        "dimensoes_quadra_m": f"{args.comprimento} x {args.largura}",
        "area_quadra_m2": round(area_quadra, 2),
        "profundidade_lote_m": round(profundidade_lote, 2),
        "area_media_lote_m2": round(area_lote, 2),
        "lotes_na_quadra": total_lotes,
        "largura_caixa_viaria_m": args.via,
        "pct_area_viaria_modulo": round(pct_viario, 2),
        "pct_area_lotes_modulo": round(pct_vendavel, 2),
        "perimetro_infraestrutura_m": round(perimetro_rede_m, 2),
        "relacao_altura_largura_hw": round(relacao_hw, 2),
        "alertas": alertas or ["Nenhum alerta normativo basico."],
    }


def cmd_area_verde(args: argparse.Namespace) -> dict:
    m2_hab = args.area_verde / args.populacao if args.populacao > 0 else 0.0
    pct_gleba = (args.area_verde / args.gleba) * 100.0 if args.gleba > 0 else 0.0
    deficit_oms = max(0.0, (9.0 * args.populacao) - args.area_verde)
    status = "ATENDE OMS (>= 9 m2/hab)" if m2_hab >= 9.0 else "ABAIXO DA META OMS (< 9 m2/hab)"
    return {
        "area_verde_m2": round(args.area_verde, 2),
        "populacao": args.populacao,
        "m2_por_habitante": round(m2_hab, 2),
        "meta_oms_m2_hab": 9.0,
        "deficit_oms_m2": round(deficit_oms, 2),
        "percentual_sobre_gleba": round(pct_gleba, 2),
        "status_oms": status,
    }


def cmd_estacionamento(args: argparse.Namespace) -> dict:
    vagas_res = args.unidades * args.vagas_uh
    vagas_com = (args.area_comercial / args.m2_vaga_com) if args.m2_vaga_com > 0 else 0.0
    vagas_brutas = vagas_res + vagas_com
    fator = 1.0 - (args.reducao_uso_misto / 100.0)
    vagas_finais = math.ceil(vagas_brutas * fator)
    area_garagem = vagas_finais * args.m2_por_vaga
    return {
        "vagas_residenciais": round(vagas_res, 1),
        "vagas_comerciais": round(vagas_com, 1),
        "vagas_sem_reducao": math.ceil(vagas_brutas),
        "reducao_uso_misto_pct": args.reducao_uso_misto,
        "vagas_recomendadas": vagas_finais,
        "area_estimada_garagem_m2": round(area_garagem, 2),
    }


def _hermite_decay(distance_m: float, max_dist: float = 1600.0) -> float:
    if distance_m <= 0:
        return 1.0
    if distance_m >= max_dist:
        return 0.0
    x = distance_m / max_dist
    return 1.0 - 3.0 * (x ** 2) + 2.0 * (x ** 3)


def cmd_caminhabilidade(args: argparse.Namespace) -> dict:
    weights = {
        "mercado": (args.mercado, 3.00),
        "restaurante": (args.restaurante, 2.25),
        "comercio": (args.comercio, 2.00),
        "cafe": (args.cafe, 1.50),
        "parque": (args.parque, 1.50),
        "banco": (args.banco, 1.00),
        "escola": (args.escola, 1.00),
        "cultura": (args.cultura, 0.75),
        "lazer": (args.lazer, 0.75),
    }
    weighted_sum = 0.0
    total_w = 0.0
    detalhes = {}
    for name, (dist, w) in weights.items():
        if dist is not None:
            s = _hermite_decay(dist)
            weighted_sum += s * w
            total_w += w
            detalhes[name] = round(s * 100, 1)

    raw_score = (weighted_sum / total_w) * 100.0 if total_w > 0 else 0.0
    bonus = 10.0 if args.intersecoes >= 200 else 10.0 * (args.intersecoes / 200.0)
    final_score = min(100, round(raw_score + bonus))

    if final_score >= 90:
        cat = "Excelente caminhabilidade (dispensa carro)"
    elif final_score >= 70:
        cat = "Muito caminhavel"
    elif final_score >= 50:
        cat = "Moderadamente caminhavel"
    elif final_score >= 25:
        cat = "Dependente de automovel"
    else:
        cat = "Altamente dependente de automovel"

    return {
        "score_base": round(raw_score, 1),
        "bonus_intersecoes": round(bonus, 1),
        "walk_score_final": final_score,
        "classificacao": cat,
        "pontuacao_por_equipamento": detalhes,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Calculadora quantitativa de urbanismo (civil-suite)")
    p.add_argument("--json", action="store_true", help="Saida em JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("densidade", help="Calcula densidade urbana e populacao estimada")
    d.add_argument("--area", type=float, required=True, help="Area liquida do terreno (m2)")
    d.add_argument("--ca", type=float, required=True, help="Coeficiente de aproveitamento (FAR)")
    d.add_argument("--unidade", type=float, default=80.0, help="Area util media por unidade (m2)")
    d.add_argument("--eficiencia", type=float, default=0.75, help="Razao NIA/GFA (0.70-0.85)")
    d.add_argument("--hab-unidade", type=float, default=2.5, help="Habitantes por unidade")
    d.add_argument("--pct-res", type=float, default=100.0, help="Percentual residencial (0-100)")
    d.add_argument("--pct-viario", type=float, default=25.0, help="Percentual viario na area bruta")

    c = sub.add_parser("ca", help="Calcula CA efetivo multi-zona, TO e area livre")
    c.add_argument("--area", type=float, required=True, help="Area do terreno (m2)")
    c.add_argument("--to", type=float, required=True, help="Taxa de ocupacao (0.0 a 1.0)")
    c.add_argument("--pavimentos", type=str, required=True, help="Pavimentos por zona (ex: 4,6,8)")
    c.add_argument("--bonus-ca", type=float, default=0.0, help="Bonus de CA (OODC/incentivos)")

    q = sub.add_parser("quadra", help="Otimiza quadra de loteamento e verifica Lei 6.766/79")
    q.add_argument("--comprimento", type=float, required=True, help="Comprimento da quadra (m)")
    q.add_argument("--largura", type=float, required=True, help="Largura total da quadra (m)")
    q.add_argument("--testada", type=float, default=12.0, help="Testada padrao do lote (m)")
    q.add_argument("--via", type=float, default=14.0, help="Largura da caixa viaria (m)")
    q.add_argument("--altura-edif", type=float, default=9.0, help="Altura media das edificacoes (m)")

    g = sub.add_parser("area-verde", help="Verifica m2 de area verde por habitante vs OMS")
    g.add_argument("--area-verde", type=float, required=True, help="Area verde disponivel (m2)")
    g.add_argument("--populacao", type=int, required=True, help="Populacao estimada (hab)")
    g.add_argument("--gleba", type=float, default=0.0, help="Area total da gleba (m2)")

    e = sub.add_parser("estacionamento", help="Dimensiona vagas e area de garagem")
    e.add_argument("--unidades", type=int, default=0, help="Numero de unidades habitacionais")
    e.add_argument("--vagas-uh", type=float, default=1.0, help="Vagas por unidade habitacional")
    e.add_argument("--area-comercial", type=float, default=0.0, help="Area comercial (m2)")
    e.add_argument("--m2-vaga-com", type=float, default=40.0, help="m2 comerciais por vaga")
    e.add_argument("--reducao-uso-misto", type=float, default=0.0, help="Reducao uso misto/TOD (%)")
    e.add_argument("--m2-por-vaga", type=float, default=30.0, help="Area bruta por vaga (m2)")

    w = sub.add_parser("caminhabilidade", help="Calcula Walk Score por distancias (m)")
    w.add_argument("--mercado", type=float, default=None)
    w.add_argument("--restaurante", type=float, default=None)
    w.add_argument("--comercio", type=float, default=None)
    w.add_argument("--cafe", type=float, default=None)
    w.add_argument("--parque", type=float, default=None)
    w.add_argument("--banco", type=float, default=None)
    w.add_argument("--escola", type=float, default=None)
    w.add_argument("--cultura", type=float, default=None)
    w.add_argument("--lazer", type=float, default=None)
    w.add_argument("--intersecoes", type=float, default=100.0, help="Densidade de intersecoes/km2")

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    dispatch = {
        "densidade": cmd_densidade,
        "ca": cmd_ca,
        "quadra": cmd_quadra,
        "area-verde": cmd_area_verde,
        "estacionamento": cmd_estacionamento,
        "caminhabilidade": cmd_caminhabilidade,
    }
    try:
        res = dispatch[args.cmd](args)
        _emit(res, args.json)
        return 0
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
