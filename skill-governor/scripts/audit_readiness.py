#!/usr/bin/env python3
"""
audit_readiness.py - MetaHarness-inspired Agent Environment Readiness Auditor.
Scores the health and readiness of the local AI agent ecosystem (0-100).

Checks:
1. Local LLM Infrastructure (FreeLLMAPI on port 3001)
2. Memory & Context Engine (bank-memory L0/L1/L2 & ReasoningBank)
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

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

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
        ensure_script = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\ensure_freellmapi.py")
        if ensure_script.exists():
            try:
                subprocess.run([sys.executable, str(ensure_script)], capture_output=True, timeout=15, check=False)
            except subprocess.TimeoutExpired:
                details["auto_start"] = {"status": "WARN", "info": "ensure_freellmapi.py timed out after 15s"}
            port_open = is_port_open("127.0.0.1", 3001)

    if port_open:
        score += 10
        details["port_3001"] = {"status": "PASS", "info": "Listening on http://127.0.0.1:3001"}
    else:
        details["port_3001"] = {"status": "FAIL", "info": "Port 3001 not listening (FreeLLMAPI stopped)"}

    # 2. .env configuration
    env_path = Path(r"C:\Agentes\tools\freellmapi\.env")
    api_key = ""
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if stripped.startswith("FREELLMAPI_API_KEY="):
                api_key = stripped.split("=", 1)[1].strip().strip('"').strip("'")
                break
    if api_key:
        score += 8
        details["env_key"] = {"status": "PASS", "info": "FREELLMAPI_API_KEY configured in C:\\Agentes\\tools\\freellmapi\\.env"}
    else:
        details["env_key"] = {"status": "WARN", "info": "API key missing or C:\\Agentes\\tools\\freellmapi\\.env not found"}

    # 3. HTTP endpoint ping
    if port_open:
        try:
            headers = {"User-Agent": "AgentReadinessAuditor/1.0"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            req = urllib.request.Request("http://127.0.0.1:3001/v1/models", headers=headers)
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

    # 1. Bank memory repository
    bank_dir = Path(r"C:\Agentes\bank-memory")
    if bank_dir.exists() and bank_dir.is_dir():
        score += 8
        details["bank_memory"] = {"status": "PASS", "info": f"Persistent store active at {bank_dir}"}
    else:
        details["bank_memory"] = {"status": "FAIL", "info": "bank-memory directory not found"}

    # 2. L0/L1 progressive indexes
    l0 = bank_dir / ".abstract.md"
    l1 = bank_dir / ".overview.md"
    if l0.exists() and l1.exists():
        score += 6
        details["l0_l1_indexes"] = {"status": "PASS", "info": "L0 (.abstract.md) and L1 (.overview.md) indexes present"}
    else:
        details["l0_l1_indexes"] = {"status": "WARN", "info": "L0/L1 indexes missing (run 'ecosystem index-memory')"}

    # 3. Free memory scripts (index + ReasoningBank distillation)
    scripts_dir = Path(r"C:\Agentes\agent-toolkit\memory-engine\scripts")
    if (scripts_dir / "index_memory_tiers.py").exists() and (scripts_dir / "distill_trajectory.py").exists():
        score += 6
        details["memory_scripts"] = {"status": "PASS", "info": "index_memory_tiers.py and distill_trajectory.py ready"}
    else:
        details["memory_scripts"] = {"status": "FAIL", "info": "Missing memory-engine scripts"}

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
        "civil-infra",
        "human-writer",
        "memory-engine",
        "token-compressor",
    ]

    skills_json = Path.home() / ".gemini" / "config" / "skills.json"
    legacy_dir = Path.home() / ".gemini" / "skills"
    if legacy_dir.exists():
        details["legacy_skills_dir"] = {"status": "WARN", "info": "Deprecated ~/.gemini/skills exists; run 'ecosystem setup'"}

    duplicate_reach = Path.home() / ".agents" / "skills" / "agent-reach"
    if duplicate_reach.exists():
        details["duplicate_agent_reach"] = {
            "status": "WARN",
            "info": "Duplicate ~/.agents/skills/agent-reach exists (covered by web-extractor)",
        }

    if not skills_json.exists():
        details["skills_json"] = {"status": "FAIL", "info": "Missing ~/.gemini/config/skills.json (run 'ecosystem setup')"}
        return {"category": "Skills & Contract Integrity", "score": 0, "max_score": max_score, "details": details}

    try:
        registered_paths = {
            Path(e["path"]).name for e in json.loads(skills_json.read_text(encoding="utf-8-sig")).get("entries", [])
            if isinstance(e, dict) and e.get("path")
        }
    except Exception as exc:
        details["skills_json"] = {"status": "FAIL", "info": f"Invalid JSON in skills.json: {exc}"}
        return {"category": "Skills & Contract Integrity", "score": 0, "max_score": max_score, "details": details}

    toolkit_dir = Path(r"C:\Agentes\agent-toolkit")
    plugin_skills: dict[str, str] = {}
    plugins_json = Path.home() / ".gemini" / "config" / "plugins.json"
    if plugins_json.exists():
        try:
            for entry in json.loads(plugins_json.read_text(encoding="utf-8-sig")).get("entries", []):
                if not isinstance(entry, dict) or not entry.get("path"):
                    continue
                root = Path(entry["path"])
                if not root.exists():
                    continue
                for plugin_dir in root.iterdir():
                    if plugin_dir.is_dir() and (plugin_dir / "plugin.json").exists():
                        skills_dir = plugin_dir / "skills"
                        if skills_dir.exists():
                            for skill_dir in skills_dir.iterdir():
                                if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                                    plugin_skills[skill_dir.name] = plugin_dir.name
        except Exception:
            pass

    valid_count = 0
    for s in essential_skills:
        skill_md = toolkit_dir / s / "SKILL.md"
        if s in registered_paths and skill_md.exists():
            valid_count += 1
            details[s] = {"status": "PASS", "info": "Registered in skills.json and SKILL.md present"}
        elif s in plugin_skills:
            valid_count += 1
            details[s] = {"status": "PASS", "info": f"Bundled in local plugin '{plugin_skills[s]}' (plugins.json) and SKILL.md present"}
        else:
            details[s] = {"status": "WARN", "info": "Missing in skills.json/plugins.json or SKILL.md"}

    pct = valid_count / len(essential_skills)
    score = round(pct * max_score)

    return {"category": "Skills & Contract Integrity", "score": score, "max_score": max_score, "details": details}

def audit_linters_and_quality() -> dict:
    score = 0
    max_score = 15
    details = {}

    # 1. human-writer check_ai_slop.py
    slop_linter = Path(r"C:\Agentes\agent-toolkit\human-writer\scripts\check_ai_slop.py")
    if slop_linter.exists():
        score += 4
        details["human_writer_linter"] = {"status": "PASS", "info": "check_ai_slop.py available"}
    else:
        details["human_writer_linter"] = {"status": "FAIL", "info": "check_ai_slop.py missing"}

    # 2. code-minimalist quality ratchet + graph audit
    ratchet_script = Path(r"C:\Agentes\agent-toolkit\code-minimalist\scripts\quality_ratchet.py")
    if ratchet_script.exists():
        score += 4
        details["quality_ratchet"] = {"status": "PASS", "info": "quality_ratchet.py available"}
    else:
        details["quality_ratchet"] = {"status": "WARN", "info": "quality_ratchet.py missing"}

    # 3. PreToolUse safety hook + Antigravity hooks JSON validation (ag-kit doctor pattern)
    safety_hook = Path(r"C:\Agentes\agent-toolkit\skill-governor\scripts\validate_tool_call.py")
    hooks_files = [
        Path.home() / ".gemini" / "config" / "hooks.json",
        Path(r"C:\Agentes\agent-toolkit\.agents\hooks.json"),
    ]
    hooks_ok = safety_hook.exists()
    for hf in hooks_files:
        if hf.exists():
            try:
                json.loads(hf.read_text(encoding="utf-8-sig"))
            except Exception as exc:
                hooks_ok = False
                details[f"json:{hf.name}"] = {"status": "FAIL", "info": f"Invalid JSON in {hf}: {exc}"}
    if hooks_ok:
        score += 4
        details["pretooluse_safety"] = {"status": "PASS", "info": "validate_tool_call.py present and hooks.json valid"}
    else:
        details["pretooluse_safety"] = {"status": "WARN", "info": "Safety hook missing or hooks.json invalid"}

    # 4. Placeholder scan in MCP config files (read-only)
    mcp_candidates = [
        Path.home() / ".gemini" / "antigravity" / "mcp_config.json",
        Path.home() / ".gemini" / "config" / "mcp_config.json",
    ]
    placeholder_hits = []
    for mcp_file in mcp_candidates:
        if mcp_file.exists():
            txt = mcp_file.read_text(encoding="utf-8", errors="ignore")
            for marker in ("YOUR_API_KEY", "REPLACE_ME", "<API_KEY>"):
                if marker in txt:
                    placeholder_hits.append(f"{mcp_file.name}:{marker}")
    if not placeholder_hits:
        score += 3
        details["mcp_placeholders"] = {"status": "PASS", "info": "No unresolved API key placeholders in MCP configs"}
    else:
        details["mcp_placeholders"] = {"status": "WARN", "info": f"Unresolved placeholders: {', '.join(placeholder_hits)}"}

    # 5. AGENTS.md size budget guard (Antigravity 24 KB per-file limit)
    agents_md = Path(r"C:\Agentes\AGENTS.md")
    if agents_md.exists():
        size = agents_md.stat().st_size
        kb = size / 1024
        if size <= 18 * 1024:
            details["agents_md_budget"] = {"status": "PASS", "info": f"{size} bytes ({kb:.1f} KB / 24 KB limit)"}
        elif size < 24 * 1024:
            details["agents_md_budget"] = {"status": "WARN", "info": f"{size} bytes ({kb:.1f} KB) approaching 24 KB limit"}
        else:
            score = max(0, score - 2)
            details["agents_md_budget"] = {"status": "FAIL", "info": f"{size} bytes ({kb:.1f} KB) exceeds 24 KB limit"}
    else:
        details["agents_md_budget"] = {"status": "WARN", "info": "C:\\Agentes\\AGENTS.md not found"}

    return {"category": "Quality, Safety & Doctor Checks", "score": score, "max_score": max_score, "details": details}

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
