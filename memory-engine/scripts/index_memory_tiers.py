#!/usr/bin/env python3
"""
index_memory_tiers.py - Hierarchical L0/L1/L2 context indexer & BM25 recall for bank-memory.

Tiers:
  L0 (.abstract.md) -> 1-sentence summary for instant relevance checks (~30 tokens)
  L1 (.overview.md) -> Structured directory map with file descriptions and line counts
  L2 (*.md)         -> Original full Markdown files, loaded only on demand

Usage:
    python index_memory_tiers.py
    python index_memory_tiers.py --read agent-toolkit --tier l0
    python index_memory_tiers.py --search "configuracao rede" --type decision
    python index_memory_tiers.py --recall "borrow" --json
"""

import argparse
import json
import math
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from memory_ranker import (  # noqa: E402, F401
    STOPWORDS,
    USAGE_FILENAME,
    _best_snippet,
    _parse_iso_date,
    _save_usage,
    adapt_recalled_memories,
    compute_utility_score,
    format_search_results,
    list_low_utility,
    load_usage,
    rank_memory_notes,
    record_feedback,
    record_usage,
    tokenize,
    validate_wikilinks_in_root,
)

DEFAULT_BANK_ROOT = Path(r"C:\Agentes\bank-memory")
ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
GENERATED_NAMES = {".abstract.md", ".overview.md"}
IGNORED_DIRS = {".git", ".obsidian", "_template", "_skills-toolkit", "_plugins-instalados", "__pycache__", "node_modules", "bootstrap", "configs", "secrets", "private-refs"}


def _is_link_or_junction(path: Path) -> bool:
    """Return True if path is a symlink or Windows NTFS junction."""
    if path.is_symlink():
        return True
    isj = getattr(os.path, "isjunction", None)
    return bool(isj and isj(path))


def _iter_md_files(root: Path, include_generated: bool = False) -> list[Path]:
    """Walk Markdown files safely without following symlinks/junctions or ignored dirs."""
    found: list[Path] = []
    for cur_root, dirs, files in os.walk(root, followlinks=False):
        cur_path = Path(cur_root)
        dirs[:] = sorted(
            d for d in dirs
            if d not in IGNORED_DIRS and not _is_link_or_junction(cur_path / d)
        )
        for fn in sorted(files):
            if not fn.lower().endswith(".md"):
                continue
            if not include_generated and fn in GENERATED_NAMES:
                continue
            fp = cur_path / fn
            if not _is_link_or_junction(fp):
                found.append(fp)
    return found
VALID_TYPES = ("decision", "error", "pattern", "learning")
VALID_OUTCOMES = ("pending", "confirmed", "revised", "reversed", "inconclusive")


def parse_frontmatter(lines: list[str]) -> tuple[dict, int]:
    """Parse lightweight YAML frontmatter using Python stdlib only."""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    meta: dict = {}
    current_key: str | None = None
    end_idx = 0
    for idx in range(1, len(lines)):
        raw = lines[idx]
        stripped = raw.strip()
        if stripped == "---":
            end_idx = idx + 1
            break
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_key:
            val = stripped[2:].strip().strip('"').strip("'")
            if isinstance(meta.get(current_key), list):
                meta[current_key].append(val)
            continue
        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip().lower()
            val = val.strip()
            current_key = key
            if val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                items = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()] if inner else []
                meta[key] = items
            elif val == "":
                meta[key] = []
            else:
                meta[key] = val.strip('"').strip("'")
    return (meta, end_idx) if end_idx > 0 else ({}, 0)


def _format_fm_value(val: str | list[str]) -> str:
    if isinstance(val, list):
        items = []
        for item in val:
            s = str(item).strip()
            if not s:
                continue
            items.append(f'"{s.replace(chr(34), chr(39))}"' if any(c in s for c in (":", ",", "[", "]", "#")) else s)
        return "[" + ", ".join(items) + "]"
    s = str(val).strip()
    if any(c in s for c in (":", "#")) and not (s.startswith('"') and s.endswith('"')):
        return f'"{s.replace(chr(34), chr(39))}"'
    return s


