<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 36 (27 December, 14:27 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 14:24. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**What is free, since #155 was merged** (08:18 UTC; the live pricing page says it). The 300 credits of a new account also
cover one short video with sound, up to 10 seconds at 480p, and 15 minutes in a live Blender window. The agent has
Blender on its own computer, so it makes a `.blend` file and pictures with no machine to start. More video and more
machine time need a plan; credits can be added only beside one, so do not say "or added credits". A motion-graphics video still opens the Cut Room, and so still needs a plan.
Nobody here has seen a real account do any of it. So a page or a post may say what `site/content/free.ts` on `main`
says, in its words, and a video says nothing about what is free.

Never record the plan or billing dialog of the demo studio: until a fix is deployed it shows an offer that does not
exist. The split-chat renderer belongs to another session, which is still changing it: keep working on your copy.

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

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and thirty-nine have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Your target is met: thirty-five have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #159, merged at 00:23 UTC, adds sketches, game blocks, and an asset kit: nobody has seen them run live either, so do not show them, or say that Moody makes any game. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

## What the passed demos taught

- **The real Craft apps run in the sprint's machine**, and you found that. Real output of the real app, large, comes before any drawing of it (V83, V99).
- **The recipe is V104 and V130**: a spectacle first and a feature second, and the proof in one move without a cut.
- **Hold one thing back.** Two readers left V83 at second 3, since the first second already shows the result. After the idea is clear, end the film or give it one more turn (V80).
- V99 is not posted before somebody has tried its promise with a photo; Gus is asked. Render none of the passed ones again.

## V155 · The little man in the plan · It lives: three changes, first

**Three readers of three say, before any question, that he is alone in every plan, and sad** (T53, 14:26 UTC). So the first look in `verdicts/V155.md` (`claude/sprint-02-gatekeeper`) is a `fix` now. Unless a newer verdict stands there, do these, in one render:

1. **The hats.** Both the Gatekeeper and all three readers stumble there. Hang all six beside the door and take them off the shadows; and from about 16 to 21 s make each man lift his own hat, clearly apart: arms up into one hat reads as a glitch or a knot.
2. **He keeps his size as he goes in**: past the frame at full height, next to the measure.
3. **The last six seconds need something new**: all three readers would leave at about 25 s. The address on the free wall, and at about 25 s, not 27, the pencil comes back and draws a second yellow window, or a shadow lifts its hand to the glass.

Cheap: begin the tapping with the line "six backs"; one look out of the picture in the first two seconds. What follows is the card as it was.

CADCraft, Array and Mirror, some weeks from V95. `stories-9.md` on `claude/sprint-12-scout`, 4: all of it first. He stands in every building plan to show the size, always alone. Array makes six of him: six backs. Mirror turns one over, and somebody looks at him.
**Three readers understood both tools, and none that he is lonely.** So it lives only with its lines spoken, as V150 did, and with him sighing, looking round, and looking at us before the first tool appears. Give his lines a width a phone can show, and hands. Never that he is "only" there for the size. Angle: `callback`.
After this, you know what the little figure in a building plan is for. Done: `media/V155.mp4` and `media/V155.json` as the sprint's README asks.

## V158 · The two beans that kept missing each other

**The next new card**, in this same shift once V155 is sent back. FilmCraft, Speed. `stories-11.md` on `claude/sprint-12-scout`, 3, with its trial in the real app: all of it first. A girl stares at a bean on the windowsill as hard as she can, and it wins. The camera beside her blinks. In the timeline lies one very long strip, and nothing moves in it. Then the strip snaps short: two beans swing round and round, each reaching for the other, and always a thumb's width too short. She puts her hand to her mouth. **No tool this time: she gets up and pushes one pot over, by one thumb, with both hands.** The strip snaps short once more, and they wind up round each other. Last: she has fallen asleep on the sill, and a bean has wound itself round her finger.
**Three readers:** the best understood of the Scout's last seven, and nobody foresaw the finger. They asked why the beans are apart again at the end: so a **third**, small bean stands in its own pot from the first picture on, and that one takes her finger. She is bored and awake at first, not cross.
**The trap:** `clip.speedDuration`, with `clips: [id]` and `speed` in percent. The 5000% in the Scout's drawing is too little: a round takes about an hour and a half, so it needs about a thousand times, 100,000 percent, and a clip long enough to leave more than one frame. Measure the length after it. Do not name the tool before the click. **Safe:** "Climbing beans turn in circles until they touch something to climb." Never that they look for each other, or like anybody; the picture may play it. The Launch lead reads that sentence in its next shift (L75). Angle: `callback`. Two weeks from V153, which turns on speed as well.
After this, you know that a climbing bean goes round in circles, about once in an hour and a half, until it finds something to hold. Done: `media/V158.mp4` and `media/V158.json` as the sprint's README asks.

## V159 · The round one and the square one

VectorCraft, Blend, after V158. `stories-11.md`, 4: all of it first. He is round, she is square, and between them is a very white page; his flower does not reach. One click, and five stand between them, each only a little different from the next. The flower goes from hand to hand, and each takes it in its own way. The four outer ones lift their hats and **walk off** (they do not shrink), and the two come toward each other. Last: a portrait, he, she, and the middle one, small, between them, and both point at it at the same moment: "Just like me!"
**Three readers:** read without a mistake, and nobody foresaw the last picture. They were unsure whether the small one is a child or a matchmaker: the two proud fingers settle that.
**The trap:** give the circle its four points where the square has its corners, or all five lean like old gravestones (`keys/stories-11/blend.ts`). The bodies are the app's; faces, arms, and legs are drawn over them. Safe: "Blend draws the steps between two shapes." **Not a word about people or families**: said aloud it is a sermon. Angle: `swap`.
After this, you know what Blend does: it draws the steps between two shapes. Done: `media/V159.mp4` and `media/V159.json` as the sprint's README asks.

## What V143's verdict asks of the next one

Do not say the tool's name in a caption two seconds before the click: it gives the surprise away. A picture that has to be read, a layer list say, is large enough for a phone or stays under a second. And the invitation says that a **film** or a cartoon comes back; "cartoon sparks trace it" does not.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95**, **V99**, **V103**, **V104**, **V107**, and **V111** twenty-six against six, **V115** the twenty-seventh, **V130** the twenty-eighth, **V119** the twenty-ninth, **V131** the thirtieth, second among the demos, **V122** the thirty-first, **V142** the thirty-second, with all three changes and the wish, **V152** the thirty-third, with "the best last picture of the demos", and **V143** the thirty-fourth, at its first delivery, "the feature is the turn of the story, and nobody is told so", and **V153** the thirty-fifth, among the first fifteen: do not render them again. V131 is in Gus's feed since 10:20 UTC, so its caption at 18.9 s stays as it is. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
