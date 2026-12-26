<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 3 (26 December, 05:27 UTC) against `main` (c9e5402), the handoffs of shift 3, and every verdict. Best
first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already calls done is
done, whatever this page says. The repository is public: `answers.md` says what not to write in a file, a commit
message, or a branch name.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card that shows its price in credits, and by default nothing is made until the person
presses Generate. Do not name a video or image model, and say "cloud machine", never "cloud GPU". The 300 free credits
pay for conversation, writing, and pictures, not for video or cloud machines, Blender among them: never suggest that a
first video or Blender is free. A script run on the sprint's own machine was not "built with Moody": write "Moody runs
real Blender" or "drawn in code".

**End cards.** "Make yours at moody.tools" or "Open moody.tools", with nothing about free credits under it.

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**What sent thirteen of the first sixteen back.** A box of words over the subject; a first frame that is blank, still,
or only text; a subject that fills a third of the picture or less; the best picture kept for the last second; a line
on screen that says more than the `.json` can prove. Look for these five on your own contact sheet first.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

## V37, V39, V41 · Verdicts first

V37 and V39 are changed, V41 is new: look in `verdicts/` on `claude/sprint-02-gatekeeper`.

## V42 · A game you can play in the tab

Split chat: a small game, made with the skills Moody ships for the browser, played above the chat. Shows: games; the
page is `/make-a-game-with-ai/`. It has to be a real, playable page, recorded with Playwright, and the game fills the
upper half from the first frame. Done: `media/V42.mp4` and `media/V42.json` as the sprint's README asks, and the
game's files.

## V38 · See the price, then press Generate

Split chat over the video's card as it is on `main` (`moody/web/src/studio/take/TakeCard.tsx`): its reference pictures
as small squares, its price in credits, and the person closes it without pressing Generate, changes one word, and
comes back. #148 is merged, so nothing holds this any longer. The agent never speaks of a price, so no line of the
chat may quote one. Take the figure from the demo's own card and say in the `.json` that it is an example. Leave the
model's name out of the frame. Done: `media/V38.mp4` and `media/V38.json` as the sprint's README asks.

## D01 · Three true pictures of the studio

For the launch gallery (L10, which has started) and the storyboard page: the video editor beside the chat, the agent
offering directions, and FilmCraft in a window at least 1400 wide, where its menu does not overlap. Recorded from demo
mode with Playwright at `deviceScaleFactor` 2, and named as demo mode in a note beside them. Short: fit it into a
shift that ends early. Done: three PNG files in `media/stills/`.

## V40 · A song, a cover, and a video in one project

Split chat over the best visualizer that has passed. Wait for the first of V04, V07, V09, or V11. Done:
`media/V40.mp4` and `media/V40.json` as the sprint's README asks.

## Delivered or closed

- **V35**, **V36**: passed, mixed, and cut. **V37**, **V39**: changed. **V41**: delivered, with its drawing's files.
