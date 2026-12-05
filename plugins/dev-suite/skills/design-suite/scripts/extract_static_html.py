#!/usr/bin/env python3
r"""
extract_static_html.py - Capture a self-contained static HTML snapshot from a local URL.
Inlines linked stylesheets and local images as data URIs using Python stdlib only.

Usage:
    python extract_static_html.py http://localhost:3000 -o snapshot.html
"""

import argparse
import base64
import mimetypes
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LINK_CSS_RE = re.compile(
    r"""<link\b[^>]*rel=["']stylesheet["'][^>]*href=["']([^"']+)["'][^>]*/?>""",
    re.IGNORECASE,
)
IMG_SRC_RE = re.compile(r"""(<img\b[^>]*\bsrc=["'])([^"']+)(["'])""", re.IGNORECASE)


def fetch_bytes(url: str, timeout: int = 10) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Antigravity-StaticSnapshot/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def inline_assets(html: str, base_url: str) -> str:
    def replace_css(match: re.Match) -> str:
        href = match.group(1)
        abs_url = urllib.parse.urljoin(base_url, href)
        raw = fetch_bytes(abs_url)
        if raw is None:
            return match.group(0)
        css_text = raw.decode("utf-8", errors="replace")
        return f"<style data-inlined-from=\"{href}\">\n{css_text}\n</style>"

    def replace_img(match: re.Match) -> str:
        prefix, src, suffix = match.groups()
        if src.startswith("data:"):
            return match.group(0)
        abs_url = urllib.parse.urljoin(base_url, src)
        raw = fetch_bytes(abs_url)
        if raw is None or len(raw) > 2 * 1024 * 1024:
            return match.group(0)
        mime, _ = mimetypes.guess_type(abs_url)
        mime = mime or "application/octet-stream"
        b64 = base64.b64encode(raw).decode("ascii")
        return f"{prefix}data:{mime};base64,{b64}{suffix}"

    html = LINK_CSS_RE.sub(replace_css, html)
    html = IMG_SRC_RE.sub(replace_img, html)
    return html


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture a self-contained static HTML snapshot.")
    parser.add_argument("url", help="URL alvo (ex: http://localhost:3000)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Arquivo .html de saída")
    args = parser.parse_args()

    raw = fetch_bytes(args.url)
    if raw is None:
        print(f"Erro: não foi possível acessar {args.url}", file=sys.stderr)
        return 1

    html = raw.decode("utf-8", errors="replace")
    bundled = inline_assets(html, args.url)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(bundled, encoding="utf-8")
    print(f"[OK] Snapshot HTML salvo em {args.output} ({len(bundled)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
