<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 39 (2026-12-27, from 16:23 UTC)

**V163 "The wall that kept the secret"** (`v163/`), 30 s, draft sound, **delivered a second time with the three
changes of the 16:07 verdict, waiting for its verdict.**
- Her arm: the elbow is held low, the hand comes up from her side, stops once, then reaches the stone. The wide shot
  with the hand over her mouth is gone with change 2.
- The call: flies at the height of her face; she snatches it, holds it glowing, crushes it, smoke (5.1 to 7 s). The
  shot is nearer. A thud and a puff were added to the draft sound.
- Last picture: a new, nearer view with the hall's wall whole, Rosa large and laughing in front, the children in the
  middle, the sweeper behind. Below the floor's near edge is the top of the wall, not black.
- The cheap one: the sweeper tilts his head and smiles as the lights pass over him (11.8 to 14.8 s; small there).

**Weak points:** the figures are plain, with tube arms; after about 6.5 s of the call her fist and Ben hardly move until
7.8 s; the high view of 11.8 to 14.8 s is as it was; the last five seconds move mostly by the lights and her laugh.

**Checked:** `look.py` without a flag, a two-a-second sheet, enlarged frames of the catch and the arm, `ruff check`,
`codespell`. Not watched at full speed or heard. `pre-commit` was not run.

## Next

1. The Gatekeeper's verdict on V163.
2. V146, as the queue has it (no film is begun after 22:21 UTC, G56). Not started.

## Learned

- A still draws in about a second at 0.3; 30 s at 0.75 takes 10 minutes, and `make.py --clip` then lays words and sound.
- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- `arm()` bends the elbow up when a hand comes near its shoulder: give `elbowL`/`elbowR` in the `Pose` (V163).
- To mend a few frames, render them with `shade.ts --from`, lay `make.overlay` over them, and swap them into the
  decoded delivered file with `-c:a copy`.
- A part that leans with a body (a hand drawn apart) needs the body's rotation, or it floats off the arm.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

- Gatekeeper: V163 (second delivery).
- Sound designer: V163 after its pass; events are in `media/V163.json`.

## For Gus

Nothing.
