#!/usr/bin/env python3
"""
OmniBridge Civil Engineering CLI Helper (`omnibridge_civil.py`)
Specialized bridge for live Civil 3D, Revit, and QGIS desktop automation.
Wraps OmniBridge's execution engine for rapid inspection, parametric edits,
and visual verification in civil engineering and land subdivision projects.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Try importing omnibridge components
try:
    from omnibridge import adapters
    from omnibridge.registry import find
except ImportError:
    print("[ERROR] omnibridge package not found in Python environment.", file=sys.stderr)
    print("Install it with: uv pip install -e C:\\Projetos\\tools\\omnibridge-mcp", file=sys.stderr)
    sys.exit(1)


CIVIL_APPS = {
    "autocad": "AutoCAD (General Drafting)",
    "civil3d": "AutoCAD Civil 3D (Infrastructure & Surfaces)",
    "revit": "Autodesk Revit (BIM & Structures)",
    "qgis": "QGIS Desktop (GIS, Parcels & Environmental APPs)",
    "tekla": "Tekla Structures (Structural Steel & Concrete)",
    "navisworks": "Navisworks Manage (Coordination & Clash Detection)",
}


def cmd_status(args: argparse.Namespace) -> int:
    """Lists status of all civil engineering relevant applications."""
    all_status = adapters.all_status()
    report = []
    
    for row in all_status:
        app_id = row["app"]
        # Include if in civil apps or if running
        if app_id in CIVIL_APPS or row["state"] in ("running", "connected"):
            desc = CIVIL_APPS.get(app_id, row["name"])
            report.append({
                "app": app_id,
                "name": row["name"],
                "role": desc,
                "state": row["state"],
                "family": row.get("family"),
                "language": row.get("script_language"),
                "next_step": row.get("next")
            })
            
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{'App ID':<14} {'State':<20} {'Role / Description'}")
        print("-" * 75)
        for r in report:
            state_disp = r["state"]
            print(f"{r['app']:<14} {state_disp:<20} {r['role']}")
            if r["next_step"]:
                print(f"  └─ Action needed: {r['next_step']}")
    return 0


def cmd_inspect(args: argparse.Namespace) -> int:
    """Inspects the active document of a target application."""
    app_id = args.app.lower()
    
    if app_id in ("autocad", "civil3d"):
        # Inspection script for AutoCAD / Civil 3D
        code = """
import sys
res = {
    "file": doc.FullName if doc else None,
    "name": doc.Name if doc else None,
    "saved": doc.Saved if doc else False,
    "units": doc.GetVariable("INSUNITS") if doc else None,
    "measurement": "Metric" if doc and doc.GetVariable("MEASUREMENT") == 1 else "Imperial",
    "entities_count": ms.Count if doc else 0,
    "layers": [doc.Layers.Item(i).Name for i in range(doc.Layers.Count)] if doc else []
}

# Check Civil 3D land application COM if available
try:
    c3d_progids = [
        "AeccXUiLand.AeccApplication.13.9", # 2027
        "AeccXUiLand.AeccApplication.13.8", # 2026
        "AeccXUiLand.AeccApplication.13.7", # 2025
        "AeccXUiLand.AeccApplication.13.6", # 2024
    ]
    c3d_app = None
    for pid in c3d_progids:
        try:
            c3d_app = acad.GetInterfaceObject(pid)
            if c3d_app:
                break
        except Exception:
            continue
    if c3d_app:
        c3d_doc = c3d_app.ActiveDocument
        res["civil3d"] = {
            "surfaces": c3d_doc.Surfaces.Count if hasattr(c3d_doc, "Surfaces") else 0,
            "alignments": c3d_doc.AlignmentsSiteless.Count if hasattr(c3d_doc, "AlignmentsSiteless") else 0,
            "pipe_networks": c3d_doc.PipeNetworks.Count if hasattr(c3d_doc, "PipeNetworks") else 0
        }
except Exception as e:
    res["civil3d_err"] = str(e)

result = res
"""
        target_app = "autocad"
    elif app_id == "revit":
        code = """
walls = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Walls).WhereElementIsNotElementType().GetElementCount()
levels = [(l.Name, round(to_mm(l.Elevation), 1)) for l in DB.FilteredElementCollector(doc).OfClass(DB.Level)]
floors = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Floors).WhereElementIsNotElementType().GetElementCount()
pipes = DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_PipeCurves).WhereElementIsNotElementType().GetElementCount()

result = {
    "title": doc.Title,
    "path": doc.PathName,
    "levels": levels,
    "elements": {
        "walls": walls,
        "floors": floors,
        "pipes": pipes
    },
    "active_view": doc.ActiveView.Name if doc.ActiveView else None
}
"""
        target_app = "revit"
    elif app_id == "qgis":
        code = """
