<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: word times read from the voice

**From**: the source of `kokoro-onnx` 0.6.1, installed here, and the model file itself. No post.

**What it claims.** Kokoro decides how long each sound lasts before it makes the audio, so the exact time of every word
exists. `tools/say.py` does not have it and shares a line's time among its words by their length. `kokoro-onnx` can hand
out the times (`create_timed`), but only from a model file with a second output, which the published one lacks. Appending
60 bytes to a copy of the file adds that output. `../tools/read_aloud.py` does it and writes the same three files as
`say.py`, so captions, `cutroom motion time`, and the split-chat ads take it unchanged.

**Evidence, measured here.** Where the voice pauses inside a line, the audio shows when the next word begins. Distance from
that moment to the word's start, on 20 pauses of 150 ms or more, in eight lines written for the test and three voices:

| | Median | Worst |
|---|---|---|
| `say.py` | 191 ms | 907 ms |
| From the model | 19 ms | 38 ms |

- Run again: `tools/measure_voice.py af_sarah:1:keys/word-times/H4.txt am_michael:1.05:... bf_emma:1.1:...` (same file).
  The rule was fixed before these lines were spoken. Four lines were left out, as their pauses did not match their
  punctuation. A first version of the measurement chose words by the model's own times; two voters caught it, and its
  figures are not used.
- The model reports sounds about 65 ms late. That constant was fitted on the sprint's own scripts, not on these lines.
- `H4` was written to have pauses, two sentences to a line. In the sprint's own scripts only four such pauses could be used:
  138 ms against 21 ms, median. Across all 248 words there, the two sets of times differ by a median of 61 ms and by
  more than 162 ms for one word in ten. So an ordinary script gains less than the table says.
- The sound is `say.py`'s, byte for byte, on three test scripts and the trial's.

**Limits.** Only this model file: the name of the inner value is fixed in the tool. Within a line without pauses nothing
independent was measured, only looked at in the trial's pictures. Moody's own product speaks through another service, so this helps `say.py` and the sprint, not
the product as it is.

**Already in `moody/skills`?** `motion` lands pieces on words and takes their times from a recognizer or a words file. The
sprint has no recognizer (`setup.py` says why). Nothing says how to get times from Kokoro.

**License.** `kokoro-onnx` is MIT, the weights Apache-2.0. The tool is written new and calls the package. `say.py`
already uses `phonemizer` and espeak-ng, which are GPL; that would matter if this shipped in a product.

## Votes: 2 yes, 1 no; no stop on license or safety, so it passes

- **Maker, yes, once fixed.** Found that merged pairs and numbers could cancel in the word count and shift words silently
  ("One of the 105 men"), and the biased measurement. Both are fixed. A line of over 510 sounds still raises an error.
- **Growth, yes, narrowly.** A cheap repair, not a growth lever: no evidence ties word timing to views. A miss of a second
  is plainly visible; a win means visibly better sync.
- **Skeptic, no, as first written.** New and allowed, but the test was unfair and the scripts were missing. Asked for
  identical audio, a rule fixed beforehand, and every omission reported; all done above. Also asked for every word boundary
  marked by hand, which was not done. Its claim that the audio changes was checked and did not hold. It has not voted again.

## The Gatekeeper's choice

Won: A, "better, by a lot", judged from the two pictures alone. It proposes A's timing for every video with words on
the voice. A tool of the sprint, not a skill: see `../ready.md`.