def update_frontmatter_preserving(file_path: Path, updates: dict[str, str | list[str]]) -> bool:
    """Update YAML frontmatter keys in-place while preserving formatting of untouched lines."""
    if not updates or not file_path.is_file():
        return False
    raw = file_path.read_text(encoding="utf-8", errors="replace")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines()
    norm_updates = {k.strip().lower(): v for k, v in updates.items() if k.strip()}
    remaining = dict(norm_updates)

    if lines and lines[0].strip() == "---":
        end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
        if end_idx > 0:
            new_fm: list[str] = [lines[0]]
            for line in lines[1:end_idx]:
                stripped = line.strip()
                if stripped and not stripped.startswith("#") and not stripped.startswith("- ") and ":" in stripped:
                    key = stripped.split(":", 1)[0].strip().lower()
                    if key in remaining:
                        new_fm.append(f"{stripped.split(':', 1)[0].strip()}: {_format_fm_value(remaining.pop(key))}")
                        continue
                new_fm.append(line)
            for k, v in remaining.items():
                new_fm.append(f"{k}: {_format_fm_value(v)}")
            new_lines = new_fm + lines[end_idx:]
            file_path.write_text(newline.join(new_lines) + (newline if raw.endswith(("\n", "\r\n")) else ""), encoding="utf-8")
            return True

    header = ["---", *(f"{k}: {_format_fm_value(v)}" for k, v in norm_updates.items()), "---", ""]
    file_path.write_text(newline.join(header + lines) + (newline if raw.endswith(("\n", "\r\n")) else ""), encoding="utf-8")
    return True


def validate_wikilinks(bank_root: Path) -> dict:
    """Scan Markdown files for [[wikilinks]] and report broken or ambiguous targets."""
    return validate_wikilinks_in_root(bank_root, _iter_md_files, GENERATED_NAMES)


def extract_file_summary(md_path: Path) -> dict:
    """Extract frontmatter, title, description, headings, and line count."""
    text = md_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    meta, body_start = parse_frontmatter(lines)

    title = md_path.stem
    description = ""
    headings: list[str] = []

    for raw in lines[body_start:]:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# ") and title == md_path.stem:
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            headings.append(line[3:].strip())
            continue
        if not description and not line.startswith(("#", "```", "|", "---", "> [!")):
            cleaned = re.sub(r"^[-*]\s+", "", line)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            if len(cleaned) >= 12:
                description = cleaned[:180]

    if not description:
        description = headings[0] if headings else title

    mtime = datetime.fromtimestamp(md_path.stat().st_mtime).strftime("%Y-%m-%d")
    return {
        "title": title, "description": description, "headings": headings[:5],
        "lines": len(lines), "mtime": mtime,
        "mem_type": str(meta.get("type", "")).strip().lower(),
        "date": str(meta.get("date") or mtime).strip(),
        "tags": [str(t).strip() for t in (meta.get("tags") or [])] if isinstance(meta.get("tags"), list) else [],
        "causes": [str(c).strip() for c in (meta.get("causes") or [])] if isinstance(meta.get("causes"), list) else [],
        "related": [str(r).strip() for r in (meta.get("related") or [])] if isinstance(meta.get("related"), list) else [],
        "outcome": str(meta.get("outcome", "")).strip().lower(),
        "review_after": str(meta.get("review_after", "")).strip()[:10],
        "prediction": str(meta.get("prediction", "")).strip(),
        "kill_criteria": str(meta.get("kill_criteria", "")).strip(),
        "supersedes": str(meta.get("supersedes", "")).strip(),
        "derived_from": [str(d).strip() for d in (meta.get("derived_from") or [])] if isinstance(meta.get("derived_from"), list) else [],
        "body_lines": lines[body_start:],
    }


