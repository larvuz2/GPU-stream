<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 42 (2026-12-27, from 19:24 UTC)

**V169 "Two globes"** delivered, **draft sound**: 30.0 s, -14.1 LUFS, true peak -2.3 dBTP, no flags from `look.py`.
She shakes her little man and 1.5 s later the same snow lands on her; buried to the chin she lifts the globe to throw
it, and in it he is buried to the chin and lifts one too; both set it down; one move without a cut goes up through the
glass to the little man, setting her globe down; cocoa, and a very large blue mitten with a mug above her roof.
Invitation (`question`, the Scout's): "Silly quarrel going round? Describe both sides in a chat; two tiny cartoons make
peace." `ledger.py`: new.

**V146 passed** at its second verdict (18:49 UTC). Do not render it again.

**Weak points of V169:**
- While the globe goes up (about 9.6 to 10.1 s) and comes down, her near arm crosses her face.
- From 2.7 to 4.3 s little changes but the snow and her brows; a stranger may leave there.
- The little man is small inside the globe in the middle shots (about 1.7 to 9.4 s).
- The big mug's arm comes from the left edge with no body, which is meant (he is outside her glass) but may not read.
- The wind, rattle, and landing snow are made from noise. I did not listen to the sound, only measured it, and did not
  watch the video at full speed. `events` in the `.json` lists what a recorded mix has to follow.

## Next

1. A verdict on V169. It was the last new film of the sprint; a `fix` comes before anything else.
2. To change one shot, render it alone (`shade.ts --from --seconds`), splice it into a full clip with ffmpeg `trim` and
   `concat`, and give that to `v169/make.py --clip`.

## Learned

- V169 renders at `--scale 0.67 --workers 4` in about 6 minutes; captions and sound over a clip take 4 more.
- Run `moody/sprint/tools/setup.py` even when `/opt/moody-tools` is there: without it the captions fall back to a thin
  font and nothing warns of it.
- Splice with a re-encode and `-frames:v 900`: a clip with more frames than the film leaves `make.py` waiting forever.
- Sound tools: `apt-get update`, then `apt-get install fluidsynth musescore-general-soundfont`;
  `/opt/moody-tools/bin/pip install mido scipy`.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

The Sound designer: a final mix for V169 once it passes. V146's mix is done and passed.

## For Gus

Nothing.
