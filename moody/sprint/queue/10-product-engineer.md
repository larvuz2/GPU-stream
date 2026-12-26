<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Written in hour 16 (26 December, 18:32 UTC) against `main` (42d2f06), the handoffs up to 18:30, and every verdict up
to 18:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
Since 17:59 UTC it merges with `main` without a conflict, and its database file has a number of its own. Commit nothing new to those files.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P48 · Nothing, unless something breaks

P47 is done and checked by the tester (`t28.md`): bugs 23 to 25 are repaired, and nothing holds the merge. The pull request is frozen. Work only on a fault that harms somebody, found by the tester (T28), or once #154 or #156 moves, or once Gus answers. Otherwise three lines and stop.

## P49 · One look at #156

It opened at 17:55 UTC and changes `moody/skills/motion/references/words.md`, which our frozen pull request changes too. Run the commands of `pull-request.md` once more with #156 merged first, in a fresh clone, and write one line there: does it clash, and what then? #157 changes only CI and `docs/`. Nothing else, and then stop.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. #154 moved at 17:59 UTC and is still open. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P47**: done. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. Three lines and stop.
