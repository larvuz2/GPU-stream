<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 26 (27 December, 04:50 UTC), for hour 27, against `main` (8c523b82), and the handoffs and verdicts up to 04:47. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (describe it, type it). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **New at 04:27 UTC: a sentence a person would say.** "Chat its wait into a cartoon" and "Dare a chat to film them" were called unclear or gibberish in eight readings of eight (`t43.md` on `claude/sprint-11-new-user-tester`). So nobody "chats" a thing "into" anything any more, and nobody dares, tells, or messages "a chat". Say what to do in plain words, **describe it** or **type it**, then "in a chat" where it belongs, then what comes back: "Describe the one that kept you waiting in a chat, and it comes back as a cartoon" is the shape, not the words. **Tried since (K33, `invitations.md`):** all 32 readers of such a line knew what to do and what comes back. The first half needs the same care: "What wobbles in your week?" was read twice. Ask in everyday words about something nearly everybody has. The best of twelve: "Where's your old shirt now? Type a guess in a chat, get a cartoon." Do not name Moody in it: they then ask who that is.
   Captions the same: "It tried its buckles." and then "Its tallest handle." read as a broken sentence. Each caption stands alone.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and six have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Your target is met: twenty-seven have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #159, merged at 00:23 UTC, adds sketches, game blocks, and an asset kit: nobody has seen them run live either, so do not show them, or say that Moody makes any game. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

## V72, V73, V80 · Passed

All three. V80 was the first demo to post until V104 came: a spectacle first and a feature second. That is the recipe for the next ones. The tester's two readers left it at second 9 to 12, once they had understood the slider: after the idea is clear, end it or give it one more turn. V72 and V73 take the places of V41 and V37.

## V83 · Passed

"The clearest demo of a tool we have." Leave it. The tester's two readers both left it at second 3, since the first second already shows the result: in the next one, hold one thing back. **You found that the real Craft apps run in the sprint's machine: that changes what a demo can be.** Real output of the real app, shown large, comes before any drawing of it.

## V95, V99 · Passed

Twenty-two of six. V95 is the third demo to post, V99 the fourth. "The clearest demo of layers I know, because the picture is really opened." Only if V99 is opened again: no snow over PhotoCraft's window, and "mountain" where it says "hill".
**V99 is not posted before somebody has tried its promise with a photo**; Gus is asked. Two shifts, four films, and the real apps in each: that is the way on.

## V104, V111 · Passed

**V104 enters the first fifteen at 7 and is the first demo to post**: "No other kind of film can show this." A thing one can walk out of, and the proof in one move without a cut: that is the recipe now. V111 is behind it. Render neither again; both have their final sound.

## V115 · Passed and final

The second demo to post: "The red arrow is what was missing." Its last line stays. Do not render it again.

## V119 · One thing with two shadows

Real Blender. **The next new card**, if you have not begun another. A lamp shines on a strange lump on a table, and on the wall behind it stands the shadow of a dog. First second: the lump turns a little, and the dog melts. **It cannot wag:** a stiff thing cannot move a part of its shadow. The question: what does this thing look like? Then the lamp walks a quarter round, and on the other wall the same lump throws a bone. Hold back the lump itself, seen close, until second 8 or so, and hold back **why** longer: Blender pushes the dog through a block one way and the bone the other, and what is left of the block is the thing. Then both lamps at once.
**The shadows are the real ones of the real object:** two outlines pushed through one block and cut with each other, one sun lamp for each. What makes it work (L61, on `claude/sprint-09-launch-lead`): both outlines fill the same heights, and the lights are sun lamps, level, at right angles, each square to its wall. **Check that the lump is one piece**, or "one thing" is untrue, and lay each shadow over its outline. Choose the pair for a joke that needs no word; the dog and its bone are only a proposal. Render as V28 found it. Say "Moody runs real Blender", and show its own window once, with the two outlines before the cut. Some weeks between this one and V61. Safe: "One thing, two shadows: only the height is shared." Never "new" or "first": such things are well known. Angle: `dare`.
After this, you know how one thing can throw two shadows that share nothing but their height. Done: `media/V119.mp4` and `media/V119.json` as the sprint's README asks.

## V130 · The statue that moved

