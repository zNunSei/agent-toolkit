# Graphify Pipeline Reference (`pipeline.md`)

Detailed documentation of the 9-step knowledge graph generation pipeline for codebases, documents, and multimedia.

## Pipeline Architecture

```text
[Files / Repo] ──> Step 1: Environment & Tool Check
               ──> Step 2: Detection & Corpus Sizing
               ──> Step 3: Entity & Relationship Extraction
                     ├── Part A: Code AST (Deterministic, Free)
                     └── Part B: Semantic (LLM / FreeLLMAPI / Subagents)
               ──> Step 4: Graph Building, Louvain/Leiden Clustering & Scoring
               ──> Step 4.5: Integrity & Health Gate
               ──> Step 5: Community Labeling (via FreeLLMAPI or Host Agent)
               ──> Step 6: Visualizations (Interactive HTML / Obsidian Vault)
               ──> Step 9: Manifest Hashing, Cost Accounting & Final Summary
```

---

## Step 1 - Environment & Interpreter Resolution
Ensures `graphifyy` is available via `uv`, `pipx`, or active virtual environment.
- Resolves interpreter path and saves to `graphify-out/.graphify_python`.
- Records root path into `graphify-out/.graphify_root`.

## Step 2 - File Detection & Scope Guard
Detects source files across 5 categories: `code`, `document`, `paper`, `image`, `video`.
- Honors `.gitignore` and `.graphifyignore`.
- If `total_words` > 2,000,000 or `total_files` > 500, suggests subfolder narrowing or `--no-cluster` to avoid runaway costs.

## Step 3 - Entity & Relationship Extraction
1. **Part A (AST Extraction)**:
   Extracts deterministic nodes (functions, classes, modules, imports, calls) for all programming languages using Tree-sitter. Fast and free.
2. **Part B (Semantic Extraction)**:
   For documents (`.md`, `.txt`), papers (`.pdf`), and images (`.png`, `.jpg`).
   - Checks extraction cache (`graphify.cache.check_semantic_cache`).
   - Splits uncached files into chunks (max 20-25 files, max 6,000 lines).
   - Extracts semantic concepts, definitions, and relationships according to `references/extraction-spec.md`.
3. **Part C (Merge)**:
   Combines AST nodes and semantic nodes, deduplicating IDs and preserving edge provenance (`_origin`).

## Step 4 - Graph Assembly, Clustering & Centrality
- Builds NetworkX graph (`DiGraph` if `--directed`, otherwise `Graph`).
- Detects communities using Louvain / Leiden modularity.
- Calculates modularity cohesion scores (`score_all`).
- Detects **God Nodes** (nodes with exceptionally high degree or betweenness centrality).
- Identifies **Surprising Connections** (edges bridging distant, low-coupling communities).
- Writes `graphify-out/graph.json` (with shrink guard protection #479).

## Step 4.5 - Graph Health Check
Non-destructive integrity verification:
- Dangling endpoints.
- Missing target nodes.
- Unintentional self-loops.
- Edge collapse diagnostics.

## Step 5 - Community Semantic Labeling
Assigns concise 2-5 word natural language titles to detected topological clusters.
- Can be automated with zero API cost via `python scripts/graphify_freellm.py label <path>`.
- Generates suggested high-value architectural questions based on bridges between clusters.

## Step 6 - Visualizations & Exports
- **Interactive HTML**: Generates `graphify-out/graph.html` with D3/WebGL force-directed visualizer (auto-collapses to community clusters if nodes > 5,000).
- **Obsidian Vault**: Generates markdown note network if `--obsidian` flag is passed.
- **Additional Formats**: See `references/exports.md` for Cypher (Neo4j/FalkorDB), SVG, GraphML, and MCP server mode.

## Step 9 - Manifest, Cost Tracker & Delivery
- Updates `graphify-out/manifest.json` with cryptographic hashes of all processed files to support fast incremental `--update`.
- Updates `graphify-out/cost.json` with token consumption metrics.
- Surfaces God Nodes, Surprising Connections, and the top recommended inquiry question.
