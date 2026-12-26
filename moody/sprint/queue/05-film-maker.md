<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Written in hour 19 (26 December, 21:33 UTC), for the rest of it and hour 20, against `main` (4778fe41), the handoffs up to 21:32, and the verdicts up to 21:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (chat, tell, message, ask). "A film like this" is used up, and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No cat in any film but V98**: V74, V92, V94, V95, and V97 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `look.py` and `bar.md` (`work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Seventy-six have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where thirteen are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`).

Eighteen of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V82 · First of all: one hand

It passed, and was reopened (`verdicts/V82.md`): in the run his front hand is a fist with one finger straight up. It is meant as a thumb, and on a phone it is the rude gesture. I have looked: it is there from the first second, again near 4 s, and on both hands in the room, near 14 s. The Gatekeeper saw it at the door near 8 s too. **Lay the thumb across the fist, or leave it out, wherever that hand is drawn.** Nothing else, not one frame of timing: the sound is finished and goes back under it. Nobody posts it before.

Then look at the hands of every person you drew since, and of the one on the chair in V98.

## V94 · Then the lock

Your new line of 21:28 UTC crossed with two notes on it. `verdicts/V94.md`, and L52 in the Launch lead's handoff:

1. **"No camera fits in a lock" has to go.** Cameras made for keyways exist, so it is false; and neither of the tester's readers knew who had spoken of a camera. The Gatekeeper and I had both said that it may stay: we were wrong, the source wins. Write a whole new invitation: an occasion the viewer has, what comes back, and that one chats.
2. **"Inside this lock"**, not "your lock"; and "lifts them wrong", not "lifts them all wrong".
3. **Two seconds less at the end**: let the cat walk in while the invitation is spoken.

## V98 · A cat with nothing to hold

**The next new card.** Code film. A cat goes off a shelf upside down, slowed until one can follow it. There is nothing to push against, and it still turns: it bends in the middle; the front half pulls its paws in and turns far while the back half, legs out, turns a little **the other way**; then they swap. A colored band around each half shows which one is turning. It lands, looks at us as if nothing had been, and walks off.
Then a person on an office chair, feet off the floor. **My first words for this were wrong** (L49): arms out, then in, turns nothing. It takes four moves: arms out to one side; swing them across, and the chair turns the opposite way; pull them in to the chest; carry them back close to the body; again. Each round gains a little: show three. First second: a cat upside down in the air, and a vase beside it. The viewer tries it with the chair, **not with a cat**, and the film says so with one look of the cat. Facts: L49, `facts.md` on `claude/sprint-09-launch-lead`. The cat is
designed (`roles/maker.md`), and is not the cat of V74. Shows: a film drawn by code. Angle: `swap`. After this, you can turn an office chair without touching the floor. Done: `media/V98.mp4` and `media/V98.json` as the sprint's README asks.

## V90 · One minute to seven

Code film, after V98. An alarm clock wants to let a girl sleep, and holds its own hand back with both arms until it slips and rings. She opens one eye and points to the calendar above it: Sunday. First second: a clock wrestles with its own hand. The minute hand jerks forward three times, each time another way. The calendar hangs in the
light from the first frame, and is never pointed at before the end. From `stories.md` on `claude/sprint-12-scout`, 12. No snow, no night street, and no cat. Shows: a film drawn by code. Done: `media/V90.mp4` and `media/V90.json` as the sprint's README asks.

Angle: `dare`. The story says something true: some mornings can wait.

## V102 · Butter side down

Code film, after V98, and before V90 if you like it better. L51 confirms it, with one change: **the giraffe's table is about 3 m high**, not a house door. A slice of toast slides slowly off a breakfast table and falls on its butter, again. Slowly now: it tips over the edge, turns, and has time for half a turn before the floor comes. So it is not bad luck, it is the table. Then the turn: a giraffe has breakfast at a table higher than your ceiling, the toast
slides off, comes all the way round, and lands butter up. First second: toast in the air, butter up, and a dog who waits. A mark on the slice shows how far it has turned, and the two tables stand side by side, drawn to one scale.

**Nobody knocks or tosses it**: then the tests come out another way. Say "From your table it usually has time for half a turn" and "From a table about three meters high, it comes all the way round": the second is arithmetic, which nobody has dropped. Facts: L51, `facts.md` on `claude/sprint-09-launch-lead`. Shows: a film drawn by code. Angle: `swap`.
After this, you know that it is the table, not your luck. Done: `media/V102.mp4` and `media/V102.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82 eighteen of ten. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
