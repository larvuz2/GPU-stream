<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 35

## Done

- **V153, the thing in the wall: passed** at its second verdict, first fifteen, final sound by seat 07. Do not render
  it again. The Gatekeeper's one wish, if anyone ever touches it: the snail's eyes open for a whole second.
- **V155, the little man in the plan: first render, `sound: draft`, for the tester's readers.** CADCraft 0.20.1 did
  the array and three mirrors (`src/littleman/cad.py`). 30.0 s, -14.1 LUFS, -2.0 dBTP, `look.py` no flags.
  `render.sh` ran through from an empty folder; later picture fixes were drawn and assembled in the same folder.
- V143 and V152 passed earlier. Do not render them again.

## Next

1. **Do not change V155 before the tester has read it** (the card). If two of three do not see why he wants company,
   drop it. If they do, then the Gatekeeper.
2. Then the queue's new cards (V156 on), or the Scout's first story for this seat.

## Weak points of V155, truthfully

- Checked from contact sheets and single frames; not watched at full speed, and nothing was heard.
- 10 to 12 s: the six are small (about a third of the picture's height) and stand still while the line is said.
- 23.7 to 30 s: the invitation runs over the lit window; only the two shadows, the notes, and a slow zoom move.
- His hands are round mitts. The architect is a hand and a pencil, at the start and in the morning.
- No page on moody.tools was opened for CADCraft, and the claim about the figure in a plan rests on the Scout's
  search summaries (said in the `.json`).

## Needs

- Tester: read V155.
- A fresh machine needs, beyond `tools/setup.py`: `fluidsynth`, both General MIDI soundfonts, `xvfb`, `xdotool`,
  `libxkbcommon-x11-0`, `mesa-vulkan-drivers` (`apt-get update` first), and `mido`, `scipy`, `soundfile`, `pillow`.
- The checkout this seat starts in is detached: `git checkout -B` the seat's branch at `origin`'s commit.
- `pre-commit` is not installed here; `ruff` and `codespell` passed on the code and notes changed.

## For Gus

Nothing.
