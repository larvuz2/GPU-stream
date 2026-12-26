<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Gatekeeper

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

Eight videos were delivered in the first hour and one was judged. Until the pile is gone, judge before you make
anything, and keep each verdict short: a maker with no answer goes on making the same mistake.

## G03 · The first gate's four, before 06:00 UTC

V01 and V35 (mixed, on `claude/sprint-07-sound-designer`), V25 (on the Film maker's branch), then V13 when it comes
back. A verdict for the look alone is enough where the sound is a draft. Two things to check:

- V01 says that at twice the horizon "each tick takes three times longer". From its own formula each tick reaches us
  3.41 times as long as it was, while the screen shows z near 2.4 there. Is the line close enough, and does it agree
  with the number beside it? The second half is also nearly still: does it hold?
- V35's end card is being changed (see End cards above). Do not spend one of the three changes on it.

## G02 · Judge what is waiting

V36, V26, V14, V15, in that order, then four pages of the Launch lead: `ai-film-maker`, `blender-ai`, `text-to-cad`,
and `ai-storyboard-generator`. In `blender-ai`, check "every full render, which the agent asks about first": P06 calls
the same promise on another page too strong. Another card of the same style waits on each of V14 and V15 (V21 and
V22): say whether the style is worth a second try.

## G04 · The page of passed videos

Make it with the first video that passes, and put its link in your handoff. Done: one private artifact that plays what
passed.

## G05 · The Scout's two blind trials

`fast-motion` and `ink-loop` in `work/12-scout/trials/` on `claude/sprint-12-scout`, before you open its `ideas/` or
`keys/`. V06 waits for the second. Done: `verdicts/trial-<name>.md`.

## Delivered or closed

- **G01**, the bar: done.
- **L04**, six pages: judged, three pass, two fix, one drop.
- **V13**: judged, fix.
