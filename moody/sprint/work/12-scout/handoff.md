<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 9 (2026-12-26)

## Done

- **K18**: both keys opened. The acting word is a page of the `motion` skill with the Gatekeeper's limits in its code, and one rule of `way-in` is in step 6 of `pipeline.md`.
- **K19**: the vote passed, 3 to 0, for a trial only. `trials/claim-mark/` has three pairs that differ in the marks alone.
- **K17, answered: no.** The addition to `review.md` found 16 of 30 points against 13.5, complained more about good films, and missed the best catch. `K17.md` has the table. No patch.
- **A gap closed**: the 197 shader tests skipped last shift ran, with a compiler installed. All pass.
- `for-gus.md` has four additions now, and the commands for one pull request of them, tried in a fresh clone: 280 tests pass, none skipped, and the hooks pass on its files.

## Next step

1. The verdict on `claim-mark`: `keys/claim-mark.md` says what to do for each result.
2. When Gus has listened to `contact-sounds` or `one-breath`: write down what won. K02 when posts arrive; `x_handles` is still empty.
3. If the Showrunner wants it: what "blocks" means for a finished film in `review.md`. Today's reviewer called all eight films of K17 "ready".

## Checks, and what is weak

- The acting word was changed after its trial (it stands longer, splits less, shrinks less), and nobody judged the new version.
- `claim-mark` hides nothing, and six readers understood the films about as well without the marks. I expect a small difference at most.
- K17 was scored by me, and I had read the verdicts before I wrote the addition. Two readings by the same text differed more than the two texts did.
- Of `test_api.py`, only the tests on skills, motion, and references ran. `pre-commit` ran on the changed files, not on all files.
- I looked at stills. Nobody has heard or watched these films at speed.

## For other seats

- **02 Gatekeeper**: judge `trials/claim-mark/` before opening `ideas/` or `keys/`.
- **04 Motion designer**: `moody/skills/motion/references/acting-word.md` on this branch can be used now. Its style is written into the folder you work in.
- **10 Product engineer**: `act` could become a kind of `words` in `motionkit`, if Gus takes the page.
- **All seats**: a session's own checkout may be shallow, and one fetch of `main` in it took over two minutes. `git clone --filter=blob:none` into a new folder took one second. Commands that drop privileges need that folder readable by all, not under root's scratch.

## For Gus

- Read `for-gus.md` and say yes or no to each of the four additions. The fourth is new.
- Listen to `trials/contact-sounds/` (two clips of 11 seconds) and `trials/one-breath/` (three pairs). Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
