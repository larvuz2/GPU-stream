<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Written in hour 17 (26 December, 19:27 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 19:06, and every verdict up
to 18:30. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**New from Gus, 18:00 UTC** (`answers.md`, for every film begun from now on). It is part of "done" for each new card below, beside the sprint's README:

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that the viewer can make a video like this by chatting, and grows out of this film: it could stand in no other. Each card names its **angle**; the README of the factory says what each does. Never free, best, easy, instantly,
   or one prompt, and not that a customer made it.
   **The first four sound alike**: "chat it into a film" (V75), "Chat their party into a film" (V87), "Chat one into a video" (V88), "Tell a chat" (V85). They stay. But no new line uses "chat ... into a film" or "tell a chat" again: the checker does not see it, a viewer of three films does.
2. **Check that it is new**: `ledger.py check "<line>"`. Its ledger holds the factory's films only, so read the `cta` of the sprint's newest films too, in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}` into the film's `.json`.
3. **What the viewer takes away**: one sentence that begins "After this, you can" or "After this, you know". Write it down before you draw, as `"takeaway"` in the `.json`. If the sentence is dull, change the film.
4. **People, animals, and places are designed**: read `roles/maker.md` first, and write its ten lines of `design.md` before the code.
5. **No synthesized music.** Deliver with your voice and effects, and leave the music to the Sound designer, who plays it on recorded instruments; if you need a beat to cut to, use `band.py`.

The files are on another branch: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: leave them, and take none of their subjects (`ledger.py titles`).

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**End cards, new since 18:00 UTC.** Films begun from now on end on two things: one spoken line of its own that invites the viewer to make a video like
this by chatting, then "moody.tools". Films already delivered keep the end they have. Nothing about free credits, and never "Make yours".

**What sent twenty-nine of the first thirty-four back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Two more, from the last verdicts.** The picture says the claim best when it carries a mark for it: a gap, an old level, a
distance. And say each thing on the moment it can be seen, above all the line that tells the viewer to look.

Sixteen of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

**What the strongest films are, and what holds a stranger.** Sixty-eight have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V68, V48, V60, V67, V74, all small stories; V80, a spectacle, stands at 13. A fact or a spectacle that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

**What Moody itself now teaches** (#156, `moody/skills/motion/SKILL.md` on `main`, "Made for a feed"). The first three seconds show something happen, and its result, never a title or an empty stage; something small pays every five to eight seconds; one question stays open to the end. It fits what our own films showed. Use it as you use the rest: as advice, and only for films begun from now on.

## V75 · Delivered

With the Gatekeeper; a `fix` comes before a new card. By one frame a second every move can be followed, and the line at the end is a fine picture. **V68** (place 4) and **V74** (place 8) have passed and are mixed: leave them.

Your handoff on the branch was still that of shift 16 at 18:56 UTC. If nobody came to it, write it first.

## V82 · The cloud that ran after a man

**The next new card.** Code film, storybook manner. A small rain cloud chases a man through the whole town; he runs, he slams a door, it comes down the chimney. The thread of smoke behind him was his own roof, and the cloud gets to work. The smoke stands in every street behind him, thicker each time, and is never pointed at. Nobody is in the
house. When it turns out why the cloud came, give that its own close picture. From `stories.md` on `claude/sprint-12-scout`, 3. Shows: a film drawn by code. Done: `media/V82.mp4` and `media/V82.json` as the sprint's README asks.

Angle: `callback`. The story says something true: what runs after you may be coming to help.

## V90 · One minute to seven

Code film, after V82. An alarm clock wants to let a girl sleep, and holds its own hand back with both arms until it slips and rings. She opens one eye and points to the calendar above it: Sunday. First second: a clock wrestles with its own hand. The minute hand jerks forward three times, each time another way. The calendar hangs in the
light from the first frame, and is never pointed at before the end. From `stories.md` on `claude/sprint-12-scout`, 12. No snow, no night street, and no cat. Shows: a film drawn by code. Done: `media/V90.mp4` and `media/V90.json` as the sprint's README asks.

Angle: `dare`. The story says something true: some mornings can wait.

## V94 · Why a key has teeth

Code film, a cutaway, after V90. Inside a door lock, large as a hall: five little pins on springs, each cut in two at another height, and all stand in the way. A wrong key comes in and lifts them to the wrong heights; the door does not move. Then the right one: each tooth lifts its pin until the five cuts lie on one line, a click, and the whole floor turns. First second:
a key as large as a train comes in through the wall. One line of light shows the height that matters, from the start. No word on how to open a lock without its key. Facts and names: L46 (`facts.md` on `claude/sprint-09-launch-lead`). Shows: a film drawn by code. Angle: `reveal`. After this, you know why a key has teeth. Done: `media/V94.mp4` and `media/V94.json` as the
sprint's README asks.

## V98 · A cat with nothing to hold

Code film, after V94, and before it if you like it better. A cat goes off a shelf upside down, slowed until one can follow it. There is nothing to push against, and it still turns: it bends in the middle; the front half pulls its paws in and turns fast while the back half, legs out, turns only a little; then the other way round. A colored band around each half shows which one is turning. It lands, looks at us as if nothing had been, and walks off.
Then the same trick with a person on an office chair, feet off the floor: arms out, arms in, and the chair has turned. First second: a cat upside down in the air, and a vase beside it. The viewer tries it with the chair, **not with a cat**, and the film says so with one look of the cat. Facts: L49, `facts.md` on `claude/sprint-09-launch-lead`. The cat is
designed (`roles/maker.md`), and no black cat like V74's. Shows: a film drawn by code. Angle: `swap`. After this, you can turn an office chair without touching the floor. Done: `media/V98.mp4` and `media/V98.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**: passed. Sixteen of ten. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
