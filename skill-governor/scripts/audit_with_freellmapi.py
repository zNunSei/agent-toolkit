#!/usr/bin/env python3
"""
SkillSpector + FreeLLMAPI Semantic Reviewer Wrapper.
Executes deterministic static inspection with NVIDIA SkillSpector (--no-llm),
then delegates the semantic deep review to the local FreeLLMAPI router
(using Headroom + RTK + Caveman stacked compression and Smart/Coding model)
to eliminate cloud API quota consumption.
"""

import os
import re
import sys
import json
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")
VERDICT_RE = re.compile(r"verdict[^A-Za-z\n]{0,12}(APPROVE|MANUAL_REVIEW_REQUIRED|BLOCKED|CAUTION|REJECT)\b", re.I)

SEMANTIC_AUDIT_PROMPT_TEMPLATE = """
You are an expert AI Agent Security Auditor.
Analyze the following NVIDIA SkillSpector static scan report alongside the target skill's SKILL.md.

Static Report:
```json
{static_report}
```

Target SKILL.md Content:
```markdown
{skill_md}
```

Evaluate the skill along two independent review lines:
1. Deterministic static patterns & flagged rule IDs.
2. Semantic intent, permission fit, hidden behaviors, untrusted command executions, network access, and user control.

Deliver your final audit in clear, structured Markdown:
- **Verdict**: [APPROVE | MANUAL_REVIEW_REQUIRED | BLOCKED]
- **Risk Score / Summary**: Brief assessment of severity and justification.
- **Key Findings & Evidence**: Specific files, tools, or lines requiring attention.
- **Recommendations**: Concrete remediation steps or sandbox precautions.
"""

def parse_verdict(text: str) -> str:
    """Extract deterministic audit verdict from semantic review output."""
    matches = [m.upper() for m in VERDICT_RE.findall(text or "")]
    if any(v in ("BLOCKED", "REJECT") for v in matches):
        return "BLOCKED"
    if any(v in ("MANUAL_REVIEW_REQUIRED", "CAUTION") for v in matches):
        return "MANUAL_REVIEW_REQUIRED"
    if "APPROVE" in matches:
        return "APPROVE"
    return "UNKNOWN"


def main():
    parser = argparse.ArgumentParser(description="Audit an AI agent skill using SkillSpector + FreeLLMAPI router.")
    parser.add_argument("target", help="Path to skill directory or skill bundle.")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart/coding).")
    parser.add_argument("--output", help="Optional path to save review report.")
    args = parser.parse_args()

    target_path = Path(args.target).resolve()
    if not target_path.exists():
        print(f"Error: Target path does not exist: {target_path}", file=sys.stderr)
        sys.exit(1)

    print(f"[1/3] Running NVIDIA SkillSpector static scan on {target_path}...")
    try:
        proc = subprocess.run(
            ["skillspector", "scan", str(target_path), "--no-llm", "--format", "json"],
            capture_output=True,
            text=True,
            check=False
        )
    except OSError as exc:
        print(f"Error: Failed to execute skillspector: {exc}", file=sys.stderr)
        sys.exit(2)

    static_report = proc.stdout.strip()
    try:
        json.loads(static_report)
    except json.JSONDecodeError as exc:
        err_msg = proc.stderr.strip() or static_report or f"exit code {proc.returncode}"
        print(f"Error: SkillSpector failed to produce valid JSON ({exc}): {err_msg}", file=sys.stderr)
        sys.exit(2)

    # Read SKILL.md if present
    skill_md_path = target_path / "SKILL.md" if target_path.is_dir() else target_path
    skill_md_content = ""
    if skill_md_path.exists() and skill_md_path.is_file():
        skill_md_content = skill_md_path.read_text(encoding="utf-8", errors="ignore")
    else:
        skill_md_content = "(SKILL.md not found or target is a raw file/archive)"

    print("[2/3] Preparing semantic evaluation prompt and compressing context...")
    prompt_content = SEMANTIC_AUDIT_PROMPT_TEMPLATE.format(
        static_report=static_report,
        skill_md=skill_md_content
    )

    import tempfile
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False, suffix=".md") as tf:
        tf.write(prompt_content)
        temp_prompt_file = tf.name

    if not ROUTER_SCRIPT.exists():
        print(f"Error: Router script not found at {ROUTER_SCRIPT}", file=sys.stderr)
        sys.exit(2)

    print(f"[3/3] Delegating semantic audit to FreeLLMAPI ({args.model}) with stacked compression...")
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--compress", "stacked",
        "--prompt", "Analyze the security audit report and SKILL.md provided in the context file.",
        "--file", temp_prompt_file
    ]

    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        output = res.stdout.strip()
    finally:
        try:
            os.remove(temp_prompt_file)
        except OSError as exc:
            print(f"Warning: could not remove temp file {temp_prompt_file}: {exc}", file=sys.stderr)

    if res.returncode != 0 or not output:
        err_msg = res.stderr.strip() or f"exit code {res.returncode}"
        print(f"Error: FreeLLMAPI semantic audit failed: {err_msg}", file=sys.stderr)
        sys.exit(2)

    if args.output:
        out_path = Path(args.output).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Audit report saved to: {out_path}")

    print("\n" + "=" * 60)
    print(output)
    print("=" * 60)

    verdict = parse_verdict(output)
    if verdict != "APPROVE":
        print(f"Audit did not approve skill (verdict={verdict}).", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
