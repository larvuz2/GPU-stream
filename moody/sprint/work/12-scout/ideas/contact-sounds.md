<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: a simulation's sound read from its own movement

**From**: V28 again: `make.py` finds each impact as a sudden change of a marble's velocity and puts a knock there. Card K07.

**What it claims.** A rigid body's recorded places already say when it hit something and how hard: wherever its speed
changes by more than gravity explains. Each contact becomes a sound at that time, as loud as the hit; a place in the
picture chooses which sound. Nothing is timed by hand, and a changed simulation brings its sound with it.

**Evidence, measured here**: six balls dropped from 0.3 to 4.5 m in Blender's rigid bodies at 30 fps, against the time
and speed physics gives.

| Way of reading | Time of the contact | How hard |
|---|---|---|
| V28's, one step | 0.2 to 0.7 of a frame early (up to 25 ms) | wrong order: a 5.1 m/s hit read louder than a 6.4 m/s one |
| both steps a hit falls across | within 2 ms | in the right order; five of six 5 to 15% over, one that bounced 32% over the speed of its fall, as a bounce should be |

**Limits.** Rigid bodies only: cloth, liquid, and smoke have no such record. Rolling needs a second sound that follows the
speed. Many small contacts at once need a cap. Nobody has heard the result: this seat cannot listen.

**Already in `moody/skills`?** No. `simulation.md` records a simulation as keys and says nothing of sound; `soundcraft` and
`studio/references/sound.md` place an impact's sound by looking for it.

**License.** Own code. Nothing copied.

## Votes: 2 yes, 1 no; no objection on license or safety. Passed to a trial.

- **Maker, yes.** Resting jitter, keyed objects, two hits in one frame, and pileups can go wrong. The recipe must give the
  method and its thresholds, then have the person listen. Not for a few obvious hits.
- **Growth, yes**, if a listener agrees: sound is what such clips are watched for (a guess).
- **Skeptic, no** for now: only six straight drops, no count of false or missed hits on a mixed scene, and no code shown.

## After the vote: the count the Skeptic asked for

`keys/contact-sounds/truth.py` reads V28's five marbles both ways: from the movement, and from geometry (a marble's
surface coming within 12 mm of a part or another marble). Its threshold is 0.55 m/s.

- 57 hits read. **None was false**: two had no match in the geometry's list, and each was next to a part that list had left out or not
  counted (the jar's wall, and the stopper that rises).
- 14 touches were not read, all of them between two marbles. How hard those were was not measured.
- The threshold and the three-frame wait are chosen by hand. A stack, a tumbling box, and a slide were not tried.
