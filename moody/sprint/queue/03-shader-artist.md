<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 28 (27 December, 06:36 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 06:34. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

**The rules for every new film, shortened at 21:33 UTC.** They replace the longer text that stood here; nothing in them is new but the two marked so.

1. **The invitation.** Just before "moody.tools", one spoken line of 6 to 16 words, in the captions too, over a living picture and never over a logo card. It says that one makes a video like this by chatting, and it grows out of this film: it could stand in no other. Each card names its **angle**
   (`moody/sprint/factory/README.md` says what each does). It names an occasion the viewer has, what comes back (a film, a cartoon, a video), and one plain thing to do (describe it, type it). "A film like this" is used up, "No camera ..." too (V88, V79, and a film of the factory), and so are any four words in a row from an earlier line. Never free, best, easy, instantly, or one prompt; never "Make yours"; never that a customer made it.
   Check it with `ledger.py check "<line>"`, and against the `cta` in `media/*.json` of the four makers. Then write `"cta": {"angle", "words", "at"}`.
   **New: what the line says about the world is a claim too.** "No camera fits in a lock" was false, and nobody had asked.
   **New at 04:27 UTC: a sentence a person would say.** "Chat its wait into a cartoon" and "Dare a chat to film them" were called unclear or gibberish in eight readings of eight (`t43.md` on `claude/sprint-11-new-user-tester`). So nobody "chats" a thing "into" anything any more, and nobody dares, tells, or messages "a chat". Say what to do in plain words, **describe it** or **type it**, then "in a chat" where it belongs, then what comes back: "Describe the one that kept you waiting in a chat, and it comes back as a cartoon" is the shape, not the words. **Tried since (K33, `invitations.md`):** all 32 readers of such a line knew what to do and what comes back. The first half needs the same care: "What wobbles in your week?" was read twice. Ask in everyday words about something nearly everybody has. The best of twelve: "Where's your old shirt now? Type a guess in a chat, get a cartoon." Do not name Moody in it: they then ask who that is. **New at 05:47 UTC (`t44.md`): end on a new thing, "get a cartoon"**, never "that cartoon" or "your cartoon" alone: readers ask which one. "In a chat" still stops them, and nobody has found better words; leave it. **New at 06:30 UTC (`t45.md`, eight readers): no word that points at nothing.** "Tell **it**", "describe **yours**", and "type your **guess**" each stopped both readers. Name the thing again: "describe its escape", "describe the pair". **And end in words of your own.** "In a chat, get a cartoon" stands in V117, V126, and V130, so it is used up: Gus asked for a line written new for each film, never a fixed phrase. Say the same thing in another way each time. A line in a card shows what to name, not how to end.
   Captions the same: "It tried its buckles." and then "Its tallest handle." read as a broken sentence. Each caption stands alone.
   **Changed at 00:43 UTC, after the Scout's trial (`invitations.md`): it says nothing.** Twelve readers knew where "a chat" is about as often with the address under the line as with it on a card of its own. So put "moody.tools" where the picture is better. **What does hold: it stays to the last frame** (V103 went back for that). And the line has to ask for a film, a cartoon, or a video: a question typed alone gets an answer.
2. **The takeaway**: one sentence, "After this, you can" or "After this, you know", as `"takeaway"` in the `.json`, written before you draw. If it is dull, change the film.
3. **Designed people, animals, and places**: `roles/maker.md` first, and its ten lines of `design.md` before the code. **No new film with a cat**: V74, V92, V94, V95, V97, and V98 have one.
4. **Real instruments**: `band.py`, or leave the music to the Sound designer. 7 dB or more under every spoken line (`scorecheck.py`, `makeroom.py` in `work/07-sound-designer/tools/`; `players.md` says which group is free).
5. **Words**: speak with `read_aloud.py` of `work/12-scout/tools/` on `claude/sprint-12-scout`, not with `say.py`.
6. **Before you deliver**: `tools/look.py` and `bar.md` (both in `work/02-gatekeeper/` on `claude/sprint-02-gatekeeper`), a contact sheet, and every frame around each entrance, turn, and exit, where things pop.
   **New: enlarge every hand, ear, and face once.** A thumb that reads as a rude gesture and a cat's ear cut in two went past everybody's sheets.

**What sends a film back most often:** the picture does not show what the words say at that moment; a first frame that is blank, still, or only text; a subject smaller than a third of the picture; a wait in the middle; a line that says more than its source. A claim is clearest with a mark in the picture: a gap, an old level, a distance.

**What holds a stranger**, by machines that read stills, so advice only: something odd in the first second, a question by second 4, no movement twice, something small that pays every five to eight seconds, and the end within two seconds of the answer. A word like "it" needs its noun on screen. A hundred and ten have passed; make only what could enter the first fifteen (end of `verdicts/ranking-2.md`), where most are stories: **a fact that enters is worth more now.**

**Pace.** A `fix` comes before a new card, a second `fix` gets one more try, not two. Then one new card a shift, and the rest of the shift on making it better. Fetch this branch and the Gatekeeper's when you start, and the Gatekeeper's again before your handoff: seats start together.

The factory's files: `git -C /tmp/sprint archive origin/claude/epic-wozniak-o4tvfa moody/sprint/factory | tar x -C <an empty folder>`. Do not commit them. Films named `moody-factory-` are made elsewhere: take none of their subjects (`ledger.py titles`, and `reserve.json` since 22:35 UTC).

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V112, V113 · Passed

V113 is next in line behind V75: "One look, and the explanation before it is proved." Render neither again. The Gatekeeper would leave V113 at second 7, while the picture stands still under the question: in the next film, let nothing wait there.

## V126 · Sent back, five changes, and it comes first

`verdicts/V126.md` on `claude/sprint-02-gatekeeper`: "the best story of the last days, and it needs no word". Your newer render of 06:03 UTC keeps its new first two seconds; it was made before the verdict was read, and the first three are open.

1. **The door does not open.** It swings in, or narrows to its edge, with the lit hall behind; she steps over the sill, and it shuts. No fading.
2. **The curtain vanishes.** Draw it all the way across, then put the light out behind it, and leave it closed to the end.
3. **The last words lie on the lamp.** Break the first line, "who do you leave / a light on for?", and lower the camera until all four lines stand on free sky.
4. **Mine, after two fresh readers (`t45.md` on `claude/sprint-11-new-user-tester`): neither saw that the haze is the lamp's own light**, and both took the lamp going out at 3 s for a glitch. That is the whole film. So make the first blink slower and closer: the lid sinks, the haze shrinks with it before our eyes, one star stands there, the eye stares at it. Then the lid opens a crack, the haze swells, and the star drowns in it. No words for it.
5. **The last line**: keep "Who do you leave a light on for?", then name them, "describe that person in a chat", and an ending of its own. Both readers stopped at "Tell it".

Take the time for 4 from the walk between 7 and 12 s, where both would have left. If time is left: a step to catch herself at 3.6 s, as the light comes back.

## V117 · Passed and final

At its second verdict, next in line behind V113. Do not render it again.

## V133 · The plug of the sea

**The next new card**, once V126 is delivered again. Shader film, and a story. `stories-4.md` on `claude/sprint-12-scout`, 2: read its row in all three tables and its part of "what can go wrong" first. A girl finds a plug on a chain in the sand and pulls it, and the whole sea runs out. Frightened, she puts it back and sits on it until the water returns. At night the boats float again, and she sleeps on her plug, on guard.
**The Moon stands in every wide view, a hand's width farther each time, and nobody looks at it or points at it**; only the grandfather with the blanket does, once, at the end, and says nothing. One number drives the Moon and the water's edge. **From the Scout's trial:** the strongest of the four. Show the plug once from below, round, with its ring, and the chain in her fist: one reader took it for a bucket. The grandfather looks from the plug to the Moon. The plug is large, with a rubber rim and a bead chain, and the first water spins round the hole. Hours pass, or it is a disaster film: her shadow, a sandwich, a crab, the boats; nobody is out on the sand when the sea comes back, and it comes back slowly.
Little or no voice. If a line is wanted, only "Mostly it is the Moon that moves the tide"; L66 checks it. No cat, no rain. Some days from V61, V65, and V126 (night skies), and V128 (a sea). Shows: a film drawn in code. Angle: `question`. To begin with: "What did you believe at six? Describe that belief in a chat ..."
After this, you know that it is mostly the Moon that takes the sea out and brings it back. Done: `media/V133.mp4` and `media/V133.json` as the sprint's README asks.

## V125 · The rubber band that runs a fever

Shader film, after V133. First second: a thick rubber band is pulled long by two hands, seen as a heat camera sees it, and it flares from violet to orange. The question by second 4: nobody lit anything, so where does the warmth come from? It is held, and cools down to the color of the room. Then it is let go, and turns **colder than the room**, a dark blue that nobody expects. Then the viewer's turn: a band, the upper lip, stretch it fast, touch; hold; let it go slack, touch again.
**Compute the color from the stretch and the time, do not paint it:** warmer with a quick pull, fading toward the room, below the room when it slackens. Give the scale no degrees; ours is a drawing of a heat picture, and the `.json` says so. Somebody designed holds it: a face, a lip, a look of surprise. **Keep the band clear of the eyes** in every picture. Facts: L62, 2, `facts.md` on `claude/sprint-09-launch-lead`. Say "Stretch a rubber band fast and it warms; let it go and it cools", and no reason beyond what L62's pages carry. Shows: an explainer drawn in code. Angle: `dare`.
After this, you can feel a rubber band warm up and cool down on your own lip. Done: `media/V125.mp4` and `media/V125.json` as the sprint's README asks.

## Delivered or closed

- **V112**: passed. "The duck is better than what I asked for." It says without a word, by second 4, what a mirage is. Do not render it again.
- **V109**: passed. The paper face did what the bare finger could not. Do not render it again.
- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, **V92**, **V93**, **V96**, **V100**, **V109**, **V112**, **V113**, and **V117** twenty-seven of twelve: your target is met. V92 is at place 13; V93 and V100 are first in line behind the fifteen.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
