import os
import sys
import subprocess
from pathlib import Path

# Delega para o script unificado em cli-generator (movido para tools/)
bridge = Path(r"C:\Agentes\tools\cli-generator\scripts\artcraft_bridge.py")
if bridge.exists():
    proc = subprocess.run([sys.executable, str(bridge)] + sys.argv[1:])
    sys.exit(proc.returncode)
else:
    print(f"[ERROR] Bridge not found at {bridge}", file=sys.stderr)
    sys.exit(1)
