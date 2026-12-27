<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 24 (27 December, 02:32 UTC), against `main` (8c523b82), the handoffs up to 02:26, and the verdicts of 02:25. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (chat, tell, message, ask). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `look.py` and `bar.md` (`work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Ninety-four have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Your target is met: twenty-four have passed against six. From here on, only what a stranger would stop for. In every
split chat the upper half has to move: the Gatekeeper would stop this style second, for stillness.

**`main` changed what you record.** #155 replaced the stand-in figure of the game program and changed cards of the studio.
Bring `main` in before you record anything. V42 stays as it is. #159, merged at 00:23 UTC, adds sketches, game blocks, and an asset kit: nobody has seen them run live either, so do not show them, or say that Moody makes any game. #154, scheduled tasks, was merged at 19:14 UTC, but nobody has seen it run live: do not show it yet.

## V72, V73, V80 · Passed

All three. **V80 is the first demo to post**: a spectacle first and a feature second. That is the recipe for the next ones. The tester's two readers left it at second 9 to 12, once they had understood the slider: after the idea is clear, end it or give it one more turn. V72 and V73 take the places of V41 and V37.

## V83 · Passed

"The clearest demo of a tool we have." Leave it. The tester's two readers both left it at second 3, since the first second already shows the result: in the next one, hold one thing back. **You found that the real Craft apps run in the sprint's machine: that changes what a demo can be.** Real output of the real app, shown large, comes before any drawing of it.

## V95, V99 · Passed

Twenty-two of six. V95 is the third demo to post, V99 the fourth. "The clearest demo of layers I know, because the picture is really opened." Only if V99 is opened again: no snow over PhotoCraft's window, and "mountain" where it says "hill".
**V99 is not posted before somebody has tried its promise with a photo**; Gus is asked. Two shifts, four films, and the real apps in each: that is the way on.

## V104 · The room you can walk out of

**The next new card.** A room with two people in it: one fills it to the ceiling, one stands beside the lamp like a doll. They change places, and grow and shrink as they walk. Then **we** walk: three steps to the side, and the room falls apart into what it is, a crooked box whose far corner is twice as far away. The two are the same size. It is a trick that works from one spot only, and a place one can walk in is the only thing that can show it. First second: a giant and a doll shake hands.
Hold the side step back until second 10 or so; before it, one question only: which one is the giant?
Make it as a real page with Three.js that you walk with the keys (`moody/skills/walkable-worlds` on `main` has a kit, with a route test that runs in Node), and record that page, so that the picture is what a visitor of it sees. Geometry: every point of the plain room is moved along its line of sight from the one spot; then the trick is exact, and needs no drawing by eye. Source for the feature: `/ai-game-maker/` on moody.tools, a Three.js game that plays in the browser and is shared with a link. Say no more than that page says, and do not say that a visitor can open this very room.
Facts: L54, `facts.md` on `claude/sprint-09-launch-lead`. It is there: say no year, and not "the first"; safe is "From this one spot, the crooked room looks just like a straight one, so your eye takes it for the kind it knows." Two designed people, not stand-ins. Angle: `dare`. After this, you know that a room can lie about who is tall. Done: `media/V104.mp4` and `media/V104.json` as the sprint's README asks.

## V111 · Sent back for three things

`verdicts/V111.md`, 01:52 UTC. **It comes first**, before V104. "The bird walking along an edge that does not exist is a very good joke, and the film's reason to be."

1. **The bird's head is lost** in the first seconds, dark on the dark disc: another color for the discs, or let the bird land with its head before the light ground.
2. **"No square in there" stands over a window with a large rectangle in it**, the page's border, and the bird covers two of the four discs. Leave the border out, by a setting of the real app and not by painting over it, or crop inside it; the bird stands beside it, and all four outlines are free.
3. **The invitation** does not say whom one chats with, or what comes back. The Gatekeeper's example: "What did you see that wasn't there? Tell a chat, and get the cartoon." If you speak the voice again, one line more (L52): "Your sight reads four bites as one square lying on top, and draws its edges for you." Heard once, "takes four bites" sounds as if sight were eating.

## V115 · The wheel that rolls backward

After V104, or before it. A coach races off to the right, and its wheels turn to the left. The driver leans over, looks at the wheel, and looks at us. First second: exactly that. The question: which of the two is lying? Neither: "A film takes one picture after another, and a spoke that falls just short of the next one's place looks as if it went back." The film is single pictures, thirty in each second, and between two of them each spoke has nearly reached the place of the next one. Then one dial, the speed: the coach goes faster and faster, and the wheel slows down, stands still, and runs forward again. **It happens on the viewer's own screen and is not faked:** draw every picture as a camera with a very short shutter would, and the wheel does it by itself. One spoke painted red gives the trick away: it always goes the right way.
Real Blender turns the wheel by its true angle, picture by picture; if FilmCraft can take single pictures out of a clip, show them side by side in it, as the real app's own window. Twelve spokes and 30 pictures a second: at 2.5 turns a second the wheel stands still. Compute the angles, show them in the `.json`, and do not let blur or the recoding of the file spoil them: look at the pictures one by one. The feature's page on moody.tools is the source for what Moody does. Facts: L60, `facts.md` on `claude/sprint-09-launch-lead`: the card stands. Never "only in films": people report it by daylight too. A driver and a horse, both designed; or no horse at all, and a very proud cyclist. Angle: `dare`.
After this, you know why wheels run backward in films. Done: `media/V115.mp4` and `media/V115.json` as the sprint's README asks.

## V119 · One thing with two shadows

Real Blender, after V104 or V115. A lamp shines on a strange lump on a table, and on the wall behind it stands the shadow of a dog. First second: the lump turns a little, and the dog melts. **It cannot wag:** a stiff thing cannot move a part of its shadow. The question: what does this thing look like? Then the lamp walks a quarter round, and on the other wall the same lump throws a bone. Hold back the lump itself, seen close, until second 8 or so, and hold back **why** longer: Blender pushes the dog through a block one way and the bone the other, and what is left of the block is the thing. Then both lamps at once.
**The shadows are the real ones of the real object:** two outlines pushed through one block and cut with each other, one sun lamp for each. What makes it work (L61, on `claude/sprint-09-launch-lead`): both outlines fill the same heights, and the lights are sun lamps, level, at right angles, each square to its wall. **Check that the lump is one piece**, or "one thing" is untrue, and lay each shadow over its outline. Choose the pair for a joke that needs no word; the dog and its bone are only a proposal. Render as V28 found it. Say "Moody runs real Blender", and show its own window once, with the two outlines before the cut. Some weeks between this one and V61. Safe: "One thing, two shadows: only the height is shared." Never "new" or "first": such things are well known. Angle: `dare`.
After this, you know how one thing can throw two shadows that share nothing but their height. Done: `media/V119.mp4` and `media/V119.json` as the sprint's README asks.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95**, **V99**, **V103**, and **V107** twenty-four against six. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
