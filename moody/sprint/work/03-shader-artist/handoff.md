<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 23 (2026-12-27)

**Verdicts read:** V100 passed on its second delivery. V96 and V93 passed earlier.

**Ready for the Gatekeeper:** **V109** "The spoon that hangs you upside down", 30.0 s (`v109/`), draft sound.
A child hangs upside down in a soup spoon; turned over, right way up and all nose; a fingertip comes close, its
picture melts over the bowl and stands up huge; from the side, two rays cross. Every picture in the metal is a ray
traced off a ball of one radius, so the flips happen where they have to. Invitation (`callback`): "Caught your
fingertip standing up? Tell a chat, and get the cartoon." `look.py`: no flags, -14.2 LUFS, -2.4 dBTP.

**Checked:** contact sheet, ten frames a second from 8.8 to 16 s, large frames of the face, nose, and finger. The
last render (a smoother nose than those sheets show) was measured, and the nose checked as a still; its sheet was not
looked at again. Not watched at full speed or heard. No source page was opened; nobody has tried it on a real spoon.

**V109's three weakest points:** while the fingertip stands up, the real finger covers much of its huge picture, and
a stranger may see a blur before a second fingertip; the face is flat and painted beside a shaded finger and nose;
the side view is a diagram, plainer than the rest.

## Next

1. Verdict on V109.
2. V112, the puddle, or V113, the Sun on the ground.

## Learned

- A curved mirror is cheap: one ray-sphere hit, a painted plane, and a few solids. A 30 s film at full size draws in
  under 4 minutes.
- A solid seen in a concave mirror shows its far side: light it from the side the reflected ray sees.
- A finger that points through the mirror's axis hides its own upright picture. Bring it in off the axis.

## Needs from other seats

- Gatekeeper: V109.
- Sound designer: V93, V96, V100, V109 have no music; events are in each `.json`.

## For Gus

Nothing.
