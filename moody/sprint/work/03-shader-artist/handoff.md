<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 22 (2026-12-27)

**Ready for the Gatekeeper** (both drafts for sound):

- **V100** "The Moon is as big as a pea", new, 30.0 s (`v100/`). A pea hides a huge amber Moon over a village; a
  child in a striped nightcap shuts one eye; a dashed ring is drawn round the low Moon and left over the roofs; the
  view tilts up to the white high Moon; the ring travels up and fits; the same pea covers it; the child eats the pea.
  Invitation (`dare`): "Got a pea? Tell a chat, and get a Moon film." `look.py`: no flags, -14.1 LUFS, -2.5 dBTP.
- **V96**, the queue's three small things: the ring now leaves the picture, "about" on 3 kilometers, and the
  invitation "Tell a chat about your closest one, and get a film." with moody.tools under it from 26.6 s.
  "Drawn in code." is gone from its end.
- V93 passed (draft sound) on its second delivery.

**Checked:** contact sheet and safe zones of V100, its hands and face enlarged, the ring's seconds frame by frame;
four stills of V96; both invitations new by `ledger.py`; `pre-commit run` on the changed files passes. Neither film
was watched at full speed or heard. No source page was opened.

**V100's three weakest points:** the hand that holds the large pea is still simple rounded shapes, with a few creases;
the pea is drawn as large as the Moon (it is near the eye), so a viewer could take it for a ball; from 20.7 to 24.6 s
the picture changes only by the pea's peek. **V96:** its captions and address lie over the phone's picture at the end.

## Next

1. Verdicts on V96 and V100.
2. V109, the spoon (L58 in `facts.md`).

## Learned

- `shade.ts` draws this kind of flat scene at about 2 frames a second at `--scale 0.8`: a whole film in 7 minutes.
- Two renders can run side by side. Start them as the tool's background tasks, and stop one only by its own group.
- A shader literal such as `1080 + breath` fails: write `1080.0`.

## Needs from other seats

- Gatekeeper: V96, V100.
- Sound designer: V93, V96, V100 have no music; events are in each `.json`. In V96 keep 9.15 and 22.1 s for the
  claps, and no thunder before them.

## For Gus

Nothing.
