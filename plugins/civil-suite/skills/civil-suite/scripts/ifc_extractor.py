#!/usr/bin/env python3
"""
Utilitario de inspecao e extracao de quantitativos em modelos BIM (.ifc).
Opera diretamente com IfcOpenShell quando disponivel.
"""

import argparse
import json
import sys
from pathlib import Path

def parse_args():
    parser = argparse.ArgumentParser(description="Extrator de dados e quantitativos IFC")
    parser.add_argument("-i", "--input", required=True, help="Caminho do arquivo .ifc")
    parser.add_argument("--summary", action="store_true", help="Gera contagem resumida de entidades")
    parser.add_argument("--entity", default="", help="Filtra classe IFC especifica (ex: IfcWall, IfcBeam, IfcColumn)")
    parser.add_argument("--json", action="store_true", help="Retorna resultado em JSON")
    return parser.parse_args()

def main():
    args = parse_args()
    ifc_path = Path(args.input)
    if not ifc_path.exists():
        print(f"Erro: Arquivo nao encontrado: {ifc_path}", file=sys.stderr)
        sys.exit(1)

    try:
        import ifcopenshell
        import ifcopenshell.util.element
    except ImportError:
        print("Aviso: 'ifcopenshell' nao esta instalado no ambiente Python atual.")
        print("Para suporte completo a modelos IFC, execute: pip install ifcopenshell")
        print(f"\nRealizando varredura sintatica basica no arquivo: {ifc_path.name}")
        
        # Fallback sintático rápido: conta ocorrências de classes IFC no arquivo de texto
        counts = {}
        with open(ifc_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("#") and "=" in line:
                    rhs = line.split("=")[1].strip()
                    entity_name = rhs.split("(")[0].strip().upper()
                    if entity_name.startswith("IFC"):
                        counts[entity_name] = counts.get(entity_name, 0) + 1
        
        print("\n--- Principais entidades detectadas (Varredura Sintática) ---")
        common = ["IFCWALL", "IFCWALLSTANDARDCASE", "IFCBEAM", "IFCCOLUMN", "IFCSLAB", "IFCDOOR", "IFCWINDOW", "IFCPIPESEGMENT"]
        for c in common:
            if c in counts:
                print(f"- {c}: {counts[c]} elementos")
        return

    # Execução nativa com IfcOpenShell
    model = ifcopenshell.open(str(ifc_path))
    print(f"Arquivo IFC carregado com sucesso: {ifc_path.name}")
    print(f"Esquema IFC: {model.schema}")

    classes = [
        "IfcWall", "IfcBeam", "IfcColumn", "IfcSlab",
        "IfcDoor", "IfcWindow", "IfcPipeSegment", "IfcFooting"
    ]

    if args.summary or not args.entity:
        summary = {}
        print("\n--- Resumo de elementos do modelo ---")
        for cls in classes:
            elements = model.by_type(cls)
            if elements:
                summary[cls] = len(elements)
                print(f"- {cls}: {len(elements)} elementos")
        if args.json:
            print(json.dumps(summary, indent=2))
        return

    # Extrai detalhes de entidade específica
    elements = model.by_type(args.entity)
    print(f"\nExtraindo {len(elements)} elementos da classe '{args.entity}':")
    records = []
    for el in elements:
        psets = ifcopenshell.util.element.get_psets(el)
        vol, area, length = None, None, None
        for pset_name, props in psets.items():
            if "Quantity" in pset_name or "Qto" in pset_name:
                vol = props.get("NetVolume") or props.get("GrossVolume") or vol
                area = props.get("NetSideArea") or props.get("GrossSideArea") or area
                length = props.get("Length") or length

        records.append({
            "GlobalId": el.GlobalId,
            "Nome": el.Name or "Sem nome",
            "Volume_m3": round(vol, 4) if isinstance(vol, (int, float)) else vol,
            "Area_m2": round(area, 4) if isinstance(area, (int, float)) else area,
            "Comprimento_m": round(length, 4) if isinstance(length, (int, float)) else length
        })

    if args.json:
        print(json.dumps(records, indent=2, ensure_ascii=False))
    else:
        for r in records[:20]:
            print(f"- [{r['GlobalId'][:8]}] {r['Nome']}: Vol={r['Volume_m3']} m³, Área={r['Area_m2']} m²")
        if len(records) > 20:
            print(f"... e mais {len(records) - 20} elementos.")

if __name__ == "__main__":
    main()
