#!/usr/bin/env python3
"""
Data-Driven Construction (DDC) Pipeline for Civil Engineering.
Extracts quantities (QTO) from IFC & DXF/DWG models, audits IDS compliance,
calculates embodied carbon footprint (CO2e), and evaluates site KPIs.
Zero-license requirement: uses open-source ifcopenshell, ezdxf, pandas and openpyxl.
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List

def run_ifc_qto(args):
    """Extrai quantitativos estruturados de um modelo IFC."""
    try:
        import ifcopenshell
        import ifcopenshell.util.element
    except ImportError:
        print("Erro: ifcopenshell não está instalado. Instale com: pip install ifcopenshell", file=sys.stderr)
        return 1

    ifc_path = Path(args.input)
    if not ifc_path.exists():
        print(f"Erro: Arquivo IFC não encontrado: {ifc_path}", file=sys.stderr)
        return 1

    print(f"Lendo modelo IFC: {ifc_path.name}...")
    model = ifcopenshell.open(str(ifc_path))
    schema = model.schema
    print(f"Esquema IFC: {schema}")

    target_types = [
        "IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcColumn",
        "IfcBeam", "IfcDoor", "IfcWindow", "IfcRoof", "IfcCovering",
        "IfcFooting", "IfcPipeSegment", "IfcDuctSegment"
    ]

    records = []
    for elem_type in target_types:
        elements = model.by_type(elem_type)
        for elem in elements:
            info = {
                "id": elem.GlobalId,
                "type": elem.is_a(),
                "name": elem.Name or elem.is_a(),
                "tag": elem.Tag or "",
                "storey": "Desconhecido",
                "volume_m3": 0.0,
                "area_m2": 0.0,
                "length_m": 0.0,
                "material": "Desconhecido"
            }

            # Pavimento (Storey)
            try:
                container = ifcopenshell.util.element.get_container(elem)
                if container and container.is_a("IfcBuildingStorey"):
                    info["storey"] = container.Name or "Pavimento"
            except Exception:
                pass

            # Material
            try:
                mat = ifcopenshell.util.element.get_material(elem)
                if mat:
                    if hasattr(mat, "Name"):
                        info["material"] = mat.Name
                    elif hasattr(mat, "ForLayerSet") and mat.ForLayerSet.MaterialLayers:
                        info["material"] = mat.ForLayerSet.MaterialLayers[0].Material.Name
                    elif hasattr(mat, "Materials") and mat.Materials:
                        info["material"] = mat.Materials[0].Name
            except Exception:
                pass

            # Quantidades (IfcElementQuantity)
            try:
                psets = ifcopenshell.util.element.get_psets(elem, qtos_only=True)
                for qto_name, quantities in psets.items():
                    for q_key, q_val in quantities.items():
                        q_lower = q_key.lower()
                        if isinstance(q_val, (int, float)):
                            if "volume" in q_lower or "netvolume" in q_lower or "grossvolume" in q_lower:
                                info["volume_m3"] = max(info["volume_m3"], float(q_val))
                            elif "area" in q_lower or "netarea" in q_lower or "grossarea" in q_lower:
                                info["area_m2"] = max(info["area_m2"], float(q_val))
                            elif "length" in q_lower or "height" in q_lower or "width" in q_lower:
                                info["length_m"] = max(info["length_m"], float(q_val))
            except Exception:
                pass

            records.append(info)

    print(f"Total de elementos processados: {len(records)}")

    # Agregação por Tipo e Pavimento
    summary = {}
    for r in records:
        key = (r["storey"], r["type"])
        if key not in summary:
            summary[key] = {"count": 0, "volume_m3": 0.0, "area_m2": 0.0, "length_m": 0.0}
        summary[key]["count"] += 1
        summary[key]["volume_m3"] += r["volume_m3"]
        summary[key]["area_m2"] += r["area_m2"]
        summary[key]["length_m"] += r["length_m"]

    print("\n" + "="*70)
    print(f"{'Pavimento':<20} | {'Tipo IFC':<20} | {'Qtd':<5} | {'Vol (m³)':<10} | {'Área (m²)'}")
    print("="*70)
    for (storey, etype), vals in sorted(summary.items()):
        print(f"{storey[:20]:<20} | {etype[:20]:<20} | {vals['count']:<5} | {vals['volume_m3']:<10.2f} | {vals['area_m2']:<10.2f}")
    print("="*70)

    out_path = args.out or str(ifc_path.with_suffix(".qto.xlsx"))
    if out_path.endswith(".xlsx"):
        import pandas as pd
        df_details = pd.DataFrame(records)
        df_summary = pd.DataFrame([
            {"Pavimento": k[0], "Tipo_IFC": k[1], "Qtd": v["count"], "Volume_m3": round(v["volume_m3"], 2), "Area_m2": round(v["area_m2"], 2), "Comprimento_m": round(v["length_m"], 2)}
            for k, v in summary.items()
        ])
        with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
            df_summary.to_excel(writer, sheet_name="Resumo_QTO", index=False)
            df_details.to_excel(writer, sheet_name="Detalhes_Elementos", index=False)
        print(f"\nPlanilha de quantitativos salva em: {out_path}")
    elif out_path.endswith(".json"):
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"summary": [{ "storey": k[0], "type": k[1], **v } for k, v in summary.items()], "elements": records}, f, indent=2, ensure_ascii=False)
        print(f"\nRelatório JSON salvo em: {out_path}")

    return 0


def run_dwg_qto(args):
    """Extrai blocos, atributos e comprimentos de camadas de um arquivo DXF."""
    try:
        import ezdxf
    except ImportError:
        print("Erro: ezdxf não está instalado. Instale com: pip install ezdxf", file=sys.stderr)
        return 1

    dxf_path = Path(args.input)
    if not dxf_path.exists():
        print(f"Erro: Arquivo DXF não encontrado: {dxf_path}", file=sys.stderr)
        return 1

    print(f"Lendo arquivo CAD/DXF: {dxf_path.name}...")
    doc = ezdxf.readfile(str(dxf_path))
    msp = doc.modelspace()

    # Contagem de blocos e atributos
    block_counts = {}
    layer_lengths = {}
    layer_entity_counts = {}

    for entity in msp:
        layer = entity.dxf.layer
        etype = entity.dxftype()
        layer_entity_counts.setdefault(layer, {})[etype] = layer_entity_counts.setdefault(layer, {}).get(etype, 0) + 1

        if etype == "INSERT":
            bname = entity.dxf.name
            block_counts[bname] = block_counts.get(bname, 0) + 1
        elif etype == "LINE":
            p1 = entity.dxf.start
            p2 = entity.dxf.end
            length = ((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2 + (p2[2]-p1[2])**2)**0.5
            layer_lengths[layer] = layer_lengths.get(layer, 0.0) + length
        elif etype in ("LWPOLYLINE", "POLYLINE"):
            try:
                length = entity.length()
                layer_lengths[layer] = layer_lengths.get(layer, 0.0) + length
            except Exception:
                pass

    print("\n--- Blocos Inseridos no Desenho ---")
    print(f"{'Nome do Bloco':<35} | {'Quantidade'}")
    print("-" * 50)
    for bname, cnt in sorted(block_counts.items(), key=lambda x: -x[1])[:20]:
        print(f"{bname[:35]:<35} | {cnt}")

    print("\n--- Extensão Linear por Camada (Metros/Unidades) ---")
    print(f"{'Camada (Layer)':<35} | {'Comprimento Total'}")
    print("-" * 55)
    for layer, length in sorted(layer_lengths.items(), key=lambda x: -x[1])[:20]:
        print(f"{layer[:35]:<35} | {length:,.2f}")

    out_path = args.out or str(dxf_path.with_suffix(".qto.json"))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "blocks": block_counts,
            "layer_lengths": layer_lengths,
            "layer_entities": layer_entity_counts
        }, f, indent=2, ensure_ascii=False)
    print(f"\nQuantitativos CAD salvos em: {out_path}")
    return 0


def run_ids_check(args):
    """Audita a conformidade de dados e requisitos de informação (IDS) em modelo IFC."""
    try:
        import ifcopenshell
        import ifcopenshell.util.element
    except ImportError:
        print("Erro: ifcopenshell não está instalado.", file=sys.stderr)
        return 1

    ifc_path = Path(args.input)
    if not ifc_path.exists():
        print(f"Erro: Arquivo IFC não encontrado: {ifc_path}", file=sys.stderr)
        return 1

    model = ifcopenshell.open(str(ifc_path))
    elements = model.by_type("IfcProduct")

    required_props = ["LoadBearing", "IsExternal", "FireRating"]
    audit_results = {"total": len(elements), "compliant": 0, "non_compliant": 0, "issues": []}

    for elem in elements:
        if elem.is_a("IfcFeatureElementAddition") or elem.is_a("IfcOpeningElement"):
            continue
        psets = ifcopenshell.util.element.get_psets(elem)
        flat_props = {}
        for pset_name, props in psets.items():
            flat_props.update(props)

        missing = [p for p in required_props if p not in flat_props]
        if missing:
            audit_results["non_compliant"] += 1
            if len(audit_results["issues"]) < 20:
                audit_results["issues"].append({
                    "id": elem.GlobalId,
                    "type": elem.is_a(),
                    "name": elem.Name or "",
                    "missing_properties": missing
                })
        else:
            audit_results["compliant"] += 1

    pct = (audit_results["compliant"] / max(1, audit_results["total"])) * 100
    print("\n" + "="*50)
    print(f"RELATÓRIO DE AUDITORIA DE DADOS BIM (IDS CHECK)")
    print("="*50)
    print(f"Total de elementos avaliados: {audit_results['total']}")
    print(f"Conformes: {audit_results['compliant']} ({pct:.1f}%)")
    print(f"Não conformes (propriedades ausentes): {audit_results['non_compliant']}")
    print("="*50)

    if audit_results["issues"]:
        print("\nAmostra de elementos não conformes:")
        for iss in audit_results["issues"][:5]:
            print(f"- [{iss['type']}] {iss['name']} ({iss['id']}): Faltando {', '.join(iss['missing_properties'])}")

    return 0


def run_co2_calc(args):
    """Calcula a pegada de carbono incorporado (A1-A3) a partir de volumes e materiais."""
    # Fatores médios (kg CO2e / unidade)
    CARBON_FACTORS = {
        "concreto": 350.0,      # kg CO2e / m3
        "alvenaria": 220.0,     # kg CO2e / m3
        "aco": 2.0 * 7850.0,    # ~15.700 kg CO2e / m3 de aço maciço
        "argamassa": 0.25 * 1800.0, # 450 kg CO2e / m3
        "asfalto": 75.0 * 2.4   # 180 kg CO2e / m3 de CBUQ
    }

    print("\n" + "="*60)
    print("CÁLCULO DE PEGADA DE CARBONO INCORPORADO (EMBODIED CARBON LCA A1-A3)")
    print("="*60)

    volumes = {
        "concreto": args.concreto or 0.0,
        "alvenaria": args.alvenaria or 0.0,
        "aco_volume": args.aco or 0.0,
        "asfalto": args.asfalto or 0.0
    }

    total_co2 = 0.0
    print(f"{'Material / Subsistema':<25} | {'Volume (m³)':<12} | {'Fator (kg/m³)':<15} | {'Emissão (ton CO2e)'}")
    print("-" * 75)

    for mat, vol in [("concreto", volumes["concreto"]), ("alvenaria", volumes["alvenaria"]), ("asfalto", volumes["asfalto"])]:
        factor = CARBON_FACTORS.get(mat, 300.0)
        emiss_kg = vol * factor
        emiss_ton = emiss_kg / 1000.0
        total_co2 += emiss_ton
        print(f"{mat.capitalize():<25} | {vol:<12.2f} | {factor:<15.1f} | {emiss_ton:,.2f}")

    print("-" * 75)
    print(f"EMISSÃO TOTAL ESTIMADA: {total_co2:,.2f} toneladas de CO2e\n")
    return 0


def run_kpi_calc(args):
    """Calcula índices de desempenho físico-financeiro (EVM) e produtividade."""
    pv = args.pv
    ev = args.ev
    ac = args.ac

    spi = ev / pv if pv > 0 else 1.0
    cpi = ev / ac if ac > 0 else 1.0
    sv = ev - pv
    cv = ev - ac

    print("\n" + "="*50)
    print("ANÁLISE DE DESEMPENHO E KPIs DE OBRA (EVM)")
    print("="*50)
    print(f"Valor Planejado (PV):   R$ {pv:,.2f}")
    print(f"Valor Agregado (EV):    R$ {ev:,.2f}")
    print(f"Custo Real (AC):        R$ {ac:,.2f}")
    print("-" * 50)
    print(f"Variação de Prazo (SV): R$ {sv:,.2f} -> {'Adiantado' if sv >= 0 else 'Atrasado'}")
    print(f"Variação de Custo (CV): R$ {cv:,.2f} -> {'Abaixo do Orçamento' if cv >= 0 else 'Estouro de Custo'}")
    print(f"Índice de Prazo (SPI):  {spi:.3f} ({'No prazo/Adiantado' if spi >= 1.0 else 'Atraso crítico' if spi < 0.9 else 'Atenção'})")
    print(f"Índice de Custo (CPI):  {cpi:.3f} ({'Econômico' if cpi >= 1.0 else 'Prejuízo/Estouro'})")
    print("="*50 + "\n")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Pipeline DDC (Data-Driven Construction) para Engenharia Civil.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # ifc-qto
    p_ifc = subparsers.add_parser("ifc-qto", help="Extração estruturada de quantitativos (QTO) de modelo IFC")
    p_ifc.add_argument("input", help="Caminho do arquivo IFC")
    p_ifc.add_argument("--out", "-o", help="Caminho de saída (.xlsx ou .json)")
    p_ifc.set_defaults(func=run_ifc_qto)

    # dwg-qto
    p_dwg = subparsers.add_parser("dwg-qto", help="Extração de blocos e comprimentos de camadas de DXF/CAD")
    p_dwg.add_argument("input", help="Caminho do arquivo DXF")
    p_dwg.add_argument("--out", "-o", help="Caminho de saída (.json)")
    p_dwg.set_defaults(func=run_dwg_qto)

    # ids-check
    p_ids = subparsers.add_parser("ids-check", help="Auditoria de conformidade de propriedades BIM (IDS)")
    p_ids.add_argument("input", help="Caminho do arquivo IFC")
    p_ids.set_defaults(func=run_ids_check)

    # co2-calc
    p_co2 = subparsers.add_parser("co2-calc", help="Cálculo de carbono incorporado por volume de materiais")
    p_co2.add_argument("--concreto", type=float, default=0.0, help="Volume de concreto em m³")
    p_co2.add_argument("--alvenaria", type=float, default=0.0, help="Volume de alvenaria em m³")
    p_co2.add_argument("--aco", type=float, default=0.0, help="Volume de aço em m³")
    p_co2.add_argument("--asfalto", type=float, default=0.0, help="Volume de asfalto (CBUQ) em m³")
    p_co2.set_defaults(func=run_co2_calc)

    # kpi-calc
    p_kpi = subparsers.add_parser("kpi-calc", help="Cálculo de índices SPI, CPI, SV, CV (EVM)")
    p_kpi.add_argument("--pv", type=float, required=True, help="Valor Planejado (Planned Value)")
    p_kpi.add_argument("--ev", type=float, required=True, help="Valor Agregado (Earned Value)")
    p_kpi.add_argument("--ac", type=float, required=True, help="Custo Real (Actual Cost)")
    p_kpi.set_defaults(func=run_kpi_calc)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