layers_summary = []
for layer in project.mapLayers().values():
    layers_summary.append({
        "id": layer.id(),
        "name": layer.name(),
        "type": "vector" if layer.type() == 0 else "raster" if layer.type() == 1 else "other",
        "crs": layer.crs().authid(),
        "features": layer.featureCount() if hasattr(layer, "featureCount") else None
    })

result = {
    "project_title": project.title(),
    "file_path": project.fileName(),
    "crs": project.crs().authid(),
    "layers_count": len(layers_summary),
    "layers": layers_summary
}
"""
        target_app = "qgis"
    else:
        print(f"[ERROR] Unsupported inspect target: {app_id}", file=sys.stderr)
        return 1

    try:
        app = find(target_app)
        reply = adapters.execute(app, code, mode="read", timeout_s=30)
        if reply.get("ok"):
            out = reply.get("result")
            print(json.dumps(out, indent=2, default=str))
            return 0
        else:
            print(f"[ERROR] Inspection failed: {reply.get('error')}", file=sys.stderr)
            if reply.get("traceback"):
                print(reply["traceback"], file=sys.stderr)
            return 1
    except Exception as e:
        print(f"[ERROR] Could not inspect {app_id}: {e}", file=sys.stderr)
        return 1


def cmd_screenshot(args: argparse.Namespace) -> int:
    """Takes a viewport screenshot of the target app."""
    try:
        app = find(args.app)
        data = adapters.screenshot(app, width=args.width, height=args.height)
        output_path = Path(args.output).resolve() if args.output else Path(f"{args.app}_viewport.png").resolve()
        output_path.write_bytes(data)
        print(f"[OK] Viewport screenshot saved: {output_path}")
        return 0
    except Exception as e:
        print(f"[ERROR] Failed capturing screenshot: {e}", file=sys.stderr)
        return 1


def cmd_exec(args: argparse.Namespace) -> int:
    """Executes a code snippet or script file in the target app."""
    if args.file:
        script_path = Path(args.file)
        if not script_path.exists():
            print(f"[ERROR] Script file not found: {script_path}", file=sys.stderr)
            return 1
        code = script_path.read_text("utf-8")
    elif args.code:
        code = args.code
    else:
        print("[ERROR] Must provide --code or --file", file=sys.stderr)
        return 1

    mode = "modify" if args.modify else "read"
    label = args.summary if args.summary else f"Civil Script ({mode})"
    
    try:
        app = find(args.app)
        reply = adapters.execute(app, code, mode=mode, timeout_s=args.timeout, label=label)
        if reply.get("ok"):
            res = reply.get("result")
            if res is not None:
                if isinstance(res, (dict, list)):
                    print(json.dumps(res, indent=2, default=str))
                else:
                    print(res)
            if reply.get("stdout"):
                print(f"[STDOUT]\n{reply['stdout']}")
            return 0
        else:
            print(f"[ERROR] Execution failed: {reply.get('error')}", file=sys.stderr)
            if reply.get("traceback"):
                print(reply["traceback"], file=sys.stderr)
            return 1
    except Exception as e:
        print(f"[ERROR] Script execution failed: {e}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(description="OmniBridge Civil Engineering CLI Bridge")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # status
    p_status = subparsers.add_parser("status", help="Check reachability of Civil 3D, Revit, QGIS, etc.")
    p_status.add_argument("--json", action="store_true", help="Output as raw JSON")

    # inspect
    p_inspect = subparsers.add_parser("inspect", help="Inspect active document of an engineering app")
    p_inspect.add_argument("app", choices=["autocad", "civil3d", "revit", "qgis"], help="Target application")

    # screenshot
    p_shot = subparsers.add_parser("screenshot", help="Capture live viewport screenshot")
    p_shot.add_argument("app", help="Application name (autocad, revit, qgis, blender, etc.)")
    p_shot.add_argument("-o", "--output", help="Output file path (default: <app>_viewport.png)")
    p_shot.add_argument("--width", type=int, default=1280, help="Image width")
    p_shot.add_argument("--height", type=int, default=800, help="Image height")

    # exec
    p_exec = subparsers.add_parser("exec", help="Execute script inside active application")
    p_exec.add_argument("app", help="Target application ID")
    p_exec.add_argument("-c", "--code", help="Script snippet to execute")
    p_exec.add_argument("-f", "--file", help="Script file path to execute")
    p_exec.add_argument("--modify", action="store_true", help="Enable modification mode (single undo transaction)")
    p_exec.add_argument("-s", "--summary", default="", help="Undo transaction label for modify")
    p_exec.add_argument("-t", "--timeout", type=int, default=120, help="Execution timeout in seconds")

    args = parser.parse_args()

    if args.command == "status":
        sys.exit(cmd_status(args))
    elif args.command == "inspect":
        sys.exit(cmd_inspect(args))
    elif args.command == "screenshot":
        sys.exit(cmd_screenshot(args))
    elif args.command == "exec":
        sys.exit(cmd_exec(args))


if __name__ == "__main__":
    main()
