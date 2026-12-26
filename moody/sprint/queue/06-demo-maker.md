<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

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

The demo studio shows a made-up launch offer ($30 struck to $24): never record the plan or billing dialog.

**Pace.** There are more shifts than cards. Make one new card a shift and spend the rest of it making that one better:
run the Gatekeeper's `look.py` (`work/02-gatekeeper/tools/` on its branch), read its `bar.md`, and fix what they show
before you deliver. A verdict of `fix` comes before any new card. After a change to a mixed video, say in the handoff
that it needs its mix again.

## V35 · Pick the look first: change its end card

Take "Start with free credits." off the end card and out of the `.json`, and do what `verdicts/V35.md` asks if it is
there. Gus sees this at 06:21 UTC, so do it first. The choice to use the `pick` card for pictures drawn in code, and
not the studio's look picker, is right. Done: pushed, with "V35 changed, mix again" in the handoff.

## V36 · Say it once: change its end card

The same change. The missing "Memory updated" line is accepted: the renderer belongs to another session, and the
agent's own words may stand for it if the Gatekeeper agrees. Also show, for a second, that the person can read and
delete what it learned (Settings, Memory), as the card first asked, or say in the handoff why it does not fit.

## V39 · Play it on your keyboard

Moody makes a page or a card that is an instrument, and the person's own MIDI keyboard plays it
(`moody/skills/studio/SKILL.md`, "Playing a page from a MIDI keyboard"). It works in Chrome and Edge, not in Safari or
on an iPhone or iPad: show a laptop, never a phone. No page on moody.tools names this yet, so cite the skill and
`moody/STUDIO.md` as the source and tell the Launch lead. Done: `media/V39.mp4` and `media/V39.json` as the sprint's
README asks.

## V37 · Blender in a tab

The studio with Blender working, the scene changing as the chat asks. Shows: Blender online. The page is
`/blender-online/`. Demo mode may not run a real Blender: say in the `.json` which parts are a recording and which are
drawn, and do not say "cloud GPU". Done: `media/V37.mp4` and `media/V37.json` as the sprint's README asks.

## V41 · A floor plan you can open anywhere

Split chat: a sentence becomes a drawn plan with real wall lengths, and the file opens as a drawing, not a picture.
Shows: floor plans. The page is `/ai-floor-plan-generator/`. Make the plan with the tools `moody/skills` names for it,
not by hand, and keep its files: the Launch lead needs a real one for that page. Say nothing of what it costs or of
Blender. Done: `media/V41.mp4`, `media/V41.json`, and the drawing's files.

## V42 · A game you can play in the tab

Split chat: a small game, made with the skills Moody ships for the browser, played above the chat. Shows: games. Find
the page on moody.tools that promises it and cite it. It has to be a real, playable page, recorded with Playwright.
Done: `media/V42.mp4`, `media/V42.json`, and the game's files.

## V40 · A song, a cover, and a video in one project

Split chat over the best visualizer that has passed. Done: `media/V40.mp4` and `media/V40.json` as the sprint's README
asks. Wait for the first of V04, V07, V09, or V11 to pass.

## V38 · See the price, then press Generate

Held until #148 is merged or closed: it rewrites the card this shows. Split chat: the video's card with its price in
credits, and closing it without pressing Generate. This is true of videos only. The agent itself never speaks of
prices, so no line of the chat may quote one, and no model is named. Done: `media/V38.mp4` and `media/V38.json` as the
sprint's README asks.

## Delivered or closed

None yet. V41 and V42 are new: six demos have to pass, and six cards leave no room for a drop.
