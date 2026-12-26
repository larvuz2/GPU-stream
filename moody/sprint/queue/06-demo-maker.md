<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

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

V35 goes to Gus at hour 4: deliver it in the first two shifts.

## V35 · Pick the look before you pay for the film

Split chat: the look card, three looks of one shot, the choice, the film in it. Both existing ads already open on a
look card, so the idea here is the choice itself: the same shot in three looks, held long enough to compare. Another
session owns this feature: read `control/video_look.py` and the card on `main`, show what it does, and change nothing.
The film above can be your own shader. The card comes before the video's approval, so "before you pay for the film" is
true; "free" is not to be said. Done: `media/V35.mp4` and `media/V35.json` as the sprint's README asks.

## V37 · Blender in a tab

The studio with Blender working, the scene changing as the chat asks. Shows: Blender online. The page is
`/blender-online/`. Demo mode may not run a real Blender: say in the `.json` which parts are a recording and which are
drawn, and do not say "cloud GPU". Done: `media/V37.mp4` and `media/V37.json` as the sprint's README asks.

## V39 · Play it on your keyboard

Moody makes a page or a card that is an instrument, and the person's own MIDI keyboard plays it
(`moody/skills/studio/SKILL.md`, "Playing a page from a MIDI keyboard"). It works in Chrome and Edge, not in Safari or
on an iPhone or iPad: show a laptop, never a phone. No page on moody.tools names this yet, so cite the skill and
`moody/STUDIO.md` as the source and tell the Launch lead. Done: `media/V39.mp4` and `media/V39.json` as the sprint's
README asks.

## V36 · It remembers what you like

Split chat: a second project opens already knowing the person's taste. Read `STUDIO.md`, Account memory. Show that the
person can read and delete what it learned (Settings, Memory). The only public page that describes it is the privacy
page. Done: `media/V36.mp4` and `media/V36.json` as the sprint's README asks.

## V40 · A song, a cover, and a video in one project

Split chat over the best visualizer that has passed. Done: `media/V40.mp4` and `media/V40.json` as the sprint's README
asks.

## V38 · See the price, then press Generate

Held until #148 is merged or closed: it rewrites the card this shows. Split chat: the video's card with its price in
credits, and closing it without pressing Generate. This is true of videos only. The agent itself never speaks of
prices, so no line of the chat may quote one, and no model is named. Done: `media/V38.mp4` and `media/V38.json` as the
sprint's README asks.
