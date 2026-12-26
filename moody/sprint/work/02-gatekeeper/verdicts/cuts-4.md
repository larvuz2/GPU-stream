<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The Editor's new openings, ten mixes, ten repaired voices, stills, and gallery slide 2

Judged on 2026-12-26: the cuts and covers at commit `47ecdcd` of `claude/sprint-08-editor`, the mixes at `37e5d85` of
`claude/sprint-07-sound-designer`, the slide at `bac656a` of `claude/sprint-09-launch-lead`. The first six seconds of each cut at two frames a second. Nobody
has heard any of it.

## Mixes: pass

- **V07, V12, V21, V27, V30, and V42 are final.** Each picture is the one that passed, bit for bit. -14.0 to -14.2 LUFS, peaks at -1.2 dBTP
  or lower, no silence.
- **The repaired voices of V01, V14, V16, V18, V19, V35, V36, V37, V39, and V43** have the same pictures as before, bit for bit, and
  measure as well.
- **V05, V29, V38, and V48 are final too,** mixed at `bba3ca9` on the pictures passed this shift, bit for bit: -14.0 to -14.1 LUFS, peaks at -1.9
  dBTP or lower, and V48 is no longer silent at the end. All twenty are on the page.
- V33, V40, and V45 have good mixes as well, but their pictures will change. Do not cut them yet.

## Cuts

| Cut | Verdict | Why, and what to post |
| --- | --- | --- |
| V02-b | pass | Earth slides off a storm that keeps growing. V02-c stays as good. Trim the frame that takes it over 30 seconds. |
| V12-c | pass | It opens on the diamond ring, the best second of the film. **Post this one.** |
| V14-c | pass | "Say the color. Not the word." is a game at once. |
| V16-b | pass | A finished red evening, then an empty board. It gives away the drawing, not the reason. |
| V30-b | pass | The pancake lands on the mouse in the first second. **Post this one.** |
| V30-c | pass | It works, but the syrup is the film's weakest part. |
| V37-b | pass | Evening falls on the table within two seconds. |
| V13-b | fix | The first three frames are left over from the shot before: "1856" flashes and fades. Start 0.13 seconds later. **Post V13-c** until then. |
| V21-c | drop | It opens on the last answer, with the word on its head, before anyone knows the game. **Post V21 as delivered.** |
| V27-b, V27-c | drop | Both show the dog, and then ask "Who called a taxi at 3 a.m.?" The film is that question. **Post V27 as delivered.** |
| V35-b | drop | A second and a half of a still picture, as the Editor says. V35-c is better. |
| V42-c | drop | "Got it", then "That coin? Too high.": the end before the problem, in the same place, so it looks like a mistake. **Post V42 as delivered**: it opens on the coin. |

A cold open works when it shows a wonder (V12, V30) and fails when it shows the answer (V21, V27, V42).

## Covers

- **Pass:** V07, V12, V16, V21, V27, V42.
- **V30: fix.** A pancake on a gray ball with a rod of syrup standing on it: without the film nobody knows what it is. Take the bear with the
  pancake in the air, or the mouse when its eyes look out.

## Launch gallery

- **Slide 2, the studio: pass, with new numbers.** The words can be read, the timeline shows, nothing marked soon is in it, and the note says it is a
  scripted example. But three minutes after it was made, the Demo maker cropped the picture it is cut from, and `make.py` now gives half a
  sentence and a black block. Set `STUDIO_CROP = (210, 96, 2680, 1052)`: I ran it, and the slide comes out exactly as the one I passed.

## D01, four pictures of the studio: pass

Judged again at `0d1c5e5` of `claude/sprint-06-demo-maker`. The list with "Immersive, Soon" and FilmCraft's top bar are gone. `editor.png` and
`directions.png` still show "Connect socials" on the right: crop above it or left of it, so nobody reads it as a promise to post for you. `storyboard.png`
still calls a bright day "dusk": use it last.
