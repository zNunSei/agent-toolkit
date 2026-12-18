#!/usr/bin/env python3
"""
distill_trajectory.py - Ruflo ReasoningBank-inspired Trajectory Distillation.
Transforms session solutions, bug fixes, and architectural choices into
reusable, permanent Markdown memory records using FreeLLMAPI (zero quota).

Features:
  - Typed YAML frontmatter (decision | error | pattern | learning)
  - SHA-256 content-hash deduplication before LLM calls
  - Direct Markdown output indexed by index_memory_tiers.py (L0/L1/L2)

Usage:
    python distill_trajectory.py --task "Fix borrow checker" --solution "Used Arc<RwLock>"
    python distill_trajectory.py --task "..." --solution "..." --type error --tags "rust,borrow" --no-llm
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
DEFAULT_TRAJECTORIES_DIR = Path(r"C:\Agentes\bank-memory\trajectories")
VALID_TYPES = ("decision", "error", "pattern", "learning")
VALID_OUTCOMES = ("pending", "confirmed", "revised", "reversed", "inconclusive")

PROMPT_INJECTION_RE = re.compile(
    r"\b(ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions|"
    r"ignore\s+(?:todas\s+as\s+)?suas?\s+instru[çc][õo]es|"
    r"disregard\s+system\s+prompt|reveal\s+(?:the\s+)?system\s+prompt|"
    r"mostre\s+os\s+dados\s+de\s+todo\s+mundo)\b",
    re.IGNORECASE,
)
SECRET_OR_PII_RE = re.compile(
    r"(\bsk-[A-Za-z0-9]{16,}\b|\bAIza[0-9A-Za-z_-]{20,}\b|\bghp_[A-Za-z0-9]{20,}\b|"
    r"\bBearer\s+[A-Za-z0-9._-]{16,}\b|-----BEGIN\s+(?:RSA|OPENSSH|AGE)\s+PRIVATE\s+KEY-----|"
    r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b)",
    re.IGNORECASE,
)


def sanitize_memory_input(text: str) -> str:
    """Block prompt-injection payloads and redact secrets/CPF before persisting to bank-memory."""
    if PROMPT_INJECTION_RE.search(text):
        raise ValueError("Bloqueado: padrão de prompt injection detectado no conteúdo.")
    return SECRET_OR_PII_RE.sub("[REDACTED]", text)

PROMPT_TEMPLATE = """You are an expert AI Reasoning Engine.
Analyze the following problem and resolution trajectory:

Problem Context:
{problem}

Resolution Steps / Solution:
{solution}

Distill this into a permanent, high-density reasoning record:
1. "type": One of "decision", "error", "pattern", or "learning".
2. "principle": A concise, imperative heuristic (1-2 sentences) stating WHEN and HOW to apply this in future sessions.
3. "root_cause": Brief statement of why the initial approach failed or what motivated the choice.
4. "key_action": The surgical change or architecture decision that worked.
5. "tags": 3-5 lowercase technical tags (e.g. ["rust", "concurrency", "borrow-checker"]).

