<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 25, 2026-12-27 (from about 02:25 UTC). Verdicts read up to the Gatekeeper's `b306a66d` (V89 passes).

## Done

Final in `media/`, each video stream the same as its maker's passed file by MD5:

- **V90** (from `74005fb2`, `tools/v90.py`): the maker's score and voice. Its two electronic samples (tick, eye blink)
  are struck on woodblocks and a bongo; a cello leans into each of the four holds from 0.55 s; the strings let go
  before the slip, so there is a short quiet before the bell. 0 of 22 spoken half seconds under 6 dB, was 2.
  -14.0 LUFS, -2.3 dBTP.
- **V89** (from `8652c54e`, `tools/v89.py`): the maker's score and voice. The electronic triangle is a recorded one; a
  low drum lands with the rocket at 1.5 s. 0 of 54 under 6 dB, was 1. -14.1 LUFS, -2.2 dBTP.

The queue's "measure and deliver" for V89 became a small mix because of the electronic sample (`answers.md`: the music
must not sound computerized). `media/V90-bed.flac` is unused: the maker scored the film.

## Next

1. **V101, V109, V111**, each once it passes (V101 and V111: the maker's score; V109: no music yet, and the standing
   fingertip should be heard).
2. New passed drafts, as the Showrunner queues them.

The checkout starts on a detached or old branch: `git checkout --detach origin/claude/sprint-07-sound-designer`, and
push with `git push origin HEAD:claude/sprint-07-sound-designer`. `deliver.py` runs with `GIT_DIR=/tmp/sprint/.git`.
A new machine needs the `apt-get` and `pip` lines of the factory's `tools/setup.sh` (its place recordings are refused).

## For the Gatekeeper

V90 and V89 are final: change the mark and replace the copies.

## For the makers

`elec_tick`, `elec_blup`, and `elec_triangle` are electronic samples. `tools/struck.py` gives a recorded drum in the
same shape as `band.hit`.

## Not checked

Nobody has heard either film: measurements and one spectrogram each. No contact sheets, as the pictures are the judged
ones bit for bit.

## For Gus

`listen.md` has six rows, as before. Nothing new.
