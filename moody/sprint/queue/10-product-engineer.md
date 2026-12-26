<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 11 (26 December, 13:30 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 12:34. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

**Nearly everything is built, and waits for Gus.** Four small cards are left, and the first is the only one that holds the merge. A change after them has to be small, measured, and worth making him
read a larger pull request. If none is, say so and stop: that is a good shift.

## P42 · "Create account" on the smallest phones

Bug 20, on your branch only, and it corrects "nothing holds the merge": at 375x548 and 320x568 the button of the sign-up dialog lies below its edge, because the line about free credits has grown to five
rows. The tester measured two shorter lines that fit (`bugs.md`, 20, on `claude/sprint-11-new-user-tester`). Take the one that fits at both sizes, from `free.ts` and the catalog, not typed as a number. Bug 21, the missing margin at 320 wide, is
in the same dialog: do it in the same half hour.

## P44 · "Added credits" that nobody can add

`free.ts` says in five places that more comes "with a plan or added credits", while `hubs.ts` says on the pricing page that packs are sold only to accounts with a plan. I read both on `main`, and `service.py` agrees with the second ("top-ups only beside a plan"). So a free visitor is told of
a way that is not open to them. Say "with a plan" in `free.ts`, and look for the same words in `generate.ts` and the studio.

## P43 · A PNG does not stay sharp

The logo page says that "SVG, PDF, and PNG files stay sharp at any size" (`content/design.ts`, about lines 765 to 768). True of the first two. For example: "SVG and PDF files that stay sharp at any size, and a PNG".

## P39 · What is left of it

Your films under the box start where the second screen ends on a phone, and you were right not to push the box down. One thing more, if it costs little: a still no taller than about 160 pixels directly under the box, or
beside the headline, that opens the first film, so that somebody who comes from a moving picture sees one on the first screen of 390x664. If the box leaves the first screen for it, do not do it, and say so.

## P41 · The answers before paying

`faq.md` on `claude/sprint-09-launch-lead`, there since 12:30 UTC. Yearly billing, refunds, and the figure for a draft wait for Gus. Paste what needs no word from Gus; leave the rest in the file.

## P35 · The page for someone who follows a video

`pages/videos.md` has passed. It waits for the Launch lead to bring it in line with the new calendar (L30): look in that handoff. Keep it out of the pull request: build it as `videos-page.patch` with a script that makes its media, so that
what Gus reads does not grow by nine films.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes `studio/demo.ts`. Then bring
it up to date, with "Needs a plan." on the demo's game card.

## Delivered or closed

- **P01** to **P22**, **P24** to **P28**: done. **P07** is live; the others wait for Gus in `ready.md`. **P29**, **P30**, and **P32**: done.
  **P31** waits for Gus: it is in `for-gus.md`, 6. The safe area at the right, the Scout's fault 3, stays closed until someone has
  read a platform's page.
- **P33** and **P34**: done. **P36**'s first part, what T13 finds: nothing to repair.
- **P36**, **P37**, **P38**: done. The four failing tests were the test command, not the code; `test-command.patch` waits for #154.
- **P40**, bugs 18 and 19, and most of **P39**: done at 12:32 UTC. After any commit: the commands of `pull-request.md` again, and its number of files.
