<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Launch lead

Checked at hour 1 (26 December, 03:30 UTC) against `main` (c7a6886), every handoff, and the verdicts. #149 is merged;
#148 is open. Best first; order is the Showrunner's, and a card keeps its id when it moves.

**What not to claim, in any card.** Some pages on moody.tools say the agent quotes a price before it spends, asks
about budgets, or keeps a running total. The code does the opposite (`moody/STUDIO.md`, "The agent never talks about
money"), and #148 corrects the pages. What is true: a *video* waits on a card that shows its price in credits, and
nothing is made until the person presses Generate. Also avoid "cloud GPU" (GPU machines may be switched off) and any
video or image model's name (#148 changes both defaults).

The site's figures ("48,000+ images", "6,500+ projects", "12,000+ hours") are invented: never repeat them. The 300
free credits pay for conversation, writing, and pictures, but not for video or cloud machines, Blender among them
(`paid_for` in `moody/control/service.py`): never suggest that a first video or Blender is free.

Ads are not yours: the Growth agent and #146 have an owner.

**End cards.** No "Start free" and no "Start with free credits" after a film: the free credits do not make one. End on
"Make yours at moody.tools" or "Open moody.tools", and nothing under it.

## L08 · A page for playing Moody from a keyboard

The best thing Moody does that no page names: an instrument the agent makes, played from the person's own MIDI
keyboard (`moody/skills/studio/SKILL.md`, "Playing a page from a MIDI keyboard"). Look for the words people search in
`moody/marketing/ads/keywords-moody.csv` on `claude/moody-ads-report`, and drop the card if nobody does. It works in
Chrome and Edge, not Safari, iPhone, or iPad: the page says so early. Done: a proposal in `pages/`, or the numbers
that say no.

## L09 · Answers for the first day's mail

Fifteen questions a new person will send to hello@moody.tools, each with an answer Gus can paste: why a video needs a
plan after 300 free credits, a picture that failed, canceling, a refund, deleting an account and its memory, who owns
what they made (say only what the terms say). Each answer names the page or code it comes from. Done: `support.md`.

## L10 · The gallery, from what passes

When four videos have passed: which picture or clip goes in each Product Hunt slot, its caption, and the order, taken
from the Gatekeeper's page. Wait until then.

## Delivered or closed

- **L01**, **L02**, **L03**, **L05**: done, and corrected at hour 1. The rules of Product Hunt, Hacker News, and the
  directories are second-hand: those sites are blocked here.
- **L04**, the pages: done. Three passed; text-to-CAD, storyboard, film maker, and Blender AI wait for the Gatekeeper.
