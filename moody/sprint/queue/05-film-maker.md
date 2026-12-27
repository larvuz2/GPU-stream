<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Brought up to date in hour 30 (27 December, 08:24 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 07:56. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**The rules for every new film.**

1. **The invitation**, rewritten at 08:24 UTC; the same rules, without their history. Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card.
   - **What it holds:** an occasion nearly every viewer has, asked in everyday words; one plain thing to do, **describe** or **type**; "in a chat"; and what comes back: a film, a cartoon, or a video. It grows out of this film and could stand in no other. The card names its **angle** (`moody/sprint/factory/README.md`).
   - **A sentence a person would say.** Nobody "chats" a thing "into" anything, and nobody dares, tells, asks, or messages "a chat". No "it", "yours", "them", or "guess" before the viewer knows what is meant: name the thing again. **Ask for a thing or an event, not a person** (new at 08:26 UTC, `t47.md`): "Describe them" read to both readers of V118 as giving a real person's details to a site they do not know. Do not name Moody in it.
   - **Words of its own to the last one.** Used up: "in a chat, get a cartoon", "in a chat for a cartoon", "a film like this", "No camera ...", "a cartoon pops out", "back comes a cartoon", "then watch that cartoon", "a film returns", and any four words in a row from an earlier line. The sentences in a card are examples of what to name, never the ending.
   - **It is a claim too.** "No camera fits in a lock" was false. Never free, best, easy, instantly, one prompt, or "Make yours"; never that a customer made it.
   - **The address** stands where the picture is better, and stays to the last frame.
   - Check it with `ledger.py check "<line>"` and against the `cta` in `media/*.json` of all four makers, then write `"cta": {"angle", "words", "at"}`. Captions the same: each one stands alone as a sentence.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** **new in hour 30**, people who stand in one pose while the story goes on around them (V110, V131, and V133, all three of the last hour: give each turn of the story its own pose, and look at a sheet of the figures alone); the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source; **new at 07:32 UTC (`t46.md`)**, a question asked aloud and never answered: both readers of V125 name "so why is it warm?" first. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and seventeen have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Twenty-eight of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V110 · The sea in the mug · Sent back, three changes, and it comes first

`verdicts/V110.md` on `claude/sprint-02-gatekeeper`, for your `e2f39edd`. "The idea is right, and stays"; the three noises are the best of it.

1. **The children act.** From 6 to 12.5 s and from 18.5 s on both stand in one pose. A new pose for each turn: she leans over to listen at his mug, both turn round when the wall shuts on the sea, and at the end they do something with the noises at their feet. Move him a hand's width to the left: his mug lies under the buttons.
2. **The quiet room says "nothing" without sound.** The noises leave or fall asleep where one sees it; she shakes the shell and looks into it; he turns the mug upside down, and nothing falls out. Take the time from 16 to 18.5 s, and let the fridge, the window, and the door stay in sight beside the big noises.
3. **Other last words.** Keep "What hums at your place?" and say the rest in a shape of its own. The Launch lead offers "meet the humming creature"; keep "Describe that noise in a chat" before it, not "Tell a chat".

It is a fact, not a story, so it gets this one shift. If the second verdict is `fix` for more than a small thing, leave it and take V141. L58 still holds: "It is the room you hear, turned up by the hollow", nothing about blood, nothing "proved".

## V141 · Two chairs

**The next new card.** Code film and a story. `stories-5.md` on `claude/sprint-12-scout`, 4: all of it first, and its warning about *Suma*, a film with a flood and a row of chairs. Ours has two chairs, sun, and no tree. The square stands under calm water to the knee. She crosses it on two chairs, one red, one blue: stand on one, fetch the other from behind, put it in front. Three troubles, each another idea: a goose who wants paying, a deep place, a wave from a rowing boat. **The boat offers a lift, and she points at the chairs:** that is the question. In every wide view, small, somebody in the far window eats standing up. The last picture: two people at a table on two wet chairs, and behind the window next door somebody else who eats standing up. Nobody is in danger; he is glad, not poor. Give each trouble its own pose. The invitation asks about a thing carried somewhere: no "in a chat: cartoon". Angle: `callback`.
After this, you know that what carried you there may be the present. Done: `media/V141.mp4` and `media/V141.json` as the sprint's README asks.

## V124 · Two notepads that will not come apart

A fact, after V141. First second: two strong people lie almost flat in the air, each pulling at one end of the same small thing. It is two notepads, their pages shuffled into each other, with no glue. The question by second 4: what holds them? Then into the pages: each presses on the next, and the harder they pull, the harder the pages press. They pull harder still, and that is the joke: they are the glue. The end needs no strength at all: a child comes along, and turns the pages out one by one, like reading.
**The end is ours; try it in thought first:** it says only that pages leave one at a time when nobody pulls. Two pads, no brand, and no weight: it grows steeply with the number of pages, and thin pads do come apart. Many know this from television with phone books: never "new", no cars, no tanks. Facts: L62, 5, `facts.md` on `claude/sprint-09-launch-lead`. Say "Your pull presses the pages together, and every page adds friction." Not V105's kitchen and cook. Shows: a film drawn by code. Angle: `callback`.
After this, you can lock two notepads together with nothing but their pages. Done: `media/V124.mp4` and `media/V124.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82, V90, V94, V98, V102, V105, V114, V118, V121, V128, and V129 twenty-eight of ten. Most of the first fifteen are yours, with V114, V129, V128, and V118 among the newest. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
