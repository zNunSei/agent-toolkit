#!/usr/bin/env python3
r"""
run_skill_evals.py - Declarative Skill Eval Validator & Runner (NotFair-inspired).
Discovers **/evals/evals.json under C:\Agentes\agent-toolkit and validates schema,
parent SKILL.md presence, and unique IDs. Optional --run mode checks adherence via FreeLLMAPI.

Usage:
    python run_skill_evals.py --validate-only [--json]
    python run_skill_evals.py --run --skill limpar [--model fast]
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TOOLKIT_ROOT = Path(r"C:\Agentes\agent-toolkit")
ROUTER_SCRIPT = TOOLKIT_ROOT / "llm-router" / "scripts" / "call_freellmapi.py"
REQUIRED_CASE_KEYS = ("id", "category", "prompt", "expected_output", "expectations")


def discover_eval_files(root: Path, skill_filter: str | None = None) -> list[Path]:
    files = sorted(root.rglob("evals/evals.json"))
    if not skill_filter:
        return files
    return [f for f in files if f.parent.parent.name == skill_filter]


def _check_skill_frontmatter(skill_md: Path, eval_path: Path) -> list[str]:
    """Ensure SKILL.md frontmatter has description and matching name (prevents silent drop)."""
    text = skill_md.read_text(encoding="utf-8", errors="replace")[:800]
    errs: list[str] = []
    if not text.startswith("---"):
        return [f"{eval_path}: {skill_md.name} sem frontmatter YAML"]
    if not re.search(r"^description:\s*\S", text, re.M):
        errs.append(f"{eval_path}: {skill_md.name} sem 'description:' no frontmatter")
    m_name = re.search(r"^name:\s*(\S+)\s*$", text, re.M)
    if m_name and m_name.group(1) != eval_path.parent.parent.name:
        errs.append(
            f"{eval_path}: frontmatter 'name: {m_name.group(1)}' diverge da pasta '{eval_path.parent.parent.name}'"
        )
    return errs


def validate_eval_file(eval_path: Path) -> list[str]:
    errors: list[str] = []
    skill_md = eval_path.parent.parent / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{eval_path}: SKILL.md pai ausente em {skill_md}")
    else:
        errors.extend(_check_skill_frontmatter(skill_md, eval_path))
    try:
        data = json.loads(eval_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{eval_path}: JSON inválido ({exc})"]

    if not isinstance(data, dict) or not data.get("skill_name") or not isinstance(data.get("evals"), list):
        return [f"{eval_path}: chaves obrigatórias 'skill_name' ou 'evals' ausentes/inválidas"]

    seen_ids: set[str] = set()
    for idx, case in enumerate(data["evals"]):
        if not isinstance(case, dict):
            errors.append(f"{eval_path}: eval[{idx}] não é objeto")
            continue
        for key in REQUIRED_CASE_KEYS:
            if key not in case or not case[key]:
                errors.append(f"{eval_path}: eval[{idx}] sem '{key}'")
        cid = str(case.get("id", ""))
        if cid in seen_ids:
            errors.append(f"{eval_path}: id duplicado '{cid}'")
        seen_ids.add(cid)
        if not isinstance(case.get("expectations"), list) or not case.get("expectations"):
            errors.append(f"{eval_path}: eval[{idx}] 'expectations' deve ser lista não vazia")
    return errors


def run_llm_eval(eval_path: Path, model: str) -> dict:
    data = json.loads(eval_path.read_text(encoding="utf-8"))
    skill_text = (eval_path.parent.parent / "SKILL.md").read_text(encoding="utf-8", errors="replace")[:6000]
    cases = data["evals"]
    prompt = (
        f"Você é um auditor de skills. Avalie se a skill '{data['skill_name']}' abaixo cobre todas as "
        f"expectativas dos casos de teste.\n\nSKILL.md:\n{skill_text}\n\nCASOS:\n"
        f"{json.dumps(cases, ensure_ascii=False, indent=2)}\n\n"
        "Responda APENAS JSON: {\"pass\": true|false, \"gaps\": [\"...\"]}"
    )
    proc = subprocess.run(
        [sys.executable, str(ROUTER_SCRIPT), "--model", model, "--compress", "stacked", "--prompt", prompt, "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False, timeout=90,
    )
    if proc.returncode != 0:
        return {"skill": data["skill_name"], "pass": False, "error": proc.stderr.strip()}
    try:
        content = json.loads(proc.stdout).get("content", "{}").strip()
        return {"skill": data["skill_name"], "result": content}
    except json.JSONDecodeError as exc:
        return {"skill": data["skill_name"], "pass": False, "error": str(exc)}


def main() -> int:
    p = argparse.ArgumentParser(description="Validador e executor de evals declarativos de skills.")
    p.add_argument("--root", type=Path, default=TOOLKIT_ROOT)
    p.add_argument("--skill", help="Filtrar por nome da pasta da skill")
    p.add_argument("--validate-only", action="store_true", help="Apenas validar schemas e SKILL.md (padrão)")
    p.add_argument("--run", action="store_true", help="Executar checagem de aderência via FreeLLMAPI")
    p.add_argument("--model", default="fast")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    files = discover_eval_files(args.root.resolve(), args.skill)
    if not files:
        print("Nenhum arquivo evals/evals.json encontrado.", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    for f in files:
        all_errors.extend(validate_eval_file(f))

    if all_errors:
        if args.json:
            print(json.dumps({"status": "failed", "files": len(files), "errors": all_errors}, ensure_ascii=False, indent=2))
        else:
            for err in all_errors:
                print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    if args.run and not args.validate_only:
        results = [run_llm_eval(f, args.model) for f in files]
        print(json.dumps({"status": "ok", "files": len(files), "runs": results}, ensure_ascii=False, indent=2))
        return 0

    if args.json:
        print(json.dumps({"status": "ok", "files": len(files), "validated": [str(f) for f in files]}, ensure_ascii=False, indent=2))
    else:
        print(f"[OK] {len(files)} arquivo(s) evals.json validado(s) sem erros.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
