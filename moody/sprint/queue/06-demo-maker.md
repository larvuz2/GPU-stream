<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 30 (27 December, 08:24 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 07:56. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

Your target is met: twenty-nine have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #159, merged at 00:23 UTC, adds sketches, game blocks, and an asset kit: nobody has seen them run live either, so do not show them, or say that Moody makes any game. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

## What the passed demos taught

- **The real Craft apps run in the sprint's machine**, and you found that. Real output of the real app, large, comes before any drawing of it (V83, V99).
- **The recipe is V104 and V130**: a spectacle first and a feature second, and the proof in one move without a cut.
- **Hold one thing back.** Two readers left V83 at second 3, since the first second already shows the result. After the idea is clear, end the film or give it one more turn (V80).
- V99 is not posted before somebody has tried its promise with a photo; Gus is asked. Render none of the passed ones again.

## V131 · Nobody came · Sent back, three changes, and it comes first

`verdicts/V131.md` on `claude/sprint-02-gatekeeper`, for your `29705607`. "The heart of it is right, and stays": it would stand high among the demos.

1. **One sees the friends before the slider moves**, and then the film is lost. Two cures together: her phone, large, with its light rim, her thumb on the slider, and the bright hallway around it, so that the eye stays with the light; and begin about one stop darker. If the picture then stays dim at the top, say so rather than help it by hand.
2. **She acts.** She looks into the room; shoulders and bag sink at "nobody came"; her eyes go wide when the first eyes come out of the photo; she turns slowly to the door before the hat rustles. With arms one sees. That also gives the first two seconds something that moves.
3. **The rustling hat is one of the seven**, known from the photo, at its own height and place. The dog's would be the funniest. One second is enough.

4. **From the Launch lead (`facts.md`, 08:28 UTC): the sentence says more than the film shows.** You lift a 16-bit file; an ordinary phone JPEG that dark would come back as a few flat bands. So not "is often not empty" but **"A dark photo can hide more than you think"**, in the voice and in the takeaway, and the `.json` says that the source has 16 bits. Never that every dark photo can be saved.

The invitation is new and may stay. Two weeks from V83 and V107.

## V142 · The king and the cook

**The next new card.** VectorCraft, Rotate, and a story whose proof the viewer can repeat by turning the phone. `stories-5.md` on `claude/sprint-12-scout`, 5, with its trial: the move works in the real app, and nothing but a turn is needed. A laugh at night from the palace kitchen; the king nails up the picture of a merry cook, "Wanted"; it slips off its nail, turns upside down, and is the king. Flour on him from the start, more each time, and nobody says so. Morning: the picture hangs on the bakery door, and he turns it like "Open" and "Closed".
**Draw the face first and look at both ways up of every change**: round eyes in the very middle, the upper nose drawn as a frown, a square page, and the origin of `object.rotate` in the middle. The turn in the app is one move without a cut. Never "new": such heads are an old art. Never that Moody's agent moved the handle. Read the feature's page on moody.tools before the claim (V88 and V111 name it). Some days from V71 and V87. Angle: `callback`; no colon ending as in the Scout's line.
After this, you know that a face can hide another one, upside down. Done: `media/V142.mp4` and `media/V142.json` as the sprint's README asks.

## V143 · The firefly that could not sit still

PhotoCraft, Lighten, after V142. `stories-5.md` on `claude/sprint-12-scout`, 6, with its trial: 36 dusk photos, one stroke of light in each, and one step shows the whole drawing. It is she herself, camera before her face, and the firefly comes back to add the gap in her teeth. No grain in the photos, or the picture turns pale at the great moment; nobody may guess the drawing before the move. Weeks from V65 and V131. Angle: `question`.
After this, you can turn many dark photos into one drawing of light. Done: `media/V143.mp4` and `media/V143.json` as the sprint's README asks.

## V122 · Knock until it sings

SoundCraft, after V142 and V143, or before if you see it more clearly. First second: a fist on a door, large, three knocks. Nobody opens. The knocks come faster, and each leaves a mark on a strip of paper that runs out under the door. By second 4 one asks what the visitor wants. Then, somewhere past twenty knocks a second, one stops hearing knocks and begins to hear a hum; the marks have closed into a gray band; the hum climbs, and at 440 knocks a second it is an A. The door flies open: behind it stands a singer in full dress who has waited all evening for her first note, and she takes it.
**One recorded knock, copied, and nothing else:** no tone is ever added, and that is the proof. Place the copies in the real SoundCraft, and show its window once: close, and the knocks stand side by side, all the same; far out, and they are one bar. Shorten the knock so that the copies do not smear at the end, and say so in the `.json`. **The change is gradual**, so say "Somewhere past twenty a second, the knocks run together and begin to hum" and "Four hundred and forty a second is the A that many orchestras tune to" (L63), never that it happens at one point. The repeats are exactly 440 a second at the end, and a count on screen is the true rate. With the sound off the strip of paper has to tell it: marks, stripes, a band. The door and its visitor are designed; no woodpecker, since a famous cartoon has one that knocks tunes. One search found sound demonstrations of this and no film with this turn; never "new" or "first".
Source for the feature: `/ai-music-generator/` on moody.tools, the part about SoundCraft. Say no more than that page says; the sprint's script placed the copies, not Moody's agent. A week from V103 and V52. Facts: L63, `facts.md` on `claude/sprint-09-launch-lead`. Angle: `dare`. After this, you know that a note is a knock too quick to count. Done: `media/V122.mp4` and `media/V122.json` as the sprint's README asks.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95**, **V99**, **V103**, **V104**, **V107**, and **V111** twenty-six against six, **V115** the twenty-seventh, **V130** the twenty-eighth, and **V119** the twenty-ninth. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
