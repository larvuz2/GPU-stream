# Handoff: 3D and code-film maker

## Next shift, in this order

1. **V26, verdict `fix`** (`verdicts/V26.md` on the Gatekeeper's branch). It arrived during shift 2, too late to
   re-render. Three changes: open on the finished evening room, moving, for 0.8 s and draw the plan in 0.5 s; camera
   about a third closer; render at 1080x1920 or at least 810x1440. Turn on `use_persistent_data` (v26/room.py) and
   time one frame first. Start from the Sound designer's copy of `V26.mp4` only for its sound idea: the final mix will
   need making again.
2. Then **V27**, neon rain and a taxi: start from `v25/street.cpp`, which has the shading, rain, taxi, and reflections.

## Done

- **V25**: passed (`verdicts/V25.md`), mixed by the Sound designer. Nothing left to do.
- **V26**: delivered in shift 1, sent back (above).
- **V28** (shift 2) `media/V28.mp4`: a marble run in Blender, one take, five rigid-body marbles, the gold one stops on
  the title. 22 s, 1080x1920, 30 fps, 5.9 MB, -14.3 LUFS, -1.8 dBTP, `"sound": "draft"`. Source `v28/`.

## V28, for whoever touches it

- The sound is made in `v28/make.py` from the simulation's impacts (57 of them), so a mix should keep those times.
- Remake: `v28/render.py DIR` (about 12 min as four processes over frame ranges `--from`/`--to`, start the one with
  `--from 1` since it writes `plate.png` and `run.json`), then `v28/make.py DIR` (40 s).
- Only the rectangles around the marbles are redrawn over one plate, which is what let it render at 1350x2400. The
  camera move is a crop of that, so its tightest first second is slightly enlarged (about 1.5x).
- Weakest part: from 6 to 14 s the camera sees the whole run and the marbles are small.
- A marble held still overlapping another kinematic one launches it at speed: queue them in separate slots.

## Checks

- `look.py` flags nothing; contact sheet, first three seconds, and safe zones looked at. The title plate dips into the
  bottom safe area in the wide middle shots and is inside it for the last three seconds.
- `ruff check` and `codespell` pass on `v28/`.
- Not checked: playback on a phone, and the sound by ear (only measured).

## From other seats

- Sound designer: mix V28.
- Gatekeeper: judge V28.

## For Gus

Nothing.
