#!/usr/bin/env python3
"""
context7_cli.py - Zero-dependency Context7 CLI for versioned library docs.

Assimilates upstash/context7 REST API v2/v3 without MCP prompt overhead:
  - search  : Natural-language search across libraries (/api/v3/search)
  - library : Resolve library name to canonical /org/project ID (/api/v2/libs/search)
  - docs    : Fetch versioned docs & snippets (/api/v2/context)
  - code    : Search library source code (/api/v2/code)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BASE_URL = "https://context7.com"
USER_AGENT = "antigravity-context7-cli/1.0"
DEFAULT_TIMEOUT = 25

# Strip ANSI CSI/OSC sequences and C0/C1 control chars (except \t, \n, \r).
ANSI_ESCAPE_RE = re.compile(r"\x1b(?:\][^\x07\x1b]*(?:\x07|\x1b\\)|\[[0-9;?]*[ -/]*[@-~]|[@-Z\\-_])")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


def strip_control_chars(value: Any) -> Any:
    """Recursively sanitize strings, lists, and dict keys/values from remote APIs."""
    if isinstance(value, str):
        return CONTROL_CHARS_RE.sub("", ANSI_ESCAPE_RE.sub("", value))
    if isinstance(value, list):
        return [strip_control_chars(item) for item in value]
    if isinstance(value, dict):
        return {
            strip_control_chars(str(k)): strip_control_chars(v)
            for k, v in value.items()
        }
    return value


def validate_library_id(library_id: str) -> str:
    """Validate canonical Context7 library ID format (/org/project or /org/project/ver)."""
    cleaned = library_id.strip()
    if not cleaned.startswith("/"):
        raise ValueError(
            f"ID de biblioteca inválido '{library_id}': precisa começar com '/'. "
            "Use 'ecosystem docs library <nome> \"<query>\"' para resolver o ID."
        )
    if any(ch.isspace() for ch in cleaned) or ".." in cleaned:
        raise ValueError(f"ID de biblioteca inválido '{library_id}': contém espaços ou '..'.")
    parts = [p for p in cleaned.split("/") if p]
    if len(parts) < 2:
        raise ValueError(
            f"ID de biblioteca inválido '{library_id}': formato esperado '/org/projeto'."
        )
    return "/" + "/".join(parts)


def truncate_text(text: str, max_chars: int) -> str:
    """Truncate output cleanly when max_chars > 0."""
    if max_chars <= 0 or len(text) <= max_chars:
        return text
    return (
        text[:max_chars].rstrip()
        + f"\n\n[... truncado em {max_chars} chars; use --max-chars 0 para completo]"
    )


def _request(
    path: str,
    params: list[tuple[str, str]],
    *,
    api_key: str | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> tuple[int, str]:
    """Perform HTTPS GET against context7.com and return (status, sanitized_body)."""
    qs = urllib.parse.urlencode(params)
    url = f"{BASE_URL}{path}?{qs}" if qs else f"{BASE_URL}{path}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/plain"}
    token = api_key or os.environ.get("CONTEXT7_API_KEY")
    if token:
        headers["Authorization"] = f"Bearer {token.strip()}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, strip_control_chars(raw)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return exc.code, strip_control_chars(body)
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Falha de rede ao consultar Context7: {exc.reason}") from exc


def _parse_error_message(body: str) -> dict[str, Any]:
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            return strip_control_chars(data)
    except json.JSONDecodeError:
        return {"message": body.strip()}
    return {"message": body.strip()}


def _handle_http_error(status: int, body: str) -> int:
    info = _parse_error_message(body)
    msg = info.get("message") or info.get("error") or f"HTTP {status}"
    if status == 429:
        print(
            f"Erro de cota/rate limit Context7 (HTTP 429): {msg}\n"
            "Defina CONTEXT7_API_KEY ou autentique via 'npx ctx7@latest login' para limites maiores.",
            file=sys.stderr,
        )
        return 1
    if status == 301 and info.get("redirectUrl"):
        print(
            f"Biblioteca redirecionada (HTTP 301): use {info['redirectUrl']}",
            file=sys.stderr,
        )
        return 1
    print(f"Erro Context7 (HTTP {status}): {msg}", file=sys.stderr)
    return 1


def cmd_library(args: argparse.Namespace) -> int:
    status, body = _request(
        "/api/v2/libs/search",
        [("libraryName", args.name), ("query", args.query)],
        api_key=args.api_key,
    )
    if status >= 400 or status == 301:
        return _handle_http_error(status, body)

    data = strip_control_chars(json.loads(body))
    results = data.get("results", [])[: max(1, args.limit)]
    if args.json:
        print(json.dumps({"results": results}, indent=2, ensure_ascii=False))
        return 0

    if not results:
        print("Nenhuma biblioteca encontrada.")
        return 0

    for item in results:
        versions = ", ".join(item.get("versions") or []) or "-"
        print(
            f"{item.get('id', '-')} | {item.get('title', '-')} | "
            f"snippets={item.get('totalSnippets', 0)} | trust={item.get('trustScore', '-')} | "
            f"bench={item.get('benchmarkScore', '-')} | versions=[{versions}]"
        )
    return 0


def cmd_docs(args: argparse.Namespace) -> int:
    lib_id = validate_library_id(args.library_id)
    out_type = "json" if args.json else "txt"
    params: list[tuple[str, str]] = [
        ("libraryId", lib_id),
        ("query", args.query),
        ("type", out_type),
    ]
    if args.version:
        params.append(("version", args.version))
    if args.language:
        params.append(("language", args.language))

    status, body = _request("/api/v2/context", params, api_key=args.api_key)
    if status >= 400 or status == 301:
        return _handle_http_error(status, body)

    if args.json:
        print(truncate_text(body, args.max_chars))
    else:
        print(truncate_text(body.strip(), args.max_chars))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    out_type = "json" if args.json else "txt"
    params: list[tuple[str, str]] = [("query", args.query), ("type", out_type)]
    for lib in args.library or []:
        params.append(("library", validate_library_id(lib)))
    if args.version:
        params.append(("version", args.version))
    if args.language:
        params.append(("language", args.language))

    status, body = _request("/api/v3/search", params, api_key=args.api_key)
    if status >= 400 or status == 301:
        return _handle_http_error(status, body)

    print(truncate_text(body.strip(), args.max_chars))
    return 0


def cmd_code(args: argparse.Namespace) -> int:
    lib_id = validate_library_id(args.library_id)
    params: list[tuple[str, str]] = [
        ("libraryId", lib_id),
        ("pattern", args.pattern),
        ("head_limit", str(max(1, args.limit))),
    ]
    if args.version:
        params.append(("version", args.version))
    if args.path:
        params.append(("path", args.path))
    for g in args.glob or []:
        params.append(("glob", g))
    if args.json:
        params.append(("format", "json"))

    status, body = _request("/api/v2/code", params, api_key=args.api_key)
    if status == 202:
        info = _parse_error_message(body)
        retry_after = info.get("retryAfter", "alguns segundos")
        print(
            f"Biblioteca ainda em indexação no Context7 (HTTP 202). Tente novamente em {retry_after}.",
            file=sys.stderr,
        )
        return 2
    if status >= 400 or status == 301:
        return _handle_http_error(status, body)

    print(truncate_text(body.strip(), args.max_chars))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context7_cli.py",
        description="Consulta documentação versionada e código-fonte via Context7 API (CLI-First).",
    )
    parser.add_argument("--api-key", default=None, help="Chave opcional (ou use CONTEXT7_API_KEY)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_lib = sub.add_parser("library", help="Resolver nome da biblioteca para ID /org/projeto")
    p_lib.add_argument("name", help="Nome da biblioteca (ex: egui, rusqlite, react)")
    p_lib.add_argument("query", help="Contexto da dúvida para ranqueamento")
    p_lib.add_argument("--limit", type=int, default=5, help="Máximo de resultados (padrão: 5)")
    p_lib.add_argument("--json", action="store_true", help="Saída em JSON")

    p_docs = sub.add_parser("docs", help="Buscar documentação de uma biblioteca (/org/projeto)")
    p_docs.add_argument("library_id", help="ID Context7 (ex: /emilk/egui)")
    p_docs.add_argument("query", help="Pergunta específica sobre um tópico")
    p_docs.add_argument("--version", default=None, help="Versão/tag específica (ex: 0.29)")
    p_docs.add_argument("--language", default=None, help="Priorizar exemplos nessa linguagem")
    p_docs.add_argument("--max-chars", type=int, default=12000, help="Limite de caracteres (0=sem limite)")
    p_docs.add_argument("--json", action="store_true", help="Saída em JSON")

    p_search = sub.add_parser("search", help="Busca direta em linguagem natural (/api/v3/search)")
    p_search.add_argument("query", help="Pergunta ou tarefa técnica")
    p_search.add_argument("--library", action="append", default=[], help="Restringir a ID /org/projeto")
    p_search.add_argument("--version", default=None, help="Versão específica")
    p_search.add_argument("--language", default=None, help="Linguagem prioritária")
    p_search.add_argument("--max-chars", type=int, default=12000, help="Limite de caracteres (0=sem limite)")
    p_search.add_argument("--json", action="store_true", help="Saída em JSON")

    p_code = sub.add_parser("code", help="Buscar padrão no código-fonte indexado (/api/v2/code)")
    p_code.add_argument("library_id", help="ID Context7 (ex: /emilk/egui)")
    p_code.add_argument("pattern", help="Símbolo ou padrão de busca")
    p_code.add_argument("--version", default=None, help="Versão específica")
    p_code.add_argument("--path", default=None, help="Subcaminho dentro do repositório")
    p_code.add_argument("--glob", action="append", default=[], help="Filtro glob de arquivos")
    p_code.add_argument("--limit", type=int, default=20, help="Limite de linhas/trechos (padrão: 20)")
    p_code.add_argument("--max-chars", type=int, default=12000, help="Limite de caracteres (0=sem limite)")
    p_code.add_argument("--json", action="store_true", help="Saída em JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "library":
            return cmd_library(args)
        if args.command == "docs":
            return cmd_docs(args)
        if args.command == "search":
            return cmd_search(args)
        if args.command == "code":
            return cmd_code(args)
        parser.print_help()
        return 1
    except (ValueError, RuntimeError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
