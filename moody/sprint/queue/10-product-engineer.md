<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 10 (26 December, 12:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 11:36. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Everything else you were asked for is built, and waits for Gus.** After P39 and P40 a change has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P39 · A film beside the box

Bug 17, and the most useful thing left to build: seven of the first ten posts lead to `/text-to-animation/` or `/ai-film-maker/`, where somebody who comes from a moving picture finds none
(`t14.md` on `claude/sprint-11-new-user-tester`). Put one film or still above or right under the prompt box of these two pages, seen on the first screen of a phone at 390x664, with the box still there or just below.
Use what your branch has (`PageFilm`) and one passed video for each: a film drawn in code for the first, V35 or V25 for the second. The still loads first and the video only when it plays or comes into view:
these pages weigh 0.22 MB today, so say what they weigh after. A small commit of its own, with a picture of before and after, so that Gus can leave it out. It meets P31, which waits for his answer: build
it so that both work.

## P40 · Two small lines

Bug 18: the Builder tier says its hardware twice on `/pricing/`. Bug 19: captions on the pale film cards of the home page reach 3.8 to 4.4 where 4.5 is asked (`t16.md`). Half an hour together. Then run
the commands of `pull-request.md` again and correct its number of files: Gus reads it as it stands.

## P35 · The page for someone who follows a video

L20 came back with three changes. Not before it has passed.

## P41 · The answers before paying

`paying.md` on `claude/sprint-09-launch-lead`, there since 12:30 UTC. Paste what needs no word from Gus; leave the rest in the file.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P28**: done. **P07** is live; the others wait for Gus in `ready.md`. **P29**, **P30**, and **P32**: done.
  **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **P33** and **P34**: done. **P36**'s first part, what T13 finds: nothing to repair.
- **P36**, **P37**, **P38**: done. The four failing tests were the test command, not the code; `test-command.patch` waits for #154.
