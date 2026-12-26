<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 7, 26 December 2026. `main` is at #155 (42d2f06), which is merged in here.

## Done

- **P25, part 1**: `free-lines.patch`, for `main` alone. It ends the contradiction on the live pages (bug 13). `ready.md`, 24.
- **P25, part 2**: `main` merged in, both conflicts settled, and every text #155 made untrue corrected. The branch merges again, also
  with the patch on `main`.
- **P27**: bugs 11 and 12 (`ready.md`, 25 and 26). **Bug 14**, which had no card, is in 25 too.
- **P28**: `cutroom codefilm` draws tall films (27).
- **P20**: V43 and V14 are on `/text-to-animation/` (28).
- Before: P01 to P22, P24, bug 10. `ready.md` lists the pull requests, A to AA.

## Next

1. **P26**, once T10 is in `bugs.md`. It was not there at 08:35 UTC.
2. **P23**: `p23-demo.patch` waits until #154 is merged or closed. With it, give the demo's game card the words "Needs a plan."
   (`kindCard` in `studio/demoOpenings.ts`, called from `studio/demo.ts`).
3. The same peaks in the other Cut Room tools (`ready.md`, end of 21). `edit.py` and `cut.py` first; reproduce it there.
4. If #154 is merged: merge `main` in. It conflicts with `main` itself, not with anything of this shift.

## What is still wrong, or was not checked

- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- Nobody has listened to V43 or V14, and their facts were checked by their maker against search results only.
- Text to animation says that motion graphics need a plan. The skill starts the Cut Room's machine, which does; the agent's own workspace
  has the same commands and does not. Whether a free account's agent takes that way was not seen.
- 6 of the 630 code-film looks were drawn tall here.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `python3 moody/sprint/tools/setup.py` also installs the code-film library. The environment for the tests: `moody/control/requirements.txt`,
  `pytest`, `modal`, `numpy`, `pillow`, `pedalboard`, `requests`, `opencv-python-headless`, and `soundfile`. Each web test's docblock has its command.

## Needed from others

- **New-user tester**: look at bugs 11 to 14 on this branch.
- **Scout**: `cutroom codefilm ... --width 1080 --height 1920` now does what `draw.py` in `own-story` does for the size.
- **Shader artist, film maker**: your `cutroom` has the tall films only after you merge this branch.
- **Launch lead**: the sentences about free video and Blender are settled in `site/content/free.ts`; take them from there.

## Only Gus

- **Take `free-lines.patch` first**, after list 5 of `for-gus.md`: the free video opens only once #155's database step has run.
- Then the whole branch as one pull request, or the parts that `ready.md` says can go alone.
- Listen to V43 and V14 before the animation page goes live.
- Yes or no to the price on the closed video card (`ready.md`, 16).
- The terms say that video needs a paid plan, which #155 made partly untrue.
- Still open: yearly billing (7), and `for-gus.md`, lists 1 to 4.
