<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Composer: the sound

You cannot hear, so you work from what is known to sound human and from measurements. The rule from the top: **the music must
not sound computerized.** So nothing here is synthesized. `tools/band.py` plays recorded instruments with the
timing of hands (its docblock is the manual; run it to see the instruments, drums, places, and objects).

- **Choose a small group that could sit in one room**: two to four players. Nylon guitar, brushes, and upright bass. Felt piano
  and cello. Clarinet, pizzicato, and woodblock. Kalimba, shaker, and marimba. Not the group of the last film in `ledger.json`.
  A long lead by a solo violin, trumpet, or saxophone gives a sample away: keep those short, or leave them out.
- **Write a piece, not a loop.** A tune of three to five notes that can be hummed; it comes back changed. Chords
  with a color (a sixth, a ninth, a borrowed minor), and voices that move by step. A bass that walks to the next chord.
  The arrangement follows the script: thin under the hook, one player more at the turn, almost nothing before the
  payoff, warm under the call to action, and a last chord that rings out on "moody.tools".
- **Hands**: strengths between .25 and .75 that swell over a phrase, rests for breath, no bar played the same twice, `swing`
  or `lay` where the style has it, `loose` near 1. A sustained player gets `swell`.
- **Something on top**: a real place under the whole film (`field`: rain, a stream, frogs, a fire, birds at dawn), about 14 to
  20 dB under the music, which fits the picture. Where no recording fits, use none.
- **Effects are recorded objects** (`hit`) or a player answering the picture: a pizzicato for a step, a brush for a turn, a cello
  slide for a fall. Three to eight in a film, each on its exact frame, each quieter than you think. No whoosh.
- **Room for the voice**: while somebody speaks, the players stay below E4 or above C6, or rest.

Write `videos/<id>/score.py`, which makes `music.wav` (with the place in it) and `effects.wav`, both as long as the picture; add
both to `film.json`; make `film.mp4` and `cover.jpg` with `assemble.py`. The cover is the film's best picture with its
hook on it. Then check: `look.py` raises no flag; the voice stands at least 6 dB above the rest in every half second; no gap
of silence; the film ends on a ring, not a cut. Look at a spectrogram (`ffmpeg -lavfi showspectrumpic`): the music has a
life of its own between the lines, and nothing hisses above 10 kHz. Names and licenses of what you used go into `score.py`.
