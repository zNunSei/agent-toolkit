#!/usr/bin/env python3
"""
Antigravity Lazy Skill Loader & Ranked Skill Router.
Loads skill definitions on-demand based on triggers and token scoring,
and supports progressive L0/L1/L2 inspection (--search, --inspect, --load).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

AGENTES_ROOT = Path(r"C:\Agentes")
TOOLKIT_DIR = AGENTES_ROOT / "agent-toolkit"
SKILL_INDEX_PATH = TOOLKIT_DIR / "skill-index.json"
TRIGGER_MAP_PATH = TOOLKIT_DIR / "skill-triggers.json"
SKILLS_JSON_PATH = Path.home() / ".gemini" / "config" / "skills.json"

CORE_SKILLS = {
    "agent-setup", "code-minimalist", "git-hygiene", "human-writer",
    "llm-router", "memory-engine", "rtk", "skill-governor",
    "token-compressor", "find-skills",
}

_WORD_RE = re.compile(r"[a-z0-9à-ÿ][a-z0-9à-ÿ+.#_-]*", re.I)


def load_json(path: Path) -> dict[str, Any]:
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def resolve_skill_dir(
    skill_name: str,
    plugin_name: str | None = None,
    toolkit_dir: Path = TOOLKIT_DIR,
) -> Path | None:
    """Resolve the directory containing SKILL.md for a core or plugin skill."""
    candidates: list[Path] = []
    if plugin_name is None:
        candidates.append(toolkit_dir / skill_name)
    else:
        plugins_root = toolkit_dir / "plugins"
        candidates.extend([
            plugins_root / plugin_name / "skills" / skill_name,
            plugins_root / plugin_name,
        ])
        if plugins_root.is_dir():
            for suite_dir in sorted(plugins_root.iterdir()):
                theme_dir = suite_dir / "themes" / plugin_name
                if theme_dir.is_dir():
                    candidates.extend([
                        theme_dir / "skills" / skill_name,
                        theme_dir,
                    ])
    for cand in candidates:
        if (cand / "SKILL.md").is_file():
            return cand
    return None


def iter_catalog_skills(
    skill_index: dict[str, Any],
    toolkit_dir: Path = TOOLKIT_DIR,
) -> list[dict[str, Any]]:
    """Yield metadata descriptors for every core and plugin skill in skill-index.json."""
    items: list[dict[str, Any]] = []
    for skill in skill_index.get("core", []):
        path = resolve_skill_dir(skill, None, toolkit_dir=toolkit_dir)
        items.append({"skill": skill, "plugin": None, "scope": "core", "path": path})
    for plugin_name, skills in skill_index.get("plugins", {}).items():
        for skill in skills:
            path = resolve_skill_dir(skill, plugin_name, toolkit_dir=toolkit_dir)
            items.append({"skill": skill, "plugin": plugin_name, "scope": "plugin", "path": path})
    return items


def parse_skill_document(skill_dir: Path) -> dict[str, str]:
    """Parse frontmatter (name, description) and Markdown body from SKILL.md."""
    skill_md = Path(skill_dir) / "SKILL.md"
    if not skill_md.is_file():
        return {"name": Path(skill_dir).name, "description": "", "body": ""}
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    body = text
    frontmatter = ""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            frontmatter = parts[1]
            body = parts[2].lstrip("\r\n")
    name_match = re.search(r"^name:\s*(.+)$", frontmatter or text[:2000], re.MULTILINE)
    desc_match = re.search(r"^description:\s*(.+)$", frontmatter or text[:2000], re.MULTILINE)
    name = name_match.group(1).strip().strip("\"'") if name_match else Path(skill_dir).name
    desc = desc_match.group(1).strip().strip("\"'") if desc_match else ""
    if desc in (">-", "|", ">", "|-") and frontmatter:
        collected: list[str] = []
        capture = False
        for line in frontmatter.splitlines():
            if line.startswith("description:"):
                capture = True
                continue
            if capture:
                if line.startswith((" ", "\t")):
                    collected.append(line.strip())
                else:
                    break
        desc = " ".join(collected).strip()
    return {"name": name, "description": desc, "body": body}


def extract_skill_metadata(skill_path: Path | str) -> tuple[str | None, str]:
    """Extract (name, description) from SKILL.md (compatible with legacy callers)."""
    skill_md = Path(skill_path) / "SKILL.md"
    if not skill_md.exists():
        return None, ""
    try:
        doc = parse_skill_document(Path(skill_path))
        return doc["name"], doc["description"]
    except OSError:
        return None, ""


def _tokenize(text: str) -> set[str]:
    return {tok.lower() for tok in _WORD_RE.findall(text or "") if len(tok) >= 2}


def search_skills(
    query: str,
    skill_index: dict[str, Any],
    trigger_map: dict[str, list[str]] | None = None,
    limit: int = 8,
    toolkit_dir: Path = TOOLKIT_DIR,
) -> list[dict[str, Any]]:
    """Rank catalog skills against a query using trigger boost + token weights."""
    q_text = (query or "").strip().lower()
    q_tokens = _tokenize(q_text)
    if not q_tokens and not q_text:
        return []

    trigger_hits: dict[str, float] = {}
    if trigger_map:
        for trigger, skills in trigger_map.items():
            if trigger.lower() in q_text:
                for sk in skills:
                    trigger_hits[sk] = trigger_hits.get(sk, 0.0) + 4.0

    results: list[dict[str, Any]] = []
    for item in iter_catalog_skills(skill_index, toolkit_dir=toolkit_dir):
        if item["path"] is None:
            continue
        doc = parse_skill_document(item["path"])
        name_l = doc["name"].lower()
        desc_l = doc["description"].lower()
        body_head = doc["body"][:4000].lower()

        score = trigger_hits.get(item["skill"], 0.0)
        if q_text and (q_text in name_l or q_text in desc_l):
            score += 5.0
        for tok in q_tokens:
            if tok in name_l:
                score += 3.0
            if tok in desc_l:
                score += 1.5
            elif tok in body_head:
                score += 0.5
        if score <= 0.0:
            continue

        body_tokens = max(len(_tokenize(body_head)), 1)
        score += 1.0 / math.sqrt(body_tokens)
        results.append({
            "skill": item["skill"],
            "name": doc["name"],
            "scope": item["scope"],
            "plugin": item["plugin"],
            "score": round(score, 3),
            "description": doc["description"][:300],
            "path": str(item["path"]).replace("\\", "/"),
        })

    results.sort(key=lambda r: (-r["score"], r["skill"]))
    return results[: max(1, limit)]


def _lookup_skill(
    identifier: str,
    skill_index: dict[str, Any],
    toolkit_dir: Path = TOOLKIT_DIR,
) -> dict[str, Any] | None:
    needle = (identifier or "").strip().lower()
    for item in iter_catalog_skills(skill_index, toolkit_dir=toolkit_dir):
        if item["path"] is None:
            continue
        doc = parse_skill_document(item["path"])
        if item["skill"].lower() == needle or doc["name"].lower() == needle:
            return {**item, **doc}
    return None


def get_skills_for_message(
    message: str,
    trigger_map: dict[str, list[str]],
    skill_index: dict[str, Any],
    toolkit_dir: Path = TOOLKIT_DIR,
) -> set[str]:
    """Determine which plugin skills to load using explicit triggers + strong ranked matches."""
    message_lower = message.lower()
    triggered_skills: set[str] = set()

    for trigger, skills in trigger_map.items():
        if trigger in message_lower:
            triggered_skills.update(skills)

    for plugin_name, skills in skill_index.get("plugins", {}).items():
        if plugin_name.replace("-", " ") in message_lower:
            triggered_skills.update(skills)

    # Supplement literal triggers with high-confidence ranked hits (skip core-only matches).
    for hit in search_skills(message, skill_index, trigger_map=None, limit=3, toolkit_dir=toolkit_dir):
        if hit["scope"] == "plugin" and hit["score"] >= 6.0:
            triggered_skills.add(hit["skill"])

    return triggered_skills


def build_skill_entries(
    triggered_skills: set[str],
    skill_index: dict[str, Any],
    toolkit_dir: Path = TOOLKIT_DIR,
) -> list[dict[str, str]]:
    """Build skills.json entries for core + triggered plugin skills."""
    entries: list[dict[str, str]] = []
    for item in iter_catalog_skills(skill_index, toolkit_dir=toolkit_dir):
        if item["scope"] == "core" or item["skill"] in triggered_skills:
            if item["path"] is None:
                continue
            name, desc = extract_skill_metadata(item["path"])
            entries.append({
                "path": str(item["path"]).replace("\\", "/"),
                "name": name or item["skill"],
                "description": desc[:500] if desc else "",
            })
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lazy skill loader and ranked L0/L1/L2 skill router.")
    parser.add_argument("message", nargs="*", help="User message for hook mode.")
    parser.add_argument("--search", help="Search catalog skills by query (L0).")
    parser.add_argument("--inspect", help="Inspect skill metadata (L0/L1; add --include-body for L2).")
    parser.add_argument("--load", help="Render skill prompt block for a task.")
    parser.add_argument("--task", default="", help="Task text paired with --load.")
    parser.add_argument("--include-body", action="store_true", help="Include full SKILL.md body in --inspect.")
    parser.add_argument("--limit", type=int, default=8, help="Max results for --search.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    trigger_map = load_json(TRIGGER_MAP_PATH)
    skill_index = load_json(SKILL_INDEX_PATH)

    if args.search is not None:
        hits = search_skills(args.search, skill_index, trigger_map=trigger_map, limit=args.limit)
        if args.json:
            print(json.dumps({"query": args.search, "count": len(hits), "results": hits}, indent=2, ensure_ascii=False))
        else:
            for h in hits:
                print(f"[{h['score']:.2f}] {h['skill']} ({h['scope']}) — {h['description'][:100]}")
        return 0

    if args.inspect is not None:
        found = _lookup_skill(args.inspect, skill_index)
        if not found:
            print(json.dumps({"error": "skill not found", "skill": args.inspect}) if args.json else f"Skill não encontrada: {args.inspect}", file=sys.stderr)
            return 1
        payload: dict[str, Any] = {
            "skill": found["skill"],
            "name": found["name"],
            "scope": found["scope"],
            "plugin": found["plugin"],
            "description": found["description"],
            "path": str(found["path"]).replace("\\", "/"),
        }
        if args.include_body:
            payload["body"] = found["body"]
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print(f"{payload['name']} ({payload['scope']}) — {payload['description']}\nPath: {payload['path']}")
            if args.include_body:
                print("\n" + payload["body"])
        return 0

    if args.load is not None:
        found = _lookup_skill(args.load, skill_index)
        if not found:
            print(f"Skill não encontrada: {args.load}", file=sys.stderr)
            return 1
        task_block = f"\n\n## Tarefa\n{args.task.strip()}" if args.task.strip() else ""
        prompt_block = f"# {found['name']} ({found['scope']})\n{found['description']}{task_block}\n\n{found['body']}"
        if args.json:
            print(json.dumps({"skill": found["skill"], "prompt": prompt_block}, indent=2, ensure_ascii=False))
        else:
            print(prompt_block)
        return 0

    message = " ".join(args.message) if args.message else (sys.stdin.read() if not sys.stdin.isatty() else "")
    if not message.strip():
        return 0

    triggered = get_skills_for_message(message, trigger_map, skill_index)
    entries = build_skill_entries(triggered, skill_index)
    SKILLS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SKILLS_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump({"entries": entries}, f, indent=2, ensure_ascii=False)

    print(f"[LazyLoader] Loaded {len(entries)} skills (core: {len(skill_index.get('core', []))}, triggered: {len(triggered)})", file=sys.stderr)
    if triggered:
        print(f"[LazyLoader] Triggered: {', '.join(sorted(triggered))}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
