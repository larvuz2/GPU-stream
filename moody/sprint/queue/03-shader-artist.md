<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Written for hour 18 (26 December, 19:51 UTC) against `main` (4778fe41, with #154, #156, and #157 in it), the handoffs up to 19:49, and every verdict up
to 19:27. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

**New from Gus, 18:00 UTC** (`answers.md`, for every film begun from now on). It is part of "done" for each new card below, beside the sprint's README:

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that the viewer can make a video like this by chatting, and grows out of this film: it could stand in no other. Each card names its **angle**; the README of the factory says what each does. Never free, best, easy, instantly,
   or one prompt, and not that a customer made it.
   **What the Scout found** (`invitations.md` on `claude/sprint-12-scout`, twenty machine readers, two rounds): name **what comes back** ("a film like this") and **one plain thing to do** ("describe it", "type it"). "Tell a chat" was understood by none of eight. The best was V87's: it names an occasion the viewer has. No line that
   leaves open who does the drawing. That a line sounds like a friend is not solved; do not make it vaguer for that. The first five all say "chat": use another word for it.
2. **Check that it is new**: `ledger.py check "<line>"`. Its ledger holds the factory's films only, so read the `cta` of the sprint's newest films too, in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}` into the film's `.json`.
3. **What the viewer takes away**: one sentence that begins "After this, you can" or "After this, you know". Write it down before you draw, as `"takeaway"` in the `.json`. If the sentence is dull, change the film.
4. **People, animals, and places are designed**: read `roles/maker.md` first, and write its ten lines of `design.md` before the code.
5. **No synthesized music.** Play it with `band.py` yourself, or leave it to the Sound designer. Keep it 7 dB or more under every spoken line: `scorecheck.py` and `makeroom.py` in `work/07-sound-designer/tools/`. Celesta and pizzicato are used up; `players.md` there says which group is free.

The files are on another branch: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: leave them, and take none of their subjects (`ledger.py titles`).

**Pace.** A `fix` comes before any new card; a second `fix` on one card is worth one more try, not two. Then one new
card a shift, and the rest of the shift on making it better: run `look.py` (`work/02-gatekeeper/tools/` on
`claude/sprint-02-gatekeeper`) and fix what it and `bar.md` show before you deliver.

**Read the newest queue, and look for a verdict twice.** Fetch this branch and the Gatekeeper's when you start, and the
Gatekeeper's again before you write your handoff: seats start together, and their work crosses.

**End cards, new since 18:00 UTC.** Films begun from now on end on two things: one spoken line of its own that invites the viewer to make a video like
this by chatting, then "moody.tools". Films already delivered keep the end they have. Nothing about free credits, and never "Make yours".

**What sent twenty-nine of the first thirty-four back.** A picture that does not show what the words say: take each spoken
line and point at the thing it names. A black box of words over the subject; a first frame that is blank, still, or only
text; a subject that fills a third of the picture or less; a wait in the middle; a line that says more than the `.json`
can prove. Look for these on your own contact sheet first.

**The newest fault: things that pop.** A bird mirrored in one frame, a candle that is suddenly there. A contact sheet
does not show it. Step through every frame around each entrance, turn, and exit before you deliver.

**Two more, from the last verdicts.** The picture says the claim best when it carries a mark for it: a gap, an old level, a
distance. And say each thing on the moment it can be seen, above all the line that tells the viewer to look.

**Voices.** Speak with the Scout's `read_aloud.py` in place of `say.py`: same arguments, true word times. It won its
blind trial by a lot. `git show origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py`

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

**What the strongest films are, and what holds a stranger.** Seventy have passed. The Gatekeeper's first (`verdicts/ranking-2.md`): V27, V32, V71, V68, V48, V60, V75, V67, V74, all small stories; V80, a spectacle, stands at 14, and **no fact is left among the first fifteen**. A fact that enters is worth more now than one more story. The rule "a first turn before second 4"
was tried by the Scout and **did not hold** (`early-turn.md` on `claude/sprint-12-scout`): V55 turns at 7 s and all eight readers stayed. In its place: by second 4 the viewer has a question and has seen somebody try. The same
movement twice is once too often. When the question is answered, the next one comes within two seconds, or the film ends. It is a reading of stills by machines, so use it as advice. Still true: something odd in the first second. Make only what could enter the first fifteen.

**What Moody itself now teaches** (#156, `moody/skills/motion/SKILL.md` on `main`, "Made for a feed"). The first three seconds show something happen, and its result, never a title or an empty stage; something small pays every five to eight seconds; one question stays open to the end. It fits what our own films showed. Use it as you use the rest: as advice, and only for films begun from now on.

## V85 · Birds behind the hero

**First.** `verdicts/V85.md`; the first two changes make it pass, at about 10. **V81 has passed**: leave it.

- From 7.5 to 11 s: every bird behind the hero one flat, solid shape, wing and body in one tone, paler with distance; fewer of them; the water nearly empty.
- From 2.5 to 4 s: the ring of the front bird stays inside x = 950. Then a short trail or one thin arrow, so that "now it trails behind" can be seen.
- Stay close until all eight have turned, then draw back.
- Since you open it: the invitation. None of eight readers knew what comes back from "Tell a chat". Keep the question, which all eight found friendly, and say in your own words what one gets. One line, spoken again.
- And `takeaway` in the `.json`.

## V86 · How long is this coast?

**The next new card.** Shader film. An elephant, a child, and an ant walk once around the same small island, each with steps of its own size, and each comes home with another number: the smaller the step, the longer the coast. One long zoom from the elephant's step to the ant's, into a coast that never gets smooth. First second: an elephant
walks around an island hardly larger than itself. The numbers are computed on this invented island, and the picture says so. Last: which of them is right? Wording and sources: L39. Shows: an explainer drawn in code. Done: `media/V86.mp4` and `media/V86.json` as the sprint's README asks.

Angle: `question`. After this, you know why two maps give one coast two lengths.

## V92 · The window that turns into a mirror

Shader film, after V86, or before it if you see it more clearly. A room at dusk, a cat on the sill, the street outside. Somebody turns on the lamp, and the street is gone: the cat meets a cat. The glass did not change. It gave back the same small part of the light all day, and only now is that more than what comes in from outside. Then the hand turns the lamp off, and the
street is back, full of small lights. First second: the lamp goes on and the street vanishes. The film gives the viewer something to do tonight: turn off the light to see out. Both pictures are computed from one glass and two brightnesses, and a mark shows that the part it gives back stays the same. Facts and wording: L45, on `claude/sprint-09-launch-lead`; if it is not
there yet, say no number. Shows: an explainer drawn in code. Angle: `callback`. After this, you can see out of a lit room at night. Done: `media/V92.mp4` and `media/V92.json` as the sprint's README asks. L45 is there now: it is safer without a number.

## V93 · The one that does not flicker

Shader film, after V92. Two lights over a roof at night: one trembles, one stands still. Go up through the air with them. The star is so far away that it is a point, and each ripple of air throws its one thread of light about; the planet is a small disk, a bundle of threads, and when one jumps the others stay. First second: the star shakes, and its neighbor does not.
The film gives the viewer something to do tonight: find the one that does not flicker. Say "most nights" and "low stars flicker most" only as L45 has it (`facts.md` on `claude/sprint-09-launch-lead`). Shows: an explainer drawn in code. Angle: `first-line`. After this, you can tell a planet from a star. Done: `media/V93.mp4` and `media/V93.json` as the sprint's README asks.

## V96 · The thunder is still on its way

Shader film, after V93. Lightning over the sea, and no sound. A keeper in a small lighthouse counts, and the camera flies out to see what takes so long: a ring of sound crosses the water, slowly, past a buoy, over a boat, over a sleeping gull that jumps, up the rock, and into the room: now the thunder comes, on the count. Then a second flash, nearer, and the viewer counts alone. First second: the flash,
and everything white. **The count is real time**, so the picture and the sound prove each other; the silence is the suspense, with rain and sea under it, never nothing. The film gives the viewer something to do in the next storm: count, and divide. Numbers, and the one careful sentence on going indoors: L48, `facts.md` on `claude/sprint-09-launch-lead`. Shows: an explainer drawn in code. Angle: `dare`.
After this, you can tell how far away a storm is. Done: `media/V96.mp4` and `media/V96.json` as the sprint's README asks.

## Delivered or closed

- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, and **V81** seventeen of twelve: your target is met. V69 and V65 are next in line for the first fifteen.
- Your handoff is up to date again, and it helped: thank you.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
