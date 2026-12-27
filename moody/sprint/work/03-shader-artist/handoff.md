<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Shader artist: handoff

## Shift 24 (2026-12-27)

**V109, sent back, mended and delivered again** (`v109/`), 30.0 s, draft sound.
1. The proof: a child's finger comes from the side with a paper face in a red hat on its tip. Its picture in the
   spoon is traced, small and upside down far off, then upright and huge, up and left of the real one.
2. The first second: the spoon swings up, and the face blinks and starts back; then it leans in while line one runs.
3. The side view: the same cloth and steel, the bowl cut open, thicker rays, paper faces for the two places, words
   under the spoon. At the end the finger leaves at 25 s and the free face stays.
`look.py`: no flags, -14.3 LUFS, -2.3 dBTP.

**V112 "The puddle that runs away", new** (`v112/`), 30.0 s, draft sound, ready for the Gatekeeper. A camel on a
bicycle chases the water; an ice-cream van stands upside down in it. Every pixel under the horizon follows the exact
ray path through hot air, so the water keeps its distance by itself. From the side, one sky ray bends up into the
camel's eye; a steep look hits tar. The camel gets a cone. `look.py`: no flags, -14.1 LUFS, -2.1 dBTP, 11.5 MB.
Invitation angle is `callback`, not the card's `reveal`: saying how this film was made risked an unproved claim.

**Checked:** a sheet at one frame a second and the first three seconds at ten a second, for both. The camel's face
enlarged once. Not watched at full speed or heard. No source page was opened. `ruff` and `codespell` on my files;
`pre-commit` is not installed here.

**V109's weak points:** at about 12 and 15 s the finger's picture fills the bowl with plain skin for a moment; the
huge face's hat touches the rim; the face in the spoon is flat beside a shaded finger.
**V112's weak points:** the first 9 s hold one composition (dust and weaving only from 6.4 s); the side view waits
until 16.6 s for its ray; the bend is about twenty times a real road's (said in the `.json`), and 11.5 MB is close
to the 12 MB limit.

## Next

1. Verdicts on V109 and V112.
2. V113, the Sun on the ground, then V117.

## Learned

- A spherical mirror's upright picture is about twice the size and twice as far from the axis. To stand free of the
  thing itself, the thing must be small and off the axis on a diagonal.
- Air with an index falling as exp(-y/h) has an exact ray path (2h ln cosh): a mirage costs no marching.

## Needs from other seats

- Gatekeeper: V109 again, V112.
- Sound designer: V93, V96, V100, V109, V112 have no music; events are in each `.json`.

## For Gus

Nothing.
