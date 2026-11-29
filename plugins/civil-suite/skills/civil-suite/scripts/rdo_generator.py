#!/usr/bin/env python3
"""
Gerador automatizado de Relatorio Diario de Obra (RDO).
Consolida notas soltas de campo em documento pericial e estruturado.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

def parse_args():
    parser = argparse.ArgumentParser(description="Gerador de Relatorio Diario de Obra (RDO)")
    parser.add_argument("--obra", required=True, help="Nome do empreendimento ou contrato")
    parser.add_argument("--data", default=datetime.today().strftime("%d/%m/%Y"), help="Data no formato DD/MM/AAAA")
    parser.add_argument("--numero", default="001", help="Numero sequencial do RDO")
    parser.add_argument("--clima-manha", default="Sol / Praticavel", help="Condicao climatica da manha")
    parser.add_argument("--clima-tarde", default="Sol / Praticavel", help="Condicao climatica da tarde")
    parser.add_argument("--efetivo", default="", help="Efetivo no formato funcao:qtd (ex: 'Mestre:1,Pedreiro:4,Servente:6')")
    parser.add_argument("--equipamentos", default="", help="Equipamentos no formato nome:horas_ativas:horas_paradas (ex: 'Escavadeira:6:2')")
    parser.add_argument("--servicos", nargs="*", default=[], help="Lista de servicos executados")
    parser.add_argument("--ocorrencias", default="Sem ocorrencias impeditivas no periodo.", help="Ocorrencias ou vistorias")
    parser.add_argument("--rt", default="Engenheiro Residente", help="Nome do responsavel tecnico")
    parser.add_argument("--crea", default="CREA/UF 000000", help="Registro profissional CREA/CAU")
    parser.add_argument("-o", "--output", default="", help="Caminho do arquivo Markdown de saida")
    parser.add_argument("--json", action="store_true", help="Retorna saida no formato JSON")
    return parser.parse_args()

def main():
    args = parse_args()
    
    # Processa equipes
    equipes = []
    total_efetivo = 0
    if args.efetivo:
        for item in args.efetivo.split(","):
            if ":" in item:
                parts = item.strip().split(":")
                funcao = parts[0].strip()
                try:
                    qtd = int(parts[1].strip())
                except ValueError:
                    qtd = 1
                equipes.append({"funcao": funcao, "quantidade": qtd})
                total_efetivo += qtd

    # Processa equipamentos
    equips = []
    if args.equipamentos:
        for item in args.equipamentos.split(","):
            parts = [p.strip() for p in item.split(":")]
            if len(parts) >= 3:
                equips.append({
                    "equipamento": parts[0],
                    "horas_ativas": parts[1],
                    "horas_paradas": parts[2]
                })
            elif len(parts) == 2:
                equips.append({
                    "equipamento": parts[0],
                    "horas_ativas": parts[1],
                    "horas_paradas": "0"
                })

    servicos_list = args.servicos if args.servicos else ["Servicos preliminares de rotina."]

    if args.json:
        data = {
            "obra": args.obra,
            "data": args.data,
            "numero_rdo": args.numero,
            "clima": {"manha": args.clima_manha, "tarde": args.clima_tarde},
            "efetivo": equipes,
            "total_efetivo": total_efetivo,
            "equipamentos": equips,
            "servicos": servicos_list,
            "ocorrencias": args.ocorrencias,
            "rt": {"nome": args.rt, "crea": args.crea}
        }
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return

    # Gera Markdown estruturado
    md = []
    md.append(f"# Relatório diário de obra — RDO nº {args.numero}")
    md.append(f"**Obra:** {args.obra}  ")
    md.append(f"**Data:** {args.data}  ")
    md.append(f"**Responsável técnico:** {args.rt} — {args.crea}\n")
    md.append("---\n")
    
    md.append("### 1. Condições climáticas")
    md.append("| Período | Condição | Impacto no canteiro |")
    md.append("| :--- | :--- | :--- |")
    md.append(f"| Manhã | {args.clima_manha} | {'Praticável' if 'praticavel' in args.clima_manha.lower() or 'sol' in args.clima_manha.lower() else 'Restrição'} |")
    md.append(f"| Tarde | {args.clima_tarde} | {'Praticável' if 'praticavel' in args.clima_tarde.lower() or 'sol' in args.clima_tarde.lower() else 'Restrição'} |\n")

    md.append("### 2. Mão de obra presente")
    if equipes:
        md.append("| Função | Quantidade alocada |")
        md.append("| :--- | :--- |")
        for eq in equipes:
            md.append(f"| {eq['funcao']} | {eq['quantidade']} |")
        md.append(f"| **Total geral** | **{total_efetivo} colaboradores** |\n")
    else:
        md.append("*Nenhum colaborador registrado especificamente.*\n")

    md.append("### 3. Equipamentos mecânicos")
    if equips:
        md.append("| Equipamento | Horas ativas | Horas paradas |")
        md.append("| :--- | :--- | :--- |")
        for eq in equips:
            md.append(f"| {eq['equipamento']} | {eq['horas_ativas']} h | {eq['horas_paradas']} h |")
        md.append("")
    else:
        md.append("*Operações predominantemente manuais no dia.*\n")

    md.append("### 4. Frentes de serviço executadas")
    for idx, s in enumerate(servicos_list, 1):
        md.append(f"{idx}. {s}")
    md.append("")

    md.append("### 5. Ocorrências e inspeções")
    md.append(f"- {args.ocorrencias}\n")

    md.append("---\n")
    md.append("_____________________________________________")
    md.append(f"{args.rt} ({args.crea})")

    content = "\n".join(md)
    if args.output:
        Path(args.output).write_text(content, encoding="utf-8")
        print(f"RDO nº {args.numero} salvo em: {args.output}")
    else:
        print(content)

if __name__ == "__main__":
    main()
