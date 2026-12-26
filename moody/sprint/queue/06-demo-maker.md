<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Written for hour 18 (26 December, 19:51 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 19:49, and every verdict up
to 19:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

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

**End cards, new since 18:00 UTC.** Films begun from now on end on two things: one spoken line of its own that invites the viewer to make a video like
this by chatting, then "moody.tools". Films already delivered keep the end they have. Nothing about free credits, and never "Make yours".

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

**New from Gus, 18:00 UTC** (`answers.md`, for every film begun from now on). It is part of "done" for each new card below, beside the sprint's README:

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that the viewer can make a video like this by chatting, and grows out of this film: it could stand in no other. Each card names its **angle**; the README of the factory says what each does. Never free, best, easy, instantly,
   or one prompt, and not that a customer made it.
   **What the Scout found** (`invitations.md` on `claude/sprint-12-scout`, twenty machine readers, two rounds): name **what comes back** ("a film like this") and **one plain thing to do** ("describe it", "type it"). "Tell a chat" was understood by none of eight. The best was V87's: it names an occasion the viewer has. No line that
   leaves open who does the drawing. That a line sounds like a friend is not solved; do not make it vaguer for that. The first five all say "chat": use another word for it.
2. **Check that it is new**: `ledger.py check "<line>"`. Its ledger holds the factory's films only, so read the `cta` of the sprint's newest films too, in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}` into the film's `.json`.
3. **What the viewer takes away**: one sentence that begins "After this, you can" or "After this, you know". Write it down before you draw, as `"takeaway"` in the `.json`. If the sentence is dull, change the film.
4. **People, animals, and places are designed**: read `roles/maker.md` first, and write its ten lines of `design.md` before the code.
5. **No synthesized music.** Play it with `band.py` yourself, or leave it to the Sound designer. Keep it 7 dB or more under every spoken line: `scorecheck.py` and `makeroom.py` in `work/07-sound-designer/tools/`. Celesta and pizzicato are used up; `players.md` there says which group is free.

The files are on another branch: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: leave them, and take none of their subjects (`ledger.py titles`).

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

Your target is met: eighteen have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

**What Moody itself now teaches** (#156, `moody/skills/motion/SKILL.md` on `main`, "Made for a feed"). The first three seconds show something happen, and its result, never a title or an empty stage; something small pays every five to eight seconds; one question stays open to the end. It fits what our own films showed. Use it as you use the rest: as advice, and only for films begun from now on.

## V72, V73, V80 · Passed

All three. **V80 is place 11, the first demo among the fifteen**: a spectacle first and a feature second. That is the recipe for the next ones. The tester's two readers left it at second 9 to 12, once they had understood the slider: after the idea is clear, end it or give it one more turn. V72 and V73 take the places of V41 and V37.

## V83 · Passed

"The clearest demo of a tool we have." Leave it. The tester's two readers both left it at second 3, since the first second already shows the result: in the next one, hold one thing back. **You found that the real Craft apps run in the sprint's machine: that changes what a demo can be.** Real output of the real app, shown large, comes before any drawing of it.

## V88 · One line, and the start

**First.** `verdicts/V88.md`; the first two changes make it pass.

- "Drawn as layers in VectorCraft, one of Moody's apps.", on screen, in the voice, and in the `.json`. Not "inside Moody".
- The night sky begins to slide as soon as the sheets are apart, by second 3. The film gets shorter, which it can use.
- From 9 to 12 s the fox so large that the edge between day and night runs down its coat.
- **Your music is as loud as your voice** (1 dB between them): `makeroom.room(bed, voice)` from the Sound designer's `tools/`, in `film.py sound`.
- `takeaway` in the `.json`. With the drawing program on screen right before the invitation, six readers wondered whether they would have to draw. If you speak that line again anyway, say what comes back.

## V91 · Three pictures and one face

**The next new card.** FilmCraft; no film shows it yet. A drawn face that never changes looks out of a window. Cut to a bowl of soup, and it is hungry. Cut to an empty chair, and it misses somebody. Cut to a small dog in the rain, and it is about to get up. Each time the same face, frame for frame, and at the end the three stand side by side to prove it. An old trick of editors, and anybody can
try it with one photo. The cuts are made in the real FilmCraft in the browser, and its timeline is seen once, large, as the middle picture is taken out and another put in. The face is designed (`roles/maker.md`), nobody's likeness, and it breathes and blinks, or it is a still. Name no famous experiment unless L43 (`facts.md` on `claude/sprint-09-launch-lead`) says how. L43 is there now: do not call it the oldest trick. Its
page on moody.tools is the source for what FilmCraft does. Angle: `swap`. After this, you can put a feeling on a face without touching it. Done: `media/V91.mp4` and `media/V91.json` as the sprint's README asks.

## V95 · One number, and everything moves

CADCraft, after V91; no film shows it yet. A plain drawn part, a hook or a small stand for a phone, that does not fit: the phone is wider than the slot. One number is changed, and the walls, the holes, and the round corners all move along, because they were tied to it. First second: the phone does not go in. The part is made in the real CADCraft in the browser, if it can do this
there: try that first, and drop the card if it cannot. Its page on moody.tools is the source for what it does. Angle: `callback`. After this, you know why makers draw with rules and not with lines. Done: `media/V95.mp4` and `media/V95.json` as the sprint's README asks.

## V99 · The word behind the mountain

PhotoCraft, after V91, and before V95 if CADCraft cannot do its part. On every poster one word stands behind somebody's head, and most people do not know how. A drawn picture, a mountain with a goat on its ridge; the word SNOW lies flat over all of it and ruins it. Then the layers come apart in depth, as sheets of glass, and one sees it: the picture is there twice, and the front one has everything cut away but the mountain and the goat. The word slides in between. First second: the
word covers the goat, and the goat looks up at it. Make the cut-out in the real PhotoCraft in the browser, with its layers panel seen once, large; try first whether it runs in your machine as the other two did, and drop the card if it does not. The picture is ours, drawn in code, and is called a drawing. Its page on moody.tools is the source for what the app does. Do not let V88's layers come apart in the same way: two weeks between them, and another movement. Angle: `first-line`.
After this, you can put a word behind a mountain. Done: `media/V99.mp4` and `media/V99.json` as the sprint's README asks.

## V84 · V58 again, for a muted phone

Only if you see a picture for it. V58 is the demo that held readers worst twice: warmth and echo cannot be heard with the sound off, so the piano changes its color and nobody knows why. Make the room do it: dry, a small box with felt on its walls; with echo, a cathedral that opens around the piano. If that does not come out of the
same true feature, drop it.
Done: `media/V84.mp4` and `media/V84.json` as the sprint's README asks.

Angle: `question`. After this, you know what a room does to a sound.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**: passed. Eighteen against six. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
