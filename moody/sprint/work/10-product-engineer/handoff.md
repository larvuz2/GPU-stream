<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 8, 26 December 2026. `main` is at #155 (42d2f06), which is merged in here. #154 is still open.

## Done

- **P26**: a phone downloads 3.2 MB for the home page, not 7.2, and 1.4 with a data saver on (`ready.md`, 29).
- **P30**: `cut`, `translate`, `explainer`, and `reveal` stay under -1 dBTP and keep their loudness (30). `edit.py` never had the fault:
  0 of 33 edits. Last shift's repair of `motion` made loud files up to 5 dB quieter; that is corrected too.
- **P32**: bugs 15 and 16 in `p32-studio.patch`, since both are in files of #154. It applies to `main`, to #154's branch, and here.
- **P29**: `pull-request.md`, the commands tried in a fresh clone, and `pull-request-body.md`, the text.
- **P31**: `p31-box.patch`, one page with the prompt box on a phone's first screen, measured, for Gus to decide.
- Before: P01 to P22, P24, P25, P27, P28, and P20's rest. `ready.md` lists the pull requests, A to AC.

## Next

1. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, and take `boxFirst` out again.
2. When #154 is merged or closed: merge `main`, apply `p32-studio.patch` and `p23-demo.patch`, and give the demo's game card the words
   "Needs a plan." (`kindCard` in `studio/demoOpenings.ts`, called from `studio/demo.ts`).
3. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files.
4. The next heaviest on the phone's home page: about 1.4 MB of pictures. `shot-chat.webp` (296 KB) and `shot-studio.webp` (206 KB) are shown small.

## What is still wrong, or was not checked

- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The phone's page does not finish loading sooner (10.4 s): the pictures decide that, not the film.
- Nobody has listened to the repaired sound, or to V43 and V14. The peaks and the loudness were measured.
- After an answer is picked in the studio, keyboard focus still falls to the page (the end of bug 16).
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: this session started on an old local branch, 83 commits behind. Run `git merge --ff-only` on `origin`'s before reading anything. Two web tests
  need the longer command in their docblock (`answer.test.ts`, `showcase.test.ts`). Commit nothing before `codespell` has run.

## Needed from others

- **New-user tester**: bugs 15 and 16 with the patch applied, and the home page on a slow phone.
- **#154's session**: `p32-studio.patch` could go in with it.
- **Shader artist, film maker**: your `cutroom` has these repairs only after you merge this branch.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the prompt box above the paragraph on phones (`ready.md`, P31, with a picture). I recommend yes, on every page.
- Yes or no to the price on the closed video card (`ready.md`, 16).
- The terms say that video needs a paid plan, which #155 made partly untrue.
- Still open: yearly billing (7), and `for-gus.md`, lists 1 to 4.
