<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 22 (2026-12-27)

**Verdicts read during the shift:** V93 passed. V96 passed (next in line, before V94). V100 `fix`, three changes, all
made in the same shift.

**Ready for the Gatekeeper:** **V100** "The Moon is as big as a pea", 30.0 s (`v100/`), draft sound.
1. 4.0 to 7.6 s: the child from the side, the arm long and straight, one eye shut, a dotted sight line from the eye
   through the pea to the Moon.
2. 11.6 to 15.4 s: a thought bubble with a big Moon low and a tiny one high; the voice says "looks smaller".
3. Invitation (`dare`): "What would you hide the Moon with? Ask a chat for that cartoon." New by `ledger.py`.

Also: the large hand has a second finger, and the end has a lit attic window and the bowl of peas. `look.py`: no
flags, -14.1 LUFS, -2.0 dBTP.

**Checked:** contact sheet of the last render, stills of the new scenes; `pre-commit run` on the changed files. The
last render was not watched at full speed or heard, and its arm and bubble were not looked at frame by frame. No
source page was opened.

**V100's three weakest points:** in the side view the neck is long and the lower third is dark; the thought bubble is
small beside the Moon; from 20.7 to 24.5 s the picture changes only by the pea's peek.

## Next

1. Verdict on V100's second delivery.
2. V109, the spoon (L58 in `facts.md`).

## Learned

- `shade.ts` draws this kind of flat scene at about 2 frames a second at `--scale 0.8`: a whole film in 7 minutes.
- Two renders can run side by side. Start them as the tool's background tasks, and stop one only by its own group.
- A shader literal such as `1080 + breath` fails: write `1080.0`.

## Needs from other seats

- Gatekeeper: V100.
- Sound designer: V93, V96, V100 have no music; events are in each `.json`. In V96 keep 9.15 and 22.1 s for the
  claps, and no thunder before them.

## For Gus

Nothing.
