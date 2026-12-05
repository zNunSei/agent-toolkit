import subprocess
import sys

def run_rust_check(mode: str = "check"):
    cmd = ["cargo", "check"]
    if mode == "clippy":
        cmd = ["cargo", "clippy", "--", "-D", "warnings"]
    elif mode == "test":
        cmd = ["cargo", "test"]
    elif mode == "build":
        cmd = ["cargo", "build", "--release"]
        
    try:
        # Tenta invocar com RTK se disponível
        res = subprocess.run(["rtk"] + cmd, capture_output=True, text=True)
    except FileNotFoundError:
        res = subprocess.run(cmd, capture_output=True, text=True)
        
    print(res.stdout)
    if res.stderr:
        print(res.stderr, file=sys.stderr)
    sys.exit(res.returncode)

if __name__ == "__main__":
    m = sys.argv[1] if len(sys.argv) > 1 else "check"
    run_rust_check(m)
