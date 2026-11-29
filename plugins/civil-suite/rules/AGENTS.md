# Live CAD, BIM & GIS Operations (`civil-suite` + `omnibridge`)

For technical drafting, infrastructure design, and territorial analysis, use the dual execution pipeline below:

1. **Live Interactive Desktop (OmniBridge)**:
   Connects directly to running sessions of AutoCAD 2027, Civil 3D, Revit, and QGIS on Windows.
   - MCP tools: `cad_apps` (discovery), `cad_skill` (syntax guide), `cad_read` (inspection), `cad_modify` (single-transaction modifications), `cad_screenshot` (viewport verification).
   - Fast CLI helper:
     ```powershell
     python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py status
     python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py inspect <autocad|civil3d|revit|qgis>
     python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py screenshot <app> -o viewport.png
     python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\omnibridge_civil.py exec <app> -c "..." [--modify] [-s "Summary"]
     ```
   - **Viewport verification requirement**: Always capture and inspect viewport screenshots via `cad_screenshot` or `omnibridge_civil.py screenshot` before confirming technical drawings or BIM edits.

2. **Headless Batch Processing (`accoreconsole` & ArtCraft)**:
   For batch cleaning, DWG/DXF audits, or background exports without GUI:
   ```powershell
   python C:\Projetos\agent-toolkit\plugins\civil-suite\skills\civil-suite\scripts\autocad_console.py -i input.dwg --audit --purge --dxfout output.dxf
   python C:\Projetos\agent-toolkit\cli-generator\scripts\artcraft_bridge.py cad info drawing.dwg --json
   ```
