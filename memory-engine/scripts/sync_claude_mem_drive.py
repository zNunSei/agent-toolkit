#!/usr/bin/env python3
"""
Safe backup and restore of ~/.claude-mem/claude-mem.db to/from Google Drive.
Uses sqlite3.Connection.backup() to avoid WAL corruption while the worker runs.
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

DRIVE_FOLDER_ID = "1cFm0HOum_iRkPIST0H5lktvd8fimM9oq"  # antigravity-workspace
ARCHIVE_NAME = "claude-mem-backup.zip"
CLAUDE_MEM_DIR = Path.home() / ".claude-mem"
DB_PATH = CLAUDE_MEM_DIR / "claude-mem.db"


def _gdrive_bin() -> str:
    found = shutil.which("gdrive")
    if found:
        return found
    fallback = Path.home() / ".gemini/config/plugins/gdrive/skills/gdrive/scripts/gdrive.cmd"
    if fallback.exists():
        return str(fallback)
    raise FileNotFoundError("CLI 'gdrive' não encontrado no PATH.")


def _find_drive_file_id() -> str | None:
    """Return existing file ID of claude-mem-backup.zip in antigravity-workspace, or None."""
    proc = subprocess.run(
        [_gdrive_bin(), "readonly", "search", "--parent-id", DRIVE_FOLDER_ID, "--name-contains", ARCHIVE_NAME],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    for line in proc.stdout.splitlines():
        if ARCHIVE_NAME in line:
            parts = line.split()
            if parts and len(parts[0]) > 15:
                return parts[0]
    return None


def backup_to_drive() -> int:
    """Safely snapshot claude-mem.db via SQLite backup API and upload/update on Drive."""
    if not DB_PATH.exists():
        print(f"Erro: banco não encontrado em {DB_PATH}", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        snap_db = tmp / "claude-mem.db"
        zip_path = tmp / ARCHIVE_NAME

        src = sqlite3.connect(str(DB_PATH))
        dst = sqlite3.connect(str(snap_db))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(snap_db, arcname="claude-mem.db")

        existing_id = _find_drive_file_id()
        if existing_id:
            cmd = [_gdrive_bin(), "mutate", "update", existing_id, str(zip_path)]
        else:
            cmd = [_gdrive_bin(), "mutate", "upload", str(zip_path), "--parent", DRIVE_FOLDER_ID]

        proc = subprocess.run(cmd, check=False)
        if proc.returncode == 0:
            size_mb = zip_path.stat().st_size / (1024 * 1024)
            print(f"Backup de claude-mem.db enviado ao Drive ({size_mb:.2f} MB).")
        return proc.returncode


def restore_from_drive() -> int:
    """Download claude-mem-backup.zip from Drive and extract to ~/.claude-mem/."""
    file_id = _find_drive_file_id()
    if not file_id:
        print(f"Erro: {ARCHIVE_NAME} não encontrado no Drive (pasta {DRIVE_FOLDER_ID}).", file=sys.stderr)
        return 1

    CLAUDE_MEM_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = Path(tmpdir) / ARCHIVE_NAME
        proc = subprocess.run(
            [_gdrive_bin(), "readonly", "download", file_id, "--out", str(zip_path)],
            check=False,
        )
        if proc.returncode != 0:
            return proc.returncode

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(CLAUDE_MEM_DIR)

    print(f"claude-mem.db restaurado em {CLAUDE_MEM_DIR}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync ~/.claude-mem/claude-mem.db with Google Drive.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--backup", action="store_true", help="Snapshot and upload claude-mem.db to Drive")
    group.add_argument("--restore", action="store_true", help="Download and restore claude-mem.db from Drive")
    args = parser.parse_args()

    return backup_to_drive() if args.backup else restore_from_drive()


if __name__ == "__main__":
    sys.exit(main())
