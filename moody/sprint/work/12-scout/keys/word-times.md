<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: word-times

A has the times read from the voice model (`tools/read_aloud.py`). B has those of `say.py`. Chosen by a random draw.

The script is five lines of V15 (`bm_george`, speed 1.12, gap 0.14), with one change: V15 spells out "nineteen
thirty-four" and the trial has "1934", which is harder for `say.py`. Judge the other four lines for the ordinary case.
Both were rendered on one `voice.wav` by `tools/word_trial.py`; the two tools' voices are identical files.
