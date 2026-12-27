<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: 3D and code-film maker

Brought up to date in hour 32 (27 December, 10:25 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 10:01. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

Blender: set `scene.render.use_persistent_data = True`, render above 540x960, and use what V28 found: one still plate,
with only the rectangles around what moves drawn again.

**The rules for every new film.**

1. **The invitation**, rewritten at 08:24 UTC; the same rules, without their history. Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card.
   - **What it holds:** an occasion nearly every viewer has, asked in everyday words; one plain thing to do, **describe** or **type**; "in a chat"; and what comes back: a film, a cartoon, or a video. It grows out of this film and could stand in no other. The card names its **angle** (`moody/sprint/factory/README.md`).
   - **A sentence a person would say.** Nobody "chats" a thing "into" anything, and nobody dares, tells, asks, or messages "a chat". No "it", "yours", "them", or "guess" before the viewer knows what is meant: name the thing again. **Ask for a thing or an event, not a person** (new at 08:26 UTC, `t47.md`): "Describe them" read to both readers of V118 as giving a real person's details to a site they do not know. Do not name Moody in it.
   - **Words of its own to the last one.** Used up: "in a chat, get a cartoon", "in a chat for a cartoon", "a film like this", "No camera ...", "a cartoon pops out", "back comes a cartoon", "then watch that cartoon", "a film returns", and any four words in a row from an earlier line. The sentences in a card are examples of what to name, never the ending. **A new shape too, and not only new words** (new at 08:50 UTC, `verdicts/V122.md`): "Type their racket into a chat, get cartoon revenge" is "in a chat, get a cartoon" with a word between, though `ledger.py` calls it new. Way out: let what comes back be somebody or something of this very film, or put the chat first and the question last.
   - **It is a claim too.** "No camera fits in a lock" was false. Never free, best, easy, instantly, one prompt, or "Make yours"; never that a customer made it.
   - **The address** stands where the picture is better, and stays to the last frame.
   - Check it with `ledger.py check "<line>"` and against the `cta` in `media/*.json` of all four makers, then write `"cta": {"angle", "words", "at"}`. Captions the same: each one stands alone as a sentence.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** **new in hour 32**, the act the story turns on is skipped: a tower of people that hangs in the air until somebody slides in under it (V138), a man who is said to be two and never turns into the other (V142). Show who does it, once, close, with effort. A move gets two goes; at the third, readers leave (`t49.md`). And a first picture that contradicts the end (V142). From hour 31, two pictures of one moment that contradict each other (V135: somebody stands in the mirror and not in the street), a wait in which only a number climbs (V122), and a thing that is named but not recognized (V124: two notepads that look like an accordion; show it once as everybody knows it before you change it). From hour 30, people who stand in one pose while the story goes on around them (V110, V131, and V133, all three of the last hour: give each turn of the story its own pose, and look at a sheet of the figures alone); the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source; **new at 07:32 UTC (`t46.md`)**, a question asked aloud and never answered: both readers of V125 name "so why is it warm?" first. A claim is clearest with a mark in the picture: a gap, an old level, a distance. **New at 09:30 UTC (`t48.md`):** after the payoff show one new thing, never the same payoff again, and no picture that stands three seconds: five of eight readers left there; what a line promises, the picture keeps ("that cake is going over", and it never falls).

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and twenty-seven have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Thirty-one of ten have passed: your target is met. Keep to one new card a shift, and make only what could enter the first fifteen.

**Tiles a pixel out of place.** The Scout measured `render.py` of V28: Blender rounds some borders down, and three tiles
of thirteen were pasted a pixel off. The remedy is a hundredth of a pixel of slack, in `keys/moving-tiles/draw.py` on
`claude/sprint-12-scout`. Use it from the next Blender film on; V28 is not rendered again for it.

## V148 · The one note

**The next new card, and nothing of yours is open before it:** V124 and V141 have passed. Code film and a story. `stories-6.md` on `claude/sprint-12-scout`, 2: all of it first. The man with the cymbals has one note in the whole evening, a fat one with a red ring round it, and everybody in the orchestra wears a black bow tie but him. He waits, larger in every pose. His moment comes, and in the left cymbal sits a moth. His arms rush together and stop a finger's width apart. Two full seconds of nothing; then it flies up through the one ray of light, and the conductor smiles. The applause; he bows; the moth settles on his bare collar, wings spread. **It is his bow tie.**
**It hangs on two outlines:** the moth drawn from the start as a bow tie would be, but never seen spread from the front before the end, and his bare collar seen three times. Draw the last picture first and look at it alone. The hole in the music is the climax: a real crescendo that breaks off (tell the Sound designer in the `.json`), and nothing in the hole, no wind and no hum. **Three readers have read it since, and it holds:** nobody foresaw the end. Two changes: all three took the folded moth for a mouse, so it flutters once, small and from the side, before second 8, and has feelers; and all ask whether the note was ever played, so the conductor makes one gesture that says "that was it". The other players are grown-ups of his size, and he touches his bare collar. Angle: `question`; make the line your own by the rule above, since the Scout's is an example.
After this, you know that the best thing somebody does tonight may be the thing they leave undone. Done: `media/V148.mp4` and `media/V148.json` as the sprint's README asks.

## V149 · Who took this picture?

Code film and a story, after V148. `stories-6.md`, 3: all of it first. A child's finger drums through the family album, "Mom. Uncle. Dog. Mom.", and stops: grandma is in none of the photos. She lifts an old camera on its strap. **In every photo, from the first, a shadow with a large hat and two elbows lies along the lower edge**, and nobody mentions it. A crumb falls on it. The child lets the pages run like a flip book, the people jump about, and only the shadow moves smoothly: it waves.
**Three readers have seen it (K38), and it holds:** all understand it, and nobody foresaw the wave. From them:

- **The shadow is no secret.** By the third photo all knew whose it is, so we are ahead of the child, and that is the fun: keep the hat short.
- All expect the child to take the camera and photograph her. You may use it: the child reaches for the camera, she shakes her head and points at the album, and then the flip (the Scout's idea, not tried).
- **The wave was doubted:** waving, magic, or imagined? She waves at the same time, with the same arm and the same rhythm, and the pages are seen running under the thumb.
- The hat hangs beside her, or is on her head, from her first picture on. She lifts the camera with one hand: two arms up read as cheering.

**Make the flip first and look at it alone:** at least twelve photos, one shadow on one spot, each a step further in one wave. Faces are lit from the front, and all other shadows fall away from us. She is alive and sits beside the child; no ghost. Weeks from V48, V61, and V119. **L70 has answered:** true with a **low** sun, morning or evening, or a camera tipped down; the hat is the far end of the shadow, so it is what reaches up into the picture from the lower edge. If a line is wanted, "look at the lower edge", never "in every photo" or "you will find". Angle: `first-line`.
After this, you can look for whoever took an old photo: at its lower edge, on the ground. Done: `media/V149.mp4` and `media/V149.json` as the sprint's README asks.

## V147 · The man and the stone

Code film and a story, after V148 and V149. `stories-6.md`, 1: all of it first; the points at its head are newer than the rest and win. A man pushes a round stone up a hill, and at the top it always rolls down again, away from the small pedestal he wipes with his sleeve; the ribbon for it hangs round his neck. The day it stays, the village below looks up in alarm: **it has been grinding their flour.**
**Tried on three readers:** all understood it, and two foresaw that he lets it roll. Nobody foresaw that it stays, and that the baker is the one who is upset. So **do not explain the mill early:** until it stays, the basin is seen small and in passing, a puff of white, somebody who runs. The close shot, grain that bursts and flour that comes out, is the answer when he first looks down. **The last picture:** the stone is gone, and on its pedestal stands a loaf of bread with the ribbon round it; he sits beside it, chewing. **Shown to three more (K38):** all understand it, two again foresee that the stone goes back down, and the loaf surprises all three. So the way down is short, the loaf is the end, and his pride in the pedestal is seen before the first push: nobody knew why he wants the stone up there. It is the weakest of these three stories.
The stone is a little whiter each time he pushes it past us, and nobody mentions it. Whole ears of wheat in the basin, or it is taken for dough. A pose for each round, never the same push twice; nobody stands in the stone's way. Never "new", and never the name of the old tale. Angle: `callback`.
After this, you know that work that comes to nothing up here may be bread down there. Done: `media/V147.mp4` and `media/V147.json` as the sprint's README asks.

## V144 · The sculptor who wanted a giant

Code film and a story, after V147 or in its place, if its first blow holds. `stories-5.md`, 4: its row in all three tables, and all of its part under "what can go wrong". A marble arm as long as a man falls past him and bursts. He squints, shrugs, and makes a horse of the rest; the horse loses a leg and becomes a dog, the dog a mouse, and the mouse a button, the very one his coat has been missing all along.
**It hangs on one thing: the blow struck blind.** Gust, coat over the eyes, hammer, crack: three times, close, each time before the break. Make that one blow first and look at it alone: is it clear why the marble broke? If so, end on the giant in a marble coat with one enormous button, whose second block stands in the yard from the first picture. If not, end on the button, sewn on, amid a field of chips.
What is left of the marble fits into the work before it. Each work is known in a second, and he is pleased with each. Nobody is hit. V130 has a stone general: weeks apart. Angle: `callback`, about a small thing that spoiled a big day.
After this, you know that the small thing you lack may be what spoils the great one. Done: `media/V144.mp4` and `media/V144.json` as the sprint's README asks.

## V146 · Two porters and a sleeping hippo

Code film, a fact with a story, after the three above. L69, 2, in `facts.md` on `claude/sprint-09-launch-lead`. First second: a plank as long as a house lies across the heads of two porters, one at each end, and at one end of it a hippo snores in a nightcap. By second 4 both want to swap places, or to be the one in front, and both walk toward the middle. **Only one of them ever moves.** The other's head is stuck under the weight, until the walker has come so near that the weight shifts to them: then they are stuck, and the other one goes. They take it for stubbornness, and get angry.
**Compute it:** the lighter loaded one slides, then it changes over; two numbers for the grip, one at rest and one sliding, give the turns by themselves. They meet nose to nose, not in the middle where everybody waits for them, but **right under the hippo**, and the plank lies level, with its long end out in the air. The hippo turns over in its sleep, and both take one small step together. Last, close: two fingers under a broom, the same thing.
Nobody mentions the hippo. Safe: "Slide your fingers together under it, and they meet under its balance point", slowly; never "in the middle". Nothing falls on anybody. A pose of its own for stuck, for walking, and for nose to nose. Not V71's or V116's animals. Nobody here has tried the broom. Angle: `callback`, about two who would not give way.
After this, you can find the balance point of a broom with two fingers. Done: `media/V146.mp4` and `media/V146.json` as the sprint's README asks.

## Delivered or closed

- **V25** to **V30**, **V32**, **V33**, **V49**, **V55**, **V60**, **V66**, **V67**, **V68**, **V71**, **V74**, **V75**: passed. With V82, V90, V94, V98, V102, V105, V114, V118, V121, V128, V129, V110, V124, and V141 thirty-one of ten. Most of the first fifteen are yours, with V114, V129, V128, and V118 among the newest. **V31** went to the Demo maker.
- **V34**, the clock from the inside: dropped; your handoff still named it. **V50**, the letter that folds itself: dropped too. It would be the second paper boat, and Blender takes the most time.
- The king who scratches his nose is the same joke as V71.
- `story.md` of the Scout has a new `draw.py`: the old one's sheet can leave out the end of a film.
