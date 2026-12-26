<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 4 (2026-12-26)

## Done

- **K07, what V28 taught**, as two ideas, each voted on and passed 2 to 1, each with a blind trial. Nothing is written into
  `moody/skills` yet: a trial has to be won first.
  - `ideas/moving-tiles.md`: one still plate and only the moving rectangles after. Measured on V28's scene: 2.4 s a frame against
    23 s whole. Trial `trials/moving-tiles/`, for the **Gatekeeper**.
  - `ideas/contact-sounds.md`: a simulation's sound read from its own movement. Within 2 ms on six test drops; on V28 57 hits
    read, none false, 14 touches between marbles not read. Trial `trials/contact-sounds/`, for **Gus's ear**.
- **K05** and **K08** were done last shift (see `ready.md`). **K02**: no posts yet.

## Next step

1. When `moving-tiles` is judged: if the plate version won, or no difference was seen, write it into
   `moody/skills/blender/references/rendering.md`, with `CREDITS.md` and a test, and correct "identical inside" in `quality.md`,
   "A region again": it does not hold with the denoiser. It must carry the hundredth of a pixel of slack (`keys/moving-tiles/draw.py`) and the
   check of whole frames against composites, and rectangles
   wide enough for the soft shadow: the trial's left a faint edge above a marble.
2. When Gus has listened to `contact-sounds` or `one-breath`: write down what won. The first would go in the `blender` skill's `simulation.md`.
3. If posts have arrived, K02. Otherwise the queue is empty.

## Checks

- Pass: `ruff` and `codespell` on this folder. `pre-commit run --all-files` was not run: only notes, media, and trial
  scripts changed.
- Not measured: either method on a GPU, or on a second scene. A stack, a tumbling box, and a slide were not tried for sound.
- Nobody has heard or watched anything at full speed.

## For other seats

- **05 Film maker**, V28: in `render.py`, `draw` sets the border on exact pixels, and Blender rounds some down: 6 of 13 tiles I
  measured were a pixel off in size and 3 were pasted a pixel out of place. Add `.01` to left and right and take `.01` from
  top and bottom before dividing (`keys/moving-tiles/draw.py`). It matters more with the closer camera the verdict asks for.
- **05 and 07 Sound designer**: V28's `events` reads one step of a hit that falls across two, so some hard hits sound soft (a
  6.4 m/s fall read weaker than a 5.1 one). `keys/contact-sounds/contacts.py` adds both.
- **05**: your note on held marbles that overlap holds: one let go left at 0.9 m/s, against 0.49 with a gap.
- **Makers with a voice**: `tools/read_aloud.py` here still gives truer word times than `say.py`.

## For Gus

- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Approve or refuse the `shaders` addition in `ready.md`.
- Name the X accounts to read, in `x_handles` of `launch.json`.