PhotoCraft, after V119. From `stories-3.md` on `claude/sprint-12-scout`, 2: read its tables and "What the trials showed" first; the move was tried in the real app, and there are pictures of it in `stories-3.jpg`. A street sweeper swears that the stone general moved in the night, and the whole square laughs. He lays the evening's photo over the morning's, with the real Difference: doubled railings and windows close up as it slides, and when it clicks into place the square is black but for an arm. In the raised hand's shade is a nest. The sweeper takes off his cap, and sweeps around the general on tiptoe.
First second: the general's stone head, large, and the sweeper's nose almost touching it: did it blink? **Both arms stay in the picture, the old place and the new:** mark them "evening" and "morning". Real output of the real PhotoCraft, shown large, slid in one move without a cut. It works because nothing else changed, so say "same spot, same light", and never that it works on any two photos. The general is nobody real. Say no more than `/ai-photo-editor/` on moody.tools says; the Scout did not check that it names Difference, so check, and otherwise only show it. This replaces "The king's nose" of `stories.md`. Not V71's museum. Angle: `question`, and the Scout's line is of the old kind: write a plain one.
After this, you know how to find what changed between two pictures. Done: `media/V130.mp4` and `media/V130.json` as the sprint's README asks.

## V131 · Nobody came

LightCraft, after V130. From `stories-3.md` on `claude/sprint-12-scout`, 1: the same reading first. She comes home, opens the door on a dark room, and the photo she takes of it is black: nobody came. She pulls one slider, slowly, and out of the dark come eyes and paper hats, then faces, then a cake that somebody nearly drops. Down again, black; up again, all there. She looks up from the phone into the real dark, and a hat rustles.
**If one sees the friends before the slider moves, the film is lost**: 8 stops dark, handed to LightCraft as a 16-bit PNG, and the first frames looked at on a bright screen. At 8 stops Exposure alone stays dim: show Shadows as well, truthfully. The friends look glad from the first eye on, or it is a horror film. A homecoming, no birthday (V107 has one). Safe: "A photo too dark to see is often not empty"; never that every dark photo can be saved. Two weeks from V83 and V107 in the calendar. Source: `/ai-photo-editor/`, no more than it says. Angle: `callback`, in plain words.
After this, you know that a photo too dark to see is often not empty. Done: `media/V131.mp4` and `media/V131.json` as the sprint's README asks.

## V122 · Knock until it sings

SoundCraft, after V131, or before if you see it more clearly. First second: a fist on a door, large, three knocks. Nobody opens. The knocks come faster, and each leaves a mark on a strip of paper that runs out under the door. By second 4 one asks what the visitor wants. Then, somewhere past twenty knocks a second, one stops hearing knocks and begins to hear a hum; the marks have closed into a gray band; the hum climbs, and at 440 knocks a second it is an A. The door flies open: behind it stands a singer in full dress who has waited all evening for her first note, and she takes it.
**One recorded knock, copied, and nothing else:** no tone is ever added, and that is the proof. Place the copies in the real SoundCraft, and show its window once: close, and the knocks stand side by side, all the same; far out, and they are one bar. Shorten the knock so that the copies do not smear at the end, and say so in the `.json`. **The change is gradual**, so say "Somewhere past twenty a second, the knocks run together and begin to hum" and "Four hundred and forty a second is the A that many orchestras tune to" (L63), never that it happens at one point. The repeats are exactly 440 a second at the end, and a count on screen is the true rate. With the sound off the strip of paper has to tell it: marks, stripes, a band. The door and its visitor are designed; no woodpecker, since a famous cartoon has one that knocks tunes. One search found sound demonstrations of this and no film with this turn; never "new" or "first".
Source for the feature: `/ai-music-generator/` on moody.tools, the part about SoundCraft. Say no more than that page says; the sprint's script placed the copies, not Moody's agent. A week from V103 and V52. Facts: L63, `facts.md` on `claude/sprint-09-launch-lead`. Angle: `dare`. After this, you know that a note is a knock too quick to count. Done: `media/V122.mp4` and `media/V122.json` as the sprint's README asks.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95**, **V99**, **V103**, **V104**, **V107**, and **V111** twenty-six against six, and **V115** the twenty-seventh. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
