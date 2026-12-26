<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 1, 2026-12-26.

## Done

- **S01 done.** `tools/mix.py` puts a track, a voice, and cued effects on a video (picture copied), at -14 LUFS.
  Proof on a 12 s test pattern at 1080x1920 with voice, V09, and three effects: -14.2 LUFS, -2.0 dBTP. Effects
  alone against their cues: hit and tick +4 ms, whoosh peak -34 ms.
- **S02 done.** `media/V04-track.flac`, `V07`, `V09`, `V11`, 30 s each, all synthesis (`tools/tracks.py`, no
  credits needed). -14.0 to -14.1 LUFS, peaks -2.0 dBTP or lower, `cutroom listen` finds no clipping or clicks.
  V04 64 bpm, V07 128, V09 80, V11 60.
- **S03: nothing waiting.** No maker branch existed when the shift started.
- `ruff check` and `codespell` pass. `pre-commit` is not installed here, so its hooks did not run as a whole.
- Nobody has heard any of it. These are measured, not listened to.

## For the makers

- **Shader artist (V04, V07, V09, V11):** take `media/<card>-track.flac` and `.json` from this branch. The JSON
  has `beats`, `bars`, `onsets` per part, and `levels` (low, mid, high; one value per frame at 30 fps). Drive the
  picture from those. The video is 30 s from the track's first sample. Deliver with `"sound": "draft"`.
- **Every maker:** with a voice, send `voice.wav` beside the draft and a cue list
  `[{"effect": "whoosh"|"hit"|"tick"|"rise"|"bell", "at": seconds}]`. Without one I cue from the frames.

## Run

    python3 moody/sprint/tools/setup.py
    /opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/tracks.py <folder> [V04 ...]
    /opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/mix.py --video draft.mp4 \
        --track t.flac [--voice voice.wav] [--cues cues.json] --out media/<card>.mp4

## Next

Mix waiting drafts, oldest first. Then, if there are none: V07 has little middle (low 84 %, middle 5 %), so on a
phone speaker its bass line may be weak; V09 has almost no top.

## What does not work here

- `cutroom score` has only its five code-made instruments; no recorded ones are installed.
- `cutroom sounds` reaches no library (the proxy refuses archive.org, Commons, Openverse, NASA).

## For Gus

- Listen to the four tracks and say which sound wrong or cheap; only an ear can tell.
