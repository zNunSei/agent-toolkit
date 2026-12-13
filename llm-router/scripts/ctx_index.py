#!/usr/bin/env python3
"""Index tool output in SQLite FTS5 for persistent search.

Uso:
    ctx_index.py --text "output aqui" --session "sessao-123"
    ctx_index.py --path file.md --source "documentacao"

Inspiração: context-mode (mksglu/context-mode)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import tempfile
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

# Configuração
CTX_DB_PATH = os.environ.get("CTX_DB_PATH", Path.home() / ".agent-toolkit" / "context.db")
MAX_CHUNK_BYTES = int(os.environ.get("MAX_CHUNK_BYTES", "4096"))

# ANSI escape regex
ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def get_db_connection() -> sqlite3.Connection:
    """Cria conexão SQLite com FTS5 e configurações otimizadas."""
    db_path = Path(CTX_DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    
    # Habilitar WAL mode
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-64000")  # 64MB cache
    
    # Criar tabelas se não existirem
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            source TEXT NOT NULL,
            seq INTEGER NOT NULL,
            content TEXT NOT NULL,
            chunk_index INTEGER,
            char_count INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS chunks_fts (
            content TEXT
        ) VIRTUAL TABLE USING FTS5(content, tokenize='porter unicode61');
        
        CREATE INDEX IF NOT EXISTS idx_chunks_session ON chunks(session_id);
        CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source);
        CREATE INDEX IF NOT EXISTS idx_chunks_seq ON chunks(seq);
    """)
    
    return conn


def rtk_compress(text: str) -> str:
    """RTK compression: ANSI strip, whitespace cleanup, log truncation."""
    # Strip ANSI escape codes
    cleaned = ANSI_ESCAPE_RE.sub("", text)
    
    # Whitespace hygiene
    lines = [line.rstrip() for line in cleaned.splitlines()]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    
    # Log truncation
    split_lines = cleaned.splitlines()
    if len(split_lines) > 130:
        head = split_lines[:35]
        tail = split_lines[-75:]
        omitted = len(split_lines) - len(head) - len(tail)
        cleaned = "\n".join(head + [
            f"\n[... Context Proxy: truncated {omitted} lines ...]\n"
        ] + tail)
    
    return cleaned


def extract_chunks(text: str, max_chunk: int = MAX_CHUNK_BYTES) -> list[tuple[int, str]]:
    """Extrai chunks de texto com até max_chunk bytes, preservando estrutura se possível."""
    chunks = []
    lines = text.split('\n')
    current_chunk = ""
    chunk_index = 0
    
    for line in lines:
        if len(current_chunk) + len(line) + 1 <= max_chunk:
            if current_chunk:
                current_chunk += '\n' + line
            else:
                current_chunk = line
        else:
            if current_chunk:
                chunks.append((chunk_index, current_chunk))
                chunk_index += 1
            current_chunk = line
    
    if current_chunk:
        chunks.append((chunk_index, current_chunk))
    
    return chunks


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Index tool output in SQLite FTS5"
    )
    parser.add_argument("--text", help="Texto inline a indexar")
    parser.add_argument("--path", help="Caminho do arquivo a indexar")
    parser.add_argument("--session", help="ID da sessão (default: gerado automaticamente)")
    parser.add_argument("--source", help="Fonte/rotulo (default: derivado do path)")
    parser.add_argument("--json", action="store_true", help="Saída JSON")
    
    args = parser.parse_args()
    
    if not args.text and not args.path:
        parser.error("Forneça --text ou --path")
    
    session_id = args.session or f"session-{int(time.time())}"
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Obter conteúdo
        if args.path:
            file_path = Path(args.path)
            if not file_path.exists():
                result = {"error": f"Arquivo não encontrado: {args.path}"}
                if args.json:
                    print(json.dumps(result, ensure_ascii=False, indent=2))
                else:
                    print(f"Erro: {result['error']}", file=sys.stderr)
                return 1
            content = file_path.read_text(encoding="utf-8", errors="replace")
            source = args.source or str(file_path.name)
        else:
            content = args.text
            source = args.source or "inline"
        
        # Compressão RTK
        compressed = rtk_compress(content)
        
        # Extrair chunks
        chunks = extract_chunks(compressed)
        
        # Inserir chunks
        for chunk_index, chunk_content in chunks:
            seq = len(chunks) * 100 + chunk_index
            
            cursor.execute("""
                INSERT INTO chunks (session_id, source, seq, content, chunk_index, char_count)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, source, seq, chunk_content, chunk_index, len(chunk_content)))
            
            cursor.execute("INSERT INTO chunks_fts(content) VALUES (?)", (chunk_content,))
        
        conn.commit()
        
        result = {
            "indexed": len(content),
            "chunks": len(chunks),
            "source": source,
            "session_id": session_id
        }
        
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"Indexado: {result['indexed']:,} bytes em {result['chunks']} chunks")
            print(f"Fonte: {result['source']}")
            print(f"Session ID: {result['session_id']}")
        
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    import sys
    raise SystemExit(main())