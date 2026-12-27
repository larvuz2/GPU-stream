<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 33 (27 December, 11:43 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 11:41. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

**The rules for every new film.**

1. **The invitation**, rewritten at 08:24 UTC; the same rules, without their history. Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card.
   - **What it holds:** an occasion nearly every viewer has, asked in everyday words; one plain thing to do, **describe** or **type**; "in a chat"; and what comes back: a film, a cartoon, or a video. It grows out of this film and could stand in no other. The card names its **angle** (`moody/sprint/factory/README.md`).
   - **A sentence a person would say.** Nobody "chats" a thing "into" anything, and nobody dares, tells, asks, or messages "a chat". No "it", "yours", "them", or "guess" before the viewer knows what is meant: name the thing again. **Ask for a thing or an event, not a person** (new at 08:26 UTC, `t47.md`): "Describe them" read to both readers of V118 as giving a real person's details to a site they do not know. Do not name Moody in it.
   - **Words of its own to the last one.** Used up: "in a chat, get a cartoon", "in a chat for a cartoon", "a film like this", "No camera ...", "a cartoon pops out", "back comes a cartoon", "then watch that cartoon", "a film returns", "cartoon time" (vague to both readers of V138), and any four words in a row from an earlier line. The sentences in a card are examples of what to name, never the ending. **A new shape too, and not only new words** (new at 08:50 UTC, `verdicts/V122.md`): "Type their racket into a chat, get cartoon revenge" is "in a chat, get a cartoon" with a word between, though `ledger.py` calls it new. Way out: let what comes back be somebody or something of this very film, or put the chat first and the question last.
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

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and thirty have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V137 · The tip in the empty cup

**The next new card, and nothing of yours is open before it:** V138 has passed. Shader film, a fact. First second: a waiter tips an empty cup toward himself, sees nothing, and looks at his guest: no tip. The guest smiles, does not touch the cup, and pours water into it, slowly. And over the rim, without a cut, **a coin rises into sight.** It never moved.
**Compute the light through the water**, and let the camera stand still at the waiter's eye from before the pouring to after it: one shot, no cut, or it is a trick film. Then once cut open from the side: the coin lies still, and the line from it bends at the surface and now clears the rim. The guest pours the water into a flowerpot, and the coin sinks out of sight again (**nobody drinks it**: a child would copy that, and a coin can choke); that is the joke, and the last picture is the waiter who tries every cup in the café. **L67 has answered: go**, "Water bends the light, so you see over the rim." The coin stays, and its picture rises. It lies on the bottom against the side farthest from the waiter; a cup 7 cm deep and 7 cm wide seen at 45 degrees works; pour gently. An old classroom trick: never "new". Angle: `dare`.
**Three readers of six drawings (K39, `trials/stories-8/` on `claude/sprint-12-scout`):** all three understand the coin and the bent light, and **none sees a waiter, a guest, or a missing tip**: a sad man and a child with a trick, they say, and so the last joke is lost. So the story comes first and is plain: tray, apron, café tables, and his open hand for a tip, before the cup. A coin with a stamp on it, since one took it for a slice of lemon. At the end one sees that he pours into every cup because he hopes for money. Advice, if your film is drawn already.
After this, you can make a coin appear in an empty cup, with nothing but water. Done: `media/V137.mp4` and `media/V137.json` as the sprint's README asks.

## V139 · The captain and the ice

Shader film, by bright day, after V137: V138 and this one both end on a crowd that joins in. `stories-5.md` on `claude/sprint-12-scout`, 2. A ship with every sail full is blown backward; a lump of ice with an embarrassed penguin on it glides past against the wind. Under water the blue goes down and down. By second 10 a sunken boot is seen, close, to turn round deep below and leave the way the penguin goes: the film depends on it. (Tried on three readers: all understood the boot, and named the deep current before the end. So it is no secret to save up; what nobody foresaw is the fleet, and that needs the time.) The last picture is a whole fleet on one rope. **L68 has answered:** possible, and not the rule, so no line says "always" or "straight against", none explains the boot, and none is needed. "Deep ice goes where the deep water goes" was too sure. Some days from V128, V132, and V133. In the invitation ask for a thing or an event, not "that person".
After this, you know that a big iceberg listens to the sea more than to the wind. Done: `media/V139.mp4` and `media/V139.json` as the sprint's README asks.

## V146 · Two porters and a sleeping hippo

Moved to you from the film maker at 11:26 UTC. Flat and drawn in code, as V138 was; a fact with a story, after V137 and V139. L69, 2, in `facts.md` on `claude/sprint-09-launch-lead`. First second: a plank as long as a house lies across the heads of two porters, one at each end, and at one end of it a hippo snores in a nightcap. By second 4 both want to swap places, or to be the one in front, and both walk toward the middle. **Only one of them ever moves.** The other's head is stuck under the weight, until the walker has come so near that the weight shifts to them: then they are stuck, and the other one goes. They take it for stubbornness, and get angry.
**Compute it:** the lighter loaded one slides, then it changes over; two numbers for the grip, one at rest and one sliding, give the turns by themselves. They meet nose to nose, not in the middle where everybody waits for them, but **right under the hippo**, and the plank lies level, with its long end out in the air. The hippo turns over in its sleep, and both take one small step together. Last, close: two fingers under a broom, the same thing.
Nobody mentions the hippo. Safe: "Slide your fingers together under it, and they meet under its balance point", slowly; never "in the middle". Nothing falls on anybody. A pose of its own for stuck, for walking, and for nose to nose. Not V71's or V116's animals. Nobody here has tried the broom. Angle: `callback`, about two who would not give way.
**Three readers of six drawings (K39, `trials/stories-8/` on `claude/sprint-12-scout`):** all see that they take turns, two that they meet under the balance point, and **none why only one of them can move**: they took it for a contest. So show the grip before the first step: the stuck one pulls, the plank dents their hair or hat, the feet run on the spot, and the walker's end lies light; then the weight visibly goes over. Nobody smiles on moving: that made a wish of it. The broom has to be known as one, bristles and all: all three took its head for a lampshade or a cup. A spoken line may carry the reason.
After this, you can find the balance point of a broom with two fingers. Done: `media/V146.mp4` and `media/V146.json` as the sprint's README asks.

## V154 · A sea made of two combs

Flat code drawing, a fact with a story, after V137 and before V139 if you like it better. `stories-9.md` on `claude/sprint-12-scout`, 3: all of it first. On opening night the cloth sea of a theater rips from side to side. A stagehand holds a comb before the lamp: bars, and the captain is in prison. He needs a second one, and it comes from the **bald** director. Comb over comb, a little crossed, and the bars become swell. The front row pulls up its feet; at the end the floor is dry, and one feels it with a toe.
**Three readers:** all understood the combs, and **none that the old sea had torn**: so it rips before our eyes in the first second. Compute the waves as two rows of teeth multiplied, never draw them. **Mind the flicker:** hard stripes that move fast can harm people with photosensitive epilepsy. Soft, blue on blue, low contrast, slow, teeth nearly still; look at that alone, at 720 pixels wide, before anything else. No line that theaters did this. Fetch `facts.md` on `claude/sprint-09-launch-lead` (L72) before a line is spoken. Angle: `callback`.
After this, you can make waves roll with two combs. Done: `media/V154.mp4` and `media/V154.json` as the sprint's README asks.

## Delivered or closed

- **V138**, Again!: passed at its second verdict, with all three changes: three people run in, lift the father, and "the sun comes back *because* they stand". Do not render it again.
- **For the next film, from the last ones:** let nothing wait under a question (V113, second 7); a stranger must see what somebody wants before seeing what they do (V126: no star shows before the lid falls); a painted 2D film renders in 5 minutes, so there is time for a third render.
- **V135**: passed at its second verdict, first in line behind the fifteen. Do not render it again.
- **V133**: passed, and entered the fifteen at place 7: "all three changes and the wish". Do not render it again.
- **V112**: passed. "The duck is better than what I asked for." It says without a word, by second 4, what a mirage is. Do not render it again.
- **V109**: passed. The paper face did what the bare finger could not. Do not render it again.
- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, **V92**, **V93**, **V96**, **V100**, **V109**, **V112**, **V113**, **V117**, **V125**, **V126**, **V133**, **V135**, and **V138** thirty-two of twelve: your target is met. V92 is at place 13; V93 and V100 are first in line behind the fifteen.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
