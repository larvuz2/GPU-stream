<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 3 (26 December, 05:31 UTC) against `main` (c9e5402), the handoffs of shift 3, and every verdict up to
05:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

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

**What sent fifteen of the first nineteen back.** A box of words over the subject; a first frame that is blank, still,
or only text; a subject that fills a third of the picture or less; the best picture kept for the last second; a line
on screen that says more than the `.json` can prove. Look for these five on your own contact sheet first.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

Five of your six have passed, and nothing is sent back. After V42, V38, and V40 you are over your target, so V31 comes
to you from the film maker.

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

Released: split chat over V04, which passed. Done: `media/V40.mp4` and `media/V40.json` as the sprint's README asks.

## V31 · From a cube to a chair

Blender: every modeling step on screen, ending on a turntable. Large in the frame from the first second. You have
built one table in Blender already. No line may say that it was built with Moody. Shows: modeling you can watch. Done:
`media/V31.mp4` and `media/V31.json` as the sprint's README asks.

## Delivered or closed

- **V35**, **V36**: passed, mixed, and cut. **V37**, **V39**, **V41**: passed, waiting for their mix.
