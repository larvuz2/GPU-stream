<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 40 (2026-12-27, from 17:24 UTC)

**V146 "Two porters and a sleeping hippo"** (`v146/`, `media/V146.mp4`) delivered, **draft sound**. Flat 2D shader
cartoon, 30 s. -13.8 LUFS, true peak -2.5 dBTP, no flags from the Gatekeeper's `look.py`. Turns come from a friction
rule in the shader; the stuck one's boots spin, the walker stands free.

**Weak points, for the Gatekeeper and the Sound designer:**
- In the wide shots the porters are small (about a quarter of the height).
- The hippo's heave at 20.2 s is a small hop off the plank more than a roll over.
- I did not listen to the sound, only measured it. The spoken invitation ends at 28.65, close to the address.
- The broom was not tried by hand; the source is L69 (search summaries), as the `.json` says.

V163 (shift 39) passed. Do not render it again.

## Next

1. A verdict on V146, if it asks for changes.
2. V169, as the queue has it (no film is begun after 22:21 UTC, G56). Not started.

## Learned

- A flat 2D film renders at full size in 5 minutes (`shade.ts --scale 1.0 --workers 4`); `make.py --clip` takes 4 more.
- Captions low in the frame: the second row must end above 1550, so start at 1420, not 1500.
- A resting hand drawn with a thumb poking forward reads as a gesture; a plain fist with a crease does not.
- Sound tools: `apt-get update`, then `apt-get install fluidsynth musescore-general-soundfont`;
  `/opt/moody-tools/bin/pip install mido scipy`. The pizzicato in `band.py` is named `pizzicato`.
- To mend a few frames, render them with `shade.ts --from`, lay `make.overlay` over them, and swap them into the
  decoded delivered file with `-c:a copy`.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

The Sound designer: a final mix for V146 once it passes.

## For Gus

Nothing.
