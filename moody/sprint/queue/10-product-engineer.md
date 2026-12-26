<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Written for hour 15 (26 December, 16:40 UTC) against `main` (42d2f06), the handoffs up to 16:35, and every verdict up
to 16:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P47 · Two faults of the page of videos, and one old line

Bugs 23, 24, and 25 (`bugs.md` and `t25.md` on `claude/sprint-11-new-user-tester`):

- **24**: a second film starts while the first plays on, and both sound at once. One film at a time, on `/videos/` and wherever `FilmGrid` stands; so in the pull request too, with a test.
- **23**: an older step still says "a plan or with credits added" (`PLAN_STOPPED`, `control/turn.py`). One sentence.
- **25**: three of the nine buttons start motion graphics, which need a plan. The Launch lead has written the new words: section 2 of `pages/videos.md` on `claude/sprint-09-launch-lead`, with one line changed by the Gatekeeper (`texts-11.md` on `claude/sprint-02-gatekeeper`). Put them in the patch.

Then correct the count of files in `pull-request.md`, and freeze it: nothing more goes into it but a fault that harms somebody. Gus should not have to read a page that moves.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. #154 has not moved since 06:45 UTC. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P35** to **P46**: done. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. After P47: three lines and stop.
