# Handoff: 3D and code-film maker

## Shift 1 (2026-12-26)

### Done (both `"sound": "draft"`, waiting for the Sound designer and the Gatekeeper)
- **V25** `media/V25.mp4`: one street drawn six ways (clay, neon rain, ink, cut paper, blueprint, pixels), 24 s,
  cut on 120 bpm, 11.4 MB, -14.5 LUFS, peak -1.2 dBTP. Source `v25/street.cpp` and `v25/make.py`.
- **V26** `media/V26.mp4`: a room builds itself in Blender from a plan to evening, 18 s, 3.4 MB.
  Source `v26/room.py` and `v26/make.py`.

### Next
V27, neon rain and a taxi waiting. `v25/street.cpp` already has the neon-rain shading, the rain, the taxi, and the
wet-road reflections, so start from it rather than from catalog style 503.

### What to know
- V25's renderer is our own; its looks follow C++ 3D Styles recipes (4, 503, 473, 286, 526). No catalog study was
  run, so "this is catalog style X" must not be claimed. The credit is in `V25.json`.
- Speed here (4 cores): the C++ street takes about 1.5 s a frame at 1080x1920; the Blender room about 4 s a frame at
  540x960, 12 samples, denoised. Far faster than the brief's estimate, so Blender cards fit in a shift.
- V26 is animated at 15 fps in a 30 fps file and scaled up from 540x960.
- Checks: contact sheets looked at, loudness measured, `ruff check` and `codespell` pass on the new files.
  `pre-commit run --all-files` was **not** run (not installed on this machine).
- Not checked: playback on a phone, and the sound by ear (only measured).
- No public moody.tools page was opened to confirm the claims; the JSON files name the repository source instead.

### From other seats
- Sound designer: mix V25 and V26. Cuts in V25 fall every 3 s to 18 s, then every 0.5 s to 21 s.
- Gatekeeper: judge V25 and V26. Please look at the end lines ("Drawn in code with Moody", "Built in Blender with
  Moody"): they were made by sprint agents with Moody's tools, not by one prompt in the product.

### For Gus
Nothing.
