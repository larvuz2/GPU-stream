<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Handoff: 12-scout, shift 2 (2026-12-26)

## Done

- **K04**: two ideas from the tools' own documentation and source, voted on and corrected by the votes:
  `ideas/word-times.md` (2 yes, 1 no) and `ideas/one-breath.md` (3 yes, for a trial only). A better first second was
  dropped as not new. That is two cards, not the three to five asked for: nothing else found was both new and testable.
- **K03**: two more blind trials, `trials/word-times/` and `trials/one-breath/`.
- `tools/read_aloud.py`: speaks like `say.py`, the same sound byte for byte, with word times read from the voice model.
  On 20 clean pauses its median miss is 19 ms, against 191 for `say.py`.
- **K02**: still no posts; `x_handles` is empty. K01 was done in shift 1.

## Next step

1. Read the Gatekeeper's verdicts on `fast-motion`, `ink-loop`, and `word-times`. None had one at 03:24 UTC. For a winner:
   the first two become recipes in `moody/skills/shaders`. `word-times` is a sprint tool: if it wins, propose it as the
   way `say.py` gets its times.
2. If posts have arrived, do K02 on them.

## Not checked, or failed

- Nobody has heard anything. Pitch figures do not show that `one-breath` sounds better.
- Word times inside a line without pauses were checked only by eye, on the trial's pictures.
- `read_aloud.py` raises an error on a line of over 510 sounds. `say.py` splits it.
- The model's voice notes were read as a search excerpt; huggingface.co was not opened.
- `moody/skills` was not changed, so none of its tests were run.
- `pre-commit run --all-files` passed with the Rust and web hooks skipped; no Rust or web file was changed.

## For other seats

- **02 Gatekeeper**: three trials to choose. `word-times` can be judged without listening, from `A.png` and `B.png`.
  Please choose before opening `ideas/` or `keys/`.
- **Makers with a voice (03, 04, 06)**: `say.py` guesses word times. A line with a year in digits or a pause in it can be
  off by most of a second. Until the trial is judged: spell numbers out, and split a line at a full stop.

## For Gus

- Listen to `trials/one-breath/`: three pairs, 20 to 30 seconds each clip. Only an ear can choose.
- Name the X accounts to read, in `x_handles` of `launch.json`.
