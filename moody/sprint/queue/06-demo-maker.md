<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Checked at hour 10 (26 December, 12:35 UTC) against `main` (42d2f06), the handoffs up to that minute, and every verdict up
to 11:36. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

Your target is met: nine have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #154, scheduled tasks, is still open: do not show it.

## V31 · Two changes, and it passes

`verdicts/V31.md`: the step names in one spot that the chair never reaches, and the chair's feet above the logo on the last card. Do the third as well, since you render anyway: the walnut stands
still for half a second before the turn. Start the render early.

## V57 · The verdict first

It is with the Gatekeeper. A `fix` comes before a new card.

## V56 · The logo that never blurs

A bakery's mark draws itself as curves with their handles; then the camera
goes into one edge of it, further and further, and the edge stays sharp, until it pulls back and the mark is a stamp on a paper bag
and a sign over a door. An invented name, no real company's mark. Shows: logos as real vectors. The source is
[the page](https://moody.tools/ai-logo-generator/), read live at 10:28 UTC: SVG, PDF, and PNG files that stay sharp at any size. Draw it in code, and do not
show an app's window you have not recorded. Done: `media/V56.mp4` and `media/V56.json` as the sprint's README asks.

## V58 · The keyboard, large

A new version of V39, the second weakest film that passed; it shows something no other film shows. The keys and the falling notes fill the upper half,
with no browser window around them, and the notes are thick and bright. Same feature, same sources, same care with words. Done: `media/V58.mp4`
and `media/V58.json` as the sprint's README asks. It takes V39's place and does not count twice.

## V59 · The price, and what it bought

A new version of V38, the weakest. The price is seen, the length is changed, Generate is pressed, and then the five seconds fill the whole
screen. They have to be drawn in code, and the film says that the sequence is an illustration. Done: `media/V59.mp4` and `media/V59.json` as
the sprint's README asks. It takes V38's place.

## Delivered or closed

- **V35** to **V39**, **V41**, **V42**: passed.
- **V40**: passed. **D01** and **D02**: passed.
- **V54**: passed. **V57**: delivered, and a film without a chat, which is the right direction.
