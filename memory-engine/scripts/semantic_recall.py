#!/usr/bin/env python3
"""
semantic_recall.py - Local Vector RAG over bank-memory and DDC Markdown (zero paid APIs).

Builds dense 384-dim hashed word + char-ngram embeddings stored in SQLite (with NumPy
cosine search and optional Ollama nomic-embed-text reranking).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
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
DDC_CANDIDATES = [
    Path(r"C:\Agentes\archive\ddc-books\DDC_2ndEdition_Portuguese.md"),
    Path(r"C:\Agentes\bank-memory\private-refs\ddc\DDC_2ndEdition_Portuguese.md"),
    Path(r"C:\Agentes\agent-toolkit\plugins\civil-suite\skills\civil-suite\references\ddc\DDC_2ndEdition_Portuguese.md"),
]
IGNORED_DIRS = {".git", ".obsidian", "_template", "_skills-toolkit", "_plugins-instalados", "__pycache__", "node_modules", "upstream", "bootstrap", "configs", "secrets", "private-refs"}


def _is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    isj = getattr(os.path, "isjunction", None)
    return bool(isj and isj(path))


def _default_sources() -> list[Path]:
    sources = [Path(r"C:\Agentes\bank-memory")]
    for cand in DDC_CANDIDATES:
        if cand.is_file():
            sources.append(cand)
            break
    return sources


DEFAULT_SOURCES = _default_sources()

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


def _resolve_dir_context(fp: Path, max_depth: int = 4) -> str:
    """Collect hierarchical directory context from .abstract.md ancestors (QMD-style tree context)."""
    parts: list[str] = []
    cur = fp.parent
    for _ in range(max_depth):
        abstract = cur / ".abstract.md"
        if abstract.is_file():
            for line in abstract.read_text(encoding="utf-8", errors="replace").splitlines():
                clean = line.strip().lstrip("#").strip()
                if clean and not clean.startswith(("|", "---", "<!--")):
                    parts.append(f"{cur.name}: {clean[:100]}")
                    break
        if cur.name in ("bank-memory", "archive", "private-refs") or cur.parent == cur:
            break
        cur = cur.parent
    if not parts:
        return f"{fp.parent.name}: {fp.stem}" if fp.parent.name else fp.stem
    return " | ".join(reversed(parts))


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
            vec BLOB NOT NULL,
            dir_context TEXT NOT NULL DEFAULT ''
        )
        """
    )
    cols = {r[1] for r in con.execute("PRAGMA table_info(chunks)").fetchall()}
    if "dir_context" not in cols:
        con.execute("ALTER TABLE chunks ADD COLUMN dir_context TEXT NOT NULL DEFAULT ''")
    con.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            chunk_id UNINDEXED,
            doc_text
        )
        """
    )
    con.commit()
    return con


def _fts_query(query: str) -> str:
    tokens = re.findall(r"[a-z0-9_]{2,}", _normalize(query))
    return " OR ".join(dict.fromkeys(tokens))


def _sync_fts_if_needed(con: sqlite3.Connection) -> None:
    """Backfill chunks_fts when upgrading an existing semantic.db."""
    total_chunks = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    total_fts = con.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0]
    if total_chunks > 0 and total_fts == 0:
        rows = con.execute("SELECT id, heading, content, dir_context FROM chunks").fetchall()
        con.executemany(
            "INSERT INTO chunks_fts (chunk_id, doc_text) VALUES (?, ?)",
            [(cid, _normalize(f"{ctx} {hd} {cnt}")) for cid, hd, cnt, ctx in rows],
        )
        con.commit()


def _iter_source_markdown(src: Path) -> list[Path]:
    if src.is_file() and src.suffix.lower() == ".md":
        return [src]
    if not src.is_dir():
        return []
    found: list[Path] = []
    for cur_root, dirs, files in os.walk(src, followlinks=False):
        cur_path = Path(cur_root)
        dirs[:] = sorted(
            d for d in dirs
            if d not in IGNORED_DIRS and not _is_link_or_junction(cur_path / d)
        )
        for fn in sorted(files):
            if not fn.lower().endswith(".md") or fn in (".abstract.md", ".overview.md"):
                continue
            fp = cur_path / fn
            if not _is_link_or_junction(fp):
                found.append(fp)
    return found


def build_index(sources: list[Path] | None = None, db_path: Path = DEFAULT_DB, rebuild: bool = False) -> dict[str, int]:
    targets = sources or _default_sources()
    md_files: list[Path] = []
    for src in targets:
        md_files.extend(_iter_source_markdown(src))

    con = init_db(db_path)
    inserted = 0
    skipped = 0
    try:
        if rebuild:
            con.execute("DELETE FROM chunks")
            con.execute("DELETE FROM chunks_fts")
            con.commit()
        _sync_fts_if_needed(con)
        existing = {r[0]: r[1] for r in con.execute("SELECT content_hash, dir_context FROM chunks").fetchall()}
        for fp in md_files:
            dir_ctx = _resolve_dir_context(fp)
            for ch in chunk_markdown(fp):
                ch_hash = hashlib.sha256(f"{fp}|{ch['text']}".encode("utf-8")).hexdigest()
                if ch_hash in existing:
                    if not existing[ch_hash] and dir_ctx:
                        con.execute("UPDATE chunks SET dir_context = ? WHERE content_hash = ?", (dir_ctx, ch_hash))
                        existing[ch_hash] = dir_ctx
                    skipped += 1
                    continue
                vec = embed_text(f"{dir_ctx}\n{ch['heading']}\n{ch['text']}")
                cur = con.execute(
                    "INSERT OR IGNORE INTO chunks (source_path, heading, content, content_hash, vec, dir_context) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(fp), ch["heading"], ch["text"], ch_hash, vec.tobytes(), dir_ctx),
                )
                if cur.rowcount > 0 and cur.lastrowid:
                    con.execute(
                        "INSERT INTO chunks_fts (chunk_id, doc_text) VALUES (?, ?)",
                        (cur.lastrowid, _normalize(f"{dir_ctx} {ch['heading']} {ch['text']}")),
                    )
                existing[ch_hash] = dir_ctx
                inserted += 1
        con.commit()
        total = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        if rebuild:
            con.execute("VACUUM")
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


def dedupe_by_cosine(mat: np.ndarray, candidate_indices: list[int], threshold: float = 0.88) -> list[int]:
    """Greedy keep-first ordering: drop hits with cosine similarity >= threshold to any kept hit."""
    if threshold <= 0.0:
        return candidate_indices
    kept: list[int] = []
    for idx in candidate_indices:
        vec = mat[idx]
        if any(float(np.dot(vec, mat[k])) >= threshold for k in kept):
            continue
        kept.append(idx)
    return kept


def search(
    query: str,
    top_k: int = 5,
    db_path: Path = DEFAULT_DB,
    rerank: bool = False,
    dedupe_threshold: float = 0.88,
    mode: str = "hybrid",
) -> list[dict[str, Any]]:
    if not db_path.exists():
        build_index(db_path=db_path)
    con = init_db(db_path)
    try:
        _sync_fts_if_needed(con)
        rows = con.execute(
            "SELECT id, source_path, heading, content, content_hash, vec, dir_context FROM chunks"
        ).fetchall()
        fts_ids: list[int] = []
        if mode == "hybrid":
            fts_q = _fts_query(query)
            if fts_q:
                try:
                    fts_ids = [
                        int(r[0])
                        for r in con.execute(
                            "SELECT chunk_id FROM chunks_fts WHERE chunks_fts MATCH ? ORDER BY bm25(chunks_fts) LIMIT ?",
                            (fts_q, max(top_k * 6, 30)),
                        ).fetchall()
                    ]
                except sqlite3.OperationalError:
                    fts_ids = []
    finally:
        con.close()
    if not rows:
        return []

    q_vec = embed_text(query)
    mat = np.vstack([np.frombuffer(r[5], dtype=np.float32) for r in rows])
    vec_scores = mat @ q_vec
    vec_order = [int(i) for i in np.argsort(vec_scores)[::-1]]

    if mode == "hybrid" and fts_ids:
        id_to_idx = {int(r[0]): idx for idx, r in enumerate(rows)}
        rrf_k = 60.0
        fused: dict[int, float] = {}
        for rank, idx in enumerate(vec_order[: max(top_k * 8, 40)], start=1):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (rrf_k + rank)
        for rank, cid in enumerate(fts_ids, start=1):
            idx = id_to_idx.get(cid)
            if idx is not None:
                fused[idx] = fused.get(idx, 0.0) + 1.0 / (rrf_k + rank)
        ranked_idx = [idx for idx, _ in sorted(fused.items(), key=lambda kv: kv[1], reverse=True)]
        score_map = {idx: round(fused[idx], 4) for idx in ranked_idx}
    else:
        ranked_idx = vec_order
        score_map = {idx: round(float(vec_scores[idx]), 4) for idx in ranked_idx}

    pool_k = min(len(rows), max(top_k * 4, top_k)) if dedupe_threshold > 0.0 else min(len(rows), max(top_k, 1))
    top_idx = dedupe_by_cosine(mat, ranked_idx[:pool_k], threshold=dedupe_threshold)[: max(top_k, 1)]
    results = []
    for i in top_idx:
        _, src, heading, content, ch_hash, _, dir_ctx = rows[i]
        results.append(
            {
                "docid": f"#{ch_hash[:6]}",
                "score": score_map[i],
                "source": src,
                "heading": heading,
                "context": dir_ctx,
                "snippet": content[:420].replace("\n", " "),
            }
        )
    if rerank and results:
        results = _ollama_rerank(query, results)
    return results[:top_k]


def _run_qmd(query: str, top_k: int) -> int | None:
    qmd_bin = shutil.which("qmd")
    if not qmd_bin:
        return None
    proc = subprocess.run([qmd_bin, "query", query, "--json", "-n", str(top_k)], check=False)
    return proc.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Busca híbrida (BM25 FTS5 + Vetorial + RRF) em bank-memory e DDC Markdown")
    parser.add_argument("query", nargs="?", default="", help="Consulta semântica")
    parser.add_argument("--index", action="store_true", help="Construir/atualizar índice vetorial + FTS5 local")
    parser.add_argument("--rebuild", action="store_true", help="Limpar e reconstruir índice vetorial + FTS5 do zero")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--mode", choices=["hybrid", "vector"], default="hybrid", help="Modo de busca (padrão: hybrid RRF)")
    parser.add_argument("--qmd", action="store_true", help="Delegar para CLI qmd se instalado no PATH")
    parser.add_argument("--dedupe-threshold", type=float, default=0.88, help="Limiar de cosseno para deduplicar hits (0 desativa)")
    parser.add_argument("--rerank", action="store_true", help="Reordenar top-K via Ollama /api/embed se online")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.index or args.rebuild:
        stats = build_index(db_path=args.db, rebuild=args.rebuild)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        if not args.query:
            return 0

    if not args.query:
        parser.print_help()
        return 0

    if args.qmd:
        rc = _run_qmd(args.query, args.top_k)
        if rc is not None:
            return rc
        print("Aviso: qmd não encontrado no PATH; usando busca híbrida RRF local.", file=sys.stderr)

    hits = search(
        args.query,
        top_k=args.top_k,
        db_path=args.db,
        rerank=args.rerank,
        dedupe_threshold=args.dedupe_threshold,
        mode=args.mode,
    )
    if args.json:
        print(json.dumps(hits, indent=2, ensure_ascii=False))
    else:
        for h in hits:
            ctx = f" | ctx: {h['context']}" if h.get("context") else ""
            print(f"[{h['score']:.4f}] {h['docid']} {h['heading']} ({Path(h['source']).name}{ctx})\n  {h['snippet'][:220]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
