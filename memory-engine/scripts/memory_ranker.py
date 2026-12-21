"""BM25 + recency + Hebbian utility ranking and adaptation helpers for bank-memory."""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Callable

ROUTER_SCRIPT = Path(r"C:\Agentes\agent-toolkit\llm-router\scripts\call_freellmapi.py")
USAGE_FILENAME = ".memory-usage.json"
STOPWORDS = {
    "de", "da", "do", "das", "dos", "em", "na", "no", "nas", "nos", "para", "por", "com", "sem", "que",
    "um", "uma", "os", "as", "ao", "ou", "se", "the", "and", "for", "with", "from", "that", "this", "are", "was", "not",
}


def tokenize(text: str) -> list[str]:
    """Fold accents, lowercase, and filter short/stopword tokens."""
    folded = "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    ).lower()
    return [tok for tok in re.findall(r"[a-z0-9_]+", folded) if len(tok) >= 2 and tok not in STOPWORDS]


def compute_utility_score(hits: int, successes: int) -> float:
    """Beta(1,1) Laplace-smoothed utility score: (succ + 1) / (hits + 2)."""
    return round((float(successes) + 1.0) / (float(hits) + 2.0), 4)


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


def _save_usage(bank_root: Path, usage: dict[str, dict]) -> None:
    usage_path = bank_root / USAGE_FILENAME
    usage_path.write_text(json.dumps(usage, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def record_usage(bank_root: Path, rel_paths: list[str], success: bool | None = None) -> None:
    """Increment hit count, optional success count, and update utility score."""
    if not rel_paths:
        return
    usage = load_usage(bank_root)
    today_str = date.today().isoformat()
    for rel in rel_paths:
        entry = usage.get(rel) if isinstance(usage.get(rel), dict) else {}
        hits = int(entry.get("hits", 0)) + 1
        succ = int(entry.get("succ", 0)) + (1 if success is True else 0)
        entry["hits"] = hits
        entry["succ"] = succ
        entry["utility"] = compute_utility_score(hits, succ)
        entry["last_used"] = today_str
        usage[rel] = entry
    _save_usage(bank_root, usage)


def record_feedback(bank_root: Path, rel_path: str, helpful: bool) -> dict:
    """Record explicit outcome feedback for a recalled note and return updated stats."""
    usage = load_usage(bank_root)
    entry = usage.get(rel_path) if isinstance(usage.get(rel_path), dict) else {}
    hits = max(1, int(entry.get("hits", 0))) if "hits" in entry else 1
    succ = int(entry.get("succ", 0)) + (1 if helpful else 0)
    entry["hits"] = hits
    entry["succ"] = succ
    entry["utility"] = compute_utility_score(hits, succ)
    entry["last_used"] = date.today().isoformat()
    usage[rel_path] = entry
    _save_usage(bank_root, usage)
    return entry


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


def rank_memory_notes(
    bank_root: Path,
    query: str,
    iter_md_files: Callable[..., list[Path]],
    extract_summary: Callable[[Path], dict],
    scope: str | None = None,
    mem_type: str | None = None,
    tag: str | None = None,
    limit: int = 10,
    touch: bool = False,
    outcome: str | None = None,
    due_reviews: bool = False,
) -> list[dict]:
    """Rank L2 Markdown notes using BM25 + recency decay + local Hebbian usage."""
    search_root = bank_root / scope if scope else bank_root
    if not search_root.is_dir():
        raise FileNotFoundError(f"Escopo não encontrado em {search_root}")

    tag_norm = " ".join(tokenize(tag)) if tag else None
    today = date.today()
    docs: list[dict] = []
    for md_path in iter_md_files(search_root, include_generated=False):
        summary = extract_summary(md_path)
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
        succ = int(u_entry.get("succ", 0))
        utility = float(u_entry.get("utility", compute_utility_score(hits, succ)))
        doc_date = _parse_iso_date(d["summary"]["date"], today)
        if u_entry.get("last_used"):
            doc_date = max(doc_date, _parse_iso_date(str(u_entry["last_used"]), doc_date))
        age_days = max(0, (today - doc_date).days)
        recency_factor = 1.0 / (1.0 + age_days / 90.0)
        usage_factor = 1.0 + 0.15 * math.log1p(hits)
        utility_factor = 0.7 + 0.6 * utility
        base_score = bm25 if query_tokens else 1.0
        outcome_factor = 0.65 if d["summary"]["outcome"] == "reversed" else 1.0
        score = round(base_score * (0.75 + 0.25 * recency_factor) * usage_factor * utility_factor * outcome_factor, 4)

        line_no, snippet = _best_snippet(d["summary"], set(query_tokens))
        entry_out = {
            "rel": d["rel"], "score": score, "type": d["summary"]["mem_type"] or "L2",
            "date": d["summary"]["date"], "hits": hits, "utility": utility,
            "tags": d["summary"]["tags"], "causes": d["summary"]["causes"],
            "line": line_no, "snippet": snippet,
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


def adapt_recalled_memories(
    results: list[dict], query: str, context: str = "", model: str = "fast", max_items: int = 5
) -> list[dict]:
    """Critique and reconstruct retrieved memories for the current context via FreeLLMAPI."""
    if not results or not ROUTER_SCRIPT.exists():
        return results
    s_curr = (context or query).strip()[:800]
    adapted_list: list[dict] = []
    for item in results[:max_items]:
        prompt = (
            "You adapt a retrieved memory principle into concise imperative guidance for the CURRENT situation, "
            "or output exactly <EMPTY> if it does not apply. Do NOT write chain-of-thought or first person.\n\n"
            f"Initial task: {query[:400]}\n"
            f"Current situation: {s_curr}\n"
            f"Retrieved note ({item['rel']}): {item['snippet'][:600]}\n\n"
            "Output ONLY one short adapted principle or <EMPTY>:"
        )
        proc = subprocess.run(
            [sys.executable, str(ROUTER_SCRIPT), "--model", model, "--compress", "stacked", "--prompt", prompt, "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False, timeout=30,
        )
        if proc.returncode != 0:
            adapted_list.append(item)
            continue
        try:
            raw = json.loads(proc.stdout).get("content", "").strip()
        except json.JSONDecodeError:
            adapted_list.append(item)
            continue
        if not raw or raw.strip().upper() == "<EMPTY>" or "<EMPTY>" in raw.upper():
            continue
        updated = dict(item)
        updated["adapted"] = re.sub(r"\s+", " ", raw).strip()[:280]
        adapted_list.append(updated)
    return adapted_list


def list_low_utility(bank_root: Path, threshold: float = 0.35, min_uses: int = 3) -> list[dict]:
    """Return recalled notes whose empirical utility fell below threshold after min_uses."""
    usage = load_usage(bank_root)
    flagged: list[dict] = []
    for rel, entry in sorted(usage.items()):
        if not isinstance(entry, dict):
            continue
        hits = int(entry.get("hits", 0))
        succ = int(entry.get("succ", 0))
        utility = float(entry.get("utility", compute_utility_score(hits, succ)))
        if hits >= min_uses and utility < threshold:
            flagged.append({"rel": rel, "hits": hits, "succ": succ, "utility": utility, "last_used": entry.get("last_used", "")})
    flagged.sort(key=lambda x: (x["utility"], -x["hits"], x["rel"]))
    return flagged


def validate_wikilinks_in_root(
    bank_root: Path, iter_md_files: Callable[..., list[Path]], generated_names: set[str]
) -> dict:
    """Scan Markdown files for [[wikilinks]] and report broken or ambiguous targets."""
    all_md = iter_md_files(bank_root, include_generated=True)
    by_rel: dict[str, str] = {}
    by_stem: dict[str, list[str]] = {}
    for p in all_md:
        rel = p.relative_to(bank_root).as_posix()
        rel_no_ext = rel[:-3] if rel.lower().endswith(".md") else rel
        by_rel[rel_no_ext.lower()] = rel
        by_rel[rel.lower()] = rel
        by_stem.setdefault(p.stem.lower(), []).append(rel)

    broken: list[dict] = []
    ambiguous: list[dict] = []
    total_links = 0
    link_re = re.compile(r"(?<!!)\[\[([^\[\]\n]+)\]\]")
    inline_code_re = re.compile(r"`[^`\n]+`")

    for p in all_md:
        rel_parts = p.relative_to(bank_root).parts
        if "_plugins-instalados" in rel_parts or p.name in generated_names:
            continue
        rel_src = p.relative_to(bank_root).as_posix()
        in_fence = False
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            cleaned = inline_code_re.sub("", line)
            for match in link_re.finditer(cleaned):
                raw_target = match.group(1).split("|", 1)[0].split("#", 1)[0].strip()
                if not raw_target:
                    continue
                total_links += 1
                key = raw_target.replace("\\", "/").lstrip("./").lower()
                if key.endswith(".md"):
                    key = key[:-3]
                if key in by_rel or (bank_root / raw_target).exists() or (bank_root / f"{raw_target}.md").exists():
                    continue
                if "/" not in key:
                    matches = by_stem.get(key, [])
                    if len(matches) == 1:
                        continue
                    if len(matches) > 1:
                        ambiguous.append({"source": rel_src, "line": lineno, "target": raw_target, "matches": matches})
                        continue
                broken.append({"source": rel_src, "line": lineno, "target": raw_target})

    return {"total_links": total_links, "broken": broken, "ambiguous": ambiguous}


def format_search_results(
    results: list[dict], query: str, as_json: bool = False
) -> int:
    if as_json:
        print(json.dumps({"query": query, "count": len(results), "results": results}, ensure_ascii=False, indent=2))
        return 0
    if not results:
        print(f"Nenhum resultado para '{query}'.")
        return 0
    for item in results:
        print(f"[score={item['score']:.2f} | u={item.get('utility', 0.5):.2f} | {item['type']}] {item['rel']}:{item['line']} -> {item['snippet']}")
        if item.get("adapted"):
            print(f"   [adapted] {item['adapted']}")
        parts = [f"tags: {', '.join(item['tags'])}" if item["tags"] else "", f"causes: {', '.join(item['causes'])}" if item["causes"] else "", f"outcome: {item['outcome']}" if item.get("outcome") else "", f"review_after: {item['review_after']}" if item.get("review_after") else "", f"supersedes: {item['supersedes']}" if item.get("supersedes") else ""]
        meta_parts = [p for p in parts if p]
        if meta_parts:
            print(f"   {' | '.join(meta_parts)}")
    return 0
