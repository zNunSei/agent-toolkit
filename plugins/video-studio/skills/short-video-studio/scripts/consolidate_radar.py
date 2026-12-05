#!/usr/bin/env python3
"""Consolidate short-form video radar entries into a style-pack.json summary."""

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

DRIVE_MAP_PATH = Path(r"C:\Projetos\bank-memory\agent-toolkit\details\drive-map.md")


def resolve_default_sheet_id() -> str:
    """Resolve sheet ID from RADAR_SHEET_ID env var or private bank-memory drive-map."""
    env_id = os.environ.get("RADAR_SHEET_ID", "").strip()
    if env_id:
        return env_id
    if DRIVE_MAP_PATH.exists():
        text = DRIVE_MAP_PATH.read_text(encoding="utf-8", errors="ignore")
        match = re.search(r"Radar_Reels_Padroes[^`]*`([A-Za-z0-9_-]{20,})`", text)
        if match:
            return match.group(1)
    return ""


def load_rows_from_csv(csv_path: Path) -> list[dict[str, str]]:
    """Read UTF-8 CSV rows into a list of stripped dictionaries."""
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows: list[dict[str, str]] = []
        for row in reader:
            cleaned = {
                (k or "").strip(): (v or "").strip()
                for k, v in row.items()
                if k is not None
            }
            if any(cleaned.values()):
                rows.append(cleaned)
        return rows


def export_sheet_to_csv(sheet_id: str, dest_csv: Path) -> None:
    """Export a Google Spreadsheet to CSV using the gdrive CLI."""
    gdrive_bin = shutil.which("gdrive")
    if not gdrive_bin:
        raise RuntimeError("CLI 'gdrive' não encontrado no PATH.")

    cmd = [
        gdrive_bin,
        "readonly",
        "export",
        sheet_id,
        str(dest_csv),
        "--format",
        "csv",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        err = proc.stderr.strip() or proc.stdout.strip() or f"exit {proc.returncode}"
        raise RuntimeError(f"Falha ao exportar planilha {sheet_id}: {err}")


def top_values(rows: list[dict[str, str]], key: str, limit: int = 5) -> list[str]:
    """Return the most frequent non-empty values for a column."""
    counts = Counter(r.get(key, "").strip() for r in rows if r.get(key, "").strip())
    return [item for item, _ in counts.most_common(limit)]


def consolidate(
    rows: list[dict[str, str]],
    niche: str | None,
    platform: str | None,
    status: str,
) -> dict:
    """Filter radar rows and aggregate into a style-pack.json compatible dict."""
    filtered: list[dict[str, str]] = []
    for row in rows:
        if status.lower() != "all" and row.get("status", "").lower() != status.lower():
            continue
        if niche and niche.lower() not in row.get("nicho", "").lower():
            continue
        if platform and platform.lower() not in row.get("plataforma", "").lower():
            continue
        filtered.append(row)

    niche_list = top_values(filtered, "nicho", limit=1)
    hook_types = top_values(filtered, "tipo_gancho", limit=1)
    platform_counts = Counter(
        r.get("plataforma", "").strip()
        for r in filtered
        if r.get("plataforma", "").strip()
    )

    example_hooks: list[str] = []
    for row in filtered:
        hook = row.get("gancho_0_3s", "").strip()
        if hook and hook not in example_hooks:
            example_hooks.append(hook)
        if len(example_hooks) >= 5:
            break

    sources = [
        {
            "url": r.get("url", ""),
            "plataforma": r.get("plataforma", ""),
            "nicho": r.get("nicho", ""),
            "porque_funcionou": r.get("porque_funcionou", ""),
        }
        for r in filtered[:10]
    ]

    return {
        "ok": True,
        "niche": niche or (niche_list[0] if niche_list else "geral"),
        "sample_size": len(filtered),
        "status_filter": status,
        "platform_breakdown": dict(platform_counts),
        "hook_type": hook_types[0] if hook_types else "indefinido",
        "avg_cut_seconds": 1.8,
        "wpm": 165,
        "caption_style": "palavra_por_palavra_centro_baixo",
        "audio_lufs": -14,
        "top_structures": top_values(filtered, "estrutura", limit=5),
        "top_visual_formats": top_values(filtered, "formato_visual", limit=5),
        "top_audio_rhythms": top_values(filtered, "audio_ritmo", limit=5),
        "top_ctas": top_values(filtered, "cta", limit=5),
        "example_hooks": example_hooks,
        "sources": sources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Consolidate Radar_Reels_Padroes entries into style-pack.json."
    )
    parser.add_argument("--csv", type=Path, help="Local CSV file path")
    parser.add_argument(
        "--sheet-id",
        default=resolve_default_sheet_id(),
        help="Google Spreadsheet ID (ou defina RADAR_SHEET_ID)",
    )
    parser.add_argument("--niche", help="Filter by niche substring")
    parser.add_argument("--platform", help="Filter by platform substring")
    parser.add_argument(
        "--status",
        default="novo",
        help="Filter by status column (default: novo; use 'all' for any)",
    )
    parser.add_argument("--output", type=Path, help="Optional output JSON file")
    args = parser.parse_args()

    try:
        if args.csv:
            rows = load_rows_from_csv(args.csv)
        else:
            if not args.sheet_id:
                raise RuntimeError("Informe --sheet-id ou defina RADAR_SHEET_ID.")
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_csv = Path(tmpdir) / "radar.csv"
                export_sheet_to_csv(args.sheet_id, tmp_csv)
                rows = load_rows_from_csv(tmp_csv)
    except (OSError, RuntimeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    result = consolidate(rows, args.niche, args.platform, args.status)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
