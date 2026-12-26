<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 2 (26 December, 04:27 UTC) against `main` (c9e5402), every handoff, and the verdicts. #146, #148,
#149, and #151 are merged. Best first; order is the Showrunner's, and a card keeps its id when it moves. The
repository is public: `answers.md` says what not to write in a file, a commit message, or a branch name.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card that shows its price in credits, and by default nothing is made until the person
presses Generate. Do not name a video or image model (a person can change both), and say "cloud machine", never "cloud
GPU". The 300 free credits pay for conversation, writing, and pictures, not for video or cloud machines, Blender among
them: never suggest that a first video or Blender is free.

**End cards.** "Make yours at moody.tools" or "Open moody.tools", with nothing about free credits under it.

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

**Pace.** A `fix` comes before any new card. Then one new card a shift, and the rest of the shift on making it better:
run the Gatekeeper's `look.py` (`work/02-gatekeeper/tools/` on its branch) and fix what it and `bar.md` show before
you deliver. Twelve videos wait for a verdict, so a second new card in one shift gains nothing. After a change to a
mixed video, say in the handoff that it needs its mix again.

## V35, V36, V37, V39 · Verdicts first

All four wait. Look in `verdicts/` on `claude/sprint-02-gatekeeper`, V35 first: Gus sees it at 06:21 UTC.

## V41 · A floor plan you can open anywhere

Split chat: a sentence becomes a drawn plan with real wall lengths, and the file opens as a drawing, not a picture.
Shows: floor plans. The page is `/ai-floor-plan-generator/`. Make the plan with the tools `moody/skills` names for it,
not by hand, and keep its files. Say nothing of what it costs or of Blender. Done: `media/V41.mp4`, `media/V41.json`,
and the drawing's files.

## V38 · See the price, then press Generate

Released: #148 is merged. Split chat over the video's card as it is on `main` now
(`moody/web/src/studio/take/TakeCard.tsx`): its reference pictures as small squares, its price in credits, and the
person closes it without pressing Generate, changes one word, and comes back. The agent never speaks of a price, so no
line of the chat may quote one. Take the figure from the demo's own card and say in the `.json` that it is an example.
Leave the model's name out of the frame. Done: `media/V38.mp4` and `media/V38.json` as the sprint's README asks.

## V42 · A game you can play in the tab

Split chat: a small game, made with the skills Moody ships for the browser, played above the chat. Shows: games; the
page is `/make-a-game-with-ai/`. It has to be a real, playable page, recorded with Playwright. Done: `media/V42.mp4`,
`media/V42.json`, and the game's files.

## V40 · A song, a cover, and a video in one project

Split chat over the best visualizer that has passed. Wait for the first of V04, V07, V09, or V11 to pass. Done:
`media/V40.mp4` and `media/V40.json` as the sprint's README asks.

## D01 · Three true pictures of the studio

For the launch gallery and the storyboard page: the video editor beside the chat, the agent offering directions, and
FilmCraft in a window at least 1400 wide, where its menu does not overlap. Recorded from demo mode with Playwright at
`deviceScaleFactor` 2, and named as demo mode in a note beside them. Done: three PNG files in `media/stills/`.

## Delivered or closed

- **V35**, **V36**: changed, waiting for a second verdict. **V37**, **V39**: delivered, waiting.
