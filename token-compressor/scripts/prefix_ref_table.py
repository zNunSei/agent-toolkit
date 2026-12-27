#!/usr/bin/env python3
"""Reversible prefix-reference table compressor & semantic row truncator.

Inspired by codebase-memory-mcp's compact table format (`rows_refs` / `@N+suffix`):
- Extracts repeated path/qualified-name prefixes into a local `<section>_refs` table.
- Rewrites cells as `@<id>+<suffix>` (non-recursive, 100% reversible).
- Applies a deterministic savings gate (default: >=15% and >=64 bytes saved),
  falling back to plain rows when compression does not pay for its header.
- Supports semantic row-level truncation (`max_output_tokens`, 4 UTF-8 bytes/token)
  that never cuts mid-row and emits `total`, `returned`, `has_more`, `next_offset`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from typing import Any

REF_RE = re.compile(r"^@(\d+)\+(.*)$")


def _extract_prefix(value: str) -> tuple[str, str] | None:
    """Split a path or dotted identifier into (prefix_with_sep, suffix)."""
    if not value or len(value) < 6:
        return None
    for sep in ("/", "\\", "."):
        idx = value.rfind(sep)
        if idx > 2:
            return value[: idx + 1], value[idx + 1 :]
    return None


def _render_plain(
    rows: list[dict[str, Any]],
    columns: list[str],
    section: str,
    total: int,
    offset: int,
    has_more: bool,
) -> str:
    lines = [f"{section}: {len(rows)}  (cols: {' '.join(columns)})"]
    for row in rows:
        lines.append("  " + " ".join(str(row.get(c, "")) for c in columns))
    if has_more:
        lines.append(
            f"meta: total={total} returned={len(rows)} has_more=true next_offset={offset + len(rows)}"
        )
    return "\n".join(lines)


def _render_compressed(
    rows: list[dict[str, Any]],
    columns: list[str],
    refs: list[str],
    ref_map: dict[str, int],
    section: str,
    total: int,
    offset: int,
    has_more: bool,
) -> str:
    lines = [f"{section}_refs: {len(refs)}  (cols: id prefix)"]
    for idx, prefix in enumerate(refs):
        lines.append(f"  {idx} {prefix}")
    lines.append(f"{section}_ref_rule: @N+suffix=prefix+suffix")
    lines.append(f"{section}: {len(rows)}  (cols: {' '.join(columns)})")
    for row in rows:
        cells: list[str] = []
        for col in columns:
            val = str(row.get(col, ""))
            split = _extract_prefix(val)
            if split and split[0] in ref_map:
                cells.append(f"@{ref_map[split[0]]}+{split[1]}")
            else:
                cells.append(val)
        lines.append("  " + " ".join(cells))
    if has_more:
        lines.append(
            f"meta: total={total} returned={len(rows)} has_more=true next_offset={offset + len(rows)}"
        )
    return "\n".join(lines)


def compress_table(
    rows: list[dict[str, Any]],
    *,
    columns: list[str] | None = None,
    section: str = "rows",
    max_output_tokens: int | None = None,
    offset: int = 0,
    min_savings_ratio: float = 0.15,
    min_savings_bytes: int = 64,
) -> dict[str, Any]:
    """Compress a list of row dicts with reversible prefix refs and row-level budgeting."""
    total = len(rows)
    sliced = rows[offset:] if offset > 0 else list(rows)
    if not sliced:
        return {
            "text": f"{section}: 0",
            "compressed": False,
            "total": total,
            "returned": 0,
            "has_more": False,
            "next_offset": offset,
            "bytes_plain": len(f"{section}: 0".encode("utf-8")),
            "bytes_final": len(f"{section}: 0".encode("utf-8")),
        }

    cols = columns or list(sliced[0].keys())

    # Apply semantic row-level truncation if max_output_tokens is set (4 UTF-8 bytes/token)
    budget_bytes = (max_output_tokens * 4) if max_output_tokens and max_output_tokens > 0 else None
    kept = sliced
    has_more = False

    def _build_best(candidate_rows: list[dict[str, Any]], more: bool) -> tuple[str, bool, int, int]:
        plain = _render_plain(candidate_rows, cols, section, total, offset, more)
        plain_bytes = len(plain.encode("utf-8"))

        counts: Counter[str] = Counter()
        for r in candidate_rows:
            for c in cols:
                split = _extract_prefix(str(r.get(c, "")))
                if split:
                    counts[split[0]] += 1

        refs = [p for p, cnt in counts.most_common() if cnt >= 2]
        if not refs:
            return plain, False, plain_bytes, plain_bytes

        ref_map = {p: i for i, p in enumerate(refs)}
        comp = _render_compressed(candidate_rows, cols, refs, ref_map, section, total, offset, more)
        comp_bytes = len(comp.encode("utf-8"))
        saved = plain_bytes - comp_bytes
        if saved >= min_savings_bytes and (saved / max(plain_bytes, 1)) >= min_savings_ratio:
            return comp, True, plain_bytes, comp_bytes
        return plain, False, plain_bytes, plain_bytes

    text, is_comp, plain_b, final_b = _build_best(kept, False)
    if budget_bytes is not None and final_b > budget_bytes:
        # Binary-search max whole rows fitting within budget_bytes (at least 1 row)
        lo, hi = 1, len(sliced)
        best_k = 1
        while lo <= hi:
            mid = (lo + hi) // 2
            t_mid, _, _, b_mid = _build_best(sliced[:mid], mid < len(sliced))
            if b_mid <= budget_bytes:
                best_k = mid
                lo = mid + 1
            else:
                hi = mid - 1
        kept = sliced[:best_k]
        has_more = (offset + best_k) < total
        text, is_comp, plain_b, final_b = _build_best(kept, has_more)

    return {
        "text": text,
        "compressed": is_comp,
        "total": total,
        "returned": len(kept),
        "has_more": has_more,
        "next_offset": offset + len(kept),
        "bytes_plain": plain_b,
        "bytes_final": final_b,
    }


def decode_table(text: str) -> list[dict[str, str]]:
    """Losslessly decode a plain or prefix-ref compressed table back to row dicts."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    refs: dict[int, str] = {}
    columns: list[str] = []
    rows: list[dict[str, str]] = []
    mode: str | None = None

    for ln in lines:
        if "_refs:" in ln and "(cols: id prefix)" in ln:
            mode = "refs"
            continue
        if "_ref_rule:" in ln or ln.startswith("meta:"):
            mode = None
            continue
        m_cols = re.match(r"^[A-Za-z0-9_]+:\s+\d+\s+\(cols:\s+(.+)\)$", ln)
        if m_cols:
            columns = m_cols.group(1).split()
            mode = "rows"
            continue
        if mode == "refs" and ln.startswith("  "):
            parts = ln.strip().split(" ", 1)
            if len(parts) == 2 and parts[0].isdigit():
                refs[int(parts[0])] = parts[1]
        elif mode == "rows" and ln.startswith("  ") and columns:
            vals = ln.strip().split(" ", len(columns) - 1)
            row: dict[str, str] = {}
            for col, raw in zip(columns, vals):
                m_ref = REF_RE.match(raw)
                if m_ref and int(m_ref.group(1)) in refs:
                    row[col] = refs[int(m_ref.group(1))] + m_ref.group(2)
                else:
                    row[col] = raw
            rows.append(row)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic prefix-reference table compressor (CBM rows_refs style)."
    )
    parser.add_argument("--file", "-f", help="Input JSON file (list of row objects)")
    parser.add_argument("--columns", "-c", help="Comma-separated columns to include")
    parser.add_argument("--section", default="rows", help="Section label (default: rows)")
    parser.add_argument("--max-output-tokens", type=int, default=None, help="Token budget (4 bytes/tok)")
    parser.add_argument("--offset", type=int, default=0, help="Row start offset")
    parser.add_argument("--json", action="store_true", help="Output metadata + text as JSON")
    parser.add_argument("--decode", action="store_true", help="Decode a compressed table from file/stdin")
    args = parser.parse_args()

    raw = open(args.file, "r", encoding="utf-8").read() if args.file else sys.stdin.read()
    if args.decode:
        print(json.dumps(decode_table(raw), indent=2, ensure_ascii=False))
        return 0

    data = json.loads(raw)
    if isinstance(data, dict) and "rows" in data:
        data = data["rows"]
    if not isinstance(data, list):
        print("Error: expected JSON array of objects", file=sys.stderr)
        return 1

    cols = [c.strip() for c in args.columns.split(",")] if args.columns else None
    result = compress_table(
        data,
        columns=cols,
        section=args.section,
        max_output_tokens=args.max_output_tokens,
        offset=args.offset,
    )
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(result["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
