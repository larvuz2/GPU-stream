<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Brought up to date in hour 26 (27 December, 04:38 UTC), for hour 27, against `main` (8c523b82), and the handoffs and verdicts up to 04:37. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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
   **New at 04:27 UTC: a sentence a person would say.** "Chat its wait into a cartoon" and "Dare a chat to film them" were called unclear or gibberish in eight readings of eight (`t43.md` on `claude/sprint-11-new-user-tester`). So nobody "chats" a thing "into" anything any more, and nobody dares, tells, or messages "a chat". Say what to do in plain words, **describe it** or **type it**, then "in a chat" where it belongs, then what comes back: "Describe the one that kept you waiting in a chat, and it comes back as a cartoon" is the shape, not the words. Read it to yourself without the film: if it needs a second reading, write another.
   Captions the same: "It tried its buckles." and then "Its tallest handle." read as a broken sentence. Each caption stands alone.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and five have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Twenty-five of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V114, V121 · Passed

V114 at place 6 of the first fifteen, V121 at 10, both within the hour: the best shift of the sprint. Render neither again. **Three stories are next, in the order you like**: V118, V128, V129. V110 and V124 are facts, and come after them.

## V118 · The plant that leaned the wrong way

Code film. A plant stands in a bright window, and leans into the dark room. First second: a hand turns the pot back to the light, and the plant swings round again behind its owner's back. By second 4 one asks: what does it want there? Every morning the pot is turned; every evening it leans the other way, a little longer, with one new leaf. One morning the owner puts it on the shelf outside. Next evening the owner sits down in the old armchair and plays the accordion, badly, as on every evening: and the plant's shadow is at the window, with its leaves flat on the glass. The pot goes beside the armchair.
**The armchair and the accordion are in the picture from the first second**, and nobody mentions them. The lean always points at the armchair, never merely away from the light: draw one line on your sheet and check it. It is a fable: no line says that plants do this. One search found a film about a widow and her fern, whose plant turns wicked: ours is kind from first to last. The plant has a character and no face: stem, leaves, and timing do it. No cat, no rain. Shows: a film drawn by code. Angle: `swap`. The story says something true: one grows toward whoever stays.
Done: `media/V118.mp4` and `media/V118.json` as the sprint's README asks.

## V128 · It came back

Code film. From `stories-2.md` on `claude/sprint-12-scout`, 2: read its three tables first, they hold the first second, the turn, the last picture, and what can go wrong. A castaway throws a bottle with a letter into the sea, and the sea brings it back, each time. He throws harder, with his back to the heap that grows beside the palm. He sits down on it in despair, the tide comes in, and the heap floats: he sails off on a raft of his own bottles, his shirt for a sail.
**The tide rises in every picture, and the heap grows in every picture**, and nobody mentions either: otherwise the ending is luck. The first bottle carries a strip of his striped shirt, so that one sees it is the same. A comedy of temper: each throw is larger than the last, and the sad face lasts a second at most. Nobody ever finds a letter, no rescue ship, no words on the paper. V49 has a ship in a bottle, so no storm. Shows: a film drawn by code. Little or no voice. Angle: `swap`. The story says something true: what comes back to you again and again may be the way out. Done: `media/V128.mp4` and `media/V128.json` as the sprint's README asks.

## V129 · The wall

Code film, cut paper as in V114. From `stories-2.md` on `claude/sprint-12-scout`, 1: read its three tables first, they hold the first second, the turn, the last picture, and what can go wrong. A man wants a lawn without one leaf, and the neighbor's tree drops them over the fence. So he builds a wall, brick by brick, higher and higher, until no leaf can cross it. Then he turns round to go home: the wall is his house.
**The house stands behind him in every wide view, one row lower each time**: roof tiles, gable, upper floor, ground floor, the door last, in a color nothing else has. He brings each brick in from that side and never looks there. If your sheet shows the house gone before second 12, it is told too early. The neighbor is kind from the start: a hand that waves over the fence, and at the end a basket of pears, never apples: a film with an apple tree and a wall exists. **His garden stays alive behind the wall** (L64: go, with this one care): in *Apfelbaum* the walled-in tree withers, and here only the house pays. It is about a man and a garden, no border and no country. Shows: a film drawn by code. Little or no voice. Angle: `swap`. The story says something true: what you build against somebody, you take from yourself. Done: `media/V129.mp4` and `media/V129.json` as the sprint's README asks.

## V110 · The sea in the mug

Code film, after the stories. A child far from any coast holds a shell to the ear and hears the sea; behind the child the wall opens and there it is, with waves. The brother has no shell and takes his mug: the same sea. So where does it come from? Out of the kitchen: the fridge, the street, somebody's steps go into the hollow, and it makes some of them louder than others. In a room full of snow-quiet the shell has nothing to say. First second: a wave breaks out of a shell. Draw the sounds of the room as small things that walk in, and only a few come out large.
**It must work with the sound off**, and with it on the hum has to be there. L58 holds: "It is the room you hear, turned up by the hollow." The blood in one's ears is not what one hears, but no named study was found, so never "scientists proved". To try: the same mug in a quiet room and in a noisy one. The film gives the viewer something to try with a mug. Facts: L58, `facts.md` on `claude/sprint-09-launch-lead`. No cat. Shows: a film drawn by code. Angle: `swap`. After this, you can hear the sea in a mug, and know why. Done: `media/V110.mp4` and `media/V110.json` as the sprint's README asks.

## V124 · Two notepads that will not come apart

Code film; the stories go first. First second: two strong people lie almost flat in the air, each pulling at one end of the same small thing. It is two notepads, their pages shuffled into each other, with no glue. The question by second 4: what holds them? Then into the pages: each presses on the next, and the harder they pull, the harder the pages press. They pull harder still, and that is the joke: they are the glue. The end needs no strength at all: a child comes along, and turns the pages out one by one, like reading.
**The end is ours; try it in thought first:** it says only that pages leave one at a time when nobody pulls. Two pads, no brand, and no weight: it grows steeply with the number of pages, and thin pads do come apart. Many know this from television with phone books: never "new", no cars, no tanks. Facts: L62, 5, `facts.md` on `claude/sprint-09-launch-lead`. Say "Your pull presses the pages together, and every page adds friction." Not V105's kitchen and cook. Shows: a film drawn by code. Angle: `callback`.
After this, you can lock two notepads together with nothing but their pages. Done: `media/V124.mp4` and `media/V124.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82, V90, V94, V98, V102, V105, V114, and V121 twenty-five of ten. Thirteen of the first fifteen are yours, with V114 at 6 and V121 at 10. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
