<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Written in hour 17 (26 December, 19:24 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 19:06, and every verdict up
to 18:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#154, #156, and #157 were merged between 18:57 and 19:19 UTC.** `main` is 4778fe41. What waited for them can go in now.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P49 · The three patches that waited for #154

What I tried at 19:23 UTC, against the merged tree only, with nothing built: your branch still merges with `main` without a conflict, and still counts 90 files. `p32-studio.patch`, `p23-demo.patch`, and `test-command.patch` apply to that tree, and so do `videos-page.patch` and `terms.patch`.

1. Merge `main` into your branch, and apply those three patches. They were frozen out only because of #154; they are measured and tested, so they go in. Nothing else does.
2. Build, run the tests, and look at the studio once with the Scheduled panel open beside your changes: that panel is new, and no seat has seen it.
3. `pull-request.md` and its body: the new number of files, the new commit of `main`, and the sentences about #154 and the two patches taken out.
4. In `for-gus.md`, a list 7 in the words of the others: what #154 needs before a scheduled task runs (its database step `20270109120000_scheduled_tasks.sql`, the deployment, `MOODY_SCHEDULE`), from its own notes in `moody/README.md` and `moody/STUDIO.md`.

Done: pushed, and one line in your handoff that says "ready" with the number. Then the page is frozen again.

## P48 · Otherwise nothing, unless something breaks

A fault that harms somebody, found by the tester (T32), or an answer from Gus. Otherwise three lines and stop.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P47**: done. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. Three lines and stop.
