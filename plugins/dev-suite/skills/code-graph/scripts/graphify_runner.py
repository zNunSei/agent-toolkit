#!/usr/bin/env python3
"""
Graphify Execution Runner (`graphify_runner.py`)
Encapsulates graph generation, file detection, AST extraction, clustering,
health auditing, and export routines for the code-graph skill.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def get_paths(target_dir: str | None = None) -> tuple[Path, Path]:
    root = Path(target_dir).resolve() if target_dir else Path.cwd()
    out = root / "graphify-out"
    out.mkdir(parents=True, exist_ok=True)
    return root, out


def cmd_detect(args: argparse.Namespace) -> int:
    try:
        from graphify.detect import detect
        from graphify.paths import out_path
        from graphify.watch import _read_build_excludes, _read_build_gitignore
    except ImportError:
        print("[ERROR] graphify library not installed. Install with: pip install graphifyy", file=sys.stderr)
        return 1

    root, out = get_paths(args.path)
    res = detect(root, extra_excludes=_read_build_excludes(out_path()), gitignore=_read_build_gitignore(out_path()))
    
    (out / ".graphify_detect.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / ".graphify_root").write_text(str(root), encoding="utf-8")

    total_files = res.get("total_files", 0)
    total_words = res.get("total_words", 0)
    files = res.get("files", {})

    print(f"Corpus: {total_files} files · ~{total_words:,} words")
    for category in ("code", "document", "paper", "image", "video"):
        cat_files = files.get(category, [])
        if cat_files:
            print(f"  {category:<10}: {len(cat_files)} files")
    return 0


def cmd_ast(args: argparse.Namespace) -> int:
    try:
        from graphify.extract import collect_files, extract
    except ImportError:
        print("[ERROR] graphify library not installed.", file=sys.stderr)
        return 1

    root, out = get_paths(args.path)
    detect_path = out / ".graphify_detect.json"
    if not detect_path.exists():
        print("[ERROR] Run detect first.", file=sys.stderr)
        return 1

    detect_data = json.loads(detect_path.read_text(encoding="utf-8"))
    code_files = []
    for f in detect_data.get("files", {}).get("code", []):
        p = Path(f)
        code_files.extend(collect_files(p) if p.is_dir() else [p])

    if code_files:
        result = extract(code_files, cache_root=root, root=root)
        (out / ".graphify_ast.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"AST extraction complete: {len(result['nodes'])} nodes, {len(result['edges'])} edges")
    else:
        empty = {"nodes": [], "edges": [], "input_tokens": 0, "output_tokens": 0}
        (out / ".graphify_ast.json").write_text(json.dumps(empty), encoding="utf-8")
        print("No code files found - AST pass skipped.")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    try:
        from graphify.build import build_from_json
        from graphify.cluster import cluster, score_all
        from graphify.analyze import god_nodes, surprising_connections, suggest_questions
        from graphify.report import generate
        from graphify.export import to_json
    except ImportError:
        print("[ERROR] graphify library not installed.", file=sys.stderr)
        return 1

    root, out = get_paths(args.path)
    extract_path = out / ".graphify_extract.json"
    
    # If no merged extract, check if AST alone is available (code-only fast path)
    if not extract_path.exists():
        ast_path = out / ".graphify_ast.json"
        if ast_path.exists():
            ast_data = json.loads(ast_path.read_text(encoding="utf-8"))
            extract_path.write_text(json.dumps(ast_data), encoding="utf-8")
        else:
            print("[ERROR] No extraction found. Run detect and ast/extract first.", file=sys.stderr)
            return 1

    extraction = json.loads(extract_path.read_text(encoding="utf-8"))
    detect_path = out / ".graphify_detect.json"
    detection = json.loads(detect_path.read_text(encoding="utf-8")) if detect_path.exists() else {}

    G = build_from_json(extraction, root=str(root), directed=args.directed)
    if G.number_of_nodes() == 0:
        print("[ERROR] Graph is empty - extraction produced zero nodes.", file=sys.stderr)
        return 1

    communities = cluster(G)
    cohesion = score_all(G, communities)
    tokens = {"input": extraction.get("input_tokens", 0), "output": extraction.get("output_tokens", 0)}
    gods = god_nodes(G)
    surprises = surprising_connections(G, communities)
    labels = {cid: f"Community {cid}" for cid in communities}
    questions = suggest_questions(G, communities, labels)

    wrote = to_json(G, communities, str(out / "graph.json"), force=args.force)
    if not wrote:
        print("[ERROR] Refused to shrink graphify-out/graph.json (use --force to allow shrink).", file=sys.stderr)
        return 1

    report = generate(G, communities, cohesion, labels, gods, surprises, detection, tokens, str(root), suggested_questions=questions)
    (out / "GRAPH_REPORT.md").write_text(report, encoding="utf-8")

    analysis = {
        "communities": {str(k): v for k, v in communities.items()},
        "cohesion": {str(k): v for k, v in cohesion.items()},
        "gods": gods,
        "surprises": surprises,
        "questions": questions,
    }
    (out / ".graphify_analysis.json").write_text(json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Graph built: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, {len(communities)} communities")
    return 0


def cmd_health(args: argparse.Namespace) -> int:
    try:
        from graphify.diagnostics import diagnose_extraction, format_diagnostic_report
    except ImportError:
        print("[ERROR] graphify library not installed.", file=sys.stderr)
        return 1

    root, out = get_paths(args.path)
    extract_path = out / ".graphify_extract.json"
    if not extract_path.exists():
        extract_path = out / ".graphify_ast.json"
    if not extract_path.exists():
        print("[ERROR] No extraction file found to inspect.", file=sys.stderr)
        return 1

    extraction = json.loads(extract_path.read_text(encoding="utf-8"))
    summary = diagnose_extraction(extraction, directed=args.directed, root=str(root))
    print(format_diagnostic_report(summary))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    _, out = get_paths(args.path)
    report_file = out / "GRAPH_REPORT.md"
    if not report_file.exists():
        print(f"[ERROR] {report_file} does not exist. Run build first.", file=sys.stderr)
        return 1

    text = report_file.read_text(encoding="utf-8")
    sections = []
    capture = False
    current_sec = []

    for line in text.splitlines():
        if line.startswith("## ") or line.startswith("# "):
            header = line.strip("# ").strip().lower()
            if any(k in header for k in ("god node", "surprising connection", "suggested question")):
                capture = True
                current_sec.append(line)
            else:
                if capture and current_sec:
                    sections.append("\n".join(current_sec))
                    current_sec = []
                capture = False
        elif capture:
            current_sec.append(line)

    if current_sec:
        sections.append("\n".join(current_sec))

    if sections:
        print("\n\n".join(sections))
    else:
        print(text[:2000])
    return 0


def main():
    parser = argparse.ArgumentParser(description="Graphify Pipeline Runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # detect
    p_detect = subparsers.add_parser("detect", help="Scan corpus and detect files")
    p_detect.add_argument("path", nargs="?", default=".", help="Target path")

    # ast
    p_ast = subparsers.add_parser("ast", help="Run structural AST extraction on code")
    p_ast.add_argument("path", nargs="?", default=".", help="Target path")

    # build
    p_build = subparsers.add_parser("build", help="Build graph, cluster communities, generate report")
    p_build.add_argument("path", nargs="?", default=".", help="Target path")
    p_build.add_argument("--directed", action="store_true", help="Preserve edge directions")
    p_build.add_argument("--force", action="store_true", help="Allow graph shrink on disk")

    # health
    p_health = subparsers.add_parser("health", help="Check graph health and edge consistency")
    p_health.add_argument("path", nargs="?", default=".", help="Target path")
    p_health.add_argument("--directed", action="store_true", help="Inspect as directed graph")

    # summary
    p_summary = subparsers.add_parser("summary", help="Print God Nodes, Surprises, and Suggested Questions")
    p_summary.add_argument("path", nargs="?", default=".", help="Target path")

    args = parser.parse_args()

    if args.command == "detect":
        sys.exit(cmd_detect(args))
    elif args.command == "ast":
        sys.exit(cmd_ast(args))
    elif args.command == "build":
        sys.exit(cmd_build(args))
    elif args.command == "health":
        sys.exit(cmd_health(args))
    elif args.command == "summary":
        sys.exit(cmd_summary(args))


if __name__ == "__main__":
    main()
