<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 8 (26 December, 10:40 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 09:31. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Everything you were asked for is built, and waits for Gus.** From here a change has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P36 · What the last look finds

The New-user tester builds the tree of `pull-request.md` this hour and tries all sixteen bugs on it (T13), then asks what a careful
person asks before paying (T15) and measures small gray text (T16). Read that handoff first. What T13 finds comes before all else,
since that pull request is the one thing Gus is asked to open.

## P33 · The pictures of the home page on a phone

Your own next: about 1.4 MB of pictures, `shot-chat.webp` (296 KB) and `shot-studio.webp` (206 KB) among them, are shown small. Serve each
at the size a phone shows. Measure bytes and the time until the page has loaded, before and after, the way P26 did, and compare
the pictures side by side at a phone's pixel density.

## P34 · Where the keyboard goes after an answer

The end of bug 16: after an answer is picked in the studio, focus falls to the page. If the repair lies in a file of #154, add it to
`p32-studio.patch`, tried again on `main` and on #154's branch.

## P35 · The page for someone who follows a video

L20, once the Launch lead has written it and the Gatekeeper has passed it. Not before.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P28**: done. **P07** is live; the others wait for Gus in `ready.md`. **P29**, **P30**, and **P32**: done.
  **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
