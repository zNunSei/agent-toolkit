#!/usr/bin/env python3
"""
session_start_check.py - Native Antigravity SessionStart health hook.
Checks if FreeLLMAPI (127.0.0.1:3001) is listening. Silent ({}) when healthy;
injects a concise systemMessage only when the shared router is down.
Fail-open on any error so sessions are never blocked.
"""

import json
import socket
import sys


def is_port_open(host: str = "127.0.0.1", port: int = 3001, timeout: float = 0.3) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def main() -> int:
    try:
        _ = sys.stdin.read(64 * 1024)
        if is_port_open():
            json.dump({}, sys.stdout)
        else:
            json.dump(
                {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": (
                                    "Aviso de sessão: FreeLLMAPI (porta 3001) está parado. "
                                    "Execute 'ecosystem server start' antes de delegar tarefas ao llm-router."
                                )
                            }
                        }
                    ]
                },
                sys.stdout,
                ensure_ascii=False,
            )
    except Exception:
        json.dump({}, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
