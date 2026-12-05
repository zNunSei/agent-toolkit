# Technical Contracts & Tooling (`contracts.md`)

## Web Page Rendering Contract (`index.html`)

Every generated film script renders deterministically via HTML5 Canvas, WebGL, or CSS. The page must expose:

| Global Variable / Function | Purpose |
|---|---|
| `window.READY = true` | Emitted when fonts, images, and shader assets finish loading |
| `window.render(t)` | Deterministically draws the scene at second `t` (float) |
| `window.DUR` | Number specifying the total film duration in seconds |
| `window.TEXTS(t)` | Returns array of on-screen text bounding boxes for readability verification |

## Core Scripts & CLI Inventory

| Utility | Execution Command | Description |
|---|---|---|
| Environment Setup | `powershell -File scripts/setup.ps1` | Validates Node.js, FFmpeg, and Python runtimes |
| Still Frame Preview | `node core/render/still.mjs <demo> <t...>` | Renders PNG frames at specific timestamps |
| Full Video Render | `node core/render/video.mjs <demo> --fps 24` | Captures headless browser frames and writes MP4 |
| Readability Check | `node core/render/readcheck.mjs <demo>` | Asserts that text elements remain visible for adequate reading time |
| Master & Mux | `sh core/render/mux.sh <vid> <aud> <out> 24` | Normalizes loudness (-14 LUFS) and muxes final video |
| Offline TTS | `python core/tts/tts.py <lines.json> <out>` | Kokoro offline neural speech synthesis |
| Sound Effects | `python core/audio/sfx.py` | Generates procedural foley and transition sound effects |
