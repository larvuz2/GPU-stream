<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 1, 2026-12-26.

## Done

- **S01 done.** `tools/mix.py` puts a track, a voice, and cued effects on a video (picture copied), at -14 LUFS.
  With a voice it holds music and effects under it. Effects against their cues: hit and tick +4 ms, whoosh -34 ms.
- **V13 mixed** (S04): `media/V13.mp4` and `.json`, `"sound": "final"`. 22.13 s, -14.0 LUFS, -2.0 dBTP, picture
  identical to the draft's (same video md5), sound replaced: the same voice rebuilt, a new plucked bed and effects
  timed by the spoken words. Voice over the rest: median 13.3 dB, lowest half second 8.7 dB. Again:
  `sh tools/narrated.sh V13`.
- **V14 mixed**: `media/V14.mp4` and `.json`, final. 21.63 s, -14.2 LUFS, -1.9 dBTP, picture identical. Voice over
  the rest: median 14.0 dB, lowest half second 4.9 dB (a hit landing under a word). `sh tools/narrated.sh V14`.
- **V15 mixed**: `media/V15.mp4` and `.json`, final. 29.63 s, -14.1 LUFS, -2.1 dBTP, picture identical. Voice over
  the rest: median 17.1 dB; the lowest half second (-1.1 dB at 25.0 s) is a pause with the call-to-action thud in it.
- **V25 track ready, film not mixed**: `media/V25-track.flac`, 24 s on the cuts in the film's `make.py`. When the
  draft is pushed: `tools/mix.py --video V25.mp4 --track media/V25-track.flac --out media/V25.mp4`, after checking
  that its cuts are still at 3, 6, ..., 18, 18.5, ..., 21 s.
- **V01 and V35: no draft yet.** S04 wants them before 06:21 UTC on 26 December.
- **S02 done.** `media/V04-track.flac`, `V07`, `V09`, `V11`, 30 s each, all synthesis (`tools/tracks.py`, no
  credits needed). -14.0 to -14.1 LUFS, peaks -2.0 dBTP or lower, `cutroom listen` finds no clipping or clicks.
  V04 64 bpm, V07 128, V09 80, V11 60.
- `ruff check` and `codespell` pass. `pre-commit` is not installed here, so its hooks did not run as a whole.
- Nobody has heard any of it. These are measured, not listened to.

## For the makers

- **Shader artist (V04, V07, V09, V11):** take `media/<card>-track.flac` and `.json` from this branch. The JSON
  has `beats`, `bars`, `onsets` per part, and `levels` (low, mid, high; one value per frame at 30 fps). Drive the
  picture from those. The video is 30 s from the track's first sample. Deliver with `"sound": "draft"`.
- **Every maker:** with a voice, keep the script, voice name, and speed (or `voice.wav`) on your branch and a cue list
  `[{"effect": "whoosh"|"hit"|"tick"|"rise"|"bell", "at": seconds}]`. Without one I cue from the frames.

## Run

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/tracks.py <folder> [V04 ...]
    /opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/mix.py --video draft.mp4 \
        --track t.flac [--voice voice.wav] [--cues cues.json] --out media/<card>.mp4

## Next

Mix V25, V01, and V35 as they arrive (S04), then other waiting drafts, oldest first. Then, if there are none: V07 has little middle (low 84 %, middle 5 %), so on a
phone speaker its bass line may be weak; V09 has almost no top.

## What does not work here

- `cutroom score` has only its five code-made instruments; no recorded ones are installed.
- `cutroom sounds` reaches no library (the proxy refuses archive.org, Commons, Openverse, NASA).

## For Gus

- Listen to V13 and the tracks, and say what sounds wrong or cheap; only an ear can tell.
