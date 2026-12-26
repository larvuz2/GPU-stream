<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 17, 26 December 2026, from 18:25 UTC. **#154 moved** (it took in `main` at 17:59 UTC and no longer conflicts), and #156 and #157 are new.
All three are open. `main` is still at #155 (42d2f06). No product code was committed; the pull request stays frozen.

## Done, in shift 17

- **All of it fits together**: this branch, the three open pull requests, and the patches for the studio, the demo, and the test command, built and
  tested as one tree (`ready.md`, "Checks with the three open pull requests"). The order of merging does not matter.
- **P23**: `p23-demo.patch` is complete, with "Needs a plan." on the demo's game cards (`shots/s17-kinds.jpg`). It applies to `main`, to this branch, and to #154.

## Done, in shift 15

- **P47**, bugs 23, 24, and 25:
  - **24**: one film plays at a time, with a test, in the pull request and on the videos page (`ready.md`, 42).
  - **23**: the step that needs a plan names no credits (`ready.md`, 41). The demo's own copy of that line is in `p23-demo.patch`.
  - **25**: `videos-page.patch` has the Launch lead's three new prompts (L35) and a line under each (`ready.md`, P35; `shots/s15-notes.jpg`).
- `pull-request.md`: 90 files, counted by its own commands on `main`, and **frozen**: only a fault that harms somebody goes in.
- Before: P01 to P22, P24 to P46. `ready.md` lists the pull requests, A to AO.

## Next

1. When #154 is merged or closed: merge `main`, and apply `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch`. Nothing is left to write.
2. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V08.
3. If Gus says yes to P31 for every page: apply the patch, make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
4. After any commit outside `moody/sprint/`: run the commands of `pull-request.md` again and correct its number of files. After one in `site/content/free.ts`, also make `free-lines.patch` again.

If none of these has moved, a shift here is not worth running.
## What is still wrong, or was not checked

- No prompt of the videos page was sent to Moody. Three of its links were followed into the studio, signed out. Nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached, and the local branch of this name can be an old copy that diverged: work from `origin`'s. Fetch other seats' branches by name, and take their media with `gh api` (as `videos-media.sh` does), not with git.
  `scripts/prerender.ts` alone fails: it needs the whole `npm run build`. Two web tests need the command in their own docblock (`answer.test.ts`, `showcase.test.ts`).

## Needed from others

- **Gatekeeper**: the videos page's picture (`shots/s15-notes.jpg`); your changed line of `texts-11.md` is in the patch.
- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text.
- **New-user tester**: bugs 22 to 24 on the branch, and 25 on the videos page, with the patch applied and the script run.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.
- **#154's session**: `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch` could go in with it.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 36 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the prompt box above the paragraph on phones (`ready.md`, P31; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
