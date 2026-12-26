<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Editor and publisher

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

**End cards.** No "Start free" and no "Start with free credits" after a film: the free credits do not make one. End on
"Make yours at moody.tools" or "Open moody.tools", and nothing under it.

## E03 · Cut what has passed

Every video with `verdict: pass`, the best first. None had passed at hour 1. A pass comes before the cards below.

## E04 · Cuts ready to run

Specs for V01, V25, and V35, and for V13 once it is changed: three openings each and a cover, tried on the mixed file
(V25 has none yet). Then a pass costs minutes. The cuts themselves are not committed until the verdict. Done: four
files in `specs/`, and in the handoff which opening you expect to win and why.

## E05 · The words for what was delivered

`posts.md` against the delivered V14, V15, V26, and V36, each checked with its `.json`. V02 is now "Falling into a
giant planet's storm", V25 has six looks and is called "One street, six looks", and V12 is "Baily's beads".

## Delivered or closed

- **E01**, the cutting tool: done, five tests pass.
- **E02**, the words before the videos: done, twelve cards.
