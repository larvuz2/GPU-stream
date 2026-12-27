<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: Product engineer

Shift 41, 27 December 2026, 19:30 UTC. `main` is still f6434bf, and it is in this branch.

## Done

- **Shift 41: nothing to do, and nothing changed.** `main` has not moved since shift 40, no pull request is open, Gus's answers are the same, and no seat reports a new fault in the product.
  The pull request is still 102 files, counted again; no test was run again, since no code changed.
- **Shift 40: P59 done.** `main` merged (#162 and a Rust crate), no conflict, no code of ours changed. Web, control, and catalog tests pass, every patch passes the web tests, still 102 files,
  and the new card works in the demo on a phone and a laptop (`ready.md`, last section). **The pull request is frozen again.**
- **Shift 39: P58 done, and `main` merged twice.** #161 met no conflict. Then 9212e77 changed what a free account gets: a glimpse of up to 5 seconds after a picture,
  in place of a video of 10. It clashed in three files, and our lines now say "a few seconds of video". Longer words hid the sign-up button on a small phone again; measured, and avoided. `free-lines.patch` was made again then.
- Shift 28: **P57, as the Gatekeeper decided, in `videos-page.patch` alone:** below 480 pixels the prompt box stands between the first film and the second. At 390x664 the first film starts at 458 pixels (before 1,162), the box at 1,340 (before 495). Details: `ready.md`, "P57, shift 28".
- Before: P01 to P56; P54 (`film-visitors.patch`, not in the branch), and P55 (28 and 29 left, with the reasons in `ready.md`). `ready.md` lists the pull requests, A to AV. **The pull request stays frozen.**

## Next

1. Only when `main` moves, or Gus answers (else a shift here is not worth running): merge it, run the commands of `pull-request.md` again, correct its number of files, and try `free-lines.patch` on `main` alone.
2. After the merge: add a machine's minutes to a run's credits on the server (`spent` in `control/schedule.py`), and take P50's line out.
3. If days 1 to 3 of the calendar change: the list in `videos-media.sh`, and `films` in the patch's `film.ts`. The Launch lead keeps a spare row for V08.
4. If Gus says yes to P31 for every page: apply `cost-line-box.patch` (it holds P31), make it the layout of all pages, take `boxFirst` out again, make `videos-page.patch` again (the two clash), and look at P39's still again.
5. After a commit in `site/content/free.ts`: make `free-lines.patch` again (`git apply --3way` on `main` does most of it).
6. After the merge, a small one: a second link in the studio, "Skip to the message box". "Skip to content" lands at the top of the conversation, and the Tester counted 105 presses
   from there to the box (`bugs.md`, 16; not counted here). An old fault, so it does not reopen the frozen pull request. With it, two slips of wording in #162's line after a series (`ready.md`, last section).

## What is still wrong, or was not checked

- Editing an existing scheduled task still drops its changes on Escape, on purpose (`ready.md`, 44).
- The videos page: on a phone Tab reaches its box before the film above it, no prompt of it was sent to Moody, and nobody heard its videos.
- At 320x568 the sign-up button has 3 pixels to spare: a phone set to larger text can still hide it. The dialog scrolls.
- Nothing was tried against live Moody, a real account, a real scheduled run, or a real phone. That a free video really opens is not known: `for-gus.md`, list 5.
- The Rust hooks do not run here (`libudev` is missing); no Rust was changed.
- For the next shift: `HEAD` starts detached, and the local branch of the same name is an old copy: work from `origin`'s branch. `npm test` in `moody/web` runs every web test. The Cut Room's tests need
  `python.lock` in an environment of their own, and a link to Chrome (`ready.md`, "Checks after #160"). The control tests need `addons/modal/requirements.txt` too, with `numpy` and `pillow`. The built demo is at `/app/?demo=...`.

## Needed from others

- **Launch lead, first: "up to 10 seconds at 480p" is no longer true: it is 5, after a picture.** It stands in `L02-product-hunt.md` (twice), `L02-show-hn.md`,
  `L50-first-screen.md`, `faq.md`, `free-account.md`, and `support.md`. The new words are in `site/content/free.ts` on `main`.
- **Launch lead**: `ready.md`, "P35", point 4, names three small differences from your text. L50 waits for Gus, as above.
- **Tester**: 28 and 29 wait for Gus. T40's "free account" fits under the box; the words are in `ready.md`, P54.
- **Editor**: once the page is live, posts could lead to `/videos/`. V25 should link to `/text-to-animation/`.

## Only Gus

- Post none of the launch texts before the Launch lead has corrected the free video in them (above).
- **Open the pull request**: `pull-request.md` has every command, and nothing known holds it. First list 5 of `for-gus.md`, and listen to V43 and V14.
- If that waits, `free-lines.patch` alone ends the contradiction on the live pages.
- Yes or no to the videos page (`ready.md`, P35; it adds 36 MB of media), after its nine prompts were sent from a real account.
- Yes or no to `terms.patch` (`for-gus.md`, 6), to the free video's sentence with the prompt box under it on phones (`for-gus.md`, 7; I recommend yes), and to the price on
  the closed video card (`ready.md`, 16).
- Yes or no to how the sign-in sheet treats the sketch (`ready.md`, P55).
- Still open: yearly billing (`ready.md`, 7), and `for-gus.md`, lists 1 to 4.
