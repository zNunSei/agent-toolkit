#!/usr/bin/env python3
"""Headroom Proxy Manager.

Helper to check status, start, or stop the Headroom optimization proxy
with safe local defaults (telemetry off, offline-friendly, custom upstreams).
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
import urllib.error


DEFAULT_PORT = 8787
DEFAULT_HOST = "127.0.0.1"


def get_health(host=DEFAULT_HOST, port=DEFAULT_PORT):
    url = f"http://{host}:{port}/health"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "headroom-manager"})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            data = resp.read().decode("utf-8")
            return True, json.loads(data) if data else {}
    except Exception as e:
        return False, str(e)


def cmd_status(args):
    ok, info = get_health(args.host, args.port)
    print("=" * 60)
    print(f" HEADROOM PROXY STATUS ({args.host}:{args.port})")
    print("=" * 60)
    if ok:
        print("Status:  ACTIVE / RUNNING")
        print(f"Health:  {json.dumps(info, indent=2)}")
    else:
        print("Status:  STOPPED / NOT REACHABLE")
        print(f"Details: {info}")
    print("=" * 60)


def cmd_start(args):
    ok, _ = get_health(args.host, args.port)
    if ok:
        print(f"Headroom proxy is already running at http://{args.host}:{args.port}")
        return

    env = os.environ.copy()
    env["HEADROOM_TELEMETRY"] = "off"
    env["HEADROOM_BEACON"] = "off"
    env["HEADROOM_TIKTOKEN_LOAD_TIMEOUT_SECONDS"] = "0.5"
    env["HEADROOM_DETECT_BACKEND"] = "pure_python"

    cmd = [
        sys.executable, "-m", "headroom.cli.main", "proxy",
        "--host", args.host,
        "--port", str(args.port),
        "--no-telemetry"
    ]

    if args.mode:
        cmd.extend(["--mode", args.mode])

    if args.openai_upstream:
        cmd.extend(["--openai-api-url", args.openai_upstream])

    if args.daemon:
        print(f"Starting Headroom proxy in background on {args.host}:{args.port}...")
        # Spawn detached process
        flags = 0
        if sys.platform == "win32":
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        proc = subprocess.Popen(
            cmd,
            env=env,
            creationflags=flags,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print(f"Spawned proxy process PID: {proc.pid}")
        # Wait up to 5s to verify startup
        for _ in range(10):
            time.sleep(0.5)
            ok, info = get_health(args.host, args.port)
            if ok:
                print(f"✓ Proxy is healthy at http://{args.host}:{args.port}")
                return
        print("Proxy started, but healthcheck did not respond immediately. Check logs.")
    else:
        print(f"Starting Headroom proxy in foreground on {args.host}:{args.port} (Ctrl+C to stop)...")
        try:
            subprocess.run(cmd, env=env)
        except KeyboardInterrupt:
            print("\nStopped.")


def main():
    parser = argparse.ArgumentParser(description="Headroom Proxy Manager")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Proxy host (default: 127.0.0.1)")
    parser.add_argument("--port", "-p", type=int, default=DEFAULT_PORT, help="Proxy port (default: 8787)")

    subparsers = parser.add_subparsers(dest="command")

    # status
    subparsers.add_parser("status", help="Check proxy health")

    # start
    start_p = subparsers.add_parser("start", help="Start the proxy")
    start_p.add_argument("--daemon", "-d", action="store_true", help="Run in background")
    start_p.add_argument("--mode", choices=["token", "cache"], default="cache", help="Optimization mode")
    start_p.add_argument("--openai-upstream", help="Upstream OpenAI URL (e.g. http://localhost:3001/v1)")

    args = parser.parse_args()

    if args.command == "start":
        cmd_start(args)
    elif args.command == "status":
        cmd_status(args)
    else:
        # Default to status if no command provided
        cmd_status(args)


if __name__ == "__main__":
    main()
