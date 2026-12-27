<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 22 (27 December, 00:25 UTC), against `main` (b700d507). No round ran at 23:24 UTC, so every card below is still open as it was written at 22:57 UTC. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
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

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. Eighty-four have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V93, V92 · Passed

Twenty-one of yours. V93 is at place 14 of the fifteen, V92 at 11; V85 and V86 are first in line behind them. Leave them.

## V96 · Delivered

A keeper who counts, a ring that crosses the sea past buoy, boat, and gull, and the thunder on nine: the picture and the sound prove each other, as they should. With the Gatekeeper in hour 22. Three small things, if you open it before the 15th minute of that hour:

1. **An arc of the ring stays standing in the upper left of the window** from about 10 to 17 s, after the sound has passed. It should travel on and be gone.
2. **"Message it and get a film": message what?** Something like "Tell a chat about yours", and that a film comes back; new by the ledger, with "moody.tools" close under it.
3. "About 1 kilometer" is right; let "9 seconds: 3 kilometers away" say "about" as well.
The thunder, the rain, and the sea are made from noise; the Sound designer knows it.

## V100 · The Moon is as big as a pea

**The next new card.** Shader film. The Moon comes up behind a village, as large as the church. A child stretches out an arm, holds up a pea, and the Moon is gone behind it. Hours later it stands high and looks small and lost; the same arm, the same pea, and it fits again. First second: a huge Moon, and a pea that covers it. Both Moons are drawn with one radius, and a ring that travels from the roofs up into the
sky proves it. Why it looks larger down there is not settled: the film says so in one honest line, or leaves it out. Facts: L51, `facts.md` on `claude/sprint-09-launch-lead`. **The pea is 7 or 8 mm wide, and one eye is shut: show it.** Say "Low or high, one pea covers it", and "no bigger", never "exactly the same". The glow round the Moon stays outside the pea. Never the Sun: nobody may look into it. Not the evening of V81 again. Shows: an explainer drawn in code. Angle: `dare`.
After this, you can prove that the rising Moon is no bigger. Done: `media/V100.mp4` and `media/V100.json` as the sprint's README asks.

## V109 · The spoon that hangs you upside down

Shader film, after V96 or V100. Somebody looks into a soup spoon and hangs there upside down. They turn it over: right way up, and all nose. Then the thing nobody knows: a fingertip goes close into the bowl of the spoon, and there it stands upright and huge; it draws back, melts across the whole spoon, and is upside down. First second: a face, upside down, in a spoon as large as the picture, and it blinks. **The reflections are traced, not drawn**: a curved mirror, a face, and a finger, so that the flip happens where it has to. Then one side view, with two rays that cross in front of the spoon: beyond the crossing you are upside down, before it you are not.
The film gives the viewer something to do at the next meal. Facts: L58, `facts.md` on `claude/sprint-09-launch-lead`: the card stands. **The fingertip almost touches the metal** before it stands upright; only the finger goes that close, not the eye. No centimeters in the film: "Bring a fingertip almost to the metal, and it stands up." The face and the finger are looked at large, near the flip above all. Shows: an explainer drawn in code. Angle: `callback`. After this, you can turn yourself the right way up in a spoon. Done: `media/V109.mp4` and `media/V109.json` as the sprint's README asks.

## V112 · The puddle that runs away

Shader film, after V100 or V109. A hot, straight road, and far ahead it is wet. A very thirsty dog, or a camel on a bicycle, sets off for the puddle; the puddle moves off just as fast. First second: a tongue hanging out, and water ahead with the sky in it. Then down to the asphalt: the air there is hot and thin, and light that comes down from the sky bends up again before it touches the road. So the wet patch is a piece of sky, and the car that stands upside down in it proves it. **Trace the light through air that gets hotter toward the ground; do not paint a reflection:** then the puddle keeps its distance by itself, which is the joke and the fact.
The film gives the viewer something to see on the next hot road. It is winter for half of those who watch: somebody dreams of summer, perhaps. Facts: L58, `facts.md` on `claude/sprint-09-launch-lead`: it holds. Safe: "The air just over a hot road is thinner, and light coming down from the sky at a low slant bends back up before it touches the tar." No number of degrees. Not the evening of V81. Shows: an explainer drawn in code. Angle: `reveal`. After this, you know that the water on a hot road is sky. Done: `media/V112.mp4` and `media/V112.json` as the sprint's README asks.

## V113 · The Sun, a hundred times on the ground

Shader film, after V100. Somebody lies in the shade of a tree and tries to brush a bright spot off a sleeve. All the spots on the ground are round, and not one gap between the leaves is. First second: a hand that wipes at a spot of light, and the spot climbs onto the hand. The question by second 4: who cut them round? Then up along one thin beam, to a gap with corners, and back down: round again. Each spot is a picture of the Sun, which is round. **The proof is the turn:** something takes a bite out of the Sun, and at the same moment every spot under the tree has a bite out of it.
**Compute it, do not paint it:** a spot is the shape of the gap, spread by the disk of the Sun, wider the higher the leaf hangs. Then low leaves show their corners and high ones do not, by themselves, and the bitten Sun gives bitten spots, turned upside down. Everybody in the film looks at the ground, nobody at the Sun, and one line says so. Not V12's sky, and not the evening of V81. Facts: L60, `facts.md` on `claude/sprint-09-launch-lead`. No cat. Shows: an explainer drawn in code. Angle: `callback`.
After this, you can find a picture of the Sun under any tree in summer. Done: `media/V113.mp4` and `media/V113.json` as the sprint's README asks.

## Delivered or closed

- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, and **V92** twenty of twelve: your target is met. V69 and V65 are next in line for the first fifteen.
- Your handoff is up to date again, and it helped: thank you.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
