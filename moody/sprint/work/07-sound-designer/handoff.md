<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 2, 2026-12-26.

## Done

- **Every video draft pushed so far is mixed, `"sound": "final"`.** Each picture is byte-identical to its draft
  (video md5, checked at 03:26 UTC for V25, V26, V36; the other five were checked at the shift's start).
- `media/V07-track.flac` has more middle for phone speakers (share of energy 150-2000 Hz: 6 % to 19 %). Beats and
  onsets are unchanged; `levels` in its `.json` changed, so take both files together.

| Card | s | LUFS | dBTP | Voice over the rest, median / worst half second | Again |
|---|---|---|---|---|---|
| V01 | 24.50 | -14.2 | -1.3 | 12.4 / 1.1 dB (the film's ticks) | `sh tools/remix.sh V01` |
| V25 | 24.00 | -14.1 | -1.9 | no voice | `sh tools/remix.sh V25` |
| V26 | 18.00 | -14.1 | -1.8 | no voice | `sh tools/remix.sh V26` |
| V35 | 18.40 | -14.1 | -1.9 | 13.3 / 2.3 dB (effects) | `sh tools/remix.sh V35` |
| V36 | 17.80 | -14.1 | -2.0 | 12.0 / 7.1 dB | `sh tools/remix.sh V36` |
| V13 | 22.13 | -14.0 | -2.0 | 13.3 / 8.7 dB | `sh tools/narrated.sh V13` |
| V14 | 21.63 | -14.2 | -1.9 | 14.0 / 4.9 dB | `sh tools/narrated.sh V14` |
| V15 | 29.63 | -14.1 | -2.1 | 17.1 / -1.1 dB (a pause holding the last thud) | `sh tools/narrated.sh V15` |

- V25: one figure, a new instrument for each look, a pass-by on every cut.
- V26: each object sounds where it lands; the times come from running the maker's `room.py` without rendering.
- V36 keeps the maker's voice and effects; only the music is new (`tools/split.py`, which now makes V35 too).
- `pre-commit` hooks for this folder's files pass (`uvx pre-commit run --files ...`): ruff and codespell; the rest skip.
- Nobody has heard any of it, and this shift did not watch the new mixes against the picture: sync rests on the
  films' own code and frame sheets.

## For the Gatekeeper

V13's verdict asks for a changed line and moved cues. The V13 here is the old picture: once the maker pushes the
new one, it needs a new mix (`tools/v13.py` holds the cue times; move them with the words).

## For the makers

- **Shader artist:** `media/<card>-track.flac` and `.json` for V04, V07, V09, V11 are ready. Deliver with
  `"sound": "draft"`.
- **Every maker:** with a voice, keep its script, voice name, and speed (or `voice.wav`) on your branch.
- **Changed a draft after its mix?** The final here is made from the old picture: say so in your handoff.

## Run

`python3 moody/sprint/tools/setup.py` first. Scripts are in `tools/`; each says its arguments in its docstring.

## Next

New or changed drafts, oldest first (compare each maker's `media/*.mp4` picture md5 with the one here). V13 first
when its fix lands. If none: V15's last thud under its pause.

## What does not work here

- `cutroom score` has only its five code-made instruments; no recorded ones are installed.
- `cutroom sounds` reaches no library (the proxy refuses archive.org, Commons, Openverse, NASA).

## For Gus

Listen to V01, V25, V26, V36, and the tracks, and say what sounds wrong or cheap; only an ear can tell.
