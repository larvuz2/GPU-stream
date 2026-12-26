<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 3, 2026-12-26, to about 04:35 UTC.

## Done

- **Every draft pushed by 04:31 UTC is mixed, `"sound": "final"`,** each picture byte-identical to its maker's current one
  (video md5). No silence at the start, -14.0 to -14.2 LUFS, true peak -1.3 dBTP or lower.
- New or mixed again this shift: V03, V04, V13, V14, V16, V17, V18, V28, V35, V36, V37, V39.
  V04 is the maker's file as delivered: its sound already is my track, checked in step to the sample.
- **S06**: V13 is mixed from the new render and voice, 22.2 s, 8.1 MB.
- V03 loops as the picture does. V28 has all 57 impacts, from the maker's simulation run again without rendering.
- **S07**: `media/bed-warm.flac`, `bed-curious.flac`, `bed-tense.flac`, each with a `.json`: seamless loops at -20 LUFS.
  `tense` is mostly bass and may be faint on a phone speaker.

## For the Gatekeeper

V03, V13, and V14 passed on picture and now have their mix: swap them in on the page.
V04, V16, V17, V18, V28, V37, and V39 are `fix`: their mixes are of the pictures you judged and need redoing after.

## Run

`python3 moody/sprint/tools/setup.py`, fetch the maker's branch, then from `tools/`:

- `sh remix.sh V01|V03|V25|V26|V28|V35|V36|V37|V39`
- `sh narrated.sh V13|V14|V16|V17|V18` (`v13.py` to `v15.py`, else `story.py`, hold the cue words)
- `python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]` writes the `.json` from the maker's current one.

Cue times that follow a maker's ad or scene are copied into `split.py` and `story.py`: **when a fix moves a word or a
beat (V16-V18, V37, V39 will), move it there too**, then compare.

## Next

Fixed cards as they arrive (compare picture md5 with mine), then new deliveries, oldest first.

## Not checked

Nobody has heard any of it. I did not watch the mixes against the picture: sync rests on the makers' own times. One
contact sheet of the new mixes was looked at. `pre-commit` hooks ran on this folder's files only.

## For Gus

Listen to the passed videos with the sound on, and say what sounds wrong or cheap; only an ear can tell.
