<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 38 (27 December, 16:33 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 16:07. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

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

**New in hour 37 (`t54.md`, tester):** six of eight readers would leave between seconds 3 and 7, at a wide or still shot in which nothing new happens (V157, V158, V160). Whatever the establishing picture is, let something change in it within a second and a half. And the end of an invitation has to mean something to somebody who only half listened: "sprouting cartoons follow" and "your cartoon steps over" did not.

**New in hour 38**, from four first verdicts in one hour: where a film rests on a size or a distance, keep one thing in the picture that never changes, or it reads as a camera moving away (V161, V164). A row that means an order stands on one line (V159). And the thing that fails has to be drawn as large as the thing that works, or nobody sees the difference (V163).

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and forty-seven have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V163 · The wall that kept the secret · Three changes, first

`verdicts/V163.md` on `claude/sprint-02-gatekeeper` (16:07 UTC): all of it. "With these it is a candidate for the first ten." Every word stays, and so does her face at 23 s.

1. **Her arm** at 18.1 to 18.4 s: elbow low all the way, the hand comes up slowly from her side and stops once before the stone. The same elbow in the wide shot from 5.4 to 8 s, where the hand covers her mouth.
2. **The call that fails**, 4.4 to 5.2 s: at the height of her face, as bright and thick as the whisper later, and she **snatches it out of the air** and puts it out in her fist. That fills 6 to 8 s too.
3. **The last picture**, from 25.2 s: no black disc. The high view of 11.5 to 15 s, or nearer, so that Rosa's laughing face is seen.

If it is cheap: the sweeper tilts his head and smiles as the lights run over him at 11.5 to 15 s. Then one knows why it is he who answers. **`t56.md` (tester) says the same:** both readers got who answers, and how, but both missed that he is there from the start, and both would leave at 7 to 10 s, in the tiny wide shot. The line stands (L78). What follows is the card as it was.

A computed whisper, and a story. `stories-13.md` on `claude/sprint-12-scout`, 3, and its `keys/stories-13/whisper.py`: all of it first. In a round hall a strict woman, as large as a tower, stands between two children, and nobody may speak. A boy calls across, and the sound goes straight at her: "SHH!" About second 8 he complains to the stone instead, and **small lights run off along the wall**, seen from above, past everybody, to a girl who lifts her head and laughs. Close, about second 18: evening, the hall is empty, and she lays her own hand on the wall. "...hello?" The lights go round once more. At the far end stands the old man with the broom, his ear on the stone: **"Hello, Rosa."** In the middle, where she stood, the children hear nothing.
**Three readers, at the second try:** all told it whole, and nobody foresaw who answers. Who he is to her is never said: at the start he looks up when she comes in, and she does not see it. **Hold her face when she is answered.**
He whispers **along** the stone, his cheek nearly on it, never into it. The lights are the sound, and nothing else glows; never that this is its real speed. A hall of your own, not St Paul's. **L77 has read it, and it stays:** "In a round hall, a whisper along the wall can be heard on the other side.", said of this one hall. Never "in every round room", nor that the middle is silent. Angle: `question`; nobody "whispers to a chat", so write your own.
The hall is quiet, and its wall smooth and curved. After this, you can **try** a whisper across a big round hall with a smooth wall: along it, not across the room (L77). Done: `media/V163.mp4` and `media/V163.json` as the sprint's README asks.

## V146 · Two porters and a sleeping hippo

**The next new card**, once V163 is delivered again.

Moved to you from the film maker at 11:26 UTC. Flat and drawn in code, as V138 was; a fact with a story, after V163. L69, 2, in `facts.md` on `claude/sprint-09-launch-lead`. First second: a plank as long as a house lies across the heads of two porters, one at each end, and at one end of it a hippo snores in a nightcap. By second 4 both want to swap places, or to be the one in front, and both walk toward the middle. **Only one of them ever moves.** The other's head is stuck under the weight, until the walker has come so near that the weight shifts to them: then they are stuck, and the other one goes. They take it for stubbornness, and get angry.
**Compute it:** the lighter loaded one slides, then it changes over; two numbers for the grip, one at rest and one sliding, give the turns by themselves. They meet nose to nose, not in the middle where everybody waits for them, but **right under the hippo**, and the plank lies level, with its long end out in the air. The hippo turns over in its sleep, and both take one small step together. Last, close: two fingers under a broom, the same thing.
Nobody mentions the hippo. Safe: "Slide your fingers together under it, and they meet under its balance point", slowly; never "in the middle". Nothing falls on anybody. A pose of its own for stuck, for walking, and for nose to nose. Not V71's or V116's animals. Nobody here has tried the broom. Angle: `callback`, about two who would not give way.
**Three readers of six drawings (K39, `trials/stories-8/` on `claude/sprint-12-scout`):** all see that they take turns, two that they meet under the balance point, and **none why only one of them can move**: they took it for a contest. So show the grip before the first step: the stuck one pulls, the plank dents their hair or hat, the feet run on the spot, and the walker's end lies light; then the weight visibly goes over. Nobody smiles on moving: that made a wish of it. The broom has to be known as one, bristles and all: all three took its head for a lampshade or a cup. A spoken line may carry the reason.
After this, you can find the balance point of a broom with two fingers. Done: `media/V146.mp4` and `media/V146.json` as the sprint's README asks.

## V169 · Two globes

After V146. `stories-18.md` on `claude/sprint-12-scout`, 2: all of it first. She shakes a snow globe, and it snows on the little man in it; then it snows on her. She is angry and shakes harder. Close, about second 14: buried to the chin, she lifts the globe to throw it, and in it he stands, buried to the chin, and **lifts something round in both hands**. She sees it, and so do we, for one second. Both set it down, and the snow stops everywhere. Then **one move without a cut**, up through her sky, through the bent glass, and out: the one who is just setting her globe down is the little man himself. She lifts her cup to the globe, he lifts his, and above her roof a very large cup is lifted.
**It is worth it only as that one move:** try it first, small, and drop the card if it does not hold. The last frame can be the first.
**Three readers:** all told the loop; one half foresaw it. That she is in a globe herself, two of three expect, so do not play that as the surprise: the turn is **who** holds it. The lifted globe above is new and was shown to nobody.
Two colors only, she red and he blue, in every size; her hair and his cap known at the size of a thumb. The snow comes to her always after the same short delay, or nobody sees the cause. Some days from V49 and V161. Angle: `question`, asking for a quarrel, not a person.
After this, you know how a quarrel that goes round can end: one of the two sets it down first. Done: `media/V169.mp4` and `media/V169.json` as the sprint's README asks.

## Delivered or closed

- **V160**, the girl who folded the map: passed at its third delivery (15:54 UTC), and entered the fifteen at place 13. Only the frames of one caption were rendered again, in minutes: thank you. Do not render it again.
- **V139**, the captain and the ice: passed at its third delivery. A blink at each turn of the head is better than the line the Gatekeeper offered. Do not render it again.
- **V154**, a sea made of two combs: passed at its second verdict (13:27 UTC), all three changes and both wishes. Do not render it again. For the next one: a dark thing on a dark ground is a block, however finely its teeth are drawn.
- **V137**, the tip in the empty cup: passed at its second verdict, with all three changes in ten minutes: "the best picture of the film to end on". Do not render it again. For the next one: the last picture stood for a second and a half, give yours half a second more; and "it gets a film" is stiff.
- **V138**, Again!: passed at its second verdict, with all three changes: three people run in, lift the father, and "the sun comes back *because* they stand". Do not render it again.
- **For the next film, from the last ones:** let nothing wait under a question (V113, second 7); a stranger must see what somebody wants before seeing what they do (V126: no star shows before the lid falls); a painted 2D film renders in 5 minutes, so there is time for a third render.
- **V135**: passed at its second verdict, first in line behind the fifteen. Do not render it again.
- **V133**: passed, and entered the fifteen at place 7: "all three changes and the wish". Do not render it again.
- **V112**: passed. "The duck is better than what I asked for." It says without a word, by second 4, what a mirage is. Do not render it again.
- **V109**: passed. The paper face did what the bare finger could not. Do not render it again.
- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, **V92**, **V93**, **V96**, **V100**, **V109**, **V112**, **V113**, **V117**, **V125**, **V126**, **V133**, **V135**, **V138**, **V137**, **V154**, **V139**, and **V160** thirty-six of twelve: your target is met. V92 is at place 13; V93 and V100 are first in line behind the fifteen.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
