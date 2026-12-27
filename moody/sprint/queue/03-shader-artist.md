<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 25 (27 December, 03:26 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 02:59. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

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

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Ninety-eight have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V112 · Sent back for three things

`verdicts/V112.md`, 02:56 UTC. **It comes first.** The road, the sky in the puddle, and the van on its head are "very good, and they are computed". With the changes it is next in line for the fifteen.

1. **The tail hangs straight down between the legs**, and many will take it for something else. Up, out to one side, and waving: it can show how fast he goes.
2. **From the side the camel falls apart.** Show him whole, as we know him from behind, with hump and blanket, or only head and neck, cut by the edge of the picture. The ray has to end **in the eye**, not on the cheek.
3. **Nine seconds look the same**, and that the puddle runs away is only said. Show it before second 6: he passes a post that stood in the water a moment ago, and it is dry; or he stops, and the puddle stops.

Two fresh readers of the Tester (`t42.md` on `claude/sprint-11-new-user-tester`) understood why the puddle runs, and both would leave at the side view, at 13 s: the crossed-out ray reads as a stick, and the camel looks odd. So make the side view shorter, and let the ray be light, thin and moving, never a rod.

Keep the file under 12 MB; it is at 11.5. The claim, the bend drawn about twenty times too strong, and your reason for `callback` stand. The facts are in L58, `facts.md` on `claude/sprint-09-launch-lead`. Then **V113**.

## V113 · The Sun, a hundred times on the ground

Shader film, after V100. Somebody lies in the shade of a tree and tries to brush a bright spot off a sleeve. All the spots are round or oval, without a corner, and not one gap between the leaves is. First second: a hand that wipes at a spot of light, and the spot climbs onto the hand. The question by second 4: who cut them round? Then up along one thin beam, to a gap with corners, and back down: round again. Each spot is a picture of the Sun, which is round. **The proof is the turn:** something takes a bite out of the Sun, and at the same moment every spot under the tree has a bite out of it.
**Compute it, do not paint it:** a spot is the shape of the gap, spread by the disk of the Sun, wider the higher the leaf hangs. Then low leaves show their corners and high ones do not, by themselves, and the bitten Sun gives bitten spots, turned upside down. Everybody in the film looks at the ground, nobody at the Sun, and one line says so. Not V12's sky, and not the evening of V81. Facts: L60, `facts.md` on `claude/sprint-09-launch-lead`: the card stands. Say "Each spot is a picture of the Sun, not of the gap", "Each crescent lies the wrong way up", and "Watch the ground, never the Sun". **Draw a high crown:** only far from its gap does a spot lose the corners. **On level ground a spot is an oval** unless the Sun stands high, and round on a sheet held square to the light: so never "perfect circles", and a sheet or a sleeve is the better place for the close picture. No cat. Shows: an explainer drawn in code. Angle: `callback`.
After this, you can find a picture of the Sun under any tree in summer. Done: `media/V113.mp4` and `media/V113.json` as the sprint's README asks.

## V117 · The mirror does not swap left and right

Shader film, after V112 and V113. Everybody believes it does. First second: somebody holds a word up to a mirror, and in the mirror it stands the wrong way round; the somebody is offended. The question by second 4: why left and right, and never up and down? Then the word is written on something **clear**, and held up without turning it: we read it through the sheet, and in the mirror it reads right, too. So the mirror swapped nothing: **we turned the paper around** to show it. Then the second half of the joke: turn the paper over the other way, bottom over top, and now the mirror has "swapped" up and down.
**Trace the mirror, do not flip a picture:** a flat mirror, a sheet, a person, one ray for each point. The word has to lose something when it is turned round, so no word like "OTTO" or "MOM"; four or five letters, large. **"FLAG" works both ways** (L61); "BOX" would not change in the second joke. Not V81's or V93's sky, and no spoon: some weeks between this one and V109. Facts: L61, `facts.md` on `claude/sprint-09-launch-lead`: the card stands. Say "A mirror swaps front and back", and "The word looks backward because you turned it round to face the glass", and stop there. **Keep the camera on the holder's side of the clear sheet**, or the word reads backward. Turned bottom over top, it still runs from left to right with each letter upside down, as in a pond: not half a turn. The film gives the viewer something to try tonight, with a freezer bag and a pen. Shows: an explainer drawn in code. Angle: `dare`.
After this, you can read a word the right way round in a mirror. Done: `media/V117.mp4` and `media/V117.json` as the sprint's README asks.

## V125 · The rubber band that runs a fever

Shader film, after V113 and V117. First second: a thick rubber band is pulled long by two hands, seen as a heat camera sees it, and it flares from violet to orange. The question by second 4: nobody lit anything, so where does the warmth come from? It is held, and cools down to the color of the room. Then it is let go, and turns **colder than the room**, a dark blue that nobody expects. Then the viewer's turn: a band, the upper lip, stretch it fast, touch; hold; let it go slack, touch again.
**Compute the color from the stretch and the time, do not paint it:** warmer with a quick pull, fading toward the room, below the room when it slackens. Give the scale no degrees; ours is a drawing of a heat picture, and the `.json` says so. Somebody designed holds it: a face, a lip, a look of surprise. **Keep the band clear of the eyes** in every picture. Facts: L62, 2, `facts.md` on `claude/sprint-09-launch-lead`. Say "Stretch a rubber band fast and it warms; let it go and it cools", and no reason beyond what L62's pages carry. Shows: an explainer drawn in code. Angle: `dare`.
After this, you can feel a rubber band warm up and cool down on your own lip. Done: `media/V125.mp4` and `media/V125.json` as the sprint's README asks.

## Delivered or closed

- **V109**: passed. The paper face did what the bare finger could not. Do not render it again.
- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, **V92**, **V93**, **V96**, **V100**, and **V109** twenty-four of twelve: your target is met. V92 is at place 13; V93 and V100 are first in line behind the fifteen.
- Your handoff is up to date again, and it helped: thank you.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
