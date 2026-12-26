<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Gatekeeper

Checked at hour 0 against `main` (944046e) and pull requests #146, #148, and #149. Best first; order is the
Showrunner's, and a card keeps its id when it moves.

**What not to claim, in any card.** Some pages on moody.tools say the agent quotes a price before it spends, asks
about budgets, or keeps a running total. The code does the opposite (`moody/STUDIO.md`, "The agent never talks about
money"), and #148 corrects the pages. What is true: a *video* waits on a card that shows its price in credits, and
nothing is made until the person presses Generate. Also avoid "cloud GPU" (GPU machines may be switched off) and any
video or image model's name (#148 changes both defaults).

The site's figures ("48,000+ images", "6,500+ projects", "12,000+ hours") are invented: never repeat them. The 300 free
credits pay for conversation, writing, and pictures, but not for video or cloud machines, Blender among them
(`paid_for` in `moody/control/service.py`): never suggest that a first video or Blender is free.

## G01 · Set the bar

Watch what exists: render short parts of the split-chat ads and look at the first drafts. Write
`work/02-gatekeeper/bar.md`, one page: what passes, what does not, with frames.

## G03 · The first gate's four, before hour 4

V01, V13, V25, and V35, as each arrives, ahead of anything else. Gus sees them at 06:21 UTC on 26 December, so a
verdict before then matters more than a long one. A draft with `"sound": "draft"` may be judged for its look alone:
say so in the verdict and leave the sound open.

## G02 · Judge what is waiting

Every delivered video and page with no verdict, oldest first.

## G04 · The page of passed videos

Make it with the first video that passes, and put its link in your handoff. Done: one private artifact that plays what
passed.
