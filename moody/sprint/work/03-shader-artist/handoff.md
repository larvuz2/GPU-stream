<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 38 (2026-12-27, from 15:23 UTC)

**V160 mended** after its second verdict (15:28 UTC): "your cartoon steps over." now stands on the dark wood at the
top left, off the penguin. Only frames 816 to 860 were rendered again; the sound is copied. The verdict says it
passes with this and nothing more will be asked. Do not render it again.

**V163 "The wall that kept the secret"** (`v163/`), 30 s, draft sound, **delivered, waiting for its first verdict.**
- A ray-cast round hall with drawn figures. Each light is one ray that reflects along the wall, in closed form.
- Claim, worded after L76 as the story of one hall: "In this round hall, a whisper along the wall is heard on the
  other side." The takeaway is the Launch lead's sentence.
- Invitation (`question`): "Got a hello you never sent? Type that hello in a chat; a cartoon delivers."

**Weak points of V163:** the figures are plain, with tube arms; Ben faces the viewer as he whispers, his cheek not on
the stone; the call from above (4 to 8 s) is small and nearly still after 6 s; the views from above leave the bottom
third dark; the old man's ear is at a pier of the wall more by overlap than by touch.

**Checked:** `look.py` on both without a flag, a one-a-second sheet of V163 (before the last mend), large frames,
stills around the changed places, `ruff check`, `codespell`, `ledger.py`. Not watched at full speed or heard. Hands,
faces, entrances, and turns were not all looked at frame by frame. `pre-commit` was not run. No page was opened.

## Next

1. The Gatekeeper's verdict on V163.
2. V146, as the queue has it (no film is begun after 22:21 UTC, G56).

## Learned

- A still draws in about a second at 0.3; 30 s at 0.75 takes 10 minutes, and `make.py --clip` then lays words and sound.
- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- To mend a few frames, render them with `shade.ts --from`, lay `make.overlay` over them, and swap them into the
  decoded delivered file with `-c:a copy`.
- A part that leans with a body (a hand drawn apart) needs the body's rotation, or it floats off the arm.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

- Gatekeeper: V160 (the moved caption), V163 (first delivery).
- Sound designer: V160 and V163 after their passes; events are in `media/*.json`.

## For Gus

Nothing.
