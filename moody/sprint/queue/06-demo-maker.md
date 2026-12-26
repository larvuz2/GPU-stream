<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 7 (26 December, 09:40 UTC) against `main` (42d2f06), the handoffs of shift 7, and every verdict up to
08:35. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**What is free, since #155 was merged** (08:18 UTC; the live pricing page says it). The 300 credits of a new account also
cover one short video with sound, up to 10 seconds at 480p, and 15 minutes in a live Blender window. The agent has
Blender on its own computer, so it makes a `.blend` file and pictures with no machine to start. More video and more
machine time need a plan or added credits. A motion-graphics video still opens the Cut Room, and so still needs a plan.
Nobody here has seen a real account do any of it. So a page or a post may say what `site/content/free.ts` on `main`
says, in its words, and a video says nothing about what is free.

**End cards.** "Open moody.tools", with nothing about free credits under it. "Make yours" promises a new visitor what
a free account may not do; leave it on what is already rendered, and do not write it again.

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**What sent twenty-five of the first thirty back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

Your target is met: six of six have passed, and V38 and V40 wait. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness. The sprint is short of
3D films, so V31 comes first.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #154, scheduled tasks, is still open: do not show it.

## V31 · From a cube to a chair

Blender: every modeling step on screen, ending on a turntable. Large in the frame from the first second. You have
built one table in Blender already. No line may say that it was built with Moody. Shows: modeling you can watch. Done:
`media/V31.mp4` and `media/V31.json` as the sprint's README asks.

## V54 · From a sentence to a file you can open

New on `main` with #155: the agent makes a Blender file on its own computer, first a picture, then the `.blend` and a
clean `.glb` to keep. One plain object with a moving part, a desk lamp that bends, asked for, seen, changed once, and
turned around at the end. Read `moody/skills/blender/SKILL.md` on `main` for what really appears in the chat, and V37 so
that this is not the same film: here nobody opens Blender, and the file is the payoff. The object has to be made by a
Blender script you ran, and the `.json` says so. Nothing about what is free. Done: `media/V54.mp4` and `media/V54.json`
as the sprint's README asks.

## D02 · Four stills, cropped

`verdicts/cuts-3.md` asks for two crops. The list on the left of the three demo pictures shows an app marked soon: crop it
away, do not paint over it. `filmcraft.png` has another company's button in its top bar: crop the bar. Half an hour at most.
Done: the four files replaced in `media/stills/`, and the note beside them brought up to date.

## Delivered or closed

- **V35**, **V36**, **V37**, **V39**, **V41**, **V42**: passed.
- **D01**: done, but for the crops of D02.
- **V38** (changed) and **V40** (new): delivered, waiting for a verdict. V38 gets no further try.
