#!/usr/bin/env python3
"""
Graphify + FreeLLMAPI Bridge.
Runs Graphify commands with zero-quota routing through the local FreeLLMAPI server
(http://localhost:3001/v1) for community labeling and semantic extractions.
"""

import os
import sys
import subprocess
from pathlib import Path

ROUTER_SCRIPT = Path(r"C:\Projetos\agent-toolkit\freellmapi-router\scripts\call_freellmapi.py")

def main():
    if len(sys.argv) < 2:
        print("Usage: python graphify_freellm.py <subcommand> [args...]")
        print("Examples:")
        print("  python graphify_freellm.py label C:\\Projetos\\gestao-loteamentos")
        print("  python graphify_freellm.py extract C:\\Projetos\\bank-memory --model smart")
        sys.exit(1)

    # Ensure FreeLLMAPI server is up
    try:
        subprocess.run([sys.executable, str(ROUTER_SCRIPT), "--status"], capture_output=True, check=False)
    except Exception:
        pass

    env = os.environ.copy()
    env["OPENAI_BASE_URL"] = "http://localhost:3001/v1"
    env["OPENAI_API_KEY"] = "freellmapi-local"
    env["OPENAI_MODEL"] = "smart"

    cmd = ["graphify"] + sys.argv[1:]
    
    # Auto-inject backend if not specified
    if sys.argv[1] in ("extract", "label", "cluster-only") and "--backend" not in sys.argv:
        cmd.extend(["--backend", "openai"])

    print(f"[graphify-freellm] Executing via FreeLLMAPI (http://localhost:3001/v1): {' '.join(cmd)}")
    result = subprocess.run(cmd, env=env)
    sys.exit(result.returncode)

if __name__ == "__main__":
    main()
