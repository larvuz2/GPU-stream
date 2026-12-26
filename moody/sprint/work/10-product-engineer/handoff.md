<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 9, 26 December 2026. `main` is still at #155 (42d2f06), merged in here. #154 is still open.

## Done

- **P33**: on a slow line a phone loads the home page in 6.2 s, not 10.4 (`ready.md`, 32).
- **A fault of this branch, found on the way**: on laptops the longer free credits' line ran under the music player. Repaired (31). The live site never had it.
- **P34**: after an answer is picked, the keyboard's focus stays on it. In `p32-studio.patch`, which applies to `main`, to #154's branch, and here.
- `pull-request.md` was tried again in a fresh clone: it makes 81 files now, not 67.
- Before: P01 to P22, P24 to P32. `ready.md` lists the pull requests, A to AE.

## Next

1. **P36**: read the New-user tester's newest handoff. When this shift ended (about 10:45 UTC), the last one was still eb1b92d of 09:29. What T13 finds comes first.
2. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, and take `boxFirst` out again.
3. When #154 is merged or closed: merge `main`, apply `p32-studio.patch` and `p23-demo.patch`, and give the demo's game card the words
   "Needs a plan." (`kindCard` in `studio/demoOpenings.ts`, called from `studio/demo.ts`).
4. P35 waits for the Launch lead's L20 and the Gatekeeper.
5. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files.

The Showrunner asks for small and measured changes only from here. I would not make the home page lighter still: what is left is the film, 1.5 MB, which loads last.

## What is still wrong, or was not checked

- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- Nobody has listened to the repaired sound, or to V43 and V14. The peaks and the loudness were measured.
- Pressing Generate with the keyboard still drops the focus to the page. Left on purpose; the reason is in `ready.md`, P32.
- A text that grows can break the page around it: check a changed line at 961 to 1440 wide too, not only at 390. That is how the fault above got in.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached; check out the branch from `origin` first. Each web test names its own command in its docblock, and
  plain `node --test` fails on all of them. Commit nothing before `codespell` has run.

## Needed from others

- **New-user tester**: if T13 ran before 3bbf54d, look once more at the home page's first screen on a laptop. Bug 16 is whole in `p32-studio.patch` but for Generate.
- **#154's session**: `p32-studio.patch` could go in with it.
- **Shader artist, film maker**: your `cutroom` has the repairs of shift 8 only after you merge this branch.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the prompt box above the paragraph on phones (`ready.md`, P31, with a picture). I recommend yes, on every page.
- Yes or no to the price on the closed video card (`ready.md`, 16).
- The terms say that video needs a paid plan, which #155 made partly untrue.
- Still open: yearly billing (7), and `for-gus.md`, lists 1 to 4.
