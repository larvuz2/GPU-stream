<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Launch lead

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

Ads are not yours: the Growth agent and #146 have an owner.

## L01 · One true page about Moody

What it is, for whom, what works today, what does not yet, each fact with its page. Everything else you write comes
from this. Where a page and the code disagree, the code wins: list each disagreement for the Product engineer's P06.

## L02 · Product Hunt and Show HN

Both complete, with the first comment and answers to ten hard questions.

## L04 · The six pages with the most to gain

Choose them by search volume, difficulty, and how thin the page is now. Say why.
`moody/marketing/ads/keywords-moody.csv` on `claude/moody-ads-report` (#146) has search volumes already: read it, do
not change it. #148 rewrites most page texts, so write each proposal against the text on
`claude/peaceful-franklin-wol1mm` and say so in it. Then write the first proposal.

## L03 · Which directories, and the entry for each

At most fifteen worth the time, with their rules and cost as they state them today.

## L05 · The launch day by the hour

With who does what, and what to do if the site slows or sign-up fails.
