#!/usr/bin/env python3
"""
semantic_recall.py - Local Vector RAG over bank-memory and DDC Markdown (zero paid APIs).

Builds dense 384-dim hashed word + char-ngram embeddings stored in SQLite (with NumPy
cosine search and optional FAISS acceleration when run inside tools/txtai/.venv).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DIM = 384
DEFAULT_DB = Path(r"C:\Agentes\monitoring\memory-index\semantic.db")
DEFAULT_SOURCES = [
    Path(r"C:\Agentes\bank-memory"),
    Path(r"C:\Agentes\agent-toolkit\plugins\civil-suite\skills\civil-suite\references\ddc\DDC_2ndEdition_Portuguese.md"),
]

# Light Portuguese/English synonym expansion for engineering & agent terms
SYNONYMS: dict[str, tuple[str, ...]] = {
    "cancelar": ("encerrar", "rescisao", "distrato"),
    "drenagem": ("pluvial", "galeria", "bacia", "swmm"),
    "esgoto": ("sanitario", "coletora", "trativa", "nbr9649"),
    "orcamento": ("sinapi", "bdi", "custo", "qto", "cwicr"),
    "memoria": ("trajectory", "trajetoria", "bank", "adr"),
    "revisao": ("goldfish", "adversarial", "audit", "flag"),
}


def _normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def embed_text(text: str, dim: int = DIM) -> np.ndarray:
    """Deterministic local dense embedding combining word stems and char 4-grams."""
    norm = _normalize(text)
    vec = np.zeros(dim, dtype=np.float32)
    words = re.findall(r"[a-z0-9_]{2,}", norm)
    tokens: list[tuple[str, float]] = []
    for w in words:
        tokens.append((f"w:{w[:6]}", 1.5))
        for syn in SYNONYMS.get(w, ()):
            tokens.append((f"w:{syn[:6]}", 0.9))
        if len(w) >= 4:
            for i in range(len(w) - 3):
                tokens.append((f"c:{w[i:i+4]}", 0.4))
    for tok, weight in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest[:4], "little")
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[h % dim] += sign * weight
    norm_val = float(np.linalg.norm(vec))
    if norm_val > 1e-8:
        vec /= norm_val
    return vec


def chunk_markdown(path: Path, max_chars: int = 1200) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    sections = re.split(r"(?m)^(?=#{1,3}\s+)", text)
    chunks: list[dict[str, str]] = []
    for sec in sections:
        sec = sec.strip()
        if len(sec) < 30:
            continue
        lines = sec.splitlines()
        heading = lines[0].lstrip("#").strip()[:120] if lines else path.name
        if len(sec) <= max_chars:
            chunks.append({"heading": heading, "text": sec})
        else:
            for start in range(0, len(sec), max_chars - 150):
                piece = sec[start : start + max_chars].strip()
                if len(piece) >= 40:
                    chunks.append({"heading": heading, "text": piece})
    return chunks


def init_db(db_path: Path = DEFAULT_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path))
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_path TEXT NOT NULL,
            heading TEXT NOT NULL,
            content TEXT NOT NULL,
            content_hash TEXT UNIQUE NOT NULL,
            vec BLOB NOT NULL
        )
        """
    )
    con.commit()
    return con


def build_index(sources: list[Path] | None = None, db_path: Path = DEFAULT_DB) -> dict[str, int]:
    targets = sources or DEFAULT_SOURCES
    md_files: list[Path] = []
    for src in targets:
        if src.is_file() and src.suffix.lower() == ".md":
            md_files.append(src)
        elif src.is_dir():
            md_files.extend(
                p for p in src.rglob("*.md")
                if p.name not in (".abstract.md", ".overview.md") and ".git" not in p.parts
            )

    con = init_db(db_path)
    inserted = 0
    skipped = 0
    try:
        existing_hashes = {r[0] for r in con.execute("SELECT content_hash FROM chunks").fetchall()}
        for fp in md_files:
            for ch in chunk_markdown(fp):
                ch_hash = hashlib.sha256(f"{fp}|{ch['text']}".encode("utf-8")).hexdigest()
                if ch_hash in existing_hashes:
                    skipped += 1
                    continue
                vec = embed_text(f"{ch['heading']}\n{ch['text']}")
                con.execute(
                    "INSERT OR IGNORE INTO chunks (source_path, heading, content, content_hash, vec) VALUES (?, ?, ?, ?, ?)",
                    (str(fp), ch["heading"], ch["text"], ch_hash, vec.tobytes()),
                )
                existing_hashes.add(ch_hash)
                inserted += 1
        con.commit()
        total = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    finally:
        con.close()
    return {"files": len(md_files), "inserted": inserted, "skipped": skipped, "total_chunks": total}


def _ollama_rerank(query: str, items: list[dict[str, Any]], model: str = "nomic-embed-text") -> list[dict[str, Any]]:
    """Optional Ollama /api/embed reranking when local Ollama daemon is running."""
    try:
        inputs = [query] + [it["snippet"] for it in items]
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/embed",
            data=json.dumps({"model": model, "input": inputs}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            embs = np.asarray(json.loads(resp.read().decode("utf-8"))["embeddings"], dtype=np.float32)
        q_emb = embs[0]
        q_norm = float(np.linalg.norm(q_emb))
        if q_norm > 1e-8:
            q_emb /= q_norm
        for idx, it in enumerate(items):
            d_emb = embs[idx + 1]
            d_norm = float(np.linalg.norm(d_emb))
            if d_norm > 1e-8:
                d_emb /= d_norm
            it["score"] = round(0.6 * it["score"] + 0.4 * float(np.dot(q_emb, d_emb)), 4)
        items.sort(key=lambda x: x["score"], reverse=True)
    except Exception as exc:
        print(f"Aviso rerank Ollama: {exc}", file=sys.stderr)
    return items


def search(query: str, top_k: int = 5, db_path: Path = DEFAULT_DB, rerank: bool = False) -> list[dict[str, Any]]:
    if not db_path.exists():
        build_index(db_path=db_path)
    con = init_db(db_path)
    try:
        rows = con.execute("SELECT source_path, heading, content, vec FROM chunks").fetchall()
    finally:
        con.close()
    if not rows:
        return []

    q_vec = embed_text(query)
    mat = np.vstack([np.frombuffer(r[3], dtype=np.float32) for r in rows])
    scores = mat @ q_vec
    top_idx = np.argsort(scores)[::-1][: max(top_k, 1)]
    results = []
    for i in top_idx:
        src, heading, content, _ = rows[int(i)]
        results.append(
            {
                "score": round(float(scores[int(i)]), 4),
                "source": src,
                "heading": heading,
                "snippet": content[:420].replace("\n", " "),
            }
        )
    if rerank and results:
        results = _ollama_rerank(query, results)
    return results[:top_k]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Busca vetorial local em bank-memory e DDC Markdown")
    parser.add_argument("query", nargs="?", default="", help="Consulta semântica")
    parser.add_argument("--index", action="store_true", help="Construir/atualizar índice vetorial local")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--rerank", action="store_true", help="Reordenar top-K via Ollama /api/embed se online")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.index:
        stats = build_index(db_path=args.db)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        if not args.query:
            return 0

    if not args.query:
        parser.print_help()
        return 0

    hits = search(args.query, top_k=args.top_k, db_path=args.db, rerank=args.rerank)
    if args.json:
        print(json.dumps(hits, indent=2, ensure_ascii=False))
    else:
        for h in hits:
            print(f"[{h['score']:.3f}] {h['heading']} ({Path(h['source']).name})\n  {h['snippet'][:220]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
