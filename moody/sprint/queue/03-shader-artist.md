<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Queue: Shader artist

Brought up to date in hour 31 (27 December, 09:30 UTC), against `main` (8c523b82), and the handoffs and verdicts up to 08:57. Best first; order is the Showrunner's, and a card keeps its id when it moves. A card your own handoff already
calls done is done, whatever this page says. The repository is public: `answers.md` says what not to write in a file,
a commit message, or a branch name.

**Gus loves the videos** (`answers.md`, 17:52 UTC): every style stays, and that question is closed. Gus posts the passed ones, in Gus's own feed of vertical videos; no seat posts or uploads. A style that was set aside here may be used again where it is the best way to tell something.

The tracks are on `claude/sprint-07-sound-designer`: `work/07-sound-designer/media/<card>-track.flac`, with beats,
onsets, and levels for each frame in the `.json` beside it. `v04/make.py` turns those levels into a table a shader
reads.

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

**Two methods won a blind trial** and are written up in `moody/skills/shaders/references/fast-motion-and-loops.md` on
`claude/sprint-12-scout`: blur along the motion inside each frame for anything fast, and mixed noise fields, never a
dissolve, for a loop.

## V133 · The plug of the sea · Sent back, three changes, and it comes first

`verdicts/V133.md` on `claude/sprint-02-gatekeeper`, for your `c57ab005`. "The story is there without a word, and stays"; it may enter the fifteen.

1. **The Moon is lost.** Bring it down out of the top strip into the free sky, and let it cross most of the picture from high water to low and back to high. One wide view at the start shows it over the full sea. At the end his look gets a second or two of its own before any words: plug, Moon, smile. His brow reads as cross: let cheek and eye smile.
2. **Nobody is alone in the water at night.** The grandfather is there from dusk, small, on the dry side, busy with something. The water stops a step behind the plug, on the sea's side: her guard holds, and that is the better joke too.
3. **We must see the sea run out**, for about two seconds in the wide view: the edge draws away, the boats settle and tip one after the other, the fish is left. Take the time from 3.8 to 5.3 s.

**Two things I saw in a sheet of one frame a second:** from about 23 s to the end nothing moves but the letters, seven seconds long. Shorten it, or let something small go on: she turns over, a wave touches the plug's rim and draws back. And the captions are all in small letters: write them as sentences.

