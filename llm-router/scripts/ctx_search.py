#!/usr/bin/env python3
"""Search indexed tool outputs via SQLite FTS5.

Uso:
    ctx_search.py "query" --session <session_id>
    ctx_search.py "erro python" --scope global --limit 20 --json

Inspiração: context-mode (mksglu/context-mode)
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import time
from pathlib import Path

# Configuração
CTX_DB_PATH = os.environ.get("CTX_DB_PATH", Path.home() / ".agent-toolkit" / "context.db")
RRF_K = int(os.environ.get("RRF_K", "60"))


def get_db_connection() -> sqlite3.Connection:
    """Cria conexão SQLite."""
    db_path = Path(CTX_DB_PATH)
    if not db_path.exists():
        raise FileNotFoundError(f"Banco não encontrado: {db_path}")
    
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    return conn


def ctx_search(queries: list[str], scope: str = "session", limit: int = 10, 
               session_id: str = None) -> dict:
    """Busca por queries no índice usando FTS5 + BM25."""
    if not queries:
        return {"error": "Forneça pelo menos uma query"}
    
    if session_id is None:
        session_id = os.environ.get("CTX_SESSION_ID", f"session-{int(time.time())}")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Construir queries FTS5
        fts_queries = " OR ".join([f'content MATCH "{q}"' for q in queries])
        
        # Adicionar restrição de escopo
        if scope == "session":
            scope_condition = f"session_id = '{session_id}'"
        else:
            scope_condition = "1=1"
        
        # Query com BM25 ranking
        sql = f"""
            SELECT 
                chunks_fts.rowid,
                chunks.content,
                chunks.source,
                chunks.seq,
                chunks.chunk_index,
                chunks.char_count,
                bm25(chunks_fts, 1.0) as rank
            FROM chunks_fts
            JOIN chunks ON chunks_fts.rowid = chunks.id
            WHERE {fts_queries} AND {scope_condition}
            ORDER BY bm25(chunks_fts, 1.0) ASC
            LIMIT ?
        """
        
        cursor.execute(sql, (limit,))
        results = cursor.fetchall()
        
        # Reciprocal Rank Fusion para múltiplas queries
        rrf_results = {}
        for row in results:
            rowid, content, source, seq, chunk_index, char_count, bm25_rank = row
            
            # Calcular RRF score
            rrf_score = 1.0 / (RRF_K + (results.index(row) + 1))
            
            if rowid not in rrf_results:
                rrf_results[rowid] = {
                    "content": content[:800],
                    "source": source,
                    "seq": seq,
                    "char_count": char_count,
                    "rrf_score": 0
                }
            rrf_results[rowid]["rrf_score"] += rrf_score
        
        # Ordenar por RRF score
        sorted_results = sorted(
            rrf_results.values(), 
            key=lambda x: x["rrf_score"], 
            reverse=True
        )[:limit]
        
        return {
            "query": queries,
            "scope": scope,
            "count": len(sorted_results),
            "results": sorted_results
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Buscar no índice do Context Proxy"
    )
    parser.add_argument("queries", nargs="+", help="Query(es) de busca")
    parser.add_argument("--scope", choices=["session", "source", "global"], 
                        default="session", help="Escopo de busca")
    parser.add_argument("--limit", type=int, default=10, help="Limite de resultados")
    parser.add_argument("--json", action="store_true", help="Saída JSON")
    
    args = parser.parse_args()
    
    # Definir session_id para o escopo session
    if args.scope == "session":
        os.environ["CTX_SESSION_ID"] = os.environ.get("CTX_SESSION_ID", f"session-{int(time.time())}")
    
    result = ctx_search(args.queries, scope=args.scope, limit=args.limit)
    
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Query: {' OR '.join(args.queries)}")
        print(f"Escopo: {args.scope}, Limite: {args.limit}")
        print("─" * 70)
        
        for i, res in enumerate(result.get("results", []), 1):
            source = res["source"]
            snippet = res["content"][:150]
            if len(res["content"]) > 150:
                snippet += "..."
            print(f"{i}. [{source}]")
            print(f"   {snippet}")
        
        print(f"\nTotal: {result.get('count', 0)} resultados")
    
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main())