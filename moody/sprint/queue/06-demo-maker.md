<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Feature demo maker

Brought up to date in hour 22 (27 December, 00:25 UTC), against `main` (b700d507). No round ran at 23:24 UTC, so every card below is still open as it was written at 22:57 UTC. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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
   **New at 22:30 UTC, from the tester (`t37.md`): both readers understood every offer, and neither knew what "a chat" is or where it is.** So let "moody.tools" come on while the invitation still stands on screen, in the same picture, close under it, and let the voice go on to it without a pause. A question typed alone gets an answer, not a film: the line has to ask for a film, a cartoon, or a video.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `look.py` and `bar.md` (`work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Eighty-one have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

Your target is met: twenty-two have passed against six. From here on, only what a stranger would stop for. In every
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

## V91 · Passed

The second demo to post, after V80, with its final sound. **V103 is the next new card.**

## V103 · Delivered; three things before the verdict

Seventeen minutes for a film with a real cut in the real SoundCraft: strong. The Gatekeeper had finished before it came, and judges it in hour 22, **from the 15th minute on**. I looked at a frame every 1.3 s, and at 10.6 to 12.4 s closely. Change these at once:

1. **The joke is not taken.** The needle breaks under the mosquito, and it hangs in the air where it sat. It should fall: legs out, one startled look at us, down behind the hills or into the lake, and later climb out wet, looking for another place to sit. That is the turn of the film, and the picture that is missing: for 25 seconds the mosquito is in one place and the view is one.
2. **The invitation promises something odd.** "Message a chat and get its video": the video of a noise? Whoever has a whistle in a recording wants it gone. Keep the question, and let the rest ask for a film of that noise as a creature, since that is what you did with it. New by the ledger, with "moody.tools" close under it. And nothing that says Moody finds the whistle by itself: you gave SoundCraft the pitch.
3. **"Same voice, no whine":** "whistle", as in the rest of the film. The hills are pointed: "these hills are a voice" is enough.

If there is time: something small before second 9, when the slot comes; now the first turn is late.

## V104 · The room you can walk out of

**The next new card.** A room with two people in it: one fills it to the ceiling, one stands beside the lamp like a doll. They change places, and grow and shrink as they walk. Then **we** walk: three steps to the side, and the room falls apart into what it is, a crooked box whose far corner is twice as far away. The two are the same size. It is a trick that works from one spot only, and a place one can walk in is the only thing that can show it. First second: a giant and a doll shake hands.
Hold the side step back until second 10 or so; before it, one question only: which one is the giant?
Make it as a real page with Three.js that you walk with the keys (`moody/skills/walkable-worlds` on `main` has a kit, with a route test that runs in Node), and record that page, so that the picture is what a visitor of it sees. Geometry: every point of the plain room is moved along its line of sight from the one spot; then the trick is exact, and needs no drawing by eye. Source for the feature: `/ai-game-maker/` on moody.tools, a Three.js game that plays in the browser and is shared with a link. Say no more than that page says, and do not say that a visitor can open this very room.
Facts: L54, `facts.md` on `claude/sprint-09-launch-lead`. It is there: say no year, and not "the first"; safe is "From this one spot, the crooked room looks just like a straight one, so your eye takes it for the kind it knows." Two designed people, not stand-ins. Angle: `dare`. After this, you know that a room can lie about who is tall. Done: `media/V104.mp4` and `media/V104.json` as the sprint's README asks.

## V107 · Why the kitchen came out orange

LightCraft, after V104, or before it if a room in 3D is too much for one shift. Somebody bakes a white cake and takes a picture of it: the cake is orange. They look up: it is white. Down: orange. Who is wrong? Nobody. The lamp is orange, the eye has allowed for it, and the camera has not. Then one setting in the real LightCraft, and the cake turns white, and with it the window behind it blue. First second: an orange cake on a phone, held before the same cake in white.
As in V83, the picture is ours, drawn in code, and every changed one is LightCraft's own output; its page on moody.tools is the source for what the app does. V83 lost both readers at second 3 because it gave the result away: hold the white cake back until the question stands. **The window has to have daylight or dusk in it** (L56); at night it stays dark. Safe: "Your eye allows for the lamp. The picture kept it", not "a camera cannot". Two weeks between the two. Facts: L56, `facts.md` on `claude/sprint-09-launch-lead`. Angle: `callback`. After this, you know why photos by lamplight come out orange.
Done: `media/V107.mp4` and `media/V107.json` as the sprint's README asks.

## V111 · The square nobody drew

VectorCraft, after V103, or instead of V104 if that is too much. Four dark discs, each with one quarter cut out; turn them until the cuts face each other, and a bright square stands between them, brighter than the paper, with edges where there are none. Nobody drew it. Turn the discs a little: gone. First second: the square is there, and somebody tries to pick it up by its corner. Hold back that it is not there until second 5 or so.
Four shapes and nothing else is what a vector app does exactly: make them in the real VectorCraft, turn them there, and show its outlines, in which there is no square. As in V88, say in the `.json` which pictures are the app's own. Two weeks between V88 and this one. Facts: L59, `facts.md` on `claude/sprint-09-launch-lead`. Safe: "Your sight takes the four bites for one square lying on top, and draws its edges for you", and "Gaetano Kanizsa made these shapes famous in 1955", never that he was the first. Why it looks brighter is not settled. Angle: `dare`. After this, you can draw something by leaving it out. Done: `media/V111.mp4` and `media/V111.json` as the sprint's README asks.

## V115 · The wheel that rolls backward

After V104, or before it. A coach races off to the right, and its wheels turn to the left. The driver leans over, looks at the wheel, and looks at us. First second: exactly that. The question: which of the two is lying? Neither: a film is single pictures, thirty in each second, and between two of them each spoke has nearly reached the place of the next one. Then one dial, the speed: the coach goes faster and faster, and the wheel slows down, stands still, and runs forward again. **It happens on the viewer's own screen and is not faked:** draw every picture as a camera with a very short shutter would, and the wheel does it by itself. One spoke painted red gives the trick away: it always goes the right way.
Real Blender turns the wheel by its true angle, picture by picture; if FilmCraft can take single pictures out of a clip, show them side by side in it, as the real app's own window. Twelve spokes and 30 pictures a second: at 2.5 turns a second the wheel stands still. Compute the angles, show them in the `.json`, and do not let blur or the recoding of the file spoil them: look at the pictures one by one. The feature's page on moody.tools is the source for what Moody does. Facts: L60, `facts.md` on `claude/sprint-09-launch-lead`. A driver and a horse, both designed; or no horse at all, and a very proud cyclist. Angle: `dare`.
After this, you know why wheels run backward in films. Done: `media/V115.mp4` and `media/V115.json` as the sprint's README asks.

## Delivered or closed

- **V31**, **V35** to **V42**, **V54**, **V56**, **V57**, **V58**, **V59**, **V72**, **V73**, **V80**, **V83**, **V88**, **V91**: passed. With **V95** and **V99** twenty-two against six. **V84** is dropped: V103 takes its question. **D01** and **D02**: passed.
- A split chat is allowed again, since Gus likes every style; it still has to move in its upper half. **V80** and **V57** are the demos in or near the first fifteen, and they have none. V58 to V73 replace four weak films and do not count twice.
