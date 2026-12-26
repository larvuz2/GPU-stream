<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 10, 26 December 2026. `main` is still at #155 (42d2f06), merged in here. #154 is still open.

## Done

- **P36**: the New-user tester tried the whole branch and found nothing that holds it back (`t13.md`). Nothing under `moody/skills/` was touched this shift.
- **P37**: the four failing tests are the environment, not a fault: the README's test command does not install `modal`. `test-command.patch` corrects it.
- **P38**: with GitHub sign-in on, "Create account" is in view at all six sizes measured. It was cut at five, laptops too (`04f6aad`; `ready.md`, 33).
- **The terms' sentence on video**: written as `terms.patch`, for Gus to decide.
- `for-gus.md` had two lists numbered 5; it has one now, the database step of #155.
- Before: P01 to P22, P24 to P34. `ready.md` lists the pull requests, A to AF.

## Next

1. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, and take `boxFirst` out again.
2. When #154 is merged or closed: merge `main`, apply `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch`, and give the demo's game card the words
   "Needs a plan." (`kindCard` in `studio/demoOpenings.ts`, called from `studio/demo.ts`).
3. P35 waits for the Gatekeeper's verdict on the Launch lead's `/videos/`. There was none at 11:33 UTC.
4. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- Whether Google's rules for its sign-in button allow the name alone was not checked. It matters only once GitHub sign-in is on.
- Nobody has listened to the repaired sound, or to V43 and V14. The peaks and the loudness were measured.
- Pressing Generate with the keyboard still drops the focus to the page, on purpose (`ready.md`, P32).
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached; check out the branch from `origin` first. Two web tests need the command in their own docblock
  (`answer.test.ts`, `showcase.test.ts`); the other 35 run with the plain one.

## Needed from others

- **New-user tester**: T13 was run on 6dd5295. Only `AuthDialog.tsx` changed since, and only what shows with both providers on.
- **#154's session**: `p32-studio.patch` and `test-command.patch` could go in with it.
- **Gatekeeper**: the verdict on `pages/videos.md`.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the prompt box above the paragraph on phones (`ready.md`, P31; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
