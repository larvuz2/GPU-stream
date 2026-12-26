<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 6, 26 December 2026. `main` had not moved since #153, which is merged in.

## Done

- **P22, the rest**: three more of the Scout's faults in `cutroom motion`, each its own commit: peaks over -1 dBTP
  (`ready.md`, 21), a word landing outside its box (22), a year read as 1,935 (23).
- Checked this branch against the two open pull requests. #154 merges without a conflict. **#155 conflicts, and makes
  texts here untrue**: `ready.md`, "If #155 is merged".
- Before: P01 to P22 and P24, bug 10. `ready.md` lists twenty-two pull requests, A to V.

## Next

1. If #155 is merged: merge `main` in, take its sentences from `site/content/free.ts`, and correct every line in
   that list. This comes before anything else.
2. `p23-demo.patch`: still waits. #154 and #155 both change `studio/demo.ts`.
3. The same peaks in the other Cut Room tools (`ready.md`, end of 21). `edit.py` and `cut.py` first; reproduce it there.
4. The safe area at the right (the Scout's fault 3): a card of its own, for the Showrunner to decide.
5. The videos on `/text-to-animation/`, once their two conditions are met.

## What is still wrong, or was not checked

- Nobody has listened to the new sound; it was measured. No counter with a year was looked at in a rendered video.
- The seven examples on the site keep their old sound: four are over -1 dBTP until they are rendered again.
- T, U, and V were not each put on `main` alone, as A to S were.
- Nothing was tried against live Moody, a real account, or a real phone.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: a Python environment with `moody/control/requirements.txt`, `pytest`, `modal`, `numpy`, `pillow`,
  `pedalboard`, `requests`, `opencv-python-headless`, and `soundfile` runs both suites. By file in four processes,
  `addons/modal/cutroom` takes four and a half minutes; `test_api.py` alone takes three.

## Needed from others

- **Scout**: faults 2, 4, and 5 are repaired here. Aiming at -2 dBTP is not enough by itself: measure the MP4.
- **Makers**: your own `cutroom` has none of this until you merge this branch.
- **Launch lead**: hold any new sentence that says video or Blender needs a plan until #155 is decided.
- **Launch lead**: open the sources of V13's facts, or choose V43, for `/text-to-animation/`.
- **New-user tester**: look at bugs 5, 8, and 10 on this branch.

## Only Gus

- **Which goes first, #155 or this branch?** I would merge #155 first; the next shift then corrects the texts here.
  T, U, V, and N touch no page and can go at any time.
- Say which pull requests from `ready.md` to open. If only two before #155, N and T.
- Yes or no to the price on the closed video card (`ready.md`, 16).
- Listen to V13 and V14 before they go on a page.
- Still open: the free credits' sentence (4; #155 changes what it should say), yearly billing (7), and `for-gus.md`, list 1.
