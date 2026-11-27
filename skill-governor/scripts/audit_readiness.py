#!/usr/bin/env python3
"""
audit_readiness.py - MetaHarness-inspired Agent Environment Readiness Auditor.
Scores the health and readiness of the local AI agent ecosystem (0-100).

Checks:
1. Local LLM Infrastructure (FreeLLMAPI on port 3001)
2. Memory & Context Engine (Claude-Mem on port 37775)
3. Core Runtimes & Dev Tools (Python, Rust/Cargo, Node, Bun, Git, RTK)
4. Skills & Symlink Integrity (~/.gemini/skills junctions)
5. Quality & Anti-Slop Linters (human-writer, code-minimalist)

Usage:
    python audit_readiness.py [--json] [--verbose]
"""

import sys
import json
import socket
import argparse
import subprocess
import urllib.request
import urllib.error
from pathlib import Path

def is_port_open(host: str, port: int, timeout: float = 0.8) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def check_cli(cmd: list[str]) -> tuple[bool, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            return True, proc.stdout.strip().splitlines()[0] if proc.stdout else "OK"
        return False, proc.stderr.strip().splitlines()[0] if proc.stderr else f"Exit code {proc.returncode}"
    except Exception as e:
        return False, str(e)

def audit_llm_infra(auto_start: bool = False) -> dict:
    score = 0
    max_score = 25
    details = {}

    # 1. Port 3001
    port_open = is_port_open("127.0.0.1", 3001)
    if not port_open and auto_start:
        ensure_script = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\ensure_freellmapi.py")
        if ensure_script.exists():
            subprocess.run([sys.executable, str(ensure_script)], capture_output=True, timeout=15)
            port_open = is_port_open("127.0.0.1", 3001)

    if port_open:
        score += 10
        details["port_3001"] = {"status": "PASS", "info": "Listening on http://127.0.0.1:3001"}
    else:
        details["port_3001"] = {"status": "FAIL", "info": "Port 3001 not listening (FreeLLMAPI stopped)"}

    # 2. .env configuration
    env_path = Path(r"C:\Projetos\agent-toolkit\FreeLLMAPI\.env")
    if env_path.exists() and "FREELLMAPI_API_KEY=" in env_path.read_text(encoding="utf-8", errors="ignore"):
        score += 8
        details["env_key"] = {"status": "PASS", "info": "FREELLMAPI_API_KEY configured in .env"}
    else:
        details["env_key"] = {"status": "WARN", "info": "API key missing or .env not found"}

    # 3. HTTP endpoint ping
    if port_open:
        try:
            req = urllib.request.Request("http://127.0.0.1:3001/v1/models", headers={"User-Agent": "AgentReadinessAuditor/1.0"})
            with urllib.request.urlopen(req, timeout=1.5) as resp:
                if resp.status == 200:
                    score += 7
                    details["http_ping"] = {"status": "PASS", "info": "Endpoint /v1/models responded HTTP 200"}
                else:
                    details["http_ping"] = {"status": "WARN", "info": f"HTTP {resp.status}"}
        except Exception as e:
            details["http_ping"] = {"status": "WARN", "info": f"Ping failed: {e}"}
    else:
        details["http_ping"] = {"status": "SKIPPED", "info": "Server not running"}

    return {"category": "Local LLM Infrastructure", "score": score, "max_score": max_score, "details": details}

def audit_memory_engine() -> dict:
    score = 0
    max_score = 20
    details = {}

    # 1. Port 37775 (Claude-Mem daemon)
    port_open = is_port_open("127.0.0.1", 37775)
    if port_open:
        score += 12
        details["port_37775"] = {"status": "PASS", "info": "Claude-Mem worker listening on port 37775"}
    else:
        details["port_37775"] = {"status": "WARN", "info": "Worker port 37775 offline (starts on demand)"}

    # 2. Bank memory repository
    bank_dir = Path(r"C:\Projetos\bank-memory")
    if bank_dir.exists() and bank_dir.is_dir():
        score += 8
        details["bank_memory"] = {"status": "PASS", "info": f"Persistent store active at {bank_dir}"}
    else:
        details["bank_memory"] = {"status": "WARN", "info": "bank-memory directory not found"}

    return {"category": "Memory & Context Engine", "score": score, "max_score": max_score, "details": details}

def audit_runtimes() -> dict:
    score = 0
    max_score = 20
    details = {}

    tools = [
        ("Python", ["python", "--version"], 4),
        ("Cargo/Rust", ["cargo", "--version"], 4),
        ("Node.js", ["node", "--version"], 4),
        ("Git", ["git", "--version"], 4),
        ("Bun", ["bun", "--version"], 2),
        ("RTK", ["rtk", "--version"], 2),
    ]

    for name, cmd, pts in tools:
        ok, out = check_cli(cmd)
        if ok:
            score += pts
            details[name] = {"status": "PASS", "info": out}
        else:
            details[name] = {"status": "WARN" if pts <= 2 else "FAIL", "info": out}

    return {"category": "Core Runtimes & Dev Tools", "score": score, "max_score": max_score, "details": details}

def audit_skills_integrity() -> dict:
    score = 0
    max_score = 20
    details = {}

    essential_skills = [
        "llm-router",
        "skill-governor",
        "code-minimalist",
        "code-graph",
        "design-suite",
        "office-suite",
        "civil-suite",
        "human-writer",
        "memory-engine",
        "token-compressor",
    ]

    skills_dir = Path(r"C:\Users\Cassio\.gemini\skills")
    if not skills_dir.exists():
        details["skills_dir"] = {"status": "FAIL", "info": "Directory ~/.gemini/skills missing"}
        return {"category": "Skills & Symlink Integrity", "score": 0, "max_score": max_score, "details": details}

    valid_count = 0
    for s in essential_skills:
        p = skills_dir / s
        if p.exists():
            valid_count += 1
            details[s] = {"status": "PASS", "info": "Linked and target exists"}
        else:
            details[s] = {"status": "WARN", "info": "Link or skill directory missing"}

    pct = valid_count / len(essential_skills)
    score = round(pct * max_score)

    return {"category": "Skills & Symlink Integrity", "score": score, "max_score": max_score, "details": details}

def audit_linters_and_quality() -> dict:
    score = 0
    max_score = 15
    details = {}

    # 1. human-writer check_ai_slop.py
    slop_linter = Path(r"C:\Projetos\agent-toolkit\human-writer\scripts\check_ai_slop.py")
    if slop_linter.exists():
        score += 8
        details["human_writer_linter"] = {"status": "PASS", "info": "check_ai_slop.py available"}
    else:
        details["human_writer_linter"] = {"status": "FAIL", "info": "check_ai_slop.py missing"}

    # 2. code-minimalist graph audit
    ponytail_audit = Path(r"C:\Projetos\agent-toolkit\code-minimalist\scripts\ponytail_graph_audit.py")
    if ponytail_audit.exists():
        score += 7
        details["code_minimalist_audit"] = {"status": "PASS", "info": "ponytail_graph_audit.py available"}
    else:
        details["code_minimalist_audit"] = {"status": "WARN", "info": "ponytail_graph_audit.py missing"}

    return {"category": "Quality & Anti-Slop Linters", "score": score, "max_score": max_score, "details": details}

def main():
    parser = argparse.ArgumentParser(description="Audit local agent environment readiness (0-100).")
    parser.add_argument("--json", action="store_true", help="Output raw JSON format.")
    parser.add_argument("--verbose", "-v", action="store_true", help="Include detailed check logs.")
    parser.add_argument("--auto-start", action="store_true", help="Attempt to auto-start stopped services (FreeLLMAPI).")
    args = parser.parse_args()

    categories = [
        audit_llm_infra(auto_start=args.auto_start),
        audit_memory_engine(),
        audit_runtimes(),
        audit_skills_integrity(),
        audit_linters_and_quality(),
    ]

    total_score = sum(c["score"] for c in categories)
    max_total = sum(c["max_score"] for c in categories)

    grade = "A+" if total_score >= 95 else "A" if total_score >= 85 else "B" if total_score >= 70 else "C" if total_score >= 50 else "F"

    if args.json:
        report = {
            "readiness_score": total_score,
            "max_score": max_total,
            "grade": grade,
            "categories": categories,
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print("=" * 68)
    print("      METAHARNESS AGENT READINESS SCORECARD - ANTIGRAVITY ECOSYSTEM")
    print("=" * 68)
    print(f" Pontuação Geral : {total_score}/{max_total} (Classificação: {grade})")
    print("-" * 68)

    for cat in categories:
        bar_len = 15
        filled = int((cat["score"] / cat["max_score"]) * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f" [{bar}] {cat['score']:02d}/{cat['max_score']:02d} | {cat['category']}")
        if args.verbose or total_score < 90:
            for item, data in cat["details"].items():
                icon = "✓" if data["status"] == "PASS" else "!" if data["status"] == "WARN" else "✗"
                print(f"    {icon} {item:<22}: {data['info']}")

    print("=" * 68)
    if total_score >= 85:
        print("✓ Ambiente pronto para orquestração autônoma de alta performance.")
    else:
        print("! Recomenda-se ajustar os componentes marcados com aviso/falha acima.")

    return 0

if __name__ == "__main__":
    sys.exit(main())
