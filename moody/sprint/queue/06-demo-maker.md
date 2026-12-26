<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 12 (26 December, 14:35 UTC) against `main` (42d2f06), the handoffs up to 13:57, and every verdict up
to 13:33. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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
machine time need a plan; credits can be added only beside one, so do not say "or added credits". A motion-graphics video still opens the Cut Room, and so still needs a plan.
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

**What sent twenty-nine of the first thirty-four back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Two more, from the last verdicts.** The picture says the claim best when it carries a mark for it: a gap, an old level, a
distance. And say each thing on the moment it can be seen, above all the line that tells the viewer to look.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

Your target is met: twelve have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #154, scheduled tasks, is still open: do not show it.

## V58 · The verdict first

It is with the Gatekeeper. A `fix` comes before a new card.

## V59 · The price, and what it bought

A new version of V38, the weakest. The price is seen, the length is changed, Generate is pressed, and then the five seconds fill the whole
screen. They have to be drawn in code, and the film says that the sequence is an illustration. Done: `media/V59.mp4` and `media/V59.json` as
the sprint's README asks. It takes V38's place.

## V72 · The sentence that becomes a flat

A new version of V41. In the scroll test it lost people first of all: a drawing and a chat log, gone within a second (`t18.md` on `claude/sprint-11-new-user-tester`). Do what V57 did: the whole screen, no chat. A sentence describes
a flat, large, on the bare sheet; each word it names turns into its room, with walls, doors, and sizes drawn on, and at the end the paper is a plan that somebody could build from. Same drawing (`media/V41-drawing/`), same claims and
sources, same care about what is a recording and what is not. First second: a word is already turning into walls. Shows: floor plans. Done: `media/V72.mp4` and `media/V72.json` as the sprint's README asks. It takes V41's place.

## V73 · The table that puts itself together

A new version of V37, second from last in the same test: a still table over a chat panel, while its best moment, the legs flying together, waits until second 3. Full frame, no chat: begin with the legs in the air, then each spoken wish
changes the table under the viewer's eyes, a round top, evening light, a vase. The same scene and sources; the wishes are heard and stand on screen as words, so that nobody takes it for a slide show. Shows: Blender online. Done: `media/V73.mp4` and
`media/V73.json` as the sprint's README asks. It takes V37's place.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**: passed. Twelve against six. **D01** and **D02**: passed.
- No new split chats. **V57** is the only demo in or near the first fifteen, and it has none. V58 to V73 replace four weak films and do not count twice.
