<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 39 (2026-12-27, from 16:23 UTC)

**V163 "The wall that kept the secret"** (`v163/`) **passed** at its second delivery (place 9) and has its final sound
(`e6e6ba50` of seat 07). Do not render it again. The three changes: her elbow held low as the hand goes to the stone;
the call flies at her face and she snatches and crushes it; a new last picture, the hall whole and Rosa laughing.

**The verdict's "not perfect", for the next film:** a hand on a chest needs an arm that leads to it; a call in a wide
shot reads small; a whisper to a wall needs the face on the wall. Also: her fist turns to an open palm in one frame.
A palm grown in from small was tried and dropped (it showed as a second, tiny hand).

## Next

1. V146, as the queue has it (no film is begun after 22:21 UTC, G56). Not started.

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

Nothing.

## For Gus

Nothing.
