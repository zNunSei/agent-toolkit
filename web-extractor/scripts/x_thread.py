#!/usr/bin/env python3
"""
x_thread.py - Browser-free X (Twitter) post & author thread reader (MIT).
Adapted from nyanshiba/muse-tan (nyanshiba/harness-bonsai x-thread, MIT),
stripped of VM-specific proxies/paths for portable Windows/CLI use.

Notice: Uses X's undocumented public syndication endpoint for single-post/thread
reading only. Do not use for bulk scraping or polling.

Usage:
    python x_thread.py "https://x.com/<user>/status/<id>"
    python x_thread.py <post_id> --mode post --json
"""

import argparse
import html as htmlmod
import http.client
import json
import re
import sys
from urllib.parse import parse_qs, urlparse

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
MAX_FETCHES = 25
STATUS_RE = re.compile(r"/status(?:es)?/(\d+)")


def extract_post_id(target: str) -> str | None:
    """Extract numeric X post ID from URL, oembed URL, or bare ID."""
    s = target.strip()
    if s.isdigit():
        return s
    parsed = urlparse(s)
    if parsed.netloc.lower() == "publish.twitter.com":
        inner = parse_qs(parsed.query).get("url", [""])[0]
        if inner:
            return extract_post_id(inner)
    m = STATUS_RE.search(parsed.path)
    return m.group(1) if m else None


def expand_tco(text: str, entities: dict | None) -> str:
    """Replace t.co shortlinks with expanded URLs from syndication entities."""
    if not text or not isinstance(entities, dict):
        return text
    for u in entities.get("urls") or []:
        short = u.get("url")
        expanded = u.get("expanded_url") or u.get("display_url")
        if short and expanded:
            text = text.replace(short, expanded)
    return text


class KeepAliveClient:
    """Persistent HTTPS connection per host."""

    def __init__(self, host: str, timeout: float):
        self.host = host
        self.timeout = timeout
        self.conn: http.client.HTTPSConnection | None = None

    def get(self, path: str, headers: dict[str, str]) -> tuple[int, bytes]:
        for attempt in range(2):
            try:
                if self.conn is None:
                    self.conn = http.client.HTTPSConnection(self.host, 443, timeout=self.timeout)
                self.conn.request("GET", path, headers=headers)
                resp = self.conn.getresponse()
                body = resp.read()
                return resp.status, body
            except (http.client.HTTPException, OSError):
                self.close()
                if attempt == 1:
                    raise
        return 0, b""

    def close(self) -> None:
        if self.conn is not None:
            try:
                self.conn.close()
            except OSError as exc:
                print(f"Aviso ao fechar conexão {self.host}: {exc}", file=sys.stderr)
            self.conn = None


def fetch_tweet(client: KeepAliveClient, post_id: str) -> dict | None:
    """Fetch single post JSON from cdn.syndication.twimg.com."""
    path = f"/tweet-result?id={post_id}&lang=en&token=0"
    try:
        status, body = client.get(path, {"user-agent": USER_AGENT, "accept": "application/json"})
    except (http.client.HTTPException, OSError) as exc:
        print(f"Erro de rede ao buscar {post_id}: {exc}", file=sys.stderr)
        return None
    if status != 200:
        return {"__status": status}
    text = body.decode("utf-8", "replace")
    if len(text) <= 2:
        return {"__status": "empty"}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    if isinstance(data, dict) and data.get("__typename") == "TweetTombstone":
        inner = (data.get("tombstone") or {}).get("text") or {}
        return {"__status": "tombstone", "tombstone_text": inner.get("text", "Post indisponível.")}
    return data if isinstance(data, dict) else None


def normalize_tweet(raw: dict) -> dict:
    """Normalize syndication payload into compact dictionary."""
    user = raw.get("user") or {}
    text = expand_tco(htmlmod.unescape(str(raw.get("text") or "")), raw.get("entities"))
    note = raw.get("note_tweet") or {}
    if isinstance(note, dict) and note.get("text"):
        text = expand_tco(htmlmod.unescape(str(note["text"])), note.get("entities") or raw.get("entities"))
    return {
        "id": str(raw.get("id_str") or raw.get("id") or ""),
        "author": str(user.get("screen_name") or "unknown"),
        "name": str(user.get("name") or ""),
        "created_at": str(raw.get("created_at") or ""),
        "text": text.strip(),
        "favorites": int(raw.get("favorite_count") or 0),
        "in_reply_to": str(raw.get("in_reply_to_status_id_str") or ""),
        "quoted_id": str((raw.get("quoted_tweet") or {}).get("id_str") or ""),
        "raw_quoted": raw.get("quoted_tweet"),
    }


