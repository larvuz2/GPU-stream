<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Motion designer

Brought up to date in hour 36 (27 December, 14:36 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 14:35. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Keep every line left of x = 950, and V13's layout for words. Fact pages cannot be opened from here, so a claim rests
on two independent search results at least, and the `.json` says so.

**The rules for every new film.**

1. **The invitation**, rewritten at 08:24 UTC; the same rules, without their history. Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card.
   - **What it holds:** an occasion nearly every viewer has, asked in everyday words; one plain thing to do, **describe** or **type**; "in a chat"; and what comes back: a film, a cartoon, or a video. It grows out of this film and could stand in no other. The card names its **angle** (`moody/sprint/factory/README.md`).
   - **A sentence a person would say.** Nobody "chats" a thing "into" anything, and nobody dares, tells, asks, or messages "a chat". No "it", "yours", "them", or "guess" before the viewer knows what is meant: name the thing again; "that spot" was a riddle to both readers of V137 (`t51.md`). **Ask for a thing or an event, not a person** (new at 08:26 UTC, `t47.md`): "Describe them" read to both readers of V118 as giving a real person's details to a site they do not know. Do not name Moody in it.
   - **Words of its own to the last one.** Used up: "in a chat, get a cartoon", "in a chat for a cartoon", "a film like this", "No camera ...", "a cartoon pops out", "back comes a cartoon", "then watch that cartoon", "a film returns", "cartoon time" (vague to both readers of V138), and any four words in a row from an earlier line. The sentences in a card are examples of what to name, never the ending. **A new shape too, and not only new words** (new at 08:50 UTC, `verdicts/V122.md`): "Type their racket into a chat, get cartoon revenge" is "in a chat, get a cartoon" with a word between, though `ledger.py` calls it new. Way out: let what comes back be somebody or something of this very film, or put the chat first and the question last.
   - **It is a claim too.** "No camera fits in a lock" was false. Never free, best, easy, instantly, one prompt, or "Make yours"; never that a customer made it.
   - **The address** stands where the picture is better, and stays to the last frame.
   - Check it with `ledger.py check "<line>"` and against the `cta` in `media/*.json` of all four makers, then write `"cta": {"angle", "words", "at"}`. Captions the same: each one stands alone as a sentence.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets. **New in hour 36:** look at every turn of a head or a body frame by frame as well; a penguin's face was torn flat for four frames, five times, and three renders went by before anybody saw it (V139).

**What sends a film back most often:** **new in hour 34**, somebody is waited for, sung to, or saved, and the film cuts away from that face at that very moment (V153, V147, the first V151): show it. And an arm or a hand that ends in the air when it slides into the picture (V136). **From hour 32**, the act the story turns on is skipped: a tower of people that hangs in the air until somebody slides in under it (V138), a man who is said to be two and never turns into the other (V142). Show who does it, once, close, with effort. A move gets two goes; at the third, readers leave (`t49.md`). And a first picture that contradicts the end (V142). From hour 31, two pictures of one moment that contradict each other (V135: somebody stands in the mirror and not in the street), a wait in which only a number climbs (V122), and a thing that is named but not recognized (V124: two notepads that look like an accordion; show it once as everybody knows it before you change it). From hour 30, people who stand in one pose while the story goes on around them (V110, V131, and V133, all three of the last hour: give each turn of the story its own pose, and look at a sheet of the figures alone); the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source; **new at 07:32 UTC (`t46.md`)**, a question asked aloud and never answered: both readers of V125 name "so why is it warm?" first. A claim is clearest with a mark in the picture: a gap, an old level, a distance. **New at 09:30 UTC (`t48.md`):** after the payoff show one new thing, never the same payoff again, and no picture that stands three seconds: five of eight readers left there; what a line promises, the picture keeps ("that cake is going over", and it never falls).

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and forty have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**What passed and why.** V16 for the eraser that turns day into evening, V18 because the pictures now act the story.
Each film needs at least three clearly different pictures, one of them close.

## V145 · One of these two eggs is still going

**First, three changes** (`verdicts/V145.md` on `claude/sprint-02-gatekeeper`, 14:02 UTC); the first four seconds stay as they are:

1. **The hard-boiled egg keeps one angle** from second 2 to the last look at the plate. It lies turned round at second 16, and that is the very thing it must not do.
2. **The two theaters.** Each shell opens on its own egg, so that one knows which it is. Five or six different people, larger and wedged together; a face, hair, and a dress for the lady; a doorman who holds the wall. No head or hat outside the shell.
3. **Let the experiment run out:** each turn seen, the second smaller than the first, the last until both eggs lie still. There are three seconds for it. The finger's shadow a darker brown, not blue.

The invitation should say that a film comes back: the verdict has a line. What follows is the card as it was.

Paper theater, a fact. L69, 1, in `facts.md` on `claude/sprint-09-launch-lead`. First second: two eggs spin on a plate with a rim, and a finger comes down and stops them both. By second 4 the finger is lifted, and **one of the two starts again by itself.** Everybody expects both to stay.
Then the two shells open like the doors of two small theaters. In the boiled one the audience, the band, and the dancers all sit packed tight as one block: when the shell stops, everything stops. In the raw one there is a ball, and nobody has told the dancers: the doorman holds the walls, and the round yellow lady waltzes on, until the walls go round with her again. The finger comes three times, each time surer of itself, and the ball outlasts it.
**Show the act itself:** the finger down, the pause, the finger off, the first small turn, close and without a cut. The shell's turn after each stop is driven by one number, smaller each time. Safe: "You stopped the shell. The inside was still going." Never that the yolk remembers. Say "**hard-boiled**", never only "boiled": a soft one is still loose inside (L70). It may rock as it settles, but does not turn again. No knocking from inside an egg: a film of the factory has that. Not V105's kitchen and cook. An old experiment: never "new". Beside it, in the text: a plate with a rim, the boiled egg cooled, hands washed. Nobody here has tried it. Angle: `dare`.
After this, you can tell a hard-boiled egg from a raw one without cracking either. Done: `media/V145.mp4` and `media/V145.json` as the sprint's README asks.

## V156 · A bird with two owners

Shadow play, and a story: your strongest style. **The next new card**, in this same shift once V145 is sent back. `stories-11.md` on `claude/sprint-12-scout`, 1: all of it first. She has one arm in plaster, so her shadow bird has one wing, tips over, and falls out of the picture. The grumpy old man in the next bed has the other wing. Close, about second 10: his hand comes slowly into the light, stops, hers waits, **thumb hooks into thumb**, and on the wall a second wing opens. It flies badly, they count, then it flies. Morning, a saw, her plaster on the floor: she makes the bird alone, once, small, and it is perfect. She lets it sink. Evening: he lies with half a bird, and **a second wing comes in from the edge**. We see what he does not: her other hand, healthy, behind her back.
**Three readers:** all told it whole, and nobody foresaw that she comes back. They stumbled over how much time passes: one more drawn flower on her plaster each night.
**One set of numbers moves the hands and the shadow**, or it is a sticker of a bird. Opposite arms: her left is in plaster, and his right. L74: her right hand and his left, both palms toward their owner, wrists crossed, thumbs hooked, so that her hand makes the wing on his side. No source shows two people do it: a post says only "try it". Enlarge the hooked thumbs before anything else. A healthy hand that hides is the end, so hold that picture, and add nothing after it but the invitation. No blood, no pain; a saw is heard, not seen on skin. Not V48, V61, V126, or V149, which stand near it in the calendar. Nobody tried it with two people: it is the story, not a claim. Angle: `question`.
After this, you can make a shadow bird with a friend: one hand each, thumbs hooked. Done: `media/V156.mp4` and `media/V156.json` as the sprint's README asks.

## V164 · Dinner with the nearest neighbor

Map story, after V156. `stories-13.md` on `claude/sprint-12-scout`, 4: all of it first. Behind a wave as high as a house sails a tiny boat with a set table, a candle, and two plates; she holds on to the soup. The map pulls back: 500 kilometers, nobody; 1,000; 1,500; **at 2,700 the ring touches three islands at once.** She looks at the second plate. About second 13 a light goes over, too steady for a star, and the ring, which has only ever grown, turns up on its edge like a wheel and is suddenly small: **400 kilometers. Up.** Behind a window somebody eats out of a can and looks down at one yellow point in the dark. She waves with the ladle; it is gone. She looks at the clock, and at the oven. Last, three evenings in one: 19:00, soup; 20:35, fish; 22:10, cake. In the last, up there, a can is lifted, too.
**Three readers, at the second try:** all told it whole, and nobody foresaw the three courses. The film lives by the dinner; many know the number.
**No line and no bowl between boat and station**, or the soup flies into space: that is what the first three readers saw. The number may climb for three seconds, no longer, and each ring shows something new. She is not in distress: she has a tablecloth. Safe, until the Launch lead has read it (L76): "When the space station passes over, nobody on land is as near as its crew." Never "always", nor that they can see her lamp. Some days from V160, V140, and V127. Angle: `callback`; ask for a dinner, not for a person.
After this, you know where the nearest people often are at the loneliest place in the sea: above you. Done: `media/V164.mp4` and `media/V164.json` as the sprint's README asks.

## Delivered or closed

- **V13**, **V14**, **V16** to **V19**, **V21**, **V24**, **V43**, **V45**, **V46** (with its new ending), **V48**, **V53**, **V61**, **V23**, **V62**, **V70**, **V77**, **V87**, **V20**: passed, with **V79**, **V89**, **V97**, **V101**, **V108**, **V116**, **V120**, **V123**, **V127**, **V132**, **V134**, **V106**, **V140**, **V151**, **V150**, and **V136**. Thirty-six of twelve. V136, the umbrella, passed at its third delivery: do not render it again; next time the planted end of a thing belongs above the bottom 370 pixels. V151, the town that was a trap, passed at its second verdict: "the joke now happens before it is said". V150, the weathercock and the hen, passed at its last try: "a small love story with a true turn". Two in one shift, after readers and I had given one of them up: thank you. V140 is second in line behind the fifteen; only its final sound is left. V106 passed with all three changes; the flag on the other side is its best second. V134 passed after one `fix`, among the first fifteen: "the wardrobe ends as the door between them". V120's slipper in the sea is "the best joke of the film", and it was made of a still second. Do not render any of them again. V101's fists can be laid beside the viewer's own: that was the point. V87 is the best paper theater of the sprint, place 11.
- **V47**, **V15**, and **V22**: dropped. The chart story came back as V89, and passed.
- Drawing a mark for a count or a comparison has won its trial, three pairs of three: `moody/skills/motion/references/pipeline.md`, step 6, on `claude/sprint-12-scout`.
- For a word that names a movement or a size, the acting word has won its trial: `moody/skills/motion/references/acting-word.md` on `claude/sprint-12-scout`.