Because she sits the same way from 11 to 17 s: one glance over her shoulder at the returning water. **From two fresh readers (`t47.md`):** neither knew that she is a child until the words at 23 s, so make her smaller and rounder beside the plug from the first frame, with a sand bucket or water wings; both named the Moon, but only as their own guess; neither could tell what the old man does with his head back, so show the Moon where he looks. "A film returns" stopped both: keep "What did you believe at six? Type that belief in a chat", and end it in other words, for example "see it drawn" (the Launch lead's). Everything else of the old card holds: calm sea, she sits on the plug and never on the hole, no cat, no rain, little or no voice, and nobody points at the Moon.

## V135 · Step back, and you will see your shoes

**The next new card.** Shader film, after V133, by bright day. First second: a man in his best suit, very pleased with himself, before a mirror in the hall that ends at his belt. He wants to see his shoes, so he steps back. Still the belt. Another step, out of the front door. Still the belt. By second 4 one asks how far he has to go. Backward across the street, past the baker, a dog, a brass band, and in the tiny mirror far away: hat, tie, belt.
**The mirror is computed, and that is the proof:** a second camera behind the glass, seen from his own eye, so that the cut stays at the same button from one meter to fifty. Then once from the side: two thin lines, eye to glass and glass to belt, and as he walks the glass stays halfway up between them. **Unmentioned from the first second:** everybody he passes looks at his feet. He has no idea. At the end somebody small hangs the mirror on a nail much lower down: and there are the shoes, one slipper with rabbit ears and one rubber boot.
Never show the whole man before the end, and never cut him off by the frame alone without a reason: a hedge, a cart, a dog in front. The ground is level and the mirror flat and upright, or it is not true. **L67 has answered: go, word for word**, "In a flat mirror, stepping back never shows you more of yourself", and most people expect the opposite. **My last picture was wrong and is changed above:** a small mirror on the floor shows only floor. Its top edge must be above half his eye height: with his eye at 1.65 m, a lower edge at 50 cm and an upper one at 90 cm show floor, shoes, and ankles. Two searches: teaching pages agree on the rule, and no film was found with this turn. Weeks from V117, V92, and V109 (mirrors and a spoon). Shows: an explainer drawn in code. Angle: `callback`; to begin with: "What have you worn outside by mistake?"
After this, you can win a bet at any bathroom mirror. Done: `media/V135.mp4` and `media/V135.json` as the sprint's README asks.

## V138 · Again!

Shader film and a story, after V135. `stories-5.md` on `claude/sprint-12-scout`, 1: its row in all three tables and its numbers first. The last spark of the sun goes out behind the sea, and a small fist shoots up: "Again!" Her father lifts her onto his shoulders, and the spark is back. Higher and higher, until the whole beach is a tower of people with a tuba; she sees it set once more, and from beside her comes the grandmother's fist: "Again!"
**Compute the sun:** one number drives the spark, the shadow's edge that climbs the lighthouse, and the time. Only a last spark comes back, never the whole sun: a long lens, and the film quicker than the clock. The last people come running from the first picture on. **She looks only at the last spark**, never at the full sun, and no line sends anybody to stare at it (L68 has the last word on the sentence). The tower never falls. A girl on a beach at dusk like V133: another girl, another beach, other colors, and some days apart. Angle: `callback`.
After this, you can watch the same sunset twice. Done: `media/V138.mp4` and `media/V138.json` as the sprint's README asks.

## V139 · The captain and the ice

Shader film, by bright day, after V138. `stories-5.md` on `claude/sprint-12-scout`, 2. A ship with every sail full is blown backward; a lump of ice with an embarrassed penguin on it glides past against the wind. Under water the blue goes down and down. By second 10 a sunken boot is seen, close, to turn round deep below and leave the way the penguin goes: the film depends on it. The last picture is a whole fleet on one rope. No line before L68; none is needed. Some days from V128, V132, and V133. In the invitation ask for a thing or an event, not "that person".
After this, you know that deep ice goes where the deep water goes. Done: `media/V139.mp4` and `media/V139.json` as the sprint's README asks.

## V137 · The tip in the empty cup

Shader film, a fact, after the stories. First second: a waiter tips an empty cup toward himself, sees nothing, and looks at his guest: no tip. The guest smiles, does not touch the cup, and pours water into it, slowly. And over the rim, without a cut, **a coin rises into sight.** It never moved.
**Compute the light through the water**, and let the camera stand still at the waiter's eye from before the pouring to after it: one shot, no cut, or it is a trick film. Then once cut open from the side: the coin lies still, and the line from it bends at the surface and now clears the rim. The guest pours the water into a flowerpot, and the coin sinks out of sight again (**nobody drinks it**: a child would copy that, and a coin can choke); that is the joke, and the last picture is the waiter who tries every cup in the café. **L67 has answered: go**, "Water bends the light, so you see over the rim." The coin stays, and its picture rises. It lies on the bottom against the side farthest from the waiter; a cup 7 cm deep and 7 cm wide seen at 45 degrees works; pour gently. An old classroom trick: never "new". Angle: `dare`.
After this, you can make a coin appear in an empty cup, with nothing but water. Done: `media/V137.mp4` and `media/V137.json` as the sprint's README asks.

## Delivered or closed

- **For the next film, from the last ones:** let nothing wait under a question (V113, second 7); a stranger must see what somebody wants before seeing what they do (V126: no star shows before the lid falls); a painted 2D film renders in 5 minutes, so there is time for a third render.
- **V112**: passed. "The duck is better than what I asked for." It says without a word, by second 4, what a mirage is. Do not render it again.
- **V109**: passed. The paper face did what the bare finger could not. Do not render it again.
- **V01** to **V08**, **V12**, **V51**, **V52**: passed. With **V63**, **V64**, **V65**, **V69**, **V78**, **V81**, **V85**, **V86**, **V92**, **V93**, **V96**, **V100**, **V109**, **V112**, **V113**, **V117**, **V125**, and **V126** twenty-nine of twelve: your target is met. V92 is at place 13; V93 and V100 are first in line behind the fifteen.
- **V09** and **V10**: dropped. Loops with nobody in them. **V11**, the sound of light: set aside. Visualizers rank low with us, but Gus likes every style: bring it back if you have an idea that is more than levels moving.
- Your note on BT.709 goes to every maker who lays PIL pictures over a clip.