def llm_abstract(folder_name: str, entries: list[tuple[str, dict]], model: str) -> str | None:
    """Optionally enrich L0 abstract via local FreeLLMAPI (zero quota)."""
    if not ROUTER_SCRIPT.exists():
        return None
    bullet_list = "\n".join(f"- {rel}: {meta['title']} — {meta['description']}" for rel, meta in entries[:25])
    prompt = f"Escreva exatamente UMA frase direta em português (máximo 30 palavras) resumindo '{folder_name}':\n{bullet_list}"
    proc = subprocess.run(
        [sys.executable, str(ROUTER_SCRIPT), "--model", model, "--compress", "stacked", "--prompt", prompt, "--json"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False, timeout=45,
    )
    if proc.returncode != 0:
        return None
    try:
        content = json.loads(proc.stdout).get("content", "").strip().splitlines()[0].strip()
        return content[:240] if content else None
    except (json.JSONDecodeError, IndexError, AttributeError):
        return None


def build_deterministic_abstract(folder_name: str, entries: list[tuple[str, dict]]) -> str:
    """Build a concise, deterministic 1-sentence L0 summary."""
    if not entries:
        return f"Pasta `{folder_name}` sem registros Markdown ativos."
    top_titles = [meta["title"] for _, meta in entries[:4]]
    joined = "; ".join(top_titles)
    extra = f" (+{len(entries) - 4} arquivos)" if len(entries) > 4 else ""
    return f"Memória de `{folder_name}` ({len(entries)} arquivos): {joined}{extra}."


def index_directory(target_dir: Path, use_llm: bool = False, model: str = "fast") -> dict:
    """Generate .abstract.md (L0) and .overview.md (L1) for a project memory folder."""
    md_files = _iter_md_files(target_dir, include_generated=False)

    entries: list[tuple[str, dict]] = []
    for md_path in md_files:
        rel = md_path.relative_to(target_dir).as_posix()
        entries.append((rel, extract_file_summary(md_path)))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    abstract_line = llm_abstract(target_dir.name, entries, model) if (use_llm and entries) else None
    if not abstract_line:
        abstract_line = build_deterministic_abstract(target_dir.name, entries)

    l0 = (
        f"# L0 Abstract — {target_dir.name}\n\n{abstract_line}\n\n"
        f"_Arquivos L2: {len(entries)} | Atualizado em: {now}_\n"
    )
    (target_dir / ".abstract.md").write_text(l0, encoding="utf-8")
    l1_lines = [
        f"# L1 Overview — {target_dir.name}", "", abstract_line, "", "## Mapa de arquivos (L2 sob demanda)", "",
        "| Arquivo (L2) | Título / Tópico | Resumo curto | Linhas | Atualizado |", "|---|---|---|---|---|",
    ]
    for rel, meta in entries:
        title = meta["title"].replace("|", "/")
        if meta["mem_type"]:
            title = f"[{meta['mem_type']}] {title}"
        desc = meta["description"].replace("|", "/")
        l1_lines.append(f"| `{rel}` | {title} | {desc} | {meta['lines']} | {meta['mtime']} |")

    l1_lines.extend(
        ["", "---", f"_Gerado por `index_memory_tiers.py` em {now}. Leia L2 apenas quando necessário._", ""]
    )
    (target_dir / ".overview.md").write_text("\n".join(l1_lines), encoding="utf-8")
    return {"project": target_dir.name, "files": len(entries), "abstract": abstract_line}


def index_root(bank_root: Path, summaries: list[dict]) -> None:
    """Generate root-level .abstract.md and .overview.md across all project banks."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_files = sum(s["files"] for s in summaries)
    names = ", ".join(s["project"] for s in summaries)

    l0 = (
        f"# L0 Abstract — bank-memory\n\n"
        f"Banco de memória declarativo com {len(summaries)} escopos ({names}) e {total_files} arquivos L2.\n\n"
        f"_Atualizado em: {now}_\n"
    )
    (bank_root / ".abstract.md").write_text(l0, encoding="utf-8")

    l1_lines = [
        "# L1 Overview — bank-memory", "",
        "Consulte `.abstract.md` (L0) ou `.overview.md` (L1) antes de abrir arquivos completos (L2).", "",
        "| Escopo | Arquivos L2 | Resumo L0 |", "|---|---|---|",
    ]
    for s in summaries:
        abs_clean = s["abstract"].replace("|", "/")
        l1_lines.append(f"| `{s['project']}/` | {s['files']} | {abs_clean} |")

    l1_lines.extend(["", f"_Gerado por `index_memory_tiers.py` em {now}._", ""])
    (bank_root / ".overview.md").write_text("\n".join(l1_lines), encoding="utf-8")


def rank_memory(
    bank_root: Path, query: str, scope: str | None = None, mem_type: str | None = None,
    tag: str | None = None, limit: int = 10, touch: bool = False,
    outcome: str | None = None, due_reviews: bool = False,
) -> list[dict]:
    """Rank L2 Markdown notes using BM25 + recency decay + local Hebbian usage."""
    return rank_memory_notes(
        bank_root, query, _iter_md_files, extract_file_summary,
        scope=scope, mem_type=mem_type, tag=tag, limit=limit,
        touch=touch, outcome=outcome, due_reviews=due_reviews,
    )


def search_memory(
    bank_root: Path, query: str, scope: str | None = None, mem_type: str | None = None,
    tag: str | None = None, limit: int = 10, touch: bool = False, as_json: bool = False,
    outcome: str | None = None, due_reviews: bool = False,
    adapt: bool = False, context: str = "", model: str = "fast",
) -> int:
    """Execute ranked memory search/recall and print formatted output."""
    try:
        results = rank_memory(
            bank_root, query=query, scope=scope, mem_type=mem_type, tag=tag,
            limit=limit, touch=touch, outcome=outcome, due_reviews=due_reviews,
        )
    except FileNotFoundError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    if adapt and results:
        results = adapt_recalled_memories(results, query=query, context=context, model=model)
    return format_search_results(results, query, as_json=as_json)


def read_tier(bank_root: Path, project: str, tier: str) -> int:
    """Read L0 or L1 summary for a project (or root when project == '.')."""
    target_dir = bank_root if project in (".", "root") else bank_root / project
    filename = ".abstract.md" if tier == "l0" else ".overview.md"
    target_file = target_dir / filename
    if not target_file.exists():
        print(f"Arquivo não encontrado: {target_file}. Execute 'ecosystem index-memory' primeiro.", file=sys.stderr)
        return 1
    print(target_file.read_text(encoding="utf-8"))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Hierarchical L0/L1/L2 indexer & BM25 recall for bank-memory.")
    p.add_argument("--root", type=Path, default=DEFAULT_BANK_ROOT)
    p.add_argument("--project")
    p.add_argument("--use-llm", action="store_true")
    p.add_argument("--model", default="fast")
    p.add_argument("--read", dest="read_project")
    p.add_argument("--tier", choices=["l0", "l1"], default="l1")
    p.add_argument("--search")
    p.add_argument("--recall")
    p.add_argument("--scope")
    p.add_argument("--type", dest="mem_type", choices=VALID_TYPES)
    p.add_argument("--outcome", choices=VALID_OUTCOMES)
    p.add_argument("--due-reviews", action="store_true")
    p.add_argument("--tag")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--touch", action="store_true")
    p.add_argument("--no-touch", action="store_true")
    p.add_argument("--adapt", "--reconstruct", action="store_true", help="Critique and adapt hits to current context via FreeLLMAPI")
    p.add_argument("--context", default="", help="Current situation text for --adapt reconstruction")
    p.add_argument("--feedback", metavar="REL_PATH", help="Record outcome feedback for a recalled note")
    p.add_argument("--helpful", action="store_true", help="Mark --feedback note as helpful (increments succ)")
    p.add_argument("--unhelpful", action="store_true", help="Mark --feedback note as unhelpful")
    p.add_argument("--low-utility", action="store_true", help="List notes with low empirical utility")
    p.add_argument("--utility-threshold", type=float, default=0.35)
    p.add_argument("--min-uses", type=int, default=3)
    p.add_argument("--check-links", action="store_true", help="Validate [[wikilinks]] across bank-memory")
    p.add_argument("--set-frontmatter", nargs="+", metavar="ARG", help="FILE KEY=VALUE ... preserving untouched YAML")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    bank_root = args.root.resolve()
    if not bank_root.exists():
        print(f"Erro: diretório bank-memory não encontrado em {bank_root}", file=sys.stderr)
        return 1
    if args.check_links:
        report = validate_wikilinks(bank_root)
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"[LINKS] {report['total_links']} wikilinks verificados | quebrados: {len(report['broken'])} | ambíguos: {len(report['ambiguous'])}")
            for item in report["broken"][:20]:
                print(f"  [BROKEN] {item['source']}:{item['line']} -> [[{item['target']}]]")
            for item in report["ambiguous"][:10]:
                print(f"  [AMBIG]  {item['source']}:{item['line']} -> [[{item['target']}]] ({', '.join(item['matches'])})")
        return 1 if report["broken"] else 0
    if args.set_frontmatter:
        if len(args.set_frontmatter) < 2:
            print("Uso: --set-frontmatter FILE KEY=VALUE [KEY=VALUE ...]", file=sys.stderr)
            return 2
        target_note = Path(args.set_frontmatter[0])
        if not target_note.is_absolute():
            target_note = bank_root / target_note
        updates: dict[str, str | list[str]] = {}
        for pair in args.set_frontmatter[1:]:
            if "=" not in pair:
                print(f"Par inválido '{pair}', esperado KEY=VALUE", file=sys.stderr)
                return 2
            k, v = pair.split("=", 1)
            updates[k.strip()] = [x.strip() for x in v.split(",") if x.strip()] if "," in v else v.strip()
        ok = update_frontmatter_preserving(target_note, updates)
        if not ok:
            print(f"Arquivo não encontrado: {target_note}", file=sys.stderr)
            return 1
        print(json.dumps({"updated": str(target_note), "fields": updates}, ensure_ascii=False) if args.json else f"[OK] Frontmatter atualizado em {target_note}")
        return 0
    if args.feedback:
        helpful = args.helpful or not args.unhelpful
        entry = record_feedback(bank_root, args.feedback, helpful=helpful)
        print(json.dumps({"rel": args.feedback, **entry}, ensure_ascii=False) if args.json else f"[OK] {args.feedback}: hits={entry['hits']} succ={entry['succ']} utility={entry['utility']:.4f}")
        return 0
    if args.low_utility:
        flagged = list_low_utility(bank_root, threshold=args.utility_threshold, min_uses=args.min_uses)
        if args.json:
            print(json.dumps({"count": len(flagged), "low_utility": flagged}, ensure_ascii=False, indent=2))
        elif not flagged:
            print("Nenhuma nota abaixo do limiar de utilidade.")
        else:
            for item in flagged:
                print(f"[u={item['utility']:.2f} | {item['succ']}/{item['hits']}] {item['rel']} (last_used={item['last_used']})")
        return 0
    if args.read_project:
        return read_tier(bank_root, args.read_project, args.tier)
    if args.recall is not None:
        return search_memory(bank_root, args.recall, args.scope, args.mem_type, args.tag, args.limit, touch=not args.no_touch, as_json=args.json, outcome=args.outcome, due_reviews=args.due_reviews, adapt=args.adapt, context=args.context, model=args.model)
    if args.search is not None or args.mem_type or args.tag or args.outcome or args.due_reviews:
        return search_memory(bank_root, args.search or "", args.scope, args.mem_type, args.tag, args.limit, touch=args.touch, as_json=args.json, outcome=args.outcome, due_reviews=args.due_reviews, adapt=args.adapt, context=args.context, model=args.model)
    if args.project:
        target = bank_root / args.project
        if not target.is_dir():
            print(f"Erro: projeto '{args.project}' não encontrado em {bank_root}", file=sys.stderr)
            return 1
        targets = [target]
    else:
        targets = sorted(
            d for d in bank_root.iterdir()
            if d.is_dir() and d.name not in IGNORED_DIRS and not d.name.startswith(".") and not _is_link_or_junction(d)
        )
    summaries = [index_directory(t, use_llm=args.use_llm, model=args.model) for t in targets]
    if not args.project:
        index_root(bank_root, summaries)
    if args.json:
        print(json.dumps({"root": str(bank_root), "indexed": summaries}, ensure_ascii=False, indent=2))
    else:
        for s in summaries:
            print(f"[OK] {s['project']}/ -> L0 (.abstract.md) + L1 (.overview.md) | {s['files']} arquivos L2")
        if not args.project:
            print(f"[OK] Raiz {bank_root.name}/ -> .abstract.md + .overview.md atualizados.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
