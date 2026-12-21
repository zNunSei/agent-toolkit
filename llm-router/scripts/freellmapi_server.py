"""Environment and local daemon lifecycle helpers for FreeLLMAPI / agx / gemini-app2api."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

_TOOLS_FREELLMAPI = Path(r"C:\Agentes\tools\freellmapi")
FREELLMAPI_DIR = _TOOLS_FREELLMAPI if _TOOLS_FREELLMAPI.exists() else Path(r"C:\Agentes\agent-toolkit\FreeLLMAPI")
ENV_FILE = FREELLMAPI_DIR / ".env"
NODE_EXE = FREELLMAPI_DIR / ".tools" / "node" / "node.exe"
SERVER_ENTRY = FREELLMAPI_DIR / "server" / "dist" / "index.js"
PID_FILE = FREELLMAPI_DIR / ".freellmapi.pid"
DEFAULT_PORT = 3001
AGX_PORT = 18080
AGX_ENTRY = Path(r"C:\Agentes\tools\agx\bin\agx")
AGX_HOME = Path.home() / ".config" / "agx"
GEMINI_APP_PORT = 18989
GEMINI_APP_DIR = Path(r"C:\Agentes\tools\gemini-app2api")
GEMINI_APP_HOME = Path.home() / ".gemini-app2api"
HEADROOM_PROXY_PORT = 8787


def load_env_value(key: str) -> str | None:
    if val := os.environ.get(key):
        return val.strip()
    if ENV_FILE.exists():
        for raw_line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    return None


def is_port_open(host: str, port: int) -> bool:
    for target in [host, "localhost", "127.0.0.1", "::1"]:
        try:
            with socket.create_connection((target, port), timeout=0.8):
                return True
        except OSError:
            continue
    return False


def get_pids_on_port(port: int) -> set[int]:
    """Finds PIDs listening on the specified TCP port on Windows."""
    pids: set[int] = set()
    try:
        out = subprocess.check_output("netstat -ano -p tcp", shell=True).decode(errors="ignore")
    except OSError:
        return pids
    for line in out.splitlines():
        if f":{port}" in line and "LISTENING" in line:
            parts = line.strip().split()
            if len(parts) >= 5 and parts[-1].isdigit():
                pids.add(int(parts[-1]))
    return pids


def stop_server(port: int = DEFAULT_PORT) -> bool:
    """Stops the FreeLLMAPI server cleanly by PID file and listening port."""
    stopped = False
    for pid in (([PID_FILE.read_text(encoding="utf-8").strip()] if PID_FILE.exists() else []) + [str(p) for p in get_pids_on_port(port)]):
        if not pid:
            continue
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", pid], capture_output=True)
            stopped = True
        except OSError as exc:
            print(f"Aviso ao encerrar PID {pid}: {exc}", file=sys.stderr)
    PID_FILE.unlink(missing_ok=True)
    time.sleep(0.5)
    return stopped


def ensure_server_running(port: int) -> None:
    if is_port_open("127.0.0.1", port):
        return
    if not NODE_EXE.exists() or not SERVER_ENTRY.exists():
        raise RuntimeError(f"FreeLLMAPI build not found at {SERVER_ENTRY}. Run npm run build first.")
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(
        [str(NODE_EXE), str(SERVER_ENTRY)], cwd=str(FREELLMAPI_DIR),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags,
    )
    try:
        PID_FILE.write_text(str(proc.pid), encoding="utf-8")
    except OSError as exc:
        print(f"Aviso ao salvar PID: {exc}", file=sys.stderr)
    for _ in range(20):
        time.sleep(0.5)
        if is_port_open("127.0.0.1", port):
            return
    raise RuntimeError(f"FreeLLMAPI server did not start on port {port} within 10s.")


def _ensure_detached_daemon(
    port: int,
    cmd: list[str],
    log_path: Path,
    pid_path: Path,
    cwd: Path | None = None,
) -> bool:
    """Start a local daemon detached on Windows and wait briefly for its TCP port."""
    if is_port_open("127.0.0.1", port):
        return True
    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    )
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("ab") as log_fh:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cwd) if cwd else None,
                stdin=subprocess.DEVNULL,
                stdout=log_fh,
                stderr=log_fh,
                creationflags=flags,
            )
        pid_path.write_text(f"{proc.pid}\n", encoding="utf-8")
    except OSError:
        return False
    for _ in range(16):
        time.sleep(0.25)
        if is_port_open("127.0.0.1", port):
            return True
    return is_port_open("127.0.0.1", port)


def ensure_agx_gateway(
    port: int = AGX_PORT,
    *,
    port_open_fn=None,
    agx_entry: Path | None = None,
    agx_home: Path | None = None,
) -> bool:
    """Best-effort auto-start for the local agx gateway when logged in."""
    check_port = port_open_fn or is_port_open
    entry = agx_entry or AGX_ENTRY
    home = agx_home or AGX_HOME
    if check_port("127.0.0.1", port):
        return True
    if not entry.exists() or not (home / "cookie.txt").exists():
        return False
    return _ensure_detached_daemon(
        port,
        [sys.executable, str(entry), "gateway", "start", "--host", "127.0.0.1", "--port", str(port)],
        home / "gateway.log",
        home / "gateway.pid",
    )


def ensure_gemini_app2api(
    port: int = GEMINI_APP_PORT,
    *,
    port_open_fn=None,
    gemini_dir: Path | None = None,
    gemini_home: Path | None = None,
) -> bool:
    """Best-effort auto-start for the local gemini-app2api OAuth gateway."""
    check_port = port_open_fn or is_port_open
    gdir = gemini_dir or GEMINI_APP_DIR
    ghome = gemini_home or GEMINI_APP_HOME
    if check_port("127.0.0.1", port):
        return True
    entry = gdir / "bin" / "gemini-gateway"
    if not entry.exists() or not ghome.exists():
        return False
    node_exe = shutil.which("node") or str(NODE_EXE)
    if not Path(node_exe).exists():
        return False
    return _ensure_detached_daemon(
        port,
        [node_exe, str(entry), "start"],
        ghome / "gateway.log",
        ghome / "gateway.pid",
        cwd=gdir,
    )
