#!/usr/bin/env python3
"""
Headless Antigravity SDK agent runner backed by local FreeLLMAPI (port 3001).
Preserves native Antigravity quota while giving full tool, skill, and budget control.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Optional

from ensure_freellmapi import FREELLMAPI_DIR, is_port_open, start_server

TOOLKIT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = FREELLMAPI_DIR / ".env"


def load_freellmapi_key() -> str:
    """Read FREELLMAPI_API_KEY from tools/freellmapi/.env or environment."""
    if os.environ.get("FREELLMAPI_API_KEY"):
        return os.environ["FREELLMAPI_API_KEY"]
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("FREELLMAPI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError(
        f"FREELLMAPI_API_KEY não encontrada em {ENV_FILE}. Configure o .env antes de iniciar."
    )


async def run_sdk_agent(
    prompt: str,
    model: str = "smart",
    workspace: Optional[str] = None,
    skills: Optional[list[str]] = None,
    allow_write: bool = False,
    max_model_calls: int = 12,
    max_tool_calls: int = 25,
    max_total_tokens: int = 120_000,
    system_instructions: Optional[str] = None,
) -> dict:
    """Run an Antigravity SDK Agent against local FreeLLMAPI and return result metadata."""
    from google.antigravity import Agent, LocalOpenAIAgentConfig, types
    from google.antigravity.hooks import policy

    if not is_port_open(3001) and not start_server():
        raise RuntimeError("Não foi possível iniciar o FreeLLMAPI na porta 3001.")

    api_key = load_freellmapi_key()
    os.environ["OPENAI_API_KEY"] = api_key

    skill_paths = [
        str(TOOLKIT_DIR / s) if (TOOLKIT_DIR / s / "SKILL.md").exists() else s
        for s in (skills or [])
    ] or [str(TOOLKIT_DIR)]

    ws = [str(Path(workspace).resolve())] if workspace else [os.getcwd()]
    policies = [policy.allow_all()] if allow_write else []

    config = LocalOpenAIAgentConfig(
        model=model,
        base_url="http://127.0.0.1:3001/v1",
        api_key=api_key,
        system_instructions=system_instructions or (
            "Seja direto, técnico e objetivo. Siga human-writer e code-minimalist."
        ),
        workspaces=ws,
        skills_paths=skill_paths,
        policies=policies,
        budget_config=types.BudgetConfig(
            max_model_calls=max_model_calls,
            max_tool_calls=max_tool_calls,
            max_total_tokens=max_total_tokens,
        ),
    ).lightweight()

    async with Agent(config=config) as agent:
        response = await agent.chat(prompt)
        text = await response.text()
        return {
            "text": text,
            "model": model,
            "stop_reason": str(getattr(response, "stop_reason", "UNSPECIFIED")),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Antigravity SDK Agent via FreeLLMAPI.")
    parser.add_argument("--prompt", "-p", required=True, help="Prompt para o agente")
    parser.add_argument("--model", "-m", default="smart", help="Modelo do FreeLLMAPI (smart, fast, etc.)")
    parser.add_argument("--workspace", "-w", default=None, help="Diretório de trabalho")
    parser.add_argument("--skill", "-s", action="append", default=[], help="Skill específica do agent-toolkit")
    parser.add_argument("--write", action="store_true", help="Permite escrita/comandos no workspace")
    parser.add_argument("--max-calls", type=int, default=12, help="Limite de chamadas ao modelo")
    parser.add_argument("--json", action="store_true", help="Imprimir saída em JSON")
    args = parser.parse_args()

    result = asyncio.run(
        run_sdk_agent(
            prompt=args.prompt,
            model=args.model,
            workspace=args.workspace,
            skills=args.skill,
            allow_write=args.write,
            max_model_calls=args.max_calls,
        )
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
