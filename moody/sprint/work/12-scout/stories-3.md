<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Three stories for the demo maker (K32)

In each, something happens to somebody, the app's own tool is the turn, and the proof is one move without a cut. The order is my judgment; no film was drawn and no reader asked. **The one move of each was tried in the real app**
with simple stand-in pictures: `stories-3.jpg` (above, LightCraft; below, PhotoCraft).

| | Story, in two lines | App and tool | After this, you know |
| --- | --- | --- | --- |
| 1 | **Nobody came.** She comes home, opens the door on a dark room, and the photo she takes of it is black: nobody. She pulls one slider, and the room is full of friends who hold their breath. | LightCraft, Exposure | that a photo too dark to see is often not empty |
| 2 | **The statue that moved.** A street sweeper swears that the stone general moved in the night, and the whole square laughs. He lays the evening's photo over the morning's, everything that stayed the same goes black, and an arm is left. | PhotoCraft, Difference | how to find what changed between two pictures |
| 3 | **The man who stole the garden.** At night a man goes backward along a flower bed, pulls out flower after flower, and leaves bare earth. Then the clip is played the other way: he is planting it. | FilmCraft, Reverse | that the same pictures in the other order can accuse a kind man |

## How each is built

| | First second | The question, by second 4 | The one move | Last picture |
| --- | --- | --- | --- | --- |
| 1 | A door opens on black; only a blue window, and her small shape against the hall light | Why does she photograph an empty room? Her face says it: "Nobody came." | The slider goes up slowly, by hand: first eyes and paper hats, then faces, then a cake somebody nearly drops. Down again, black; up again, all there | She looks up from the phone into the real dark. A hat rustles. The light goes on |
| 2 | The general's stone head, large, and the sweeper's nose almost touching it: did it blink? | Did it move? Two photos, evening and morning, look the same | The morning's photo slides over the evening's. Doubled railings and windows close up, and when it clicks into place the whole square is black but for two arms, the old place and the new | In the raised hand's shade, a nest. The sweeper takes off his cap, and sweeps around the general on tiptoe |
| 3 | Water leaps out of a flower, up into a watering can | Why does this thief walk backward? | The playhead is dragged back the way it came, over the same pictures: the flower goes into the earth, the water falls down | Morning. An old woman opens her shutters on the full bed; behind the hedge, the tip of his hat |

## What the trials showed, and what the maker must do

**1. Nobody came.** LightCraft 0.21.1, a drawn room darkened by 4 to 8 stops, Exposure at 0, +2.5, and +5 (its limit).

- **At 4 to 6 stops one sees the friends before the slider moves**, and the film is lost. Seven still shows them faintly. Take 8, look at the first frame on a bright screen, and darken their hats and eyes further if they show.
- **Give LightCraft a 16-bit PNG, not a JPEG.** At 7 and 8 stops the JPEG came back blotched, with a floor that had turned olive or purple; the 16-bit file came back clean. So say "often not empty", never that every dark photo can be saved.
- At 8 stops, Exposure +5 alone is still dim. Shadows +100 after it helps: two sliders, so show both, or say one and stay at 7.
- The window goes white as the room comes up. That is true, and it looks right.
- Friends who wait in the dark must look glad from the first eye on, or it is a horror film. V107's invitation has a birthday photo: make this a homecoming, with no birthday in the words.

**2. The statue that moved.** PhotoCraft 0.23.1. The part of the picture that is not black was 59% with the top photo 160 pixels off, 20% at 20, 6% at 4, and **1.6% in register: the two arms and nothing else**. The most striking of the three moves.

- Open both photos, then `layer.copyToDocument {document: 0}`, `document.activate {document: 0}`, `layer.setProps {layer, blend: "Difference"}`, `layer.translate {layer, dx, dy}`. `file.placeEmbedded` is refused on the control channel.
- **Both arms stay, the old place and the new.** Say so with a mark on each, "evening" and "morning", or it looks like a statue with two arms too many.
- It works because nothing else changed: same spot, same light. Morning light would break it, so the second photo is taken before sunrise under the same lamps, or say "same spot, same light". Never that it works on any two photos.
- The slide needs rich detail to close up (railings, windows, cobbles). The two arms are dim on black; let the square fade up behind them for the last picture.

**3. The man who stole the garden.** FilmCraft 0.20.1, `clip.speedDuration {speed: 100, reverse: true}`, exported both ways: 180 frames each, and the reversed file is the forward one read from its end (mean difference 0.05 of 255 a pixel, against 3.75
for the same frame numbers). So "the same pictures, frame for frame" is true, if the film is really made so: **draw the planting once, forward, and let FilmCraft turn it.** Never draw the theft by hand.

- The clues are honest and in sight: he walks backward, the water rises, the lamp's moths fly tail first. Three are enough; with five it is guessed by second 6.
- The dragged playhead was not tried, only the reversed export: `playhead.set {frame}` and `ui.screenshot {panel: "Program"}`, a frame at a time, as `src/window/cut.py` photographs panels.
- Do not say who turned the clip, or that somebody lied. "This was running backward" is all.

**Which first:** 1 for the feeling, 2 for the move. V83 and V107 are LightCraft too, so if that is one too many, 2 first. Source for the claims: `/ai-photo-editor/` for 1 and 2, `/ai-video-editor/` for 3, the pages V107 and V91 name;
I did not check that they name these tools, so the words should not say more than the pages do. None speaks of plan, price, or what the agent does by itself.

**Invitations**, all "new" by `ledger.py check`; not compared with every maker's `cta`:

1. "A photo too dark to show? Tell a chat who was there, get a cartoon."
2. "Swear something moved overnight? Tell a chat, and have it filmed as a cartoon."
3. "Which of your clips is funnier backward? Tell a chat, get it as a cartoon."

## One search for each (27 December 2026)

I read lists of results and short descriptions, opened no page, and watched no film. One search proves little: never "new" or "first".

| | Found |
| --- | --- |
| 1 | No film with this turn. Several called *Surprise*, about surprise parties, none with a photo |
| 2 | No film with this turn. Relatives: *None of That* (Ringling College), a night guard and classical statues; *This Is Your Museum Speaking* (NFB). So a square and a sweeper, not a museum and a guard |
| 3 | No film with this turn. Relative: *Palindromo*, a short that is the same in both directions. Stories told backward are an old form |

**Near things of our own:** number 2 shares a statue that moves at night with "The king's nose" in `stories.md`, which is not among the titles made: of those two make only one. Number 3 is FilmCraft like V91, but there the neighbor pictures change and here the order.

## Written, and left out

- **Two neighbors who drown each other out**, and SoundCraft turns one wave over, so that both vanish and a cricket is left: with the sound off nothing happens, and V103 and V122 have SoundCraft.
- **A sandwich gone from the museum**, found with Difference in the statue's hand: "The portrait that wanted the cake" already has a museum, a guard, and a theft of food.

Sources of the searches: [Surprise](https://www.nobudge.com/all-films/videos/surprise), [None of That](https://history.siggraph.org/animation-video-pod/none-of-that-by-paddock),
[This Is Your Museum Speaking](https://nfb.ca/film/this_is_your_museum_speaking), [Palindromo](https://vimeo.com/493340270).
