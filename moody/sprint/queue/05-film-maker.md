<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Written in hour 20 (26 December, 22:35 UTC), for the rest of it and for hour 21, against `main` (4778fe41), the handoffs up to 22:29, and the verdicts of 22:29. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (chat, tell, message, ask). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **New at 22:35 UTC, from the tester (`t37.md`): both readers understood every offer, and neither knew what "a chat" is or where it is.** So let "moody.tools" come on while the invitation still stands on screen, in the same picture, close under it, and let the voice go on to it without a pause. A question typed alone gets an answer, not a film: the line has to ask for a film, a cartoon, or a video.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `look.py` and `bar.md` (`work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Eighty-one have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`).

Nineteen of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V98 · Three changes, two of them needed

`verdicts/V98.md`: about place 8 with them. First, before any new card:

1. **The blink is broken.** When the cat shuts its eyes, both turn into black disks, like sunglasses: at 2.5, 8.3, and 12.5 s, and near 24 s in the chair scene. Closed eyes are the color of the fur, with one dark line.
2. **The cat in the chair scene floats:** bring its shadow up to the paws.
3. **The red and the green thing in the hands:** say what they are, "a bottle in each hand", or leave the hands empty. With bottles the chair turns further, and that is worth saying to somebody who will try it.

## V82, V94 · Passed

V82 keeps place 4, and its final sound is under your new picture. V94 is next in line. Three verdicts in one shift: well done.

## V90 · One minute to seven

Code film, after V102. An alarm clock wants to let a girl sleep, and holds its own hand back with both arms until it slips and rings. She opens one eye and points to the calendar above it: Sunday. First second: a clock wrestles with its own hand. The minute hand jerks forward three times, each time another way. The calendar hangs in the
light from the first frame, and is never pointed at before the end. From `stories.md` on `claude/sprint-12-scout`, 12. No snow, no night street, and no cat. Shows: a film drawn by code. Done: `media/V90.mp4` and `media/V90.json` as the sprint's README asks.

Angle: `dare`. The story says something true: some mornings can wait.

## V102 · Butter side down

**The next new card.** Code film. L51 confirms it, with one change: **the giraffe's table is about 3 m high**, not a house door. A slice of toast slides slowly off a breakfast table and falls on its butter, again. Slowly now: it tips over the edge, turns, and has time for half a turn before the floor comes. So it is not bad luck, it is the table. Then the turn: a giraffe has breakfast at a table higher than your ceiling, the toast
slides off, comes all the way round, and lands butter up. First second: toast in the air, butter up, and a dog who waits. A mark on the slice shows how far it has turned, and the two tables stand side by side, drawn to one scale.

**Nobody knocks or tosses it**: then the tests come out another way. Say "From your table it usually has time for half a turn" and "From a table about three meters high, it comes all the way round": the second is arithmetic, which nobody has dropped. Facts: L51, `facts.md` on `claude/sprint-09-launch-lead`. Shows: a film drawn by code. Angle: `swap`.
After this, you know that it is the table, not your luck. Done: `media/V102.mp4` and `media/V102.json` as the sprint's README asks.

## V105 · Try to break it in two

Code film, after V102 or V90. A cook takes one dry spaghetti by its two ends, bends it, and it breaks: into three. Another one: four, and a splinter sticks in the hat. The cook tries it slower, tries it with a stern look, and never gets two halves. Then slowly: the first crack lets the ends go, they spring straight, and the shake that runs back through them bends the rest further, until it cracks as well. **The way to get two is a machine's:** "In a lab, with a machine, a hard twist first gives two." A small, serious machine beside the desperate cook is a good last joke; nobody is asked to try that part (L55).
First second: a snap, and three pieces in the air. A mark runs along the stick and shows where the shake is. The film gives the viewer something to try at dinner. Facts: L55, `facts.md` on `claude/sprint-09-launch-lead`: it is there. "Almost never", not "never". The ends that spring straight are the two new ones at the crack, not those in the hands. What the viewer tries at dinner is the plain bend: count the pieces. One designed cook, two designed hands, each looked at large. No cat. Shows: a film drawn by code. Angle: `dare`.
After this, you know why spaghetti does not break in two. Done: `media/V105.mp4` and `media/V105.json` as the sprint's README asks.

## V110 · The sea in the mug

Code film, after V105 or V90. A child far from any coast holds a shell to the ear and hears the sea; behind the child the wall opens and there it is, with waves. The brother has no shell and takes his mug: the same sea. So where does it come from? Out of the kitchen: the fridge, the street, somebody's steps go into the hollow, and it makes some of them louder than others. In a room full of snow-quiet the shell has nothing to say. First second: a wave breaks out of a shell. Draw the sounds of the room as small things that walk in, and only a few come out large.
**It must work with the sound off**, and with it on the hum has to be there. It is not the blood in one's ears, as many say: only if L58 confirms that. The film gives the viewer something to try with a mug. Facts: L58, `facts.md` on `claude/sprint-09-launch-lead`. No cat. Shows: a film drawn by code. Angle: `swap`. After this, you can hear the sea in a mug, and know why. Done: `media/V110.mp4` and `media/V110.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82 and V94 nineteen of ten. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
