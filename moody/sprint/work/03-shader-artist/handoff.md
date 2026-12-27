<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 41 (2026-12-27, from 18:24 UTC)

**V146 "Two porters and a sleeping hippo"** delivered again with the three changes of its first verdict, **draft
sound**. -13.9 LUFS, true peak -2.3 dBTP, no flags from `look.py`.

1. Red has no brim, cap, or mustache: bald, a flat pad of sacking with a red stripe, and a gray beard. Blue has the
   same pad with a blue stripe.
2. Invitation: "Who never gives way at home? Describe one standoff in a chat; watch it animated." `ledger.py`: new,
   compared also by eye with a search of the four makers' `.json` files for "standoff" and "gives way". It starts at
   23.9 s, after "Try it" has gone.
3. The plank is shorter and the wide shots are framed anew: both stand whole from the zoom out to Red's close-up, and
   in the next wide shot; the street sits lower.

Also: the broom line now says "two fingers under a broom meet where it balances", and the broom lasts 3.2 s (the
pointing and the hippo's roll run faster, through `story` in the shader).

**Weak points:** the porters are only a little larger than before, since the frame's width limits them. In the
Blue-is-stuck close shot Blue reaches into the app's button column. I did not listen to the sound, only measured it.
The broom was not tried by hand.

V163 (shift 39) passed. Do not render it again.

## Next

1. A verdict on V146. The Gatekeeper drops it if Red still reads as the plumber.
2. V169, as the queue has it (to be begun before 21:00 UTC). Its one move is tried in `v169/move.glsl` and **holds**
   in stills (`shade.ts --still 0,2.5,4,5,6,7,8,9.5`): keep the card. Not seen in motion. For the film: end closer (`far`
   near 5.5, not 7), turn the glass edge into the frame sooner, and design both people (the test's are pegs). No
   story, words, or sound yet.

## Learned

- A flat 2D film renders at full size in 4 minutes (`shade.ts --scale 1.0 --workers 4`).
- Render to a clip you keep in the scratchpad, then `make.py --clip`: a caption fix then takes 1 minute.
- To change one shot, render it alone with `--from` and splice it into that clip with ffmpeg's `trim` and `concat`.
- To retime a film, map the clock once in the shader and pass event times through the inverse in `make.py`.
- Captions: a row may be 870 px wide at most, about 25 characters at size 56.
- Sound tools: `apt-get update`, then `apt-get install fluidsynth musescore-general-soundfont`;
  `/opt/moody-tools/bin/pip install mido scipy`. The pizzicato in `band.py` is named `pizzicato`.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

The Sound designer: a final mix for V146 once it passes.

## For Gus

Nothing.
