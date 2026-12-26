<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 5 (26 December, 07:27 UTC) against `main` (22415d1), the handoffs of shift 5, and every verdict up to
06:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". The 300 free credits pay for
conversation, writing, and pictures, not for video or cloud machines. Blender and the motion styles run on one: never
suggest that a first video, a motion-graphics video, or Blender is free. Pull request #155 would change this (one short
video, some Blender): until Gus has merged it and it is live, write nothing from it. A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account cannot do; leave it on what is already rendered, and do not write it again.

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**What sent eighteen of the first twenty-three back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

Five of your six have passed, V42 waits, and V38 came back. From here on, only what a stranger would stop for.

**Two pull requests change what you record.** #155 replaces the stand-in figure of the game program and gives a new
account more; #154 adds scheduled tasks. Make no second game video, and show neither until Gus has merged it.

## D01 · Four true pictures of the studio

First, before the `fix` as well, this once: it has waited two shifts, the launch gallery has no real picture of the
studio, and two film pages need one. The video editor beside the chat; the agent offering directions; a storyboard; and
FilmCraft in a window at least 1400 wide, where its menu does not overlap. Recorded from demo mode with Playwright at
`deviceScaleFactor` 2, and named as demo mode in a note beside them. No plan or billing dialog, no balance, and no
question before a machine starts. Done: four PNG files in `media/stills/`, in half a shift.

## V38 · One more try

`verdicts/V38.md` on `claude/sprint-02-gatekeeper`: open on the big Generate button with its example price, cut the part
about leaving and coming back, and show the card at least a third larger. It is dropped if the price is not on screen in
the first second. The price must still be shown on the opened card, as `main` has it.

## V40 · A song, a cover, and a video in one project

Released: split chat over V04, which passed. Done: `media/V40.mp4` and `media/V40.json` as the sprint's README asks.

## V31 · From a cube to a chair

Blender: every modeling step on screen, ending on a turntable. Large in the frame from the first second. You have
built one table in Blender already. No line may say that it was built with Moody. Shows: modeling you can watch. Done:
`media/V31.mp4` and `media/V31.json` as the sprint's README asks.

## Delivered or closed

- **V35**, **V36**, **V37**, **V39**, **V41**: passed, mixed, and cut.
- **V42**: delivered, waiting for its verdict.
