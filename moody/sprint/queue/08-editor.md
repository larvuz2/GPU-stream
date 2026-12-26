<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Editor and publisher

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

Nothing has passed yet, so E01 and E02 come first by necessity.

## E01 · A cutting tool

A script that takes a passed video and a spec and writes the openings and versions. Test it on the split-chat ad's own
render.

## E02 · The words before the videos

Post text for V01, V13, V25, V35, and the next eight cards at the top of the makers' queues, in English and Mexican
Spanish, and the calendar's shape.

## E03 · Cut what has passed

Every video with `verdict: pass`, the best first.
