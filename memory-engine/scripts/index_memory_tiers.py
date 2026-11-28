#!/usr/bin/env python3
"""
index_memory_tiers.py - Hierarchical L0/L1/L2 context indexer for bank-memory.
Inspired by OpenViking's tiered context loading without external servers or AGPL dependencies.

Tiers:
  L0 (.abstract.md) -> 1-sentence summary for instant relevance checks (~30 tokens)
  L1 (.overview.md) -> Structured directory map with file descriptions and line counts
  L2 (*.md)         -> Original full Markdown files, loaded only on demand

Usage:
    python index_memory_tiers.py
    python index_memory_tiers.py --project agent-toolkit
    python index_memory_tiers.py --use-llm --model fast
    python index_memory_tiers.py --read agent-toolkit --tier l0
    python index_memory_tiers.py --search "token" --scope trajectories
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_BANK_ROOT = Path(r"C:\Projetos\bank-memory")
ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\llm-router\scripts\call_freellmapi.py")
GENERATED_NAMES = {".abstract.md", ".overview.md"}
IGNORED_DIRS = {".git", "_template", "__pycache__", "node_modules"}


def extract_file_summary(md_path: Path) -> dict:
    """Extract title, first meaningful description line, headings, and line count."""
    text = md_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    title = md_path.stem
    description = ""
    headings: list[str] = []

    in_frontmatter = False
    for idx, raw in enumerate(lines):
        line = raw.strip()
        if idx == 0 and line == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if line == "---":
                in_frontmatter = False
            continue
        if not line:
            continue
        if line.startswith("# "):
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

    return {
        "title": title,
        "description": description,
        "headings": headings[:5],
        "lines": len(lines),
        "mtime": datetime.fromtimestamp(md_path.stat().st_mtime).strftime("%Y-%m-%d"),
    }


def llm_abstract(folder_name: str, entries: list[tuple[str, dict]], model: str) -> str | None:
    """Optionally enrich L0 abstract via local FreeLLMAPI (zero quota)."""
    if not ROUTER_SCRIPT.exists():
        return None
    bullet_list = "\n".join(
        f"- {rel}: {meta['title']} — {meta['description']}" for rel, meta in entries[:25]
    )
    prompt = (
        f"Escreva exatamente UMA frase direta em português (máximo 30 palavras, sem rodeios) "
        f"resumindo o escopo da pasta de memória '{folder_name}' com base nos arquivos abaixo:\n"
        f"{bullet_list}"
    )
    proc = subprocess.run(
        [
            sys.executable,
            str(ROUTER_SCRIPT),
            "--model",
            model,
            "--compress",
            "stacked",
            "--prompt",
            prompt,
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=45,
    )
    if proc.returncode != 0:
        return None
    try:
        payload = json.loads(proc.stdout)
        content = payload.get("content", "").strip().splitlines()[0].strip()
        return content[:240] if content else None
    except Exception:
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
    abstract_line = None
    if use_llm and entries:
        abstract_line = llm_abstract(target_dir.name, entries, model)
    if not abstract_line:
        abstract_line = build_deterministic_abstract(target_dir.name, entries)

    # L0: .abstract.md
    l0_content = (
        f"# L0 Abstract — {target_dir.name}\n\n"
        f"{abstract_line}\n\n"
        f"_Arquivos L2: {len(entries)} | Atualizado em: {now}_\n"
    )
    (target_dir / ".abstract.md").write_text(l0_content, encoding="utf-8")

    # L1: .overview.md
    l1_lines = [
        f"# L1 Overview — {target_dir.name}",
        "",
        abstract_line,
        "",
        "## Mapa de arquivos (L2 sob demanda)",
        "",
        "| Arquivo (L2) | Título / Tópico | Resumo curto | Linhas | Atualizado |",
        "|---|---|---|---|---|",
    ]
    for rel, meta in entries:
        title = meta["title"].replace("|", "/")
        desc = meta["description"].replace("|", "/")
        l1_lines.append(f"| `{rel}` | {title} | {desc} | {meta['lines']} | {meta['mtime']} |")

    l1_lines.extend(
        [
            "",
            "---",
            f"_Gerado por `index_memory_tiers.py` em {now}. Leia L2 apenas quando necessário._",
            "",
        ]
    )
    (target_dir / ".overview.md").write_text("\n".join(l1_lines), encoding="utf-8")

    return {
        "project": target_dir.name,
        "files": len(entries),
        "abstract": abstract_line,
    }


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
        "# L1 Overview — bank-memory",
        "",
        "Consulte `.abstract.md` (L0) ou `.overview.md` (L1) antes de abrir arquivos completos (L2).",
        "",
        "| Escopo | Arquivos L2 | Resumo L0 |",
        "|---|---|---|",
    ]
    for s in summaries:
        abs_clean = s["abstract"].replace("|", "/")
        l1_lines.append(f"| `{s['project']}/` | {s['files']} | {abs_clean} |")

    l1_lines.extend(["", f"_Gerado por `index_memory_tiers.py` em {now}._", ""])
    (bank_root / ".overview.md").write_text("\n".join(l1_lines), encoding="utf-8")


def search_memory(bank_root: Path, query: str, scope: str | None = None) -> int:
    """Subtree-scoped search prioritizing L0/L1 summaries before L2 snippets."""
    search_root = bank_root / scope if scope else bank_root
    if not search_root.exists():
        print(f"Erro: escopo não encontrado em {search_root}", file=sys.stderr)
        return 1

    pattern = re.compile(re.escape(query), re.IGNORECASE)
    hits: list[tuple[int, str, int, str]] = []

    for md_path in sorted(search_root.rglob("*.md")):
        rel_parts = md_path.relative_to(bank_root).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        tier_rank = 0 if md_path.name == ".abstract.md" else (1 if md_path.name == ".overview.md" else 2)
        rel = md_path.relative_to(bank_root).as_posix()
        for line_no, line in enumerate(md_path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if pattern.search(line):
                hits.append((tier_rank, rel, line_no, line.strip()[:140]))
                if len([h for h in hits if h[1] == rel]) >= 3:
                    break

    hits.sort(key=lambda x: (x[0], x[1], x[2]))
    if not hits:
        print(f"Nenhum resultado para '{query}' em {search_root}.")
        return 0

    for tier_rank, rel, line_no, snippet in hits[:30]:
        tier_label = f"L{tier_rank}"
        print(f"[{tier_label}] {rel}:{line_no} -> {snippet}")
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
    parser = argparse.ArgumentParser(description="Hierarchical L0/L1/L2 indexer for bank-memory.")
    parser.add_argument("--root", type=Path, default=DEFAULT_BANK_ROOT, help="Caminho raiz do bank-memory")
    parser.add_argument("--project", help="Indexar apenas um projeto específico")
    parser.add_argument("--use-llm", action="store_true", help="Enriquecer resumos L0 via FreeLLMAPI")
    parser.add_argument("--model", default="fast", help="Modelo do llm-router (padrão: fast)")
    parser.add_argument("--read", dest="read_project", help="Ler L0/L1 de um projeto (use '.' para raiz)")
    parser.add_argument("--tier", choices=["l0", "l1"], default="l1", help="Camada de leitura (l0 ou l1)")
    parser.add_argument("--search", help="Buscar termo em uma subárvore do bank-memory")
    parser.add_argument("--scope", help="Subpasta para restringir a busca (ex: trajectories, agent-toolkit)")
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args()

    bank_root = args.root.resolve()
    if not bank_root.exists():
        print(f"Erro: diretório bank-memory não encontrado em {bank_root}", file=sys.stderr)
        return 1

    if args.read_project:
        return read_tier(bank_root, args.read_project, args.tier)

    if args.search:
        return search_memory(bank_root, args.search, args.scope)

    if args.project:
        target = bank_root / args.project
        if not target.is_dir():
            print(f"Erro: projeto '{args.project}' não encontrado em {bank_root}", file=sys.stderr)
            return 1
        targets = [target]
    else:
        targets = sorted(
            d for d in bank_root.iterdir() if d.is_dir() and d.name not in IGNORED_DIRS and not d.name.startswith(".")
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
