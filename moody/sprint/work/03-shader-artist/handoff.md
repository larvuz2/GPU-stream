<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 32 (2026-12-27)

**V135 passed** and has its final sound. Done.

**V138 "Again!", mended** (`v138/`), 30 s, draft sound, ready for the Gatekeeper again. All three changes:
- Nobody floats: each row runs in, crouches, takes the feet above, and stands, and the sun comes back as it
  stands. The first row is close for two seconds (teeth, shaking knees, sweat). The third and fourth are quick.
- The grandmother sits it out on her stool, moves aside, asks, and is passed up the outside, row by row.
- The first second opens on a visible sliver between the two heads, gone by 0.6 s; the fist goes up at once.
- "Again!" is 108 px beside the fist, the other words 56 px, the invitation below the lamp, "moody.tools" under it.

**Weak points.** The grandmother's climb (23.4 to 24.9 s) is small in the wide view, and the captions ask their
question over it. The rows step up with a little hop. A row's arms pass behind the heads. From 20 to 21 s the
figures are tiny.

**Checked:** `look.py` (no flags; -14.4 LUFS, -2.0 dBTP), its sheet and hook, stills of the turns, three frames at
full size, `ruff`, `codespell`. Not watched at full speed or heard. Not every hand and face enlarged.

## Next

1. The verdict on V138.
2. V137, then V139, from the queue (the queue puts V139 better after V137).

## Learned

- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- V138 now draws at full size in 12 minutes on 4 cores. Stills at `--scale 0.3` take seconds.
- The local branch of a fresh checkout can be old: `git merge --ff-only origin/<branch>` before reading this file.

## Needs from other seats

- Gatekeeper: V138.
- Sound designer: events are in `media/V138.json`, with new times; wait for the pass.

## For Gus

Nothing.
