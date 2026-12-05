#!/usr/bin/env python3
"""Validate a rendered video against TikTok, Reels, and YouTube Shorts specs."""

import argparse
import json
import sys
from pathlib import Path

STUDIO_SCRIPTS = Path(__file__).resolve().parents[2] / "short-video-studio" / "scripts"
sys.path.insert(0, str(STUDIO_SCRIPTS))
from inspect_video import inspect_video  # noqa: E402

LIMITS = {
    "tiktok": {"max_sec": 600.0},
    "reels": {"max_sec": 90.0},
    "shorts": {"max_sec": 60.0},
}


def validate(video: Path, platform: str) -> dict:
    info = inspect_video(video)
    if not info.get("ok"):
        return info

    targets = list(LIMITS.keys()) if platform == "all" else [platform]
    checks = {}
    all_ok = True

    for target in targets:
        issues = []
        if not info.get("is_9x16"):
            issues.append(f"Proporção não é 9:16 ({info['width']}x{info['height']})")
        if not info.get("audio_codec"):
            issues.append("Faixa de áudio ausente")
        max_sec = LIMITS[target]["max_sec"]
        if info["duration_sec"] <= 0 or info["duration_sec"] > max_sec:
            issues.append(f"Duração {info['duration_sec']}s fora do limite (<= {max_sec}s)")
        checks[target] = {"pass": len(issues) == 0, "issues": issues}
        if issues:
            all_ok = False

    return {"ok": all_ok, "video": info, "platforms": checks}


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate short-form video specs.")
    parser.add_argument("video", type=Path, help="Path to .mp4 file")
    parser.add_argument("--platform", choices=["tiktok", "reels", "shorts", "all"], default="all")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    res = validate(args.video, args.platform)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"ok={res['ok']} file={args.video}")
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
