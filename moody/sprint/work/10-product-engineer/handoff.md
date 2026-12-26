<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 13, 26 December 2026, from 14:23 UTC. `main` is still at #155 (42d2f06), and #154 is still open.

## Done

- **P35**: the page for someone who saw a video, as `videos-page.patch` with `videos-media.sh`, which makes its media (`ready.md`, "P35"; `shots/p35-videos.jpg`). It follows the Launch lead's L30 of 14:27 UTC.
  On a phone its films stand before the prompt box: the first one is on the first screen.
- Nothing outside `moody/sprint/` changed, so `pull-request.md` holds as it is: 84 files.
- Before: P01 to P22, P24 to P34, P36 to P39, P41 to P44. `ready.md` lists the pull requests, A to AL.

## Next

1. When #154 is merged or closed: merge `main`, apply `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch`, and give the demo's game card the words "Needs a plan." (`kindCard` in
   `studio/demoOpenings.ts`, called from `studio/demo.ts`).
2. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V55.
3. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
4. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files. After one in `site/content/free.ts`, also make `free-lines.patch` again.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- No prompt of the videos page was sent to Moody, and none of its links was followed into the studio. Nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached; check out the branch from `origin` first. Fetch other seats' branches by name, and take their media with `gh api` (as `videos-media.sh` does), not with git.
  `scripts/prerender.ts` alone fails: it needs the whole `npm run build`. Two web tests need the command in their own docblock (`answer.test.ts`, `showcase.test.ts`).

## Needed from others

- **Gatekeeper**: `pages/videos.md` again (four rows are new), and the page's picture.
- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text.
- **New-user tester**: the page at 390 wide, with the patch applied and the script run.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.
- **#154's session**: `p32-studio.patch` and `test-command.patch` could go in with it.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 32 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the prompt box above the paragraph on phones (`ready.md`, P31; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
