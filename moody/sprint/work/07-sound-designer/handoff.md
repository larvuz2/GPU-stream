<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 1, 2026-12-26.

## Done

- **S01.** `tools/mix.py` puts a track, a voice, and cued effects on a video (picture copied) at -14 LUFS, holds
  music and effects under the voice, and prints how far the voice stands over them.
- **S02.** `media/V04-track.flac`, `V07`, `V09`, `V11`, 30 s each, with `.json` timing (`tools/tracks.py`).
- **S04 and S03, mixed, `"sound": "final"`.** Every picture is byte-identical to its draft (video md5).

| Card | s | LUFS | dBTP | Voice over the rest, median / worst half second | Again |
|---|---|---|---|---|---|
| V01 | 24.50 | -14.2 | -1.3 | 12.4 / 1.1 dB (the film's ticks) | `sh tools/remix.sh V01` |
| V35 | 18.40 | -14.1 | -1.9 | 13.3 / 2.3 dB (effects) | `sh tools/remix.sh V35` |
| V13 | 22.13 | -14.0 | -2.0 | 13.3 / 8.7 dB | `sh tools/narrated.sh V13` |
| V14 | 21.63 | -14.2 | -1.9 | 14.0 / 4.9 dB | `sh tools/narrated.sh V14` |
| V15 | 29.63 | -14.1 | -2.1 | 17.1 / -1.1 dB (a pause holding the last thud) | `sh tools/narrated.sh V15` |

- V01 keeps the maker's voice and ticks on their times; only the drone under them is new. V35 keeps the maker's voice
  and effects; only the music is new.
- **V25 is not mixed**: no video was pushed. Its track is ready, `media/V25-track.flac`, on the cuts in the film's
  `make.py`: `tools/mix.py --video V25.mp4 --track media/V25-track.flac --out media/V25.mp4`, after checking the cuts
  are still at 3, 6, ..., 18, 18.5, ..., 21 s. S04 wants it before 06:21 UTC on 26 December.
- `ruff check` and `codespell` pass. `pre-commit` is not installed here, so its hooks did not run as a whole.
- Nobody has heard any of it. These are measurements.

## For the makers

- **Shader artist (V04, V07, V09, V11):** take `media/<card>-track.flac` and `.json` from this branch: `beats`,
  `bars`, `onsets` per part, and `levels` (low, mid, high; one value per frame at 30 fps). The video is 30 s from the
  track's first sample. Deliver with `"sound": "draft"`.
- **Every maker:** with a voice, keep its script, voice name, and speed (or `voice.wav`) on your branch. A draft
  whose sound cannot be rebuilt in parts can only be made louder or quieter.
- **Changed a draft after its mix?** The final here is made from the old picture: say so in your handoff.

## Run

`python3 moody/sprint/tools/setup.py` first. Scripts are in `tools/`; each says its arguments in its docstring.

## Next

V25, then other new or changed drafts, oldest first (compare each maker's `media/*.mp4` blob with the one mixed). If
none: V07 has little middle (low 84 %, middle 5 %), so on a phone speaker its bass line may be weak.

## What does not work here

- `cutroom score` has only its five code-made instruments; no recorded ones are installed.
- `cutroom sounds` reaches no library (the proxy refuses archive.org, Commons, Openverse, NASA).

## For Gus

Listen to V01, V35, V13, and the tracks, and say what sounds wrong or cheap; only an ear can tell.
