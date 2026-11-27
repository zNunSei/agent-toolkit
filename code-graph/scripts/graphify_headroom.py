#!/usr/bin/env python3
"""
Graphify + Headroom + FreeLLMAPI Compressed Query Pipeline.
Queries the local graphify knowledge graph (graphify-out/graph.json),
compresses the graph slice using Headroom, and answers architecture
queries using the local FreeLLMAPI router with zero cloud quota usage.
"""

import sys
import json
import argparse
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\freellmapi-router\scripts\call_freellmapi.py")

GRAPHIFY_PROMPT = """
You are a senior software architect analyzing a project's knowledge graph.
User Query: {query}

Relevant Graph Slice:
{graph_slice}

Answer the query thoroughly based strictly on the graph nodes, dependencies, and communities.
"""

def main():
    parser = argparse.ArgumentParser(description="Query Graphify knowledge graph via FreeLLMAPI.")
    parser.add_argument("query", help="Architectural question or symbol/file query")
    parser.add_argument("--project-dir", default=".", help="Root directory containing graphify-out/")
    parser.add_argument("--model", default="smart", help="FreeLLMAPI model (default: smart)")
    args = parser.parse_args()

    project_path = Path(args.project_dir).resolve()
    graph_json = project_path / "graphify-out" / "graph.json"
    
    if not graph_json.exists():
        # Fallback to skills repo graphify-out if in subproject
        alt_graph = Path(r"C:\Projetos\agent-toolkit\graphify-out\graph.json")
        if alt_graph.exists():
            graph_json = alt_graph
        else:
            print(f"Error: graphify-out/graph.json not found in {project_path}. Run /graphify first.", file=sys.stderr)
            sys.exit(1)

    print(f"[1/2] Loading graph from {graph_json}...")
    try:
        data = json.loads(graph_json.read_text(encoding="utf-8"))
        # Extract matching nodes/links for the query
        keywords = args.query.lower().split()
        matched_nodes = [
            n for n in data.get("nodes", [])
            if any(k in n.get("id", "").lower() or k in n.get("label", "").lower() for k in keywords)
        ][:30]
        
        slice_data = {
            "matched_nodes": matched_nodes,
            "graph_summary": {
                "total_nodes": len(data.get("nodes", [])),
                "total_edges": len(data.get("links", data.get("edges", []))),
                "communities": data.get("communities", [])[:5]
            }
        }
        graph_slice_str = json.dumps(slice_data, indent=2)
    except Exception as e:
        print(f"Error reading graph: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"[2/2] Analyzing architecture with FreeLLMAPI ({args.model}) + Headroom compression...")
    prompt = GRAPHIFY_PROMPT.format(query=args.query, graph_slice=graph_slice_str)
    
    cmd = [
        sys.executable,
        str(ROUTER_SCRIPT),
        "--model", args.model,
        "--compress", "stacked",
        "--prompt", prompt
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    print("\n" + "=" * 60)
    print(res.stdout)
    print("=" * 60)

if __name__ == "__main__":
    main()
