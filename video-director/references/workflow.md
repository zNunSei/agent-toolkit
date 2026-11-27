# Film Directing Workflow (`workflow.md`)

When producing short films, animations, or explainers, execute the 6-stage directing pipeline:

```text
[1. Brief] ──> [2. Treatment] ──> [3. Look Validation] ──> [4. Storyboard*] ──> [5. Production] ──> [6. Delivery]
```

## Step 1: Brief & Intake
Gather the project parameters in a single message:
1. Topic, technical facts, and specific brands or logos to display.
2. Target visual style chosen from `references/styles.md`.
3. Existing narration, audio score, or CAD/image assets.
4. Language for voiceover and subtitles.
5. Duration (default: 30-60 seconds) and resolution (default: 1920x1080 @ 24 fps).

## Step 2: Treatment (`TREATMENT.md`)
Create a project folder (e.g. `films/<project-name>/`) and compose `TREATMENT.md`:
- Three narrative structure options with selection rationale.
- Logline and narrative arc (setup, turn, resolution).
- Benchmark visual works to study.
- Detailed shot list: framing, angle, camera movement, duration.
- Beat sheet: second-by-second pacing timeline.
- Audio cue map: tempo, instrumentation, foley effects, and ambience.

## Step 3: Look Validation
Render 2-3 style keyframes using code:
```bash
node core/render/still.mjs <project_dir> 2 5 10
```
Validate against the chosen style invariants (color palette, linework weight, camera grammar).

## Step 4: Storyboard (Optional)
If requested by the user, compile 6-9 keyframes via `sheet.py` for visual alignment before proceeding to code.

## Step 5: Production
1. **Narration & TTS**: Synthesize voice lines via Kokoro (`core/tts/tts.py`) or Edge-TTS (`core/tts/tts_zh.py`).
2. **Speech Alignment**: Validate audio alignment via Whisper (`core/tts/asr_check.py`).
3. **Soundtrack & Foley**: Generate background music and procedural SFX (`core/audio/sfx.py`, `sampler.py`).
4. **Animation Code**: Write deterministic `index.html` obeying the rendering contract.
5. **Frame-by-Frame Render**:
   ```bash
   node core/render/video.mjs <project_dir> --fps 24 --workers 3 --out <project_dir>/out/video.mp4
   ```
6. **Audio-Video Multiplexing**:
   Master with LUFS loudness normalization (-14 LUFS / -1 dBTP):
   ```bash
   sh core/render/mux.sh <project_dir>/out/video.mp4 <project_dir>/mix.wav <project_dir>/final.mp4 24
   ```

## Step 6: Delivery & Readability Check
- Verify that on-screen titles meet readability duration thresholds:
  ```bash
  node core/render/readcheck.mjs <project_dir>
  ```
- Deliver the final MP4 video, still frames, and reproducible code.
