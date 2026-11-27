#!/usr/bin/env python3
"""
distill_trajectory.py - Ruflo ReasoningBank-inspired Trajectory Distillation.
Transforms session solutions, bug fixes, and architectural choices into
reusable, permanent memory principles using FreeLLMAPI (zero quota consumption).

Workflow:
  1. INGEST   -> Raw problem summary, error trace, or diff
  2. JUDGE    -> Identifies what failed and what fixed it
  3. DISTILL  -> Extracts 1-2 sentence actionable heuristic via llm-router
  4. CONSOLIDATE -> Appends to bank-memory/trajectories with metadata

Usage:
    python distill_trajectory.py --task "Fix borrow checker in egui list" --solution "Used Arc<RwLock> instead of clone"
    python distill_trajectory.py --context-file "path/to/log.txt" --title "Port conflict resolution"
"""

import sys
import json
import time
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")
BANK_MEMORY_TRAJECTORIES = Path(r"C:\Projetos\bank-memory\trajectories")

PROMPT_TEMPLATE = """You are an expert AI Reasoning Engine.
Analyze the following problem and resolution trajectory:

Problem Context:
{problem}

Resolution Steps / Solution:
{solution}

Distill this into a permanent, high-density reasoning record:
1. "principle": A concise, imperative heuristic (1-2 sentences) stating WHEN and HOW to apply this in future sessions.
2. "root_cause": Brief statement of why the initial approach failed.
3. "key_action": The surgical change that worked.
4. "tags": 3-5 technical tags (e.g. ["rust", "concurrency", "borrow-checker"]).

Output ONLY a valid JSON object matching this schema:
{{
  "principle": "...",
  "root_cause": "...",
  "key_action": "...",
  "tags": ["..."]
}}"""

def distill(problem: str, solution: str, model: str = "smart") -> dict:
    prompt = PROMPT_TEMPLATE.format(problem=problem, solution=solution)
    
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", model,
        "--compress", "stacked",
        "--prompt", prompt,
        "--json"
    ]
    
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Router error: {proc.stderr}")
    
    try:
        data = json.loads(proc.stdout)
        raw_content = data.get("content", "").strip()
        # Clean markdown codeblocks if wrapped
        if raw_content.startswith("```"):
            lines = raw_content.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_content = "\n".join(lines).strip()
        
        parsed = json.loads(raw_content)
        parsed["routed_via"] = data.get("routed_via", "unknown")
        return parsed
    except Exception as e:
        # Fallback heuristic if JSON parsing fails
        return {
            "principle": solution[:200],
            "root_cause": "Unspecified",
            "key_action": solution[:100],
            "tags": ["general"],
            "raw": proc.stdout,
            "error": str(e)
        }

def main():
    parser = argparse.ArgumentParser(description="Distill trajectory into bank-memory (ReasoningBank).")
    parser.add_argument("--task", "-t", help="Description of the task or problem encountered.")
    parser.add_argument("--solution", "-s", help="The solution or fix that worked.")
    parser.add_argument("--context-file", "-f", help="Optional file containing problem/solution context.")
    parser.add_argument("--title", default="unnamed_trajectory", help="Short slug title.")
    parser.add_argument("--model", default="fast", help="Router model (default: fast).")
    args = parser.parse_args()

    problem_text = args.task or ""
    solution_text = args.solution or ""

    if args.context_file:
        cp = Path(args.context_file)
        if cp.exists():
            file_text = cp.read_text(encoding="utf-8", errors="ignore")
            if not problem_text:
                problem_text = file_text[:4000]
            else:
                solution_text = (solution_text + "\n\n" + file_text)[:4000]

    if not problem_text and not solution_text:
        parser.error("Must provide --task and --solution, or --context-file")

    print(f"Distilling trajectory for '{args.title}' via llm-router ({args.model})...")
    result = distill(problem_text, solution_text, model=args.model)

    # Save to bank-memory
    BANK_MEMORY_TRAJECTORIES.mkdir(parents=True, exist_ok=True)
    slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in args.title.lower().replace(" ", "_"))
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = BANK_MEMORY_TRAJECTORIES / f"{timestamp}_{slug}.json"
    
    payload = {
        "title": args.title,
        "timestamp": timestamp,
        "problem": problem_text,
        "solution": solution_text,
        "distilled": result,
    }
    
    out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✓ Trajectory distilled and consolidated into {out_file}")
    print(f"  Heuristic: {result.get('principle')}")
    print(f"  Tags     : {', '.join(result.get('tags', []))}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
