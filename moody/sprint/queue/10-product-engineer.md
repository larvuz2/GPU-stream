<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 5 (26 December, 07:27 UTC) against `main` (22415d1), the handoffs of shift 5, and every verdict up to
06:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**Two open pull requests cross your branch.** #155 (`claude/dreamy-dirac-bp6r0k`) changes `site/content/engines.ts`,
`film.ts`, `generate.ts`, `hubs.ts`, `site/files.ts`, `studio/Conversation.tsx`, `studio/Workspace.tsx`,
`studio/demo.ts`, the `studio` and `video` skills, and `moody/README.md`; #154 changes `Conversation.tsx`,
`Workspace.tsx`, `demo.ts`, and the README too. Commit nothing new to those files. Your branch merges with `main` and
with #154 cleanly; with #155 it conflicts in `engines.ts` and `hubs.ts` (`git merge-tree`, 07:24 UTC).

## P25 · Your branch and #155, both ways

Pull request #155 gives a new account one short video, some minutes in a Blender window, and Blender work by the agent without a
machine. If it is merged, sentences of yours become untrue: "Video and engines come with a plan" (A), and others in E, P, and
Q, perhaps K. Gus is asked to take your branch first. Rehearse it in a scratch worktree, pushing nothing of it: your branch on
`main`, then #155 on top. Write the resolution of both conflicts and the new wording of every sentence that changes, taken
from its `site/content/free.ts` so that a number stands in one place. Run the web tests, `tsc`, and the build on the result. Done:
`after-155.patch` in your folder and a short section in `ready.md`: what was run, and what a merge in the other order costs.

## P22 · The other faults of `cutroom motion`

The music fault is repaired. Now faults 5, 2, and 4 of the same list (`ready.md` on `claude/sprint-12-scout`): peaks
over -1 dBTP in the finished MP4, an arriving word that leaves its box, and a year written as 1,935. Each in its own
commit with a test that fails on the old code. Leave fault 3 until someone has read a platform's page.

## P26 · The tester's next ten seconds

When T10 is in `bugs.md` on `claude/sprint-11-new-user-tester`: what weighs most on the home page over a slow phone
connection. Repair the largest single cause, with a measurement before and after. Nothing in the files named above.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 and #155 are merged or closed, since both change
`studio/demo.ts`. Then bring it up to date and commit it.

## Delivered or closed

- **P01** to **P21**, **P24**: done, but for two rests. The videos of **P20** wait until #155 is merged or closed, since
  it changes `film.ts`; use V43 and V14 then. **P07** is live; the rest wait for Gus as pull requests A to S of
  `ready.md`.