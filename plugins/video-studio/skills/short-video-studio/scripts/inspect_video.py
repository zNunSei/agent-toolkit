#!/usr/bin/env python3
"""Inspect video metadata using ffprobe for 9:16 short-form workflows."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def inspect_video(path: Path) -> dict:
    if not path.exists():
        return {"ok": False, "error": f"Arquivo não encontrado: {path}"}

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"ok": False, "error": "ffprobe não encontrado no PATH."}

    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        return {"ok": False, "error": res.stderr.strip() or "Falha ao executar ffprobe."}

    data = json.loads(res.stdout or "{}")
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0
    duration = float(fmt.get("duration", 0.0) or 0.0)
    is_vertical = height > width and width > 0 and abs((width / height) - (9 / 16)) < 0.03

    return {
        "ok": True,
        "file": str(path),
        "width": width,
        "height": height,
        "is_9x16": is_vertical,
        "duration_sec": round(duration, 2),
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "size_mb": round(int(fmt.get("size", 0) or 0) / (1024 * 1024), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect video file for short-form specs.")
    parser.add_argument("video", type=Path, help="Path to video file")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    result = inspect_video(args.video)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for k, v in result.items():
            print(f"{k}: {v}")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
