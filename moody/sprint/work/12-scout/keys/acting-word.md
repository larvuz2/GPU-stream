<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: acting-word

**The words act in 1B and in 2B.** Drawn at random twice; it fell the same way both times. In the other of each pair they slam in and stay.

- `acting-word/build.py` writes all four scenes from one function, so nothing but the field `act` differs in a pair; `acts.py` and `acts.json` are the project
  style, about 40 lines of drawing. A letter hides nothing here: whoever looks sees at once which has the idea. It is a choice between two, not a blind test.
- Voice: `read_aloud.py --gap 0.5 --speed 0.88`, the first with its own voice, the second with `--voice am_michael`.
- The acts: grow (from a sixth of its size, 30 frames), shrink (to a fifth, 20 frames), split across the middle (14), and tip, drop, and bounce (24).
  Each begins 6 frames after the word lands, but for grow, which begins small.
- `cutroom motion check` finds no problem in any of the four. Loudness in a pair is the same: -14.1 LUFS and -1.5 dBTP, -14.5 and -1.4.

**Found while making it.** A split word's halves need room: at 840 px wide the turned halves left the safe area, at 740 not. A word that ends as small
as "small" does is under any size a phone shows well (about 40 px); its last line has said it by then, but it must have been large first.

**If it wins**: a kind of the `words` style in `motionkit` (the Product engineer's to take), or the example above in `references/words.md` for a project
style. Say when not to: only a word whose meaning is a movement or a size, never a word acting against its meaning. No other act was tried. The Maker's
wish, an `act` on one word inside a `phrase`, was not built: here the word stands alone.
