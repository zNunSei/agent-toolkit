#!/usr/bin/env python3
"""
scholar_cli.py - Zero-dependency Scientific Literature CLI (OpenAlex, arXiv, Crossref).

Assimilates google-deepmind/science-skills (OpenAlex + arXiv) and Crossref Citation Checker:
  - openalex : Search scholarly works with slim fields & optional OPENALEX_API_KEY
  - resolve  : Resolve entity names (institutions, authors, sources, topics) to IDs
  - arxiv    : Search arXiv preprints via Atom XML API
  - download : Download & verify arXiv PDF safely
  - cite     : Verify DOI or title via Crossref/OpenAlex and format ABNT/BibTeX
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

OPENALEX_BASE = "https://api.openalex.org"
CROSSREF_BASE = "https://api.crossref.org"
ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_PDF_BASE = "https://arxiv.org/pdf"
USER_AGENT = "antigravity-scholar-cli/1.0 (https://github.com/zNunSei/agent-toolkit)"

ANSI_ESCAPE_RE = re.compile(r"\x1b(?:\][^\x07\x1b]*(?:\x07|\x1b\\)|\[[0-9;?]*[ -/]*[@-~]|[@-Z\\-_])")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
DOI_RE = re.compile(r"(10\.\d{4,9}/[^\s\"'<>]+)", re.IGNORECASE)
ARXIV_ID_RE = re.compile(r"^(?:\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)$")


def strip_control_chars(value: Any) -> Any:
    """Recursively strip ANSI escapes and C0/C1 control chars from remote payloads."""
    if isinstance(value, str):
        return CONTROL_CHARS_RE.sub("", ANSI_ESCAPE_RE.sub("", value))
    if isinstance(value, list):
        return [strip_control_chars(item) for item in value]
    if isinstance(value, dict):
        return {strip_control_chars(str(k)): strip_control_chars(v) for k, v in value.items()}
    return value


def is_plan_upgrade_429(status_code: int, body: str) -> bool:
    """Detect OpenAlex HTTP 429 'Plan upgrade required' so we fail fast without retrying."""
    return status_code == 429 and "plan upgrade required" in body.lower()


def _http_get(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    timeout: int = 30,
    max_retries: int = 3,
) -> bytes:
    """Perform HTTPS GET with exponential backoff + jitter on transient errors."""
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)

    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, headers=req_headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            if is_plan_upgrade_429(exc.code, body):
                raise RuntimeError(
                    "OpenAlex rejeitou o filtro (HTTP 429: Plan upgrade required)."
                ) from exc
            retriable = exc.code == 429 or 500 <= exc.code < 600
            if not retriable or attempt == max_retries:
                raise RuntimeError(f"Erro HTTP {exc.code}: {body[:240]}") from exc
        except urllib.error.URLError as exc:
            if attempt == max_retries:
                raise RuntimeError(f"Falha de rede: {exc.reason}") from exc

        delay = min(1.0 * (2**attempt), 8.0) + random.uniform(0, 0.5)
        time.sleep(delay)

    raise RuntimeError("Falha inesperada após retentativas.")


def reconstruct_abstract(inverted_index: dict[str, list[int]] | None, max_chars: int = 350) -> str:
    """Reconstruct readable abstract snippet from OpenAlex abstract_inverted_index."""
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""
    positions: dict[int, str] = {}
    for word, idxs in inverted_index.items():
        if isinstance(idxs, list):
            for pos in idxs:
                if isinstance(pos, int):
                    positions[pos] = word
    if not positions:
        return ""
    text = " ".join(positions[i] for i in sorted(positions))
    if max_chars > 0 and len(text) > max_chars:
        return text[:max_chars].rstrip() + "..."
    return text


def normalize_doi(raw: str) -> str | None:
    """Extract normalized DOI (10.xxxx/...) from raw string or doi.org URL."""
    cleaned = raw.strip()
    match = DOI_RE.search(cleaned)
    if not match:
        return None
    return match.group(1).rstrip(".,;)")


def validate_arxiv_id(arxiv_id: str) -> str:
    """Validate arXiv ID strictly to prevent path traversal or injection."""
    cleaned = arxiv_id.strip()
    if not ARXIV_ID_RE.match(cleaned):
        raise ValueError(f"ID arXiv inválido: '{arxiv_id}'. Exemplo esperado: 2305.10601v1")
    return cleaned


def _fold_tokens(text: str) -> set[str]:
    norm = unicodedata.normalize("NFKD", text.lower())
    ascii_text = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return set(re.findall(r"[a-z0-9]+", ascii_text))


def title_similarity(a: str, b: str) -> float:
    """Compute Jaccard token similarity between two titles (accent-folded)."""
    ta = _fold_tokens(a)
    tb = _fold_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def parse_arxiv_atom(xml_bytes: bytes) -> list[dict[str, Any]]:
    """Parse arXiv Atom XML response into clean paper dictionaries."""
    root = ET.fromstring(xml_bytes)
    ns = "{http://www.w3.org/2005/Atom}"
    papers: list[dict[str, Any]] = []
    for entry in root.findall(f"{ns}entry"):
        paper: dict[str, Any] = {"authors": []}
        for child in entry:
            tag = child.tag.split("}", 1)[-1]
            text = (child.text or "").strip()
            if tag == "id" and text:
                paper["id"] = text.split("/abs/")[-1]
            elif tag == "title":
                paper["title"] = re.sub(r"\s+", " ", text)
            elif tag == "summary":
                paper["summary"] = re.sub(r"\s+", " ", text)
            elif tag == "published":
                paper["published"] = text
            elif tag == "author":
                name_node = child.find(f"{ns}name")
                if name_node is not None and name_node.text:
                    paper["authors"].append(name_node.text.strip())
            elif tag == "link" and child.get("title") == "pdf":
                paper["pdf_url"] = child.get("href")
            elif tag == "primary_category":
                paper["primary_category"] = child.get("term")
            elif tag in {"doi", "journal_ref", "comment"} and text:
                paper[tag] = text
        papers.append(strip_control_chars(paper))
    return papers


def format_abnt(meta: dict[str, Any]) -> str:
    """Format verified paper metadata in ABNT NBR 6023 style."""
    authors = meta.get("authors") or []
    if not authors:
        author_str = "AUTOR DESCONHECIDO"
    elif len(authors) > 3:
        author_str = f"{authors[0].upper()} et al."
    else:
        author_str = "; ".join(a.upper() for a in authors)
    title = meta.get("title") or "Sem título"
    journal = meta.get("venue") or ""
    year = meta.get("year") or "s.d."
    doi = meta.get("doi")
    parts = [f"{author_str.rstrip('.')}. {title}."]
    if journal:
        parts.append(f"{journal},")
    parts.append(f"{year}.")
    if doi:
        parts.append(f"DOI: https://doi.org/{doi}.")
    return " ".join(parts)


def format_bibtex(meta: dict[str, Any]) -> str:
    """Format verified paper metadata as a BibTeX @article entry."""
    authors = meta.get("authors") or ["Unknown"]
    first_surname = re.sub(r"[^a-zA-Z0-9]", "", authors[0].split()[-1].lower()) or "ref"
    year = meta.get("year") or "0000"
    key = f"{first_surname}{year}"
    lines = [
        f"@article{{{key},",
        f"  title = {{{meta.get('title') or ''}}},",
        f"  author = {{{' and '.join(authors)}}},",
        f"  year = {{{year}}},",
    ]
    if meta.get("venue"):
        lines.append(f"  journal = {{{meta['venue']}}},")
    if meta.get("doi"):
        lines.append(f"  doi = {{{meta['doi']}}},")
    lines.append("}")
    return "\n".join(lines)


def cmd_openalex(args: argparse.Namespace) -> int:
    limit = max(1, min(25, args.limit))
    filters: list[str] = []
    if args.filter:
        filters.append(args.filter)
    if args.year_from:
        filters.append(f"publication_year:>{args.year_from - 1}")
    if args.oa_only:
        filters.append("is_oa:true")

    params: dict[str, str] = {
        "search": args.query,
        "per-page": str(limit),
        "select": "id,doi,title,publication_year,cited_by_count,authorships,primary_location,open_access,abstract_inverted_index",
    }
    if filters:
        params["filter"] = ",".join(filters)
    if args.sort:
        params["sort"] = args.sort
    api_key = args.api_key or os.environ.get("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key.strip()

    url = f"{OPENALEX_BASE}/works?{urllib.parse.urlencode(params)}"
    data = strip_control_chars(json.loads(_http_get(url).decode("utf-8", errors="replace")))
    results = data.get("results", [])

    if args.json:
        print(json.dumps({"results": results}, indent=2, ensure_ascii=False))
        return 0

    if not results:
        print("Nenhum artigo encontrado no OpenAlex.")
        return 0

    for item in results:
        authors = [
            a.get("author", {}).get("display_name", "")
            for a in (item.get("authorships") or [])[:3]
        ]
        oa = item.get("open_access") or {}
        abstract = reconstruct_abstract(item.get("abstract_inverted_index"), max_chars=260)
        print(f"- {item.get('title', 'Sem título')} ({item.get('publication_year', '-')})")
        print(
            f"  Autores: {', '.join(a for a in authors if a) or '-'} | "
            f"Citações: {item.get('cited_by_count', 0)} | OA: {oa.get('is_oa', False)}"
        )
        print(f"  DOI: {item.get('doi') or '-'} | OpenAlex: {item.get('id', '-')}")
        if oa.get("oa_url"):
            print(f"  PDF/OA: {oa['oa_url']}")
        if abstract:
            print(f"  Resumo: {abstract}")
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    limit = max(1, min(15, args.limit))
    params = {"q": args.query}
    api_key = args.api_key or os.environ.get("OPENALEX_API_KEY")
    if api_key:
        params["api_key"] = api_key.strip()
    url = f"{OPENALEX_BASE}/autocomplete/{args.entity}?{urllib.parse.urlencode(params)}"
    data = strip_control_chars(json.loads(_http_get(url).decode("utf-8", errors="replace")))
    results = (data.get("results") or [])[:limit]

    if args.json:
        print(json.dumps({"results": results}, indent=2, ensure_ascii=False))
        return 0
    if not results:
        print("Nenhum identificador encontrado.")
        return 0
    for r in results:
        print(f"{r.get('id', '-')} | {r.get('display_name', '-')} | {r.get('hint', '')}")
    return 0


def cmd_arxiv(args: argparse.Namespace) -> int:
    limit = max(1, min(25, args.limit))
    params: dict[str, Any] = {
        "start": 0,
        "max_results": limit,
        "sortBy": args.sort,
        "sortOrder": args.order,
    }
    if args.id_list:
        params["id_list"] = args.id_list
    else:
        params["search_query"] = f"all:{args.query}" if ":" not in args.query else args.query

    qs = urllib.parse.urlencode(params, quote_via=urllib.parse.quote_plus)
    papers = parse_arxiv_atom(_http_get(f"{ARXIV_API}?{qs}"))
    if args.json:
        print(json.dumps({"results_count": len(papers), "papers": papers}, indent=2, ensure_ascii=False))
        return 0
    if not papers:
        print("Nenhum preprint encontrado no arXiv.")
        return 0
    for p in papers:
        authors = ", ".join(p.get("authors", [])[:3]) or "-"
        print(f"- [{p.get('id', '-')}] {p.get('title', 'Sem título')} ({p.get('published', '')[:10]})")
        print(f"  Autores: {authors} | Categoria: {p.get('primary_category', '-')}")
        print(f"  PDF: {p.get('pdf_url', '-')} | DOI: {p.get('doi', '-')}")
    return 0


def cmd_download(args: argparse.Namespace) -> int:
    arxiv_id = validate_arxiv_id(args.arxiv_id)
    out_path = Path(args.out)
    if out_path.exists() and not args.force:
        raise RuntimeError(f"Arquivo já existe: {out_path}. Use --force para sobrescrever.")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_bytes = _http_get(f"{ARXIV_PDF_BASE}/{arxiv_id}.pdf", timeout=60)
    if not pdf_bytes.startswith(b"%PDF") or len(pdf_bytes) < 1024:
        raise RuntimeError(f"Download inválido para {arxiv_id}: conteúdo não é um PDF válido.")
    out_path.write_bytes(pdf_bytes)
    print(f"PDF salvo em {out_path} ({len(pdf_bytes)} bytes).")
    return 0


def _crossref_item_to_meta(item: dict[str, Any]) -> dict[str, Any]:
    titles = item.get("title") or []
    authors = [
        " ".join(p for p in [a.get("given", ""), a.get("family", "")] if p).strip()
        for a in (item.get("author") or [])
    ]
    container = item.get("container-title") or []
    published = item.get("published") or item.get("issued") or {}
    parts = (published.get("date-parts") or [[None]])[0]
    return {
        "doi": item.get("DOI"),
        "title": titles[0] if titles else "",
        "authors": [a for a in authors if a],
        "venue": container[0] if container else "",
        "year": parts[0] if parts else None,
        "url": item.get("URL"),
    }


def cmd_cite(args: argparse.Namespace) -> int:
    doi = normalize_doi(args.target)
    if doi:
        url = f"{CROSSREF_BASE}/works/{urllib.parse.quote(doi, safe='/')}"
        payload = strip_control_chars(json.loads(_http_get(url).decode("utf-8", errors="replace")))
        meta = _crossref_item_to_meta(payload.get("message") or {})
        status = "VERIFIED"
        score = 1.0
    else:
        qs = urllib.parse.urlencode({"query.bibliographic": args.target, "rows": 3})
        payload = strip_control_chars(
            json.loads(_http_get(f"{CROSSREF_BASE}/works?{qs}").decode("utf-8", errors="replace"))
        )
        items = (payload.get("message") or {}).get("items") or []
        best_meta: dict[str, Any] = {}
        best_score = 0.0
        for item in items:
            cand = _crossref_item_to_meta(item)
            sc = title_similarity(args.target, cand.get("title", ""))
            if sc > best_score:
                best_score = sc
                best_meta = cand
        meta = best_meta
        score = round(best_score, 2)
        if score >= 0.75:
            status = "VERIFIED"
        elif score >= 0.45:
            status = "PARTIAL_MATCH"
        else:
            status = "UNVERIFIED"

    if args.format == "json":
        print(json.dumps({"status": status, "score": score, "metadata": meta}, indent=2, ensure_ascii=False))
    elif args.format == "abnt":
        print(f"[{status} | score={score}] {format_abnt(meta)}")
    elif args.format == "bibtex":
        print(f"% [{status} | score={score}]\n{format_bibtex(meta)}")
    else:
        print(f"Status: {status} (score={score})")
        print(f"Título: {meta.get('title', '-')}")
        print(f"Autores: {', '.join(meta.get('authors') or []) or '-'}")
        print(f"Ano: {meta.get('year', '-')} | Periódico: {meta.get('venue', '-')}")
        print(f"DOI: {meta.get('doi', '-')}")
    return 0 if status != "UNVERIFIED" else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scholar_cli.py",
        description="Pesquisa literatura científica e verifica citações (OpenAlex, arXiv, Crossref).",
    )
    parser.add_argument("--api-key", default=None, help="Chave opcional OpenAlex (ou OPENALEX_API_KEY)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_oa = sub.add_parser("openalex", help="Buscar artigos no OpenAlex")
    p_oa.add_argument("query", help="Termo de busca")
    p_oa.add_argument("--filter", default=None, help="Filtro OpenAlex (ex: publication_year:>2020)")
    p_oa.add_argument("--sort", default=None, choices=["cited_by_count:desc", "publication_year:desc", "relevance_score:desc"])
    p_oa.add_argument("--year-from", type=int, default=None, help="Ano inicial mínimo")
    p_oa.add_argument("--oa-only", action="store_true", help="Somente acesso aberto")
    p_oa.add_argument("--limit", type=int, default=5, help="Resultados (1-25, padrão 5)")
    p_oa.add_argument("--json", action="store_true", help="Saída em JSON")

    p_res = sub.add_parser("resolve", help="Resolver nome de entidade OpenAlex para ID")
    p_res.add_argument("entity", choices=["works", "authors", "institutions", "sources", "topics", "publishers", "funders"])
    p_res.add_argument("query", help="Nome para resolver (ex: UTFPR)")
    p_res.add_argument("--limit", type=int, default=5, help="Máximo de candidatos")
    p_res.add_argument("--json", action="store_true", help="Saída em JSON")

    p_ax = sub.add_parser("arxiv", help="Buscar preprints no arXiv")
    p_ax.add_argument("query", help="Consulta arXiv (ex: 'traffic flow simulation')")
    p_ax.add_argument("--id-list", default=None, help="IDs separados por vírgula")
    p_ax.add_argument("--limit", type=int, default=5, help="Resultados (1-25)")
    p_ax.add_argument("--sort", default="relevance", choices=["relevance", "submittedDate", "lastUpdatedDate"])
    p_ax.add_argument("--order", default="descending", choices=["descending", "ascending"])
    p_ax.add_argument("--json", action="store_true", help="Saída em JSON")

    p_dl = sub.add_parser("download", help="Baixar PDF de um preprint do arXiv")
    p_dl.add_argument("arxiv_id", help="ID arXiv (ex: 2305.10601v1)")
    p_dl.add_argument("--out", required=True, help="Caminho do arquivo PDF de saída")
    p_dl.add_argument("--force", action="store_true", help="Sobrescrever se já existir")

    p_cite = sub.add_parser("cite", help="Verificar DOI ou título no Crossref e formatar citação")
    p_cite.add_argument("target", help="DOI (10.xxxx/...) ou título do artigo")
    p_cite.add_argument("--format", default="text", choices=["text", "abnt", "bibtex", "json"])

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "openalex":
            return cmd_openalex(args)
        if args.command == "resolve":
            return cmd_resolve(args)
        if args.command == "arxiv":
            return cmd_arxiv(args)
        if args.command == "download":
            return cmd_download(args)
        if args.command == "cite":
            return cmd_cite(args)
        parser.print_help()
        return 1
    except (ValueError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
