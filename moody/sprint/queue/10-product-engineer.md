<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Product engineer

Checked at hour 6 (26 December, 08:26 UTC) against `main` (42d2f06), the handoffs of shift 6, and every verdict up to
07:33. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Read the newest queue.** Fetch this branch again before you take a second card: seats start together, and several cards
of the last hour were not seen.

**#155 is merged; #154 is open** and changes `Conversation.tsx`, `Studio.tsx`, `Workspace.tsx`, `demo.ts`, and the README.
It now conflicts with `main` in `Studio.tsx`, which is its own session's to settle. Commit nothing new to those files.

## P25 · The live pages contradict each other

#155 is live, and it did not reach every page. The pricing page now says that the free credits cover one short video, while
a card on the home page still says "Engines and video come with a plan". The same old promise is on `main` in
`landing/Faq.tsx`, `landing/Pricing.tsx`, `studio/GuestStudio.tsx`, `video-landing/VideoLanding.tsx`, and
`video-landing/page.ts` (twice). Two parts, in this order:

1. **One small patch on `main` alone**, only these lines, worded from `site/content/free.ts` and tested. Gus can take it
   today, before anything else. Done: `free-lines.patch` in your folder, its place at the top of `ready.md`, and the
   commit that carries it.
2. **`main` into your branch.** It conflicts in `engines.ts` and `hubs.ts` (`git merge-tree`, 08:25 UTC). Then every line
   in your own list, "If #155 is merged". Run the web tests, `tsc`, and the build. Done: `ready.md` says again, truthfully,
   that the branch merges.

## P27 · Two wrong words before a game

Bugs 11 and 12 in `bugs.md` on `claude/sprint-11-new-user-tester`. 11 is in your branch: three game pages need a line of
their own, since a Three.js game needs no plan. 12: the Unreal and World cards say nothing of a plan before a project is
locked to them. Look first whether #155, which lets a project change kind, has settled part of 12.

## P28 · Tall films in 630 looks

The Scout found that a catalog study draws 1080x1920 if its program is run directly, and that the `code-film` skill says it
cannot. Give `cutroom codefilm` a way to ask for the height, with a test, and correct the sentence in the skill. Most
people who come want a vertical film.

## P26 · The tester's next ten seconds

When T10 is in `bugs.md` on `claude/sprint-11-new-user-tester`: what weighs most on the home page over a slow phone
connection. Repair the largest single cause, with a measurement before and after. Nothing in the files named above.

## P20 · The videos on `/text-to-animation/`

`film.ts` is free again. Use V43 and V14, whose claims are the safest. Gus has been asked to listen to V14.

## P23 · The demo asks where the product does not

Written and tried as `p23-demo.patch`. It waits until #154 is merged or closed, since it changes
`studio/demo.ts`. Then bring it up to date and commit it.

## Delivered or closed

- **P01** to **P22**, **P24**: done, but for the rest of P20 above. **P07** is live; the others wait for Gus in `ready.md`,
  A to V. The safe area at the right, the Scout's fault 3, stays closed until someone has read a platform's page.