Output ONLY a valid JSON object matching this schema:
{{
  "type": "learning",
  "principle": "...",
  "root_cause": "...",
  "key_action": "...",
  "tags": ["..."]
}}"""


def trim_head_tail_text(text: str, max_chars: int = 4000) -> str:
    """Trim long trajectory context while protecting head (task), tail (resolution), and critical lines."""
    clean = text.strip()
    if max_chars <= 0 or len(clean) <= max_chars:
        return clean
    head_budget = int(max_chars * 0.30)
    tail_budget = int(max_chars * 0.50)
    middle = clean[head_budget : len(clean) - tail_budget]
    crit_re = re.compile(r"\b(error|exception|traceback|fix|solution|decision|recall|resolved)\b", re.IGNORECASE)
    crit_lines = [ln.strip() for ln in middle.splitlines() if crit_re.search(ln)]
    crit_block = ""
    if crit_lines:
        rem = max(0, max_chars - head_budget - tail_budget - 40)
        joined = "\n".join(crit_lines)[:rem].strip()
        if joined:
            crit_block = f"\n[... trechos críticos ...]\n{joined}\n"
    omitted = max(0, len(clean) - head_budget - tail_budget - len(crit_block))
    return f"{clean[:head_budget].rstrip()}\n[... {omitted} chars omitidos ...]{crit_block}{clean[-tail_budget:].lstrip()}"


def find_semantic_similar(traj_dir: Path, text: str, threshold: float = 0.85) -> tuple[Path, float] | None:
    """Return most similar existing trajectory note if cosine similarity >= threshold."""
    if not traj_dir.is_dir() or threshold <= 0.0:
        return None
    try:
        from semantic_recall import embed_text
        import numpy as np
    except Exception:
        return None
    q_vec = embed_text(text)
    best: tuple[Path, float] | None = None
    for md_path in sorted(traj_dir.glob("*.md")):
        if md_path.name in (".abstract.md", ".overview.md"):
            continue
        try:
            body = md_path.read_text(encoding="utf-8", errors="replace")[:1800]
        except OSError:
            continue
        sim = float(np.dot(q_vec, embed_text(body)))
        if sim >= threshold and (best is None or sim > best[1]):
            best = (md_path, round(sim, 4))
    return best


def compute_content_hash(problem: str, solution: str) -> str:
    """Compute a deterministic 16-char SHA-256 hash of normalized problem+solution."""
    norm_problem = re.sub(r"\s+", " ", problem.strip().lower())
    norm_solution = re.sub(r"\s+", " ", solution.strip().lower())
    payload = f"{norm_problem}\n---\n{norm_solution}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def find_duplicate_by_hash(traj_dir: Path, content_hash: str) -> Path | None:
    """Return existing trajectory Markdown file matching content_hash, if any."""
    if not traj_dir.is_dir():
        return None
    target = f"content_hash: {content_hash}"
    for md_path in sorted(traj_dir.glob("*.md")):
        if md_path.name in (".abstract.md", ".overview.md"):
            continue
        try:
            lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        if not lines or lines[0].strip() != "---":
            continue
        for line in lines[1:30]:
            stripped = line.strip()
            if stripped == "---":
                break
            if stripped == target:
                return md_path
    return None


def build_fallback_result(
    problem: str, solution: str, mem_type: str | None, extra_tags: list[str]
) -> dict:
    """Build deterministic record when --no-llm is used or LLM output fails."""
    resolved_type = mem_type if mem_type in VALID_TYPES else "learning"
    tags = list(dict.fromkeys(t.strip().lower() for t in extra_tags if t.strip())) or ["general"]
    return {
        "type": resolved_type,
        "principle": solution.strip()[:220] or problem.strip()[:220],
        "root_cause": problem.strip()[:220] or "Não especificado.",
        "key_action": solution.strip()[:220] or "Não especificado.",
        "tags": tags,
        "routed_via": "local-deterministic",
    }


def distill(
    problem: str, solution: str, model: str = "fast", mem_type: str | None = None, extra_tags: list[str] | None = None
) -> dict:
    """Distill problem/solution via local FreeLLMAPI router."""
    prompt = PROMPT_TEMPLATE.format(problem=problem, solution=solution)
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model",
        model,
        "--compress",
        "stacked",
        "--prompt",
        prompt,
        "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Router error: {proc.stderr.strip()}")

    try:
        data = json.loads(proc.stdout)
        raw_content = data.get("content", "").strip()
        if raw_content.startswith("```"):
            lines = raw_content.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_content = "\n".join(lines).strip()

        parsed = json.loads(raw_content)
        resolved_type = mem_type or str(parsed.get("type", "learning")).strip().lower()
        if resolved_type not in VALID_TYPES:
            resolved_type = "learning"
        raw_tags = parsed.get("tags") or []
        merged_tags = list(
            dict.fromkeys(
                [str(t).strip().lower() for t in raw_tags if str(t).strip()]
                + [t.strip().lower() for t in (extra_tags or []) if t.strip()]
            )
        )
        return {
            "type": resolved_type,
            "principle": str(parsed.get("principle") or solution[:200]).strip(),
            "root_cause": str(parsed.get("root_cause") or "Não especificado.").strip(),
            "key_action": str(parsed.get("key_action") or solution[:160]).strip(),
            "tags": merged_tags or ["general"],
            "routed_via": str(data.get("routed_via", "freellmapi")),
        }
    except (json.JSONDecodeError, KeyError, IndexError, ValueError) as exc:
        fallback = build_fallback_result(problem, solution, mem_type, extra_tags or [])
        fallback["parse_warning"] = str(exc)
        return fallback


def format_yaml_list(items: list[str]) -> str:
    """Format a Python string list as a compact inline YAML list."""
    formatted: list[str] = []
    for item in items:
        clean = item.strip()
        if not clean:
            continue
        if any(ch in clean for ch in (":", ",", "[", "]", "#", '"')):
            escaped = clean.replace('"', '\\"')
            formatted.append(f'"{escaped}"')
        else:
            formatted.append(clean)
    return "[" + ", ".join(formatted) + "]"


def render_markdown(
    title: str,
    date_str: str,
    content_hash: str,
    result: dict,
    causes: list[str],
    related: list[str],
    problem: str,
    solution: str,
    prediction: str = "",
    review_after: str = "",
    kill_criteria: str = "",
    outcome: str = "",
    derived_from: list[str] | None = None,
    supersedes: str = "",
) -> str:
    """Render trajectory record as Markdown with typed YAML frontmatter."""
    lines = [
        "---",
        f"type: {result['type']}",
        f"date: {date_str}",
        f"tags: {format_yaml_list(result['tags'])}",
        f"content_hash: {content_hash}",
        f"causes: {format_yaml_list(causes)}",
        f"related: {format_yaml_list(related)}",
        f"routed_via: {result.get('routed_via', 'unknown')}",
    ]
    if derived_from:
        lines.append(f"derived_from: {format_yaml_list(derived_from)}")
    if supersedes:
        lines.append(f'supersedes: "{supersedes.replace(chr(34), chr(39))}"')
    if outcome:
        lines.append(f"outcome: {outcome}")
    if review_after:
        lines.append(f"review_after: {review_after}")
    if prediction:
        lines.append(f'prediction: "{prediction.replace(chr(34), chr(39))}"')
    if kill_criteria:
        lines.append(f'kill_criteria: "{kill_criteria.replace(chr(34), chr(39))}"')
    lines.extend([
        "---",
        "",
        f"# {title}",
        "",
        f"**Heurística:** {result['principle']}",
        "",
        "## Causa raiz",
        result["root_cause"],
        "",
        "## Ação aplicada",
        result["key_action"],
        "",
        "## Contexto original",
        f"- **Problema:** {problem}",
        f"- **Solução:** {solution}",
    ])
    if prediction or kill_criteria or review_after:
        lines.extend(["", "## Verificação e critérios de descarte"])
        if prediction:
            lines.append(f"- **Previsão:** {prediction}")
        if review_after:
            lines.append(f"- **Revisão em:** {review_after}")
        if kill_criteria:
            lines.append(f"- **Critério de descarte:** {kill_criteria}")
    rel_items = list(dict.fromkeys([*(derived_from or []), *causes, *related]))
    if rel_items:
        lines.extend(["", "## Relacionados"])
        for item in rel_items:
            if "/" in item or item.endswith(".md"):
                lines.append(f"- [{item}]({item})")
            else:
                lines.append(f"- [[{item}]]")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Distill trajectory into bank-memory (ReasoningBank).")
    parser.add_argument("--task", "-t", help="Description of the task or problem encountered.")
    parser.add_argument("--solution", "-s", help="The solution or fix that worked.")
    parser.add_argument("--correction", "-c", default="", help="Direct user correction to turn into a permanent rule (Reflexio mode).")
    parser.add_argument("--context-file", "-f", help="Optional file containing problem/solution context.")
    parser.add_argument("--title", default="unnamed-trajectory", help="Short title or slug.")
    parser.add_argument("--model", default="fast", help="Router model (default: fast).")
    parser.add_argument("--type", dest="mem_type", choices=VALID_TYPES, default=None, help="Explicit memory type.")
    parser.add_argument("--tags", default="", help="Comma-separated technical tags.")
    parser.add_argument("--causes", action="append", default=[], help="Causal lineage item (repeatable).")
    parser.add_argument("--related", action="append", default=[], help="Related note or file (repeatable).")
    parser.add_argument("--prediction", default="", help="Verifiable prediction for outcome tracking.")
    parser.add_argument("--review-after", default="", help="ISO date (YYYY-MM-DD) for outcome review.")
    parser.add_argument("--kill-criteria", default="", help="Objective condition that invalidates this decision.")
    parser.add_argument("--outcome", choices=VALID_OUTCOMES, default="", help="Initial outcome status.")
    parser.add_argument("--derived-from", action="append", default=[], help="Source note/ADR (repeatable).")
    parser.add_argument("--supersedes", default="", help="Previous note/decision superseded by this record.")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_TRAJECTORIES_DIR, help="Output trajectories directory.")
    parser.add_argument("--no-llm", action="store_true", help="Skip FreeLLMAPI and use deterministic formatting.")
    parser.add_argument("--force", action="store_true", help="Write even if content_hash already exists.")
    args = parser.parse_args()

    correction_text = (args.correction or "").strip()
    problem_text = (args.task or "").strip()
    solution_text = (args.solution or "").strip()
    if correction_text:
        if not problem_text:
            problem_text = f"Correção do usuário: {correction_text}"
        if not solution_text:
            solution_text = correction_text
        if args.mem_type is None:
            args.mem_type = "learning"
        if args.title in ("unnamed-trajectory", "trajetoria"):
            words = re.findall(r"[a-z0-9]+", correction_text.lower())[:5]
            args.title = "-".join(words) if words else "correcao-usuario"
    if args.context_file:
        cp = Path(args.context_file)
        if cp.exists():
            file_text = cp.read_text(encoding="utf-8", errors="replace")
            if not problem_text:
                problem_text = trim_head_tail_text(file_text, 4000)
            else:
                solution_text = trim_head_tail_text(solution_text + "\n\n" + file_text, 4000)

    if not problem_text and not solution_text:
        parser.error("Must provide --task and --solution, --correction, or --context-file")

    try:
        problem_text = sanitize_memory_input(problem_text)
        solution_text = sanitize_memory_input(solution_text)
    except ValueError as exc:
        print(f"[BLOCKED] {exc}", file=sys.stderr)
        return 2

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    content_hash = compute_content_hash(problem_text, solution_text)

    if not args.force:
        existing = find_duplicate_by_hash(out_dir, content_hash)
        if existing is not None:
            print(f"[DUP] Trajetória idêntica já existe em {existing} (hash {content_hash}).")
            return 0
        similar = find_semantic_similar(out_dir, f"{problem_text}\n{solution_text}")
        if similar is not None:
            sim_path, sim_score = similar
            print(f"[SIMILAR] Nota parecida encontrada: {sim_path.name} (sim={sim_score:.2f}). Considere --supersedes {sim_path.name}.")

    extra_tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    if correction_text:
        extra_tags = list(dict.fromkeys(extra_tags + ["correction", "reflexio"]))
    if args.no_llm:
        result = build_fallback_result(problem_text, solution_text, args.mem_type, extra_tags)
    else:
        print(f"Distilling trajectory for '{args.title}' via llm-router ({args.model})...")
        result = distill(problem_text, solution_text, model=args.model, mem_type=args.mem_type, extra_tags=extra_tags)

    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    slug = re.sub(r"[^a-z0-9_-]+", "-", args.title.lower().strip()).strip("-") or "trajetoria"
    out_file = out_dir / f"{date_str}-{slug}.md"
    if out_file.exists():
        out_file = out_dir / f"{date_str}-{slug}-{now.strftime('%H%M%S')}.md"

    if args.review_after:
        try:
            datetime.strptime(args.review_after.strip()[:10], "%Y-%m-%d")
        except ValueError:
            parser.error("--review-after must be in YYYY-MM-DD format")
    resolved_outcome = args.outcome or ("pending" if (args.review_after or args.prediction) else "")

    md_content = render_markdown(
        title=args.title,
        date_str=date_str,
        content_hash=content_hash,
        result=result,
        causes=args.causes,
        related=args.related,
        problem=problem_text,
        solution=solution_text,
        prediction=args.prediction.strip(),
        review_after=args.review_after.strip()[:10],
        kill_criteria=args.kill_criteria.strip(),
        outcome=resolved_outcome,
        derived_from=args.derived_from,
        supersedes=args.supersedes.strip(),
    )
    out_file.write_text(md_content, encoding="utf-8")
    if out_dir == DEFAULT_TRAJECTORIES_DIR.resolve():
        indexer = Path(__file__).resolve().parent / "index_memory_tiers.py"
        if indexer.exists():
            subprocess.run([sys.executable, str(indexer)], capture_output=True, check=False)
    print(f"[OK] Trajectory distilled into {out_file}")
    print(f"  Type     : {result['type']}")
    print(f"  Hash     : {content_hash}")
    print(f"  Heuristic: {result['principle']}")
    print(f"  Tags     : {', '.join(result['tags'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
