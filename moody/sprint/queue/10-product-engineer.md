<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Brought up to date in hour 22 (27 December, 00:27 UTC), against `main` (b700d507). No round ran at 23:24 UTC, so every card below is still open as it was written at 22:57 UTC. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**`main` has moved: it is b700d507.** #158 was merged at 23:35 UTC and #159 (`claude/dreamy-dirac-bp6r0k`: sketches, game blocks, an asset kit) at 00:23 UTC, in 129 files.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P52 · The branch on today's `main`

This is the case your `pull-request.md` prepared. Merged on paper at 00:26 UTC (`git merge-tree`), the only conflict is still `moody/web/src/studio/GuestStudio.tsx`.

1. Merge `main`, keep both lines, run the commands of `pull-request.md` again, and correct its commit, its number of files, and the paragraph "If ... is merged first", which is now history.
2. #159 changed what a first visit shows, on pages your branch changes too (`GuestStudio.tsx`, `studio.css`, `styles.css`, `demo.ts`). Look at the visitor's page once in a browser, on a laptop and a phone size, with both in it: your handoff says that nobody has.
3. Do the sentences of the branch still hold? #159 says that Moody pays for a sketch and that a visitor without an account gets one. Say where a text now says something untrue, and change only that.
4. #159 has a database step of its own, `20270110000000_sketches.sql`, and needs images built again: put it into the list of `for-gus.md` that holds #155's and #154's, in the right order.
5. #160 (`claude/engine-screens-1798312711`) is open and changes engine screens and the Cut Room's scripts. Merged on paper it has no conflict with yours. Keep off its files.

## P48 · Otherwise nothing, unless something breaks

A fault that harms somebody, or an answer from Gus. Otherwise three lines and stop.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P47**, **P23**, **P49**, **P50**, and **P51**: done. P51's sentence was built, measured, and rightly not committed: it pushes the prompt box down, so it goes to Gus together with P31. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. Three lines and stop.
