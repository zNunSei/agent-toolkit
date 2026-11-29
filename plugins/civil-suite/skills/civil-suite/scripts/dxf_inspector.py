#!/usr/bin/env python3
"""Auditor deterministico de arquivos DXF para engenharia civil (civil-suite).

Subcomandos:
  health     Relatorio de saude do DXF (versao, $INSUNITS, layers, entidades, higiene).
  diff       Comparacao entre duas revisoes DXF (layers, entidades, blocos e textos).
  zones      Deteccao de poligonos fechados (LWPOLYLINE) com calculo de area por layer.
  crs        Verificacao fail-closed de georreferenciamento (.prj, GEODATA e $INSUNITS).

Principios de seguranca:
  - Somente leitura sobre o arquivo original (nunca modifica o DXF fonte).
  - Camadas protegidas padrao: TITLE, TITLEBLOCK, SEAL, REVISION, CARIMBO, SELO.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

try:
    import ezdxf
except ImportError as exc:
    print(f"Erro: ezdxf nao instalado ({exc}). Execute: pip install ezdxf", file=sys.stderr)
    raise SystemExit(1)

PROTECTED_LAYERS = {"TITLE", "TITLEBLOCK", "SEAL", "REVISION", "CARIMBO", "SELO"}

INSUNITS_MAP = {
    0: "Unitless",
    1: "Inches",
    2: "Feet",
    3: "Miles",
    4: "Millimeters",
    5: "Centimeters",
    6: "Meters",
    7: "Kilometers",
}


def _emit(payload: dict, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _poly_area_and_bbox(entity) -> tuple[float, tuple[float, float, float, float]]:
    pts = [(p[0], p[1]) for p in entity.get_points()]
    if len(pts) < 3:
        return 0.0, (0.0, 0.0, 0.0, 0.0)
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return abs(area) * 0.5, (min(xs), min(ys), max(xs), max(ys))


def _extract_texts(msp) -> list[tuple[str, str, float, float]]:
    texts = []
    for e in msp.query("TEXT MTEXT"):
        layer = e.dxf.layer
        if e.dxftype() == "TEXT":
            val = (e.dxf.text or "").strip()
            ins = e.dxf.insert
        else:
            val = (e.plain_text() or "").strip()
            ins = e.dxf.insert
        if val:
            texts.append((layer, val, float(ins.x), float(ins.y)))
    return texts


def cmd_health(args: argparse.Namespace) -> dict:
    doc = ezdxf.readfile(args.file)
    msp = doc.modelspace()
    insunits = int(doc.header.get("$INSUNITS", 0))
    unit_name = INSUNITS_MAP.get(insunits, f"Unknown({insunits})")

    type_counts: Counter[str] = Counter()
    layer_counts: Counter[str] = Counter()
    block_counts: Counter[str] = Counter()

    for e in msp:
        etype = e.dxftype()
        layer = e.dxf.layer
        type_counts[etype] += 1
        layer_counts[layer] += 1
        if etype == "INSERT":
            block_counts[e.dxf.name] += 1

    defined_layers = {layer.dxf.name for layer in doc.layers}
    empty_layers = sorted(defined_layers - set(layer_counts.keys()) - {"0", "Defpoints"})
    protected_present = sorted(l for l in defined_layers if l.upper() in PROTECTED_LAYERS)
    entities_on_zero = layer_counts.get("0", 0)

    warnings = []
    if insunits == 0:
        warnings.append("$INSUNITS = 0 (Unitless): confirmar escala do desenho antes de extrair quantitativos.")
    if entities_on_zero > 0:
        warnings.append(f"{entities_on_zero} entidades no layer '0': recomenda-se organizar em layers disciplinares.")
    if len(empty_layers) > 10:
        warnings.append(f"{len(empty_layers)} layers vazios: executar PURGE antes da emissao.")

    return {
        "arquivo": os.path.abspath(args.file),
        "versao_dxf": doc.dxfversion,
        "insunits": insunits,
        "unidade": unit_name,
        "total_entidades_modelspace": sum(type_counts.values()),
        "total_layers_definidos": len(defined_layers),
        "layers_vazios_qtd": len(empty_layers),
        "layers_protegidos_encontrados": protected_present,
        "entidades_por_tipo": dict(type_counts.most_common()),
        "top_layers": dict(layer_counts.most_common(15)),
        "top_blocos": dict(block_counts.most_common(15)),
        "alertas_higiene": warnings or ["Nenhum alerta critico de higiene DXF."],
    }


def cmd_diff(args: argparse.Namespace) -> dict:
    doc_a = ezdxf.readfile(args.old)
    doc_b = ezdxf.readfile(args.new)
    msp_a, msp_b = doc_a.modelspace(), doc_b.modelspace()

    layers_a = {l.dxf.name for l in doc_a.layers}
    layers_b = {l.dxf.name for l in doc_b.layers}

    types_a = Counter(e.dxftype() for e in msp_a)
    types_b = Counter(e.dxftype() for e in msp_b)
    all_types = sorted(set(types_a) | set(types_b))
    type_deltas = {
        t: {"antes": types_a[t], "depois": types_b[t], "delta": types_b[t] - types_a[t]}
        for t in all_types
        if types_a[t] != types_b[t]
    }

    blocks_a = Counter(e.dxf.name for e in msp_a.query("INSERT"))
    blocks_b = Counter(e.dxf.name for e in msp_b.query("INSERT"))
    all_blocks = sorted(set(blocks_a) | set(blocks_b))
    block_deltas = {
        b: {"antes": blocks_a[b], "depois": blocks_b[b], "delta": blocks_b[b] - blocks_a[b]}
        for b in all_blocks
        if blocks_a[b] != blocks_b[b]
    }

    texts_a = Counter((l, t) for l, t, _, _ in _extract_texts(msp_a))
    texts_b = Counter((l, t) for l, t, _, _ in _extract_texts(msp_b))
    texts_added = [f"[{l}] {t}" for (l, t) in sorted((texts_b - texts_a).keys())][:40]
    texts_removed = [f"[{l}] {t}" for (l, t) in sorted((texts_a - texts_b).keys())][:40]

    protected_touched = sorted(
        l for l in (layers_b - layers_a) | (layers_a - layers_b) if l.upper() in PROTECTED_LAYERS
    )

    return {
        "revisao_anterior": os.path.abspath(args.old),
        "revisao_nova": os.path.abspath(args.new),
        "layers_adicionados": sorted(layers_b - layers_a),
        "layers_removidos": sorted(layers_a - layers_b),
        "alerta_layers_protegidos": protected_touched,
        "delta_entidades_por_tipo": type_deltas,
        "delta_blocos": block_deltas,
        "textos_adicionados": texts_added,
        "textos_removidos": texts_removed,
    }


def cmd_zones(args: argparse.Namespace) -> dict:
    doc = ezdxf.readfile(args.file)
    msp = doc.modelspace()
    texts = _extract_texts(msp)

    zones = []
    area_by_layer: Counter[str] = Counter()

    for idx, e in enumerate(msp.query("LWPOLYLINE"), start=1):
        if not e.closed:
            continue
        if args.layer and e.dxf.layer.lower() != args.layer.lower():
            continue
        area, (xmin, ymin, xmax, ymax) = _poly_area_and_bbox(e)
        if area < args.min_area:
            continue

        # Associa textos internos ao bounding box da polilinha fechada
        labels = [
            t for (_, t, tx, ty) in texts if xmin <= tx <= xmax and ymin <= ty <= ymax
        ]
        area_by_layer[e.dxf.layer] += area
        zones.append(
            {
                "id": idx,
                "layer": e.dxf.layer,
                "area": round(area, 3),
                "rotulos_internos": labels[:5],
            }
        )

    return {
        "arquivo": os.path.abspath(args.file),
        "insunits": INSUNITS_MAP.get(int(doc.header.get("$INSUNITS", 0)), "Unknown"),
        "zonas_detectadas": len(zones),
        "area_total_por_layer": {k: round(v, 3) for k, v in area_by_layer.items()},
        "zonas": zones[:100],
    }


def cmd_crs(args: argparse.Namespace) -> dict:
    path = Path(args.file)
    doc = ezdxf.readfile(str(path))
    insunits = int(doc.header.get("$INSUNITS", 0))
    unit_name = INSUNITS_MAP.get(insunits, f"Unknown({insunits})")

    source = None
    crs_raw = None

    if args.crs:
        source = "caller_override"
        crs_raw = args.crs
    else:
        prj_path = path.with_suffix(".prj")
        if prj_path.exists():
            source = "prj_sidecar"
            crs_raw = prj_path.read_text(encoding="utf-8", errors="replace").strip()
        else:
            geodata = doc.modelspace().get_geodata()
            if geodata is not None:
                source = "dxf_geodata"
                crs_raw = (geodata.coordinate_system_definition or "").strip()

    if not crs_raw:
        return {
            "arquivo": str(path.resolve()),
            "status": "NAO_GEORREFERENCIADO",
            "insunits": unit_name,
            "orientacao": "Forneca --crs EPSG:31982 (SIRGAS 2000 UTM 22S para PR) ou arquivo .prj ao lado do DXF.",
        }

    # Validacao fail-closed de unidades projetadas vs $INSUNITS
    crs_upper = crs_raw.upper()
    is_projected_meters = any(tok in crs_upper for tok in ("UTM", "PROJCS", "31982", "31983", "31981", "UNIT[\"METRE"))
    contradiction = is_projected_meters and insunits in (1, 2, 3, 4, 5)  # polegadas/pes/mm/cm em CRS metrico

    if contradiction:
        raise ValueError(
            f"Contradicao CRS vs $INSUNITS: CRS '{crs_raw[:80]}' espera metros, "
            f"mas o DXF declara $INSUNITS={insunits} ({unit_name}). Corrija a escala antes de transformar."
        )

    return {
        "arquivo": str(path.resolve()),
        "status": "OK",
        "origem_crs": source,
        "crs": crs_raw[:200],
        "insunits": unit_name,
        "compatibilidade_unidades": "OK (metros ou unitless compatível)",
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Auditor deterministico de DXF (civil-suite)")
    p.add_argument("--json", action="store_true", help="Saida em JSON (padrao)")
    sub = p.add_subparsers(dest="cmd", required=True)

    h = sub.add_parser("health", help="Relatorio de saude e higiene de um DXF")
    h.add_argument("file", help="Caminho do arquivo .dxf")

    d = sub.add_parser("diff", help="Compara duas revisoes DXF (anterior vs nova)")
    d.add_argument("old", help="DXF revisao anterior")
    d.add_argument("new", help="DXF revisao nova")

    z = sub.add_parser("zones", help="Detecta poligonos fechados (LWPOLYLINE) e calcula areas")
    z.add_argument("file", help="Caminho do arquivo .dxf")
    z.add_argument("--layer", default=None, help="Filtrar por nome de layer")
    z.add_argument("--min-area", type=float, default=0.5, help="Area minima para incluir")

    c = sub.add_parser("crs", help="Valida CRS (.prj / GEODATA) e coerencia com $INSUNITS")
    c.add_argument("file", help="Caminho do arquivo .dxf")
    c.add_argument("--crs", default=None, help="Override explicito (ex: EPSG:31982)")

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    dispatch = {
        "health": cmd_health,
        "diff": cmd_diff,
        "zones": cmd_zones,
        "crs": cmd_crs,
    }
    try:
        res = dispatch[args.cmd](args)
        _emit(res, True)
        return 0
    except Exception as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