def collect_thread(client: KeepAliveClient, start_id: str, mode: str) -> tuple[list[dict], list[dict], str | None]:
    """Walk reply chain upward to root and collect quoted tweets within MAX_FETCHES."""
    seen: dict[str, dict] = {}
    fetches = 0

    def get_norm(pid: str) -> tuple[dict | None, str | None]:
        nonlocal fetches
        if pid in seen:
            return seen[pid], None
        if fetches >= MAX_FETCHES:
            return None, "Limite de requisições atingido."
        fetches += 1
        raw = fetch_tweet(client, pid)
        if raw is None:
            return None, "Falha de rede ou JSON inválido."
        if "__status" in raw:
            msg = raw.get("tombstone_text") or f"Status HTTP {raw['__status']}"
            return None, msg
        norm = normalize_tweet(raw)
        seen[pid] = norm
        return norm, None

    start_post, err = get_norm(start_id)
    if not start_post:
        return [], [], err

    chain = [start_post]
    if mode == "thread":
        cur = start_post
        while cur["in_reply_to"] and fetches < MAX_FETCHES:
            parent, _ = get_norm(cur["in_reply_to"])
            if not parent or parent["id"] in {p["id"] for p in chain}:
                break
            chain.append(parent)
            cur = parent
        chain.reverse()

    quotes: list[dict] = []
    q_seen: set[str] = set()
    for p in chain:
        rq = p.get("raw_quoted")
        if isinstance(rq, dict) and rq.get("id_str"):
            qn = normalize_tweet(rq)
            if qn["id"] and qn["id"] not in q_seen:
                q_seen.add(qn["id"])
                quotes.append(qn)
    for p in chain:
        p.pop("raw_quoted", None)
    for q in quotes:
        q.pop("raw_quoted", None)
    return chain, quotes, None


def format_digest(chain: list[dict], quotes: list[dict], start_id: str) -> str:
    root = chain[0]
    lines = [f"[x-thread] @{root['author']} / {len(chain)} post(s) / root={root['id']} / start={start_id}"]
    for idx, p in enumerate(chain, 1):
        fav = f" · fav {p['favorites']}" if p["favorites"] else ""
        lines.append(f"\n[{idx}] @{p['author']} ({p['created_at']}{fav}) https://x.com/{p['author']}/status/{p['id']}")
        lines.append(p["text"])
    if quotes:
        lines.append("\n--- Quoted posts ---")
        for q in quotes:
            lines.append(f"\n[Q] @{q['author']} https://x.com/{q['author']}/status/{q['id']}\n{q['text']}")
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser(description="Leitor browser-free de posts/threads públicos do X (endpoint syndication).")
    p.add_argument("target", help="URL do post no X/Twitter ou ID numérico")
    p.add_argument("--mode", choices=["thread", "post"], default="thread")
    p.add_argument("--timeout", type=float, default=15.0)
    p.add_argument("--json", action="store_true", help="Saída em JSON")
    args = p.parse_args()

    post_id = extract_post_id(args.target)
    if not post_id:
        print(f"Erro: URL ou ID inválido: {args.target}", file=sys.stderr)
        return 2

    client = KeepAliveClient("cdn.syndication.twimg.com", timeout=args.timeout)
    try:
        chain, quotes, err = collect_thread(client, post_id, args.mode)
    finally:
        client.close()

    if err or not chain:
        print(f"Indisponível ({post_id}): {err or 'sem dados'}", file=sys.stderr)
        return 3 if err and ("tombstone" in err.lower() or "404" in err) else 4

    if args.json:
        print(json.dumps({"start_id": post_id, "mode": args.mode, "posts": chain, "quotes": quotes}, ensure_ascii=False, indent=2))
    else:
        print(format_digest(chain, quotes, post_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
