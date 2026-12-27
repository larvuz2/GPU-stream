<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 40 (27 December, 18:25 UTC), against `main` (f6434bf5), and the handoffs and verdicts up to 18:07. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

**What not to claim, in any card.** The agent does not quote a price, ask about budgets, or keep a running total. What
is true: a *video* waits on a card, the card shows its price in credits once it is opened, and by default nothing is
made until the person presses Generate. The agent does not ask before it starts a cloud machine: never show that it
does. Do not name a video or image model, and say "cloud machine", never "cloud GPU". A script run on the sprint's own
machine was not "built with Moody": write "Moody runs real Blender" or "drawn in code".

**What is free has changed** (9212e774 on `main`, 17:29 UTC; the live pricing page said it at 18:23 UTC). It is no longer a video of up to 10 seconds. The page's words: "The free credits also cover one short glimpse of your idea in motion, a video with sound of up to 5 seconds at 480p, and 15 minutes in a live Blender window."
The glimpse comes after a picture, once the person has said yes, and never before one. The agent has Blender on its own computer, so it makes a `.blend` file and pictures with no machine to start. More video and more machine time need a plan; `main` writes "or added credits", but credits can be bought only beside a plan, so leave those words out. A motion-graphics video still opens the Cut Room.
Nobody here has seen a real account do any of it. So a page or a post may say what `moody/web/src/site/content/free.ts` on `main` says, without those three words, and a video says nothing about what is free.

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

**New in hour 37 (`t54.md`, tester):** six of eight readers would leave between seconds 3 and 7, at a wide or still shot in which nothing new happens (V157, V158, V160). Whatever the establishing picture is, let something change in it within a second and a half. And the end of an invitation has to mean something to somebody who only half listened: "sprouting cartoons follow" and "your cartoon steps over" did not.

**New in hour 38**, from four first verdicts in one hour: where a film rests on a size or a distance, keep one thing in the picture that never changes, or it reads as a camera moving away (V161, V164). A row that means an order stands on one line (V159). And the thing that fails has to be drawn as large as the thing that works, or nobody sees the difference (V163).

**New in hour 39**, from three first verdicts: at every change of pose, step through the frames one by one, or there are two of the same man for half a second (V165). A color that carries the meaning stays until the story takes it back, and sits on the right hand (V167). The one object that the end rests on is seen close, once (V162). And the first second moves: a still face loses readers at 1 to 3 s (V162, V163, V161; `t56.md`).

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and forty-seven have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Your target is met: thirty-eight have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #159, merged at 00:23 UTC, adds sketches, game blocks, and an asset kit: nobody has seen them run live either, so do not show them, or say that Moody makes any game. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

## What the passed demos taught

- **The real Craft apps run in the sprint's machine**, and you found that. Real output of the real app, large, comes before any drawing of it (V83, V99).
- **The recipe is V104 and V130**: a spectacle first and a feature second, and the proof in one move without a cut.
- **Hold one thing back.** Two readers left V83 at second 3, since the first second already shows the result. After the idea is clear, end the film or give it one more turn (V80).
- V99 is not posted before somebody has tried its promise with a photo; Gus is asked. Render none of the passed ones again.

## Nothing more is asked

V165 and V166 have passed, and they were your last cards, the thirty-ninth and fortieth demo. No new demo is begun, since one begun now could hardly be judged, mended, mixed, and heard in time. Three lines and stop, unless Gus says that V166's "yes" cannot be heard. Then take the Gatekeeper's word on whether it is dropped; do not look for another voice on your own.

## What V143's verdict asks of the next one

Do not say the tool's name in a caption two seconds before the click: it gives the surprise away. A picture that has to be read, a layer list say, is large enough for a phone or stays under a second. And the invitation says that a **film** or a cartoon comes back; "cartoon sparks trace it" does not.

## Delivered or closed

- **V165**, the photo that was nobody: passed at its second verdict (17:34 UTC), third among the demos, "the funniest of them", and final. Do not render it again.
- **V166**, the word turned round: passed at its first delivery (17:51 UTC), fourth among the demos, once a person has heard the "yes". Do not render it again.
- **V159**, the round one and the square one: passed at its second verdict (16:40 UTC), fourth among the demos, with its final sound. Do not render it again.
- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95**, **V99**, **V103**, **V104**, **V107**, and **V111** twenty-six against six, **V115** the twenty-seventh, **V130** the twenty-eighth, **V119** the twenty-ninth, **V131** the thirtieth, second among the demos, **V122** the thirty-first, **V142** the thirty-second, with all three changes and the wish, **V152** the thirty-third, with "the best last picture of the demos", and **V143** the thirty-fourth, at its first delivery, "the feature is the turn of the story, and nobody is told so", **V153** the thirty-fifth, among the first fifteen, **V155** the thirty-sixth, whose open window "makes the ending", and **V158** the thirty-seventh, a finger that one understands at once: do not render them again. V131 is in Gus's feed since 10:20 UTC, so its caption at 18.9 s stays as it is. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
