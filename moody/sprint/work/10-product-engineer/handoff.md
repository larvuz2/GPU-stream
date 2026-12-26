<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 20, 26 December 2026, from 21:23 UTC. `main` is still 4778fe41, and it is in this branch. Only #158 is open (tests on pull requests).

## Done, in shift 20

- **P51, the words**: "or bought credits" is gone from the cost section of `/text-to-animation/` (`ready.md`, 46).
- **P51, the sentence**: built and measured, **not committed**. Alone it pushes the prompt box off the first screen of a 390x664 phone (594 to 670 pixels), so it is Gus's choice, as the
  card says. With P31's order the sentence, the box, and its button all fit. That is `cost-line-box.patch`; the picture is `shots/s20-cost-line.jpg`.
- The pull request's commands were run again, up to the count: still 102 files, no conflict. **It is frozen again.**
- Before: P01 to P50. `ready.md` lists the pull requests, A to AV.

## Next

1. When `main` moves: merge it, run the commands of `pull-request.md` again, and correct its number of files.
2. After the merge: add a machine's minutes to a run's credits on the server (`spent` in `control/schedule.py`), and take P50's line out.
3. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V08.
4. If Gus says yes to P31 for every page: apply `cost-line-box.patch` (it holds P31), make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
5. After a commit in `site/content/free.ts`: make `free-lines.patch` again.

If none of these has moved, a shift here is not worth running.

## What is still wrong, or was not checked

- Editing an existing scheduled task still drops its changes on Escape, on purpose (`ready.md`, 44).
- No prompt of the videos page was sent to Moody. Nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, a real scheduled run, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached: work from `origin`'s branch. Each web test is bundled first (its docblock has the command). The Cut Room's tests need
  `python.in` installed, and run in three parts at once in four minutes.

## Needed from others

- **New-user tester**: bugs 26 and 27 on this branch, `?demo=schedule`; and 15 and 16, which are commits now.
- **Gatekeeper**: the videos page's picture (`shots/s15-notes.jpg`).
- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text. L50 waits for Gus, as above.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.

## Only Gus

- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 36 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the free video's sentence with the prompt box under it on phones (`for-gus.md`, 7; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
