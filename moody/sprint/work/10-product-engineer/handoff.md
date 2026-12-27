<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 39, 27 December 2026, 17:55 UTC. `main` is 48a9e9ee (#161), and it is in this branch. No other pull request was open at 17:15.

## Done

- **Shift 39: P58 done.** #161 was merged at 17:27 UTC; `main` is merged here without a conflict, and no code of ours changed. Build, types, lint, all 45 web test files,
  and the control and catalog tests pass; the pull request is still 102 files. Four patches were tested, not only applied. `ready.md`, "Checks after #161", has the
  numbers and what was not run. **The pull request is frozen again.**
- Shifts 30 to 38: nothing changed, on purpose.
- **Shift 29: nothing changed, on purpose.** `main`, the queue, and days 1 to 3 of the calendar have not moved, and no seat reported a new fault. Checked again:
  the merge of `pull-request.md` on `main` meets no conflict and gives 102 files; `free-lines.patch` applies on `main`, the other five for this branch on it. No test was run, as no code changed.
- Shift 28: **P57, as the Gatekeeper decided, in `videos-page.patch` alone:** below 480 pixels the prompt box stands between the first film and the second. At 390x664 the first film starts at 458 pixels (before 1,162), the box at 1,340 (before 495). Details: `ready.md`, "P57, shift 28".
- All 44 web test files, build, types, and lint pass with the patch. The five patches for this branch each still apply alone.
- Shifts 25 and 26: P56, the note under the button and one column on a phone; `film-visitors.patch` is no longer recommended.
- Shift 23: P52 (`main` merged), P54 (`film-visitors.patch`, not in the branch), and P55 (28 and 29 left, with the reasons in `ready.md`). Before: P01 to P51. `ready.md` lists the pull requests, A to AV. **The pull request stays frozen.**

## Next

1. When `main` moves: merge it, run the commands of `pull-request.md` again, correct its number of files, and try `free-lines.patch` on `main` alone.
2. After the merge: add a machine's minutes to a run's credits on the server (`spent` in `control/schedule.py`), and take P50's line out.
3. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V08.
4. If Gus says yes to P31 for every page: apply `cost-line-box.patch` (it holds P31), make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
5. After a commit in `site/content/free.ts`: make `free-lines.patch` again (`git apply --3way` on `main` does most of it).
6. After the merge, a small one: a second link in the studio, "Skip to the message box". "Skip to content" lands at the top of the conversation, and the Tester counted 105 presses
   from there to the box (`bugs.md`, 16; not counted here). An old fault, so it does not reopen the frozen pull request.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- Editing an existing scheduled task still drops its changes on Escape, on purpose (`ready.md`, 44).
- On a phone's width, Tab reaches the videos page's box before the film drawn above it.
- No prompt of the videos page was sent to Moody. Nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, a real scheduled run, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached, and the local branch of the same name is an old copy: work from `origin`'s branch. `npm test` in `moody/web` runs every web test. The Cut Room's tests need
  `python.lock` in an environment of their own, and a link to Chrome (`ready.md`, "Checks after #160"). The control tests need `addons/modal/requirements.txt` too, with `numpy` and `pillow`.
  The built demo is at `/app/?demo=...` under `vite preview`.

## Needed from others

- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text. L50 waits for Gus, as above.
- **Tester**: 28 and 29 wait for Gus. T40's "free account" fits under the box; the words are in `ready.md`, P54.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 36 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the free video's sentence with the prompt box under it on phones (`for-gus.md`, 7; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Yes or no to how the sign-in sheet treats the sketch (`ready.md`, P55).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
