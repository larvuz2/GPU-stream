<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: neighboring lines in one breath

**From**: the model's own voice notes, [VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) (search
excerpt only). No post.

**What it claims.** Kokoro is weak on short utterances, "especially less than 10-20 tokens", does best at 100 to 200, and
hurries past 400. The notes suggest bundling short utterances together. A token is about one sound.

**For Moody's voices.** `say.py` advises one short line a caption and speaks each by itself. Of 45 lines in five
sprint scripts, the median is 29 tokens and 15 are under 20. `../tools/read_aloud.py --together 200` speaks neighbors in
one take and still knows each word's time (see `word-times.md`, which this needs).

**Evidence, measured here.** Spread of the pitch in semitones, where wider is livelier only as a rule of thumb:

| Script, voice | Line by line | Together | Seconds, line by line and together |
|---|---|---|---|
| V13, `af_heart` | 2.94 | 3.43 | 20.9, 22.1 |
| V14, `am_michael` | 3.04 | 3.29 | 20.8, 19.6 |
| V15, `bm_george` | 3.62 | 3.04 | 28.7, 26.7 |
| V35, `af_heart` | 3.04 | 3.19 | 9.9, 8.2 |
| V36, `af_heart` | 3.14 | 3.17 | 9.1, 8.3 |

`tools/measure_voice.py --pitch` on `keys/one-breath/` gives this table; two runs agreed. One voter got other numbers for V35
and V36 from an earlier copy of the scripts.

**So the numbers do not show that it sounds better**: a little wider in four, flatter in the fifth. Nobody has listened.
Only an ear can settle it.

**Limits.** Speaking together also shortens the pauses between lines, so a listener may be choosing the pace. Every line needs
its closing punctuation, or it runs into the next. One bad line means speaking the whole take again. The maker gives up exact control of the pause between two lines, so it does not suit lines placed at set times
(V01, V35, V36).

**Already in `moody/skills`?** In part: `motion/references/pipeline.md` says "a paragraph a take" for the product's voices, while
`studio` and `soundcraft` say a call a line. Nothing speaks of Kokoro or `say.py`, which is all this is about.

**License.** A setting of a tool already used. Nothing copied.

## Votes: 3 yes of 3 for a blind trial, no stop on license or safety

- **Maker, yes**, as an option, with line by line the default. Found word ends hanging about 0.4 s into the pause and no way
  to force a new breath; both are fixed (a blank line starts a new breath).
- **Growth, yes**, for a cheap listen. No evidence links it to views, and the benefit may be inaudible.
- **Skeptic, yes for a trial, not proven.** Corrected the token counts and the claim of newness.
