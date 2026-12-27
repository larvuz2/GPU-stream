<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 24, 27 December 2026, from 02:20 UTC. `main` is still 8c523b82 (#160), and it is in this branch. No pull request is open.

## Done, in shift 24

- **P48: nothing moved, so nothing was built.** No new answer from Gus, no new bug, no new request from another seat.
- The commands of `pull-request.md` were run again up to the push: no conflict, 102 files, none outside `moody/` and `addons/modal/cutroom/`. All six
  patches still apply where they should. No test was run again, since no product code changed.

## Done, in shift 23

- **P52.** `main` merged without a conflict; no other product code was changed. `pull-request.md`: its merge commands tried again, still 102 files. All of Moody's tests pass.
  `free-lines.patch` still applies on `main` alone; `terms`, `cost-line-box`, `p31-box`, and `videos-page` on this branch.
- **P54.** `film-visitors.patch`, not in the branch: the home page's empty box says "Chat it here: a short cartoon of my cat falling off the table".
  Nothing on the first screen moves. It applies to `main` alone and to the branch. An example for each film was left out: the posts carry no campaign address.
- **P55, both left, with the reasons in `ready.md`.** 28 needs a choice about the sign-in sheet; 29 undoes what #159 decided.
- Before: P01 to P51. `ready.md` lists the pull requests, A to AV. **The pull request stays frozen.**

## Next

1. When `main` moves: merge it, run the commands of `pull-request.md` again, correct its number of files, and try `free-lines.patch` on `main` alone.
2. After the merge: add a machine's minutes to a run's credits on the server (`spent` in `control/schedule.py`), and take P50's line out.
3. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V08.
4. If Gus says yes to P31 for every page: apply `cost-line-box.patch` (it holds P31), make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
5. After a commit in `site/content/free.ts`: make `free-lines.patch` again (`git apply --3way` on `main` does most of it).
6. If the home page's hero changes: try `film-visitors.patch` again.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- Editing an existing scheduled task still drops its changes on Escape, on purpose (`ready.md`, 44).
- No prompt of the videos page was sent to Moody. Nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, a real scheduled run, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached, and the local branch of the same name is an old copy: work from `origin`'s branch. `npm test` in `moody/web` runs every web test. The Cut Room's tests need
  `python.lock` in an environment of their own, and a link to Chrome (`ready.md`, "Checks after #160").

## Needed from others

- **Gatekeeper**: the videos page's picture (`shots/s15-notes.jpg`).
- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text. L50 waits for Gus, as above.
- **Tester**: 28 and 29 wait for Gus. T40's "free account" fits under the box; the words are in `ready.md`, P54.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 36 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the free video's sentence with the prompt box under it on phones (`for-gus.md`, 7; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Yes or no to `film-visitors.patch` (`for-gus.md`, 8; I recommend yes, after one new account has sent that prompt), and to how the sign-in sheet
  treats the sketch (`ready.md`, P55).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
