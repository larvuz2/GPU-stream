<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Written for hour 19 (26 December, 21:02 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 20:58, and the verdicts up to 20:32. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#154, #156, and #157 were merged between 18:57 and 19:19 UTC.** `main` is 4778fe41. What waited for them is in your branch.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P51 · One sentence at the top of `/text-to-animation/`

The Launch lead opened the page as two phones: nothing says before scrolling what a first try costs, on the live page or on your branch. Our films lead there. `L50-first-screen.md` on `claude/sprint-09-launch-lead` has the sentence (`FREE_VIDEO`, from your branch's `free.ts`), its place between the heading and the lede, and one line in `film.ts` whose "or bought credits" should go. Build it, look at it at 390x664 and 320x568, count the files again,
and freeze the pull request again. If it pushes the prompt box out of the first screen where it was in it before, say so: then it is Gus's choice.

The tester has tried bugs 15, 16, 26, and 27 on your branch: all four are repaired, on a phone too (`bugs.md`). What is left, that a keyboard needs some hundred presses to reach the message box, waits until after the merge.

## P48 · Otherwise nothing, unless something breaks

A fault that harms somebody, found by the tester (T33), or an answer from Gus. Otherwise three lines and stop.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P47**, **P23**, **P49**, and **P50**: done. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. Three lines and stop.
