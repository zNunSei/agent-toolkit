#!/usr/bin/env python3
"""
Ponytail Graph Auditor (Anti-Bloat, Dead Code & Change Impact).
Primary engine: codebase-memory-mcp CLI (Hybrid LSP + Cypher + detect_changes).
Fallback engine: Graphify AST graph (graphify-out/graph.json) if CBM binary is absent.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

CBM_DEFAULT_BIN = Path(r"C:\Agentes\tools\bin\codebase-memory-mcp.exe")


def _find_cbm() -> str | None:
    if CBM_DEFAULT_BIN.is_file():
        return str(CBM_DEFAULT_BIN)
    return shutil.which("codebase-memory-mcp")


def _run_cbm(exe: str, tool: str, args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(
        [exe, "cli", "--quiet", tool, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def _norm_path(p: str) -> str:
    return p.replace("\\", "/").rstrip("/").lower()


def _ensure_project(exe: str, target_dir: Path, reindex: bool = False) -> str | None:
    target_norm = _norm_path(str(target_dir.resolve()))
    rc, out, _ = _run_cbm(exe, "list_projects", ["--format", "json"])
    if rc == 0 and out:
        try:
            data = json.loads(out)
            for proj in data.get("projects", []):
                if _norm_path(proj.get("root_path", "")) == target_norm:
                    if reindex:
                        _run_cbm(exe, "index_repository", ["--repo-path", str(target_dir.resolve())])
                    return proj["name"]
        except json.JSONDecodeError:
            pass

    rc, out, err = _run_cbm(exe, "index_repository", ["--repo-path", str(target_dir.resolve())])
    if rc != 0:
        print(f"Error indexing {target_dir}: {err or out}", file=sys.stderr)
        return None
    try:
        return json.loads(out).get("project")
    except json.JSONDecodeError:
        return None


def _audit_with_cbm(exe: str, target_dir: Path, reindex: bool, skip_impact: bool) -> int:
    proj = _ensure_project(exe, target_dir, reindex=reindex)
    if not proj:
        return 1

    print("=" * 64)
    print(f"PONYTAIL GRAPH AUDIT (CBM Hybrid LSP): {target_dir.resolve().name}")
    print(f"Project ID: {proj}")
    print("=" * 64)

    # 1. God Nodes / High-Degree Symbols
    rc, out, _ = _run_cbm(
        exe,
        "search_graph",
        ["--project", proj, "--label", "Function", "--min-degree", "12", "--limit", "50", "--format", "json"],
    )
    print("\n[!] Top Couplings (God Nodes - degree >= 12):")
    if rc == 0 and out:
        try:
            payload = json.loads(out)
            parsed: list[tuple[int, int, int, str, str]] = []
            for grp in payload.get("groups", []):
                fpath = grp.get("file", "")
                for row in grp.get("rows", []):
                    if len(row) >= 5:
                        name, in_d, out_d = str(row[0]), int(row[3]), int(row[4])
                        parsed.append((in_d + out_d, in_d, out_d, name, fpath))
            parsed.sort(key=lambda x: x[0], reverse=True)
            if not parsed:
                print("  (none detected with degree >= 12)")
            for deg, in_d, out_d, name, fpath in parsed[:10]:
                print(f"  * {name} ({fpath}) - deg={deg} (in:{in_d}, out:{out_d})")
        except (json.JSONDecodeError, ValueError, TypeError):
            print(out[:600])

    # 2. Dead Code Candidates (0 inbound CALLS / CALL_REFERENCE / USAGE via Hybrid LSP)
    cypher = (
        "MATCH (f:Function) "
        "WHERE NOT EXISTS { (f)<-[:CALLS]-() } "
        "AND NOT EXISTS { (f)<-[:CALL_REFERENCE]-() } "
        "AND NOT EXISTS { (f)<-[:USAGE]-() } "
        "RETURN f.name, f.file_path LIMIT 60"
    )
    rc, out, _ = _run_cbm(exe, "query_graph", ["--project", proj, "--query", cypher, "--format", "json"])
    dead: list[tuple[str, str]] = []
    if rc == 0 and out:
        try:
            for row in json.loads(out).get("rows", []):
                name = str(row[0]) if len(row) > 0 else ""
                fpath = str(row[1]) if len(row) > 1 else ""
                low = name.lower()
                fpath_low = fpath.replace("\\", "/").lower()
                if any(t in fpath_low for t in ("/__tests__/", "/tests/", ".test.", ".spec.")):
                    continue
                if any(k in low for k in ("main", "test", "setup", "init", "run_", "cli")):
                    continue
                if fpath_low.endswith((".tsx", ".jsx")) and (
                    name.endswith("View")
                    or name.startswith("handle")
                    or (name.startswith("on") and len(name) > 2 and name[2].isupper())
                ):
                    continue
                dead.append((name, fpath))
        except json.JSONDecodeError:
            pass

    print(f"\n[?] Unreferenced Functions (Dead Code Candidates: {len(dead)}):")
    for name, fpath in dead[:12]:
        print(f"  - {name} ({fpath})")
    if len(dead) > 12:
        print(f"  ... and {len(dead) - 12} more.")

    # 3. Git Diff Blast Radius (detect_changes)
    if not skip_impact and (target_dir / ".git").exists():
        print("\n[~] Git Change Impact (detect_changes):")
        rc, out, err = _run_cbm(exe, "detect_changes", ["--project", proj, "--limit", "25"])
        if rc == 0 and out:
            for line in out.splitlines()[:25]:
                print(f"  {line}")
        else:
            print(f"  (unavailable: {(err or out)[:160]})")

    print("=" * 64)
    return 0


def _audit_with_graphify(target_dir: Path) -> int:
    graph_path = target_dir / "graphify-out" / "graph.json"
    if not graph_path.exists():
        print(f"Error: neither codebase-memory-mcp nor {graph_path} found.", file=sys.stderr)
        return 1

    with open(graph_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    nodes = data.get("nodes", [])
    edges = data.get("links", []) or data.get("edges", [])
    in_degree = {n["id"]: 0 for n in nodes}
    out_degree = {n["id"]: 0 for n in nodes}

    for edge in edges:
        src, tgt = edge.get("source"), edge.get("target")
        if tgt in in_degree:
            in_degree[tgt] += 1
        if src in out_degree:
            out_degree[src] += 1

    dead_code = [
        (n.get("label", n["id"]), n.get("type", "unknown"), out_degree.get(n["id"], 0))
        for n in nodes
        if in_degree.get(n["id"], 0) == 0
        and out_degree.get(n["id"], 0) > 0
        and not any(k in n.get("label", "").lower() for k in ("main", "mod", "app", "test", "build"))
    ]
    god_nodes = sorted(
        nodes, key=lambda n: in_degree.get(n["id"], 0) + out_degree.get(n["id"], 0), reverse=True
    )[:5]

    print("=" * 60)
    print(f"PONYTAIL GRAPH AUDIT (Graphify fallback): {target_dir.resolve().name}")
    print(f"Total Nodes: {len(nodes)} | Total Edges: {len(edges)}")
    print("=" * 60)
    print("\n[!] Top Couplings (God Nodes - Risk of Bloat):")
    for g in god_nodes:
        gid = g["id"]
        total = in_degree.get(gid, 0) + out_degree.get(gid, 0)
        print(f"  * {g.get('label', gid)} ({g.get('type', 'node')}) - {total} connections")
    print(f"\n[?] Unreferenced Symbols (Dead Code Candidates: {len(dead_code)}):")
    for label, kind, out_deg in dead_code[:10]:
        print(f"  - {label} [{kind}] (calls {out_deg}, 0 inbound)")
    print("=" * 60)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponytail Graph Auditor (CBM Hybrid LSP + Graphify fallback)")
    parser.add_argument("target", nargs="?", default=".", help="Repository directory to audit")
    parser.add_argument("--reindex", action="store_true", help="Force reindex in codebase-memory-mcp")
    parser.add_argument("--no-impact", action="store_true", help="Skip git detect_changes check")
    parser.add_argument("--legacy-graphify", action="store_true", help="Force legacy graphify-out/graph.json")
    args = parser.parse_args()

    target_dir = Path(args.target)
    exe = None if args.legacy_graphify else _find_cbm()
    if exe:
        return _audit_with_cbm(exe, target_dir, reindex=args.reindex, skip_impact=args.no_impact)
    return _audit_with_graphify(target_dir)


if __name__ == "__main__":
    sys.exit(main())
