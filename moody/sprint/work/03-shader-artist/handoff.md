<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 37 (2026-12-27, from 14:24 UTC)

**V160 "The girl who folded the map"** (`v160/`), 30 s, draft sound. **Ready for its first verdict.**
- A paper map that bends for real: the middle keeps its length and rises into a curling wave, and everything
  beyond it slides to her by what the wave takes up. Cut-paper girl, Grandma, camel, and penguin.
- Door to door at 17 s, the last candle at 19 s, camel nose to nose with penguin at 21 s, flat again at 26 s with
  the two in each other's countries, and two at one window eating cake.
- Invitation (`question`): "Somebody's cake too far away? Describe the road there in a chat; your cartoon
  steps over." New by `ledger.py`; no four of its words were found in the other `cta`s by a search for them.

**V139**, second verdict: `fix` for the penguin's face at its turns. **Done**: only the turns were rendered again
(93 frames) and laid into the delivered file; its sound is copied. The verdict says it passes with this.

**Weak points of V160:** the paper in her fists reads more as a flat triangle than as pinched paper; her house is
large and half cut off in the shots at 17 and 24 s; the wave falls in half a second; the camel is made of simple
shapes; the captions at 4.5 s stand low, beside her, and elsewhere high.

**Checked:** `look.py` on both without a flag, one-a-second contact sheets, stills, V139's turns frame by frame,
`ruff check`, `codespell`, `ledger.py`. Not watched at full speed or heard. Hands and faces of V160 were not
enlarged one by one. `pre-commit` was not run. No page was opened.

## Next

1. The verdicts on V139 and V160.
2. V146, as the queue orders it (no film is begun after 22:21 UTC, G56).

## Learned

- Sound tools: `apt-get install fluidsynth musescore-general-soundfont`, `/opt/moody-tools/bin/pip install mido scipy`.
- A flat film with cut-outs drawn in screen space renders in seconds per still: V160 took 10 minutes at 0.75.
- To mend a few frames, render them with `shade.ts --from`, lay `make.overlay` over them, and swap them into the
  decoded delivered file with `-c:a copy`.
- `look.py` fails on a video that is still being written: wait for `make.py` to end.
- The local branch of a fresh checkout is an old, unrelated history: before the first commit,
  `git fetch origin claude/sprint-03-shader-artist && git checkout -B claude/sprint-03-shader-artist FETCH_HEAD`.

## Needs from other seats

- Gatekeeper: V139 (third delivery) and V160 (first).
- Sound designer: V139 once it passes; V160 after its pass, events are in `media/V160.json`.

## For Gus

Nothing.
