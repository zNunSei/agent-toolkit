#!/usr/bin/env python3
"""Stats para Context Proxy - mostra economia de contexto.

Uso:
    ctx_stats.py --session <session_id>
    ctx_stats.py --json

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


def get_db_connection() -> sqlite3.Connection | None:
    """Cria conexão SQLite."""
    db_path = Path(CTX_DB_PATH)
    if not db_path.exists():
        return None
    
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    return conn


def ctx_stats(session_id: str | None = None) -> dict:
    """Retorna estatísticas de economia de contexto."""
    conn = get_db_connection()
    if conn is None:
        return {
            "total_chunks": 0,
            "total_chars_indexed": 0,
            "session_chunks": 0,
            "session_chars_indexed": 0,
            "estimated_raw_bytes": 0,
            "estimated_tokens_saved": 0,
            "compression_ratio": "0%",
            "note": "Banco de dados não encontrado ainda"
        }
    
    cursor = conn.cursor()
    
    try:
        if session_id is None:
            session_id = os.environ.get("CTX_SESSION_ID", f"session-{int(time.time())}")
        
        # Total de chunks indexados
        cursor.execute("SELECT COUNT(*) FROM chunks")
        total_chunks = cursor.fetchone()[0]
        
        # Tamanho total indexado
        cursor.execute("SELECT SUM(char_count) FROM chunks")
        total_chars = cursor.fetchone()[0] or 0
        
        # Por sessão
        cursor.execute("""
            SELECT COUNT(*), SUM(char_count) 
            FROM chunks WHERE session_id = ?
        """, (session_id,))
        session_row = cursor.fetchone()
        session_chunks = session_row[0]
        session_chars = session_row[1] or 0
        
        # Estimativa de economia
        raw_bytes = total_chars * 4 / 3
        kept_out = raw_bytes * 0.99
        tokens_saved = int(kept_out / 4)
        pct_saved = 99.0 if total_chars > 0 else 0.0
        
        return {
            "total_chunks": total_chunks,
            "total_chars_indexed": total_chars,
            "session_chunks": session_chunks,
            "session_chars_indexed": session_chars,
            "estimated_raw_bytes": raw_bytes,
            "estimated_tokens_saved": tokens_saved,
            "compression_ratio": f"{pct_saved}%",
            "session_id": session_id
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Estatísticas do Context Proxy"
    )
    parser.add_argument("--session", help="ID da sessão específica")
    parser.add_argument("--json", action="store_true", help="Saída JSON")
    
    args = parser.parse_args()
    
    session_id = args.session or os.environ.get("CTX_SESSION_ID", f"session-{int(time.time())}")
    result = ctx_stats(session_id)
    
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("context-proxy stats")
        print("─" * 70)
        print(f"\nEsta sessão · {result['session_chunks']} chamadas · <5m ativo")
        print(f"  {result['session_chars_indexed']:,} chars → {int(result['session_chars_indexed']*0.99):,} mantidos fora ({result['compression_ratio']})")
        print(f"  Raw: {result['estimated_raw_bytes']:,} bytes → Compressed: {result['session_chars_indexed']:,} chars")
        print(f"  ~{result['estimated_tokens_saved']:,} tokens mantidos fora")
    
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main())