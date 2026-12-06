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
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_BANK_ROOT = Path(r"C:\Projetos\bank-memory")
ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")
GENERATED_NAMES = {".abstract.md", ".overview.md"}
IGNORED_DIRS = {".git", "_template", "__pycache__", "node_modules"}
USAGE_FILENAME = ".memory-usage.json"
VALID_TYPES = ("decision", "error", "pattern", "learning")
VALID_OUTCOMES = ("pending", "confirmed", "revised", "reversed", "inconclusive")
STOPWORDS = {
    "de", "da", "do", "das", "dos", "em", "na", "no", "nas", "nos", "para", "por", "com", "sem", "que",
    "um", "uma", "os", "as", "ao", "ou", "se", "the", "and", "for", "with", "from", "that", "this", "are", "was", "not",
}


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


def tokenize(text: str) -> list[str]:
    """Fold accents, lowercase, and filter short/stopword tokens."""
    folded = "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    ).lower()
    return [tok for tok in re.findall(r"[a-z0-9_]+", folded) if len(tok) >= 2 and tok not in STOPWORDS]


def load_usage(bank_root: Path) -> dict[str, dict]:
    """Load local Hebbian usage stats (.memory-usage.json)."""
    usage_path = bank_root / USAGE_FILENAME
    if not usage_path.is_file():
        return {}
    try:
        data = json.loads(usage_path.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def record_usage(bank_root: Path, rel_paths: list[str]) -> None:
    """Increment hit count and update last_used date for recalled notes."""
    if not rel_paths:
        return
    usage = load_usage(bank_root)
    today_str = date.today().isoformat()
    for rel in rel_paths:
        entry = usage.get(rel) if isinstance(usage.get(rel), dict) else {}
        entry["hits"] = int(entry.get("hits", 0)) + 1
        entry["last_used"] = today_str
        usage[rel] = entry
    usage_path = bank_root / USAGE_FILENAME
    usage_path.write_text(json.dumps(usage, indent=2, sort_keys=True) + "\n", encoding="utf-8")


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
    md_files = sorted(
        p
        for p in target_dir.rglob("*.md")
        if p.name not in GENERATED_NAMES
        and not any(part in IGNORED_DIRS for part in p.relative_to(target_dir).parts)
    )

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


def _parse_iso_date(value: str, fallback: date) -> date:
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return fallback


def _best_snippet(summary: dict, query_tokens: set[str]) -> tuple[int, str]:
    body_lines = summary["body_lines"]
    offset = summary["lines"] - len(body_lines)
    if not query_tokens:
        return max(1, offset + 1), summary["description"]
    best_line_no = max(1, offset + 1)
    best_text = summary["description"]
    best_overlap = 0
    for idx, raw in enumerate(body_lines, start=offset + 1):
        stripped = raw.strip()
        if not stripped or stripped == "---":
            continue
        overlap = len(set(tokenize(stripped)) & query_tokens)
        if overlap > best_overlap:
            best_overlap = overlap
            best_line_no = idx
            best_text = re.sub(r"\s+", " ", stripped)[:140]
    return best_line_no, best_text


def rank_memory(
    bank_root: Path, query: str, scope: str | None = None, mem_type: str | None = None,
    tag: str | None = None, limit: int = 10, touch: bool = False,
    outcome: str | None = None, due_reviews: bool = False,
) -> list[dict]:
    """Rank L2 Markdown notes using BM25 + recency decay + local Hebbian usage."""
    search_root = bank_root / scope if scope else bank_root
    if not search_root.is_dir():
        raise FileNotFoundError(f"Escopo não encontrado em {search_root}")

    tag_norm = " ".join(tokenize(tag)) if tag else None
    today = date.today()
    docs: list[dict] = []
    for md_path in sorted(search_root.rglob("*.md")):
        if md_path.name in GENERATED_NAMES:
            continue
        rel_parts = md_path.relative_to(bank_root).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        summary = extract_file_summary(md_path)
        if mem_type and summary["mem_type"] != mem_type.lower():
            continue
        if outcome and summary["outcome"] != outcome.lower():
            continue
        if due_reviews:
            ra = summary["review_after"]
            if not ra or summary["outcome"] not in ("", "pending"):
                continue
            try:
                if date.fromisoformat(ra) > today:
                    continue
            except ValueError:
                continue
        if tag_norm:
            doc_tags = {" ".join(tokenize(t)) for t in summary["tags"]}
            if tag_norm not in doc_tags:
                continue

        tf: Counter[str] = Counter()
        for tok in tokenize(summary["title"]):
            tf[tok] += 3
        for t in summary["tags"]:
            for tok in tokenize(t):
                tf[tok] += 3
        for h in summary["headings"]:
            for tok in tokenize(h):
                tf[tok] += 2
        for line in summary["body_lines"]:
            for tok in tokenize(line):
                tf[tok] += 1

        docs.append({"rel": md_path.relative_to(bank_root).as_posix(), "summary": summary, "tf": tf, "dl": max(1, sum(tf.values()))})

    if not docs:
        return []
    query_tokens = tokenize(query)
    if not query_tokens and not (mem_type or tag or outcome or due_reviews):
        return []
    n_docs = len(docs)
    avgdl = sum(d["dl"] for d in docs) / n_docs
    df: Counter[str] = Counter()
    for d in docs:
        for tok in d["tf"]:
            df[tok] += 1

    usage = load_usage(bank_root)
    today = date.today()
    k1, b = 1.5, 0.75
    ranked: list[dict] = []

    for d in docs:
        bm25 = 0.0
        for qt in query_tokens:
            freq = float(d["tf"].get(qt, 0))
            if freq == 0.0 and len(qt) >= 4:
                freq = 0.6 * sum(
                    cnt for tok, cnt in d["tf"].items() if tok.startswith(qt) or (len(tok) >= 4 and qt.startswith(tok))
                )
            if freq <= 0.0:
                continue
            doc_freq = df.get(qt, 0)
            idf = math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))
            denom = freq + k1 * (1.0 - b + b * (d["dl"] / avgdl))
            bm25 += idf * (freq * (k1 + 1.0)) / denom

        if query_tokens and bm25 <= 0.0:
            continue

        u_entry = usage.get(d["rel"]) if isinstance(usage.get(d["rel"]), dict) else {}
        hits = int(u_entry.get("hits", 0))
        doc_date = _parse_iso_date(d["summary"]["date"], today)
        if u_entry.get("last_used"):
            doc_date = max(doc_date, _parse_iso_date(str(u_entry["last_used"]), doc_date))
        age_days = max(0, (today - doc_date).days)
        recency_factor = 1.0 / (1.0 + age_days / 90.0)
        usage_factor = 1.0 + 0.15 * math.log1p(hits)
        base_score = bm25 if query_tokens else 1.0
        outcome_factor = 0.65 if d["summary"]["outcome"] == "reversed" else 1.0
        score = round(base_score * (0.75 + 0.25 * recency_factor) * usage_factor * outcome_factor, 4)

        line_no, snippet = _best_snippet(d["summary"], set(query_tokens))
        entry_out = {
            "rel": d["rel"], "score": score, "type": d["summary"]["mem_type"] or "L2",
            "date": d["summary"]["date"], "hits": hits, "tags": d["summary"]["tags"],
            "causes": d["summary"]["causes"], "line": line_no, "snippet": snippet,
        }
        for k in ("outcome", "review_after", "supersedes", "derived_from"):
            if d["summary"][k]:
                entry_out[k] = d["summary"][k]
        ranked.append(entry_out)

    ranked.sort(key=lambda item: (-item["score"], item["rel"]))
    top = ranked[: max(1, limit)]
    if touch and top:
        record_usage(bank_root, [item["rel"] for item in top[:3]])
    return top


