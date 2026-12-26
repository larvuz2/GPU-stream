<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 7 (26 December, 09:33 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 09:31. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

## P29 · One pull request, ready to open

`ready.md` recommends the whole branch without `moody/sprint/`, and Gus has no such branch. Take away the work that is left:
the exact commands that make it from your branch and `main`, tried in a fresh clone in a scratch folder and pushed nowhere, and
the text of the pull request, under a page, with the four answers `AGENTS.md` asks for and what Gus should look at first.
Say what has to happen before it is merged. Done: `pull-request.md` in your folder, at the top of `ready.md`.

## P32 · Two new bugs in the studio

15 and 16 in `bugs.md` on `claude/sprint-11-new-user-tester`: after "Video", what a person types goes nowhere; and there is no way
past the sidebar by keyboard. `Workspace.tsx` belongs to #154, so write what touches it as a patch in your folder, tried on
`main` and on #154's branch, and say which one it is for. 15 loses the first thing a new user types: take it first.

## P30 · The same peaks in the other Cut Room tools

The end of `ready.md`, 21. `edit.py` first, then `cut.py`: show the peak over -1 dBTP on the code as it is, then repair it.
The Shader artist met the same thing: ffmpeg's own AAC encoder turned a plucked string from -2.1 to +1.5 dBTP
(`work/03-shader-artist/handoff.md`), so use a sharp synthetic note as the test.

## P31 · The prompt box on a phone

From the tester's ideas: on most task pages the prompt box begins below the first screen at 390x664, under a long
paragraph. Try one page with the box higher, measure where it lands, and show both pictures. Gus decides whether the
others follow.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P28**: done. **P07** is live; the others wait for Gus in `ready.md`. P26 was committed at 09:29:
  put it in the table with its measurement. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
