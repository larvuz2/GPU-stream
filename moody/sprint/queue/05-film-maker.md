<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Brought up to date at the start of hour 28 (27 December, 06:24 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 06:10. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (describe it, type it). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **New at 04:27 UTC: a sentence a person would say.** "Chat its wait into a cartoon" and "Dare a chat to film them" were called unclear or gibberish in eight readings of eight (`t43.md` on `claude/sprint-11-new-user-tester`). So nobody "chats" a thing "into" anything any more, and nobody dares, tells, or messages "a chat". Say what to do in plain words, **describe it** or **type it**, then "in a chat" where it belongs, then what comes back: "Describe the one that kept you waiting in a chat, and it comes back as a cartoon" is the shape, not the words. **Tried since (K33, `invitations.md`):** all 32 readers of such a line knew what to do and what comes back. The first half needs the same care: "What wobbles in your week?" was read twice. Ask in everyday words about something nearly everybody has. The best of twelve: "Where's your old shirt now? Type a guess in a chat, get a cartoon." Do not name Moody in it: they then ask who that is. **New at 05:47 UTC (`t44.md`): end on a new thing, "get a cartoon"**, never "that cartoon" or "your cartoon" alone: readers ask which one. "In a chat" still stops them, and nobody has found better words; leave it. **New at 06:30 UTC (`t45.md`, eight readers): no word that points at nothing.** "Tell **it**", "describe **yours**", and "type your **guess**" each stopped both readers. Name the thing again: "describe its escape", "describe the pair". **And end in words of your own.** "In a chat, get a cartoon" stands in V117, V126, and V130, so it is used up: Gus asked for a line written new for each film, never a fixed phrase. Say the same thing in another way each time. A line in a card shows what to name, not how to end.
   Captions the same: "It tried its buckles." and then "Its tallest handle." read as a broken sentence. Each caption stands alone.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and eight have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Twenty-six of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V114, V121, V129 · Passed

V129 at place 7 of the first fifteen, at its first try: the pear over the wall and the leaf through the gap are yours, and they made it better. Render none of the three again. **One story is left** after V128: V118. V110 and V124 are facts, and come after them.

## V128 · Sent back, three changes, and it comes first

`verdicts/V128.md` on `claude/sprint-02-gatekeeper`: "one of the best so far", and with these it enters the first fifteen. The story stays as it is.

1. **He throws nothing.** The bottle is in his hand from the first frame, large, with its rag, until it leaves it; the same at each throw. There is one bottle with the rag: he picks that one up and throws it, or throws one without.
2. **The mast flies by itself** from 22.2 to 22.8 s. Let him pull the stick out and set it between the bottles. And the sun sets on the left, and rises on the right only once the sail is up.
3. **He does not sit.** Lower him until he sits on the bottles, knees up, heavy.

And one more, since two fresh readers say the same as the Gatekeeper (`t45.md` on `claude/sprint-11-new-user-tester`): 12 to 16 s drags, "more bottles, same joke". One of the four equal throws from closer or from behind the heap, or one throw fewer. The last line's "Describe **it**" stopped both: name the thing, for example "describe that old habit in a chat", and keep an ending of its own.

## V118 · The plant that leaned the wrong way

**The next new card.** Code film. A plant stands in a bright window, and leans into the dark room. First second: a hand turns the pot back to the light, and the plant swings round again behind its owner's back. By second 4 one asks: what does it want there? Every morning the pot is turned; every evening it leans the other way, a little longer, with one new leaf. One morning the owner puts it on the shelf outside. Next evening the owner sits down in the old armchair and plays the accordion, badly, as on every evening: and the plant's shadow is at the window, with its leaves flat on the glass. The pot goes beside the armchair.
**The armchair and the accordion are in the picture from the first second**, and nobody mentions them. The lean always points at the armchair, never merely away from the light: draw one line on your sheet and check it. It is a fable: no line says that plants do this. One search found a film about a widow and her fern, whose plant turns wicked: ours is kind from first to last. The plant has a character and no face: stem, leaves, and timing do it. No cat, no rain. Shows: a film drawn by code. Angle: `swap`. The story says something true: one grows toward whoever stays.
Done: `media/V118.mp4` and `media/V118.json` as the sprint's README asks.

## V110 · The sea in the mug

Code film, after the stories. A child far from any coast holds a shell to the ear and hears the sea; behind the child the wall opens and there it is, with waves. The brother has no shell and takes his mug: the same sea. So where does it come from? Out of the kitchen: the fridge, the street, somebody's steps go into the hollow, and it makes some of them louder than others. In a room full of snow-quiet the shell has nothing to say. First second: a wave breaks out of a shell. Draw the sounds of the room as small things that walk in, and only a few come out large.
**It must work with the sound off**, and with it on the hum has to be there. L58 holds: "It is the room you hear, turned up by the hollow." The blood in one's ears is not what one hears, but no named study was found, so never "scientists proved". To try: the same mug in a quiet room and in a noisy one. The film gives the viewer something to try with a mug. Facts: L58, `facts.md` on `claude/sprint-09-launch-lead`. No cat. Shows: a film drawn by code. Angle: `swap`. After this, you can hear the sea in a mug, and know why. Done: `media/V110.mp4` and `media/V110.json` as the sprint's README asks.

## V124 · Two notepads that will not come apart

Code film; the stories go first. First second: two strong people lie almost flat in the air, each pulling at one end of the same small thing. It is two notepads, their pages shuffled into each other, with no glue. The question by second 4: what holds them? Then into the pages: each presses on the next, and the harder they pull, the harder the pages press. They pull harder still, and that is the joke: they are the glue. The end needs no strength at all: a child comes along, and turns the pages out one by one, like reading.
**The end is ours; try it in thought first:** it says only that pages leave one at a time when nobody pulls. Two pads, no brand, and no weight: it grows steeply with the number of pages, and thin pads do come apart. Many know this from television with phone books: never "new", no cars, no tanks. Facts: L62, 5, `facts.md` on `claude/sprint-09-launch-lead`. Say "Your pull presses the pages together, and every page adds friction." Not V105's kitchen and cook. Shows: a film drawn by code. Angle: `callback`.
After this, you can lock two notepads together with nothing but their pages. Done: `media/V124.mp4` and `media/V124.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82, V90, V94, V98, V102, V105, V114, V121, and V129 twenty-six of ten. Most of the first fifteen are yours, with V114 at 6 and V129 at 7. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