def search_memory(
    bank_root: Path, query: str, scope: str | None = None, mem_type: str | None = None,
    tag: str | None = None, limit: int = 10, touch: bool = False, as_json: bool = False,
    outcome: str | None = None, due_reviews: bool = False,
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

    if as_json:
        print(json.dumps({"query": query, "count": len(results), "results": results}, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print(f"Nenhum resultado para '{query}'.")
        return 0
    for item in results:
        print(f"[score={item['score']:.2f} | {item['type']}] {item['rel']}:{item['line']} -> {item['snippet']}")
        parts = [f"tags: {', '.join(item['tags'])}" if item["tags"] else "", f"causes: {', '.join(item['causes'])}" if item["causes"] else "", f"outcome: {item['outcome']}" if item.get("outcome") else "", f"review_after: {item['review_after']}" if item.get("review_after") else "", f"supersedes: {item['supersedes']}" if item.get("supersedes") else ""]
        meta_parts = [p for p in parts if p]
        if meta_parts:
            print(f"   {' | '.join(meta_parts)}")
    return 0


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
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    bank_root = args.root.resolve()
    if not bank_root.exists():
        print(f"Erro: diretório bank-memory não encontrado em {bank_root}", file=sys.stderr)
        return 1
    if args.read_project:
        return read_tier(bank_root, args.read_project, args.tier)
    if args.recall is not None:
        return search_memory(bank_root, args.recall, args.scope, args.mem_type, args.tag, args.limit, touch=not args.no_touch, as_json=args.json, outcome=args.outcome, due_reviews=args.due_reviews)
    if args.search is not None or args.mem_type or args.tag or args.outcome or args.due_reviews:
        return search_memory(bank_root, args.search or "", args.scope, args.mem_type, args.tag, args.limit, touch=args.touch, as_json=args.json, outcome=args.outcome, due_reviews=args.due_reviews)
    if args.project:
        target = bank_root / args.project
        if not target.is_dir():
            print(f"Erro: projeto '{args.project}' não encontrado em {bank_root}", file=sys.stderr)
            return 1
        targets = [target]
    else:
        targets = sorted(d for d in bank_root.iterdir() if d.is_dir() and d.name not in IGNORED_DIRS and not d.name.startswith("."))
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
