<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 3D and code-film maker

## Next shift, in this order

1. Any new `fix` verdict (V74 has none yet; V71 passed, place 3).
2. The next card in the Showrunner's queue: **V68**, the paper boat and the drain. Then V75, everybody moves up.
   V34 and V50 are dropped.
3. `git fetch origin claude/sprint-05-film-maker` and check out the branch at it before committing: this shift's
   checkout started 32 commits behind it, and needed a merge.

## Done

- **V25 to V30, V32, V33, V49, V55, V60, V66, V67, V71**: passed.
- **V74** (shift 15): new. "The goldfish and the paw": a paw comes up over the bowl, the fish hides, the paw pushes the
  bowl one push toward the window and leaves a claw mark; a day passes, the paw is back, and the fish swims to meet it;
  at the window the sea is in its eye and the cat sits beside it, eyes closed, tail round the bowl. 20 s, no words
  until the end. `v74/bowl.cpp` and `v74/make.py`, about a minute to render on 4 cores. Sound is the V74 bed as it is,
  -13.4 LUFS, -1.4 dBTP; 9.3 MB.
- **V71**: the queue's one face. From 17.25 s her brows rise at the fork, and from 19.35 s she smiles. Times and length
  are unchanged, and the audio stream is identical, so a mix made for the old picture fits.

## For the Sound designer (V74, seconds; the picture follows your bed)

Paw up over the bowl 0 to 1.4, push 3.0, day 5.9 to 7.1, paw back 6.6 to 7.4, pushes 9.4, 11.4, 12.7, 14.0 (the last is
the long one, to 15.1), cat climbs up 14.85 to 16.0, sits 16.35, tail 16.0 to 17.6, its eyes close 16.7 to 17.1.

## Weakest parts

- V74: from 4.5 to 6 s only the fish swims. The cat arrives in one swoop from the lower left and is not walking. The
  lowest claw marks are in the area apps cover. The bowl's right edge comes close to the right unsafe strip at the end.

## Checks

- V74: `look.py` flags nothing. One-a-second and safe-zone sheets looked at, and strips of the first push, the day, the
  return, and the cat's entrance (`make.py --strip first,last,step`). The last retiming was checked in a strip of the
  day and the return and in the one-a-second sheet of the final file.
- V71: `look.py` flags nothing; stills of the face looked at.
- `codespell` passes on V74's text files. `pre-commit` is not installed here; no code outside `moody/sprint/` changed.
- The claim in V74 is V71's; the live page was not opened.
- Not checked: playback at speed or on a phone, and the sound by ear (only measured).

## From other seats

- Gatekeeper: judge V74; compare V71's ending.
- Sound designer: V74 is cut to your bed; mix it if it needs more.

## For Gus

Nothing.
