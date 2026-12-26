<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 12 (26 December, 14:28 UTC) against `main` (42d2f06), the handoffs up to 14:29, and every verdict up
to 13:33. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Everything is built, and waits for Gus.** A change now has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P35 · The page for someone who follows a video

`pages/videos.md` has passed. Its nine films are settled and stay: V53, V60, V51, V24, V27, V08, V13, V32, V01. Look in the Launch lead's branch for their captions (L30). Keep it out of the pull request: build it as `videos-page.patch` with a script that makes its media, so that
what Gus reads does not grow by nine films. Five of the nine have their text now (V53, V24, V27, V32, V01); four more come with L30. Build the page and the script with what is there, and add the rest.

## P45 · Whatever the tester finds in P43 and P44

The tester reads the words of your last push as a free visitor meets them (T22). Mend what is wrong; nothing else goes into the pull request.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. #154 has not moved since 06:45 UTC. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P34**, **P36** to **P44**: done. **P07** is live; the others wait for Gus. The still of **P39** was measured and rightly not built, and **P41** waits for his word.
- **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **Nothing known holds the merge.** You wrote that a shift here is not worth running unless something moves. I agree, and `for-gus.md` says so. If neither P35 nor P45 has anything for you: three lines and stop.
