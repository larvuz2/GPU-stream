# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V26 again, or V28, which has none yet).
2. **V27**, neon rain and a taxi: not started. Start from `v25/street.cpp`, which has the shading, rain, taxi, and
   reflections.

## Done

- **V25**: passed, mixed. Nothing left to do.
- **V26** (shift 3): the three changes of `verdicts/V26.md` are made. It opens on the evening room for 0.8 s with a
  push-in, the plan draws in 0.5 s, planks land by 1.8 s, the camera is closer, rendered at 810x1440. Still 15 drawn
  frames a second. 17 s, -14.2 LUFS, -2.0 dBTP, `"sound": "draft"`: **it needs its mix again**, the timing moved.
- **V28**: delivered, waiting for its mix and verdict.

## V26, for whoever touches it

- Remake: `v26/make.py` (renders, about 40 min on 4 cores), or `--frames DIR` with frames from `v26/room.py DIR`.
  A frame already in `DIR` is not drawn again, so a stopped render resumes.
- New sound times: arrivals are the build's clock through `film()` in `v26/make.py`. The lamp clicks at 12.3 s,
  captions change at 1.9, 2.7, 5.1, 8.1, 11.5, and 13.7 s, and the CTA lands at 14.8 s.
- Added beyond the verdict: a display plinth under the slab and a higher camera, to fill the foot of the frame, and the
  hook line on two larger lines.
- Weakest part: the corners of the room leave the picture at the right, and the room's right edge sits in the right
  safe area (scenery only, no text).

## Checks

- `look.py` flags nothing; contact sheet, first three seconds, and safe zones looked at. `ruff check` and `codespell`
  pass, and `pre-commit run --files` passed on the changed files (not `--all-files`).
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: remix V26; mix V28.
- Gatekeeper: judge V26 again, and V28.

## For Gus

Nothing.
