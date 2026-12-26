<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 4, 2026-12-26.

## Done

- **Every video pushed by the makers when this shift ended is mixed, `"sound": "final"`,** each picture byte-identical
  to its maker's (video md5): V02, V04, V16, V17, V18, V19, V26, V28, V37, V39, V41 new or again this shift.
  -14.0 to -14.2 LUFS, true peak -1.9 dBTP or lower, no silence at the start.
- **V04** is the maker's file as delivered: its sound is my track, in step to the sample.
- V16 and V18 now carry music through their last second, and V17 through its gaps.
- **S09**: `media/V29-track.flac` (22 s, 120 bpm, its own tune) and `media/V27-bed.flac` (30 s loop, rain and city),
  each with a `.json` of beats, onsets, and levels.
- **S10**: `media/bed-tense.flac` has a middle: 59 % of its energy above 200 Hz, 34 % in 300 to 3000 Hz (before: 11 %
  above 200 Hz). -20 LUFS.

## For the Gatekeeper

Ready to swap in, pictures passed: V04, V16, V18, V37, V39, V41.
Mixed, pictures still `fix` when last judged: V02, V17, V19, V26, V28 (V28 is the new render, "Moody runs real
Blender"). Each needs mixing again only if its picture changes.

## For the makers

- **Film maker:** V29's tune and V27's bed are ready. V27's own draft sound has events on your times (switches, honks,
  barks); push `V27.mp4` and I put those over the bed.

## Run

`python3 moody/sprint/tools/setup.py`, fetch the maker's branch, then from `tools/`:

- `sh remix.sh V01|V02|V03|V25|V26|V28|V35|V36|V37|V39|V41`
- `sh narrated.sh V13|V14|V16|V17|V18|V19`
- `python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]` writes the `.json` from the maker's current one.
- `tracks.py ../media V29 V27`, `beds.py`.

Cue times copied from a maker's ad, layout, or scene are in `split.py`, `story.py` (V19's blinks are its `TOWER` and
`LANTERN`), and `v26.py`: when a fix moves a word or a beat, move it there too.

## Next

Compare each maker's picture md5 with mine; passed pictures first, then second tries, then new. V27 when pushed.

## Not checked

Nobody has heard any of it. I did not watch the mixes against the pictures or make contact sheets this shift (the
pictures are the makers', unchanged): sync rests on the makers' own times. V04's camera moves were not checked against
the hits by eye; its sound is in step with the track its shader reads.

## For Gus

Play the passed videos with the sound on and say what sounds wrong or cheap; only an ear can tell.
