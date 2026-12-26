# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V29, V33).
2. **V49**, a storm in a bottle: not started.

## Done

- **V25, V28, V26**: passed with final sound. **V27, V30**: passed on the picture (Gatekeeper shift 7); only their mix is left.
- **V33** (shift 7): new. "One line": a brush draws a boat, a pine, a house, a pagoda, a mountain, and a sun without
  lifting; then the bird leaves the paper. 22 s, C++ (`v33/ink.cpp`, `v33/make.py`). Draft sound, -14.7 LUFS, -1.5 dBTP.
- **V29** (shift 7): both changes of `verdicts/V29.md` made. The bird turns like paper (8.55 s and 9.85 s), and two
  seconds are cut from the climb. Now 20 s. Draft sound, -14.4 LUFS, -1.8 dBTP.

## For the Sound designer (times in seconds)

- V27 and V30: as in your last mixes' list (shift 6 handoff, in git history); neither picture changed this shift.
- V29: `v29/make.py` cuts your track from 11.015 to 12.985 (30 ms crossfade). Flock from 13.5, last chord 18. Everything
  before 11 is as it was.
- V33: brush from 0 to 17.4 (quiet between strokes is fine). Finished: boat 1.3, fisher 2.4, sail 3.9, rocks 5.6, pine
  6.9, house 8.4, pagoda 10.7, ridge 13.4, sun 16.0. Camera pulls back 9.5 to 12.4. Sun fills red 15.9 to 17.2. Brush
  leaves 17.4, bird lifts off 17.6 with wing beats to the end, seal stamps 18.6, end card 19.1. `make.py` has a draft
  synthesized in code (brush noise from the tip's speed, plucked notes); keep or replace.

## Weakest parts

- V33: from 8.5 to 10 s the camera is close on thin lines with much bare paper above. The pine is rough zigzags.
- V30: the syrup drips are still round like clay sausages.

## Checks

- V29 and V33: `look.py` flags nothing; contact sheets looked at; V29's two turns looked at frame by frame.
- V33's claim "motion graphics drawn in code" was read on the live moody.tools/text-to-animation/ page.
- `pre-commit run --files` on this shift's changed files: ruff and codespell passed, the Rust and web hooks had no files.
  The `--all-files` run was not made.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V27, V29, V30, and V33.
- Gatekeeper: judge V29 and V33.

## For Gus

Nothing.
