#!/usr/bin/env python3
"""
Ponytail Graph Auditor (Anti-Bloat & Dead Code Detection).
Uses Graphify's AST knowledge graph (graphify-out/graph.json) to pinpoint:
1. Dead code candidates (zero inbound callers).
2. God nodes (excessive coupling / bloat violations).
"""

import sys
import json
from pathlib import Path

def main():
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    graph_path = target_dir / "graphify-out" / "graph.json"

    if not graph_path.exists():
        print(f"Error: graph.json not found in {target_dir / 'graphify-out'}.")
        print("Run 'graphify extract .' first.")
        sys.exit(1)

    with open(graph_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    nodes = data.get("nodes", [])
    edges = data.get("links", []) or data.get("edges", [])

    in_degree = {n["id"]: 0 for n in nodes}
    out_degree = {n["id"]: 0 for n in nodes}

    for edge in edges:
        src = edge.get("source")
        tgt = edge.get("target")
        if tgt in in_degree:
            in_degree[tgt] += 1
        if src in out_degree:
            out_degree[src] += 1

    # Dead code candidates: code elements with zero inbound references (excluding entrypoints like main)
    dead_code = []
    for n in nodes:
        nid = n["id"]
        label = n.get("label", nid)
        kind = n.get("type", "unknown")
        if in_degree.get(nid, 0) == 0 and out_degree.get(nid, 0) > 0:
            if not any(k in label.lower() for k in ("main", "mod", "app", "test", "build")):
                dead_code.append((label, kind, out_degree.get(nid, 0)))

    # God nodes: top 5 highest total degree
    god_nodes = sorted(nodes, key=lambda n: in_degree.get(n["id"], 0) + out_degree.get(n["id"], 0), reverse=True)[:5]

    print("=" * 60)
    print(f"PONYTAIL GRAPH AUDIT: {target_dir.resolve().name}")
    print(f"Total Nodes: {len(nodes)} | Total Edges: {len(edges)}")
    print("=" * 60)

    print("\n[!] Top Couplings (God Nodes - Risk of Bloat):")
    for g in god_nodes:
        gid = g["id"]
        total = in_degree.get(gid, 0) + out_degree.get(gid, 0)
        print(f"  * {g.get('label', gid)} ({g.get('type', 'node')}) - {total} connections (in: {in_degree.get(gid, 0)}, out: {out_degree.get(gid, 0)})")

    print(f"\n[?] Unreferenced Symbols (Dead Code Candidates: {len(dead_code)}):")
    for label, kind, out_deg in dead_code[:10]:
        print(f"  - {label} [{kind}] (calls {out_deg} dependencies but has 0 inbound callers)")

    if len(dead_code) > 10:
        print(f"  ... and {len(dead_code) - 10} more.")
    print("=" * 60)

if __name__ == "__main__":
    main()
