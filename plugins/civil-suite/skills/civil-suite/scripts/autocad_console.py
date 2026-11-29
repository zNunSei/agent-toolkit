#!/usr/bin/env python3
"""
AutoCAD 2027 Headless AcCoreConsole Bridge
Runs headless batch scripts, AutoLISP, and maintenance (Audit, Purge, Export)
using AutoCAD 2027's native accoreconsole.exe without opening the heavy GUI.
"""

import sys
import os
import subprocess
import argparse
import tempfile
from pathlib import Path

DEFAULT_ACCORECONSOLE = Path(r"C:\Program Files\Autodesk\AutoCAD 2027\accoreconsole.exe")

def find_accoreconsole() -> Path:
    if DEFAULT_ACCORECONSOLE.exists():
        return DEFAULT_ACCORECONSOLE
    
    # Check PATH or other standard locations
    for year in ["2027", "2026", "2025", "2024"]:
        candidate = Path(rf"C:\Program Files\Autodesk\AutoCAD {year}\accoreconsole.exe")
        if candidate.exists():
            return candidate
            
    raise FileNotFoundError(f"AutoCAD accoreconsole.exe not found at {DEFAULT_ACCORECONSOLE}")

def run_script(dwg_path: str = None, script_path: str = None, commands: list = None, readonly: bool = False, timeout: int = 60) -> int:
    exe = find_accoreconsole()
    temp_script = None

    if commands:
        # Create temp .scr file and ensure it exits cleanly
        fd, temp_script = tempfile.mkstemp(suffix=".scr", prefix="acad_batch_")
        with open(fd, "w", encoding="utf-8") as f:
            for cmd in commands:
                f.write(f"{cmd}\n")
            # Always ensure clean quit on separate lines
            f.write("_.QUIT\n")
            f.write("_Y\n")
        run_scr = temp_script
    elif script_path:
        run_scr = script_path
    else:
        print("[ERROR] Must provide either --script or --cmd", file=sys.stderr)
        return 1

    cmd_args = [str(exe)]
    if dwg_path:
        cmd_args.extend(["/i", str(Path(dwg_path).resolve())])
    
    cmd_args.extend(["/s", str(Path(run_scr).resolve())])
    
    if readonly:
        cmd_args.append("/readonly")

    try:
        print(f"[ACCORECONSOLE] Executing: {' '.join(cmd_args)}")
        proc = subprocess.run(cmd_args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        print(proc.stdout)
        return proc.returncode
    except subprocess.TimeoutExpired:
        print(f"[ERROR] AutoCAD console timed out after {timeout} seconds", file=sys.stderr)
        return 124
    except Exception as e:
        print(f"[ERROR] Execution failed: {e}", file=sys.stderr)
        return 1
    finally:
        if temp_script and os.path.exists(temp_script):
            try:
                os.remove(temp_script)
            except Exception:
                pass

def main():
    parser = argparse.ArgumentParser(description="AutoCAD Headless Batch Runner (accoreconsole.exe)")
    parser.add_argument("-i", "--input", help="Input DWG/DXF file")
    parser.add_argument("-s", "--script", help="Existing .scr script file")
    parser.add_argument("-c", "--cmd", action="append", help="Single command/AutoLISP expression to execute (can be repeated)")
    parser.add_argument("--purge", action="store_true", help="Quick batch purge unused blocks, layers, and styles")
    parser.add_argument("--audit", action="store_true", help="Quick batch audit and fix errors")
    parser.add_argument("--dxfout", help="Export to DXF file")
    parser.add_argument("--readonly", action="store_true", help="Open drawing in read-only mode")
    parser.add_argument("--timeout", type=int, default=60, help="Execution timeout in seconds (default 60)")
    parser.add_argument("--status", action="store_true", help="Check AutoCAD accoreconsole installation")

    args = parser.parse_args()

    if args.status:
        try:
            exe = find_accoreconsole()
            print(f"[OK] AutoCAD accoreconsole found: {exe}")
            return 0
        except Exception as e:
            print(f"[MISSING] {e}")
            return 1

    commands = []
    if args.audit:
        commands.append("_AUDIT Y")
    if args.purge:
        commands.append("-PURGE ALL * N")
    if args.dxfout:
        dxf_target = Path(args.dxfout).resolve()
        commands.append(f"_DXFOUT \"{dxf_target}\" 16")
    if args.cmd:
        commands.extend(args.cmd)

    if not args.script and not commands:
        if not args.input:
            parser.print_help()
            return 0
        else:
            # Default to audit if only input is given
            commands.append("_AUDIT Y")

    return run_script(
        dwg_path=args.input,
        script_path=args.script,
        commands=commands if commands else None,
        readonly=args.readonly,
        timeout=args.timeout
    )

if __name__ == "__main__":
    sys.exit(main())
