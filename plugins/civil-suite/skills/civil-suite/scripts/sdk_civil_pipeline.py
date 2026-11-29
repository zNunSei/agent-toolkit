#!/usr/bin/env python3
"""
Headless civil engineering pipeline using Antigravity SDK + FreeLLMAPI + civil-suite.
Processes a target file/folder (DWG/IFC/CSV/DXF) and writes a structured technical report.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

LLM_ROUTER_SCRIPTS = Path(__file__).resolve().parents[2] / "llm-router" / "scripts"
sys.path.insert(0, str(LLM_ROUTER_SCRIPTS))

from sdk_agent import run_sdk_agent  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run headless civil-suite SDK pipeline.")
    parser.add_argument("target", help="Arquivo ou pasta de projeto (IFC, CSV, DWG, DXF)")
    parser.add_argument("--task", "-t", required=True, help="Tarefa de engenharia (ex: extrair quantitativos, gerar memorial)")
    parser.add_argument("--out", "-o", default=None, help="Arquivo Markdown de saída (opcional)")
    parser.add_argument("--model", "-m", default="smart", help="Modelo FreeLLMAPI (smart|fast)")
    args = parser.parse_args()

    target_path = Path(args.target).resolve()
    prompt = (
        f"Analise o alvo '{target_path}' usando a skill civil-suite. "
        f"Tarefa: {args.task}. "
        "Retorne resumo técnico objetivo em português (padrão human-writer) com tabelas e valores verificados."
    )

    result = asyncio.run(
        run_sdk_agent(
            prompt=prompt,
            model=args.model,
            workspace=str(target_path if target_path.is_dir() else target_path.parent),
            skills=["civil-suite", "human-writer"],
            allow_write=False,
        )
    )

    if args.out:
        Path(args.out).write_text(result["text"], encoding="utf-8")
        print(f"Relatório salvo em: {args.out}")
    else:
        print(result["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
