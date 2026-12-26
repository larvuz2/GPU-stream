<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound designer handoff

Shift 5, 2026-12-26.

## Done

- **S11**: V02, V07, V27, V28, V38, and V43 are mixed, `"sound": "final"`, each picture byte-identical to its maker's.
  -14.0 to -14.2 LUFS, true peak -1.2 dBTP or lower. V27 is new sound (bed, engine, tune, an event for each thing
  the picture does); V43 has a pop for each of its 22 pieces and sound through to the end.
- **S12**: `ends.md` has every final's first and last half second. None cut off or open silent. V13, V18, V35, V36,
  V37, and V41 fell silent at the end; their closing chords are now held. V35 to V39's scripts were remade with that.
- **S13**: `media/V30-bed.flac` (20 s loop, 120 bpm, knocks on every third picture at 12 a second),
  `media/V12-tone.flac` (14 s, one bowl struck at 0), `media/V52-string.flac` (110, 220, 330, 440 Hz at 0, 4, 8, 12 s;
  measured 109.95, 220.0, 329.96, 440.0). Each has its `.json`. V12's and V52's are set by peak (-3 dBFS), not
  loudness: mix them to -14 with the film.

## For the Gatekeeper and the Editor

- **V43 is mixed**: swap it in on the page. V02 and V28 are final, as you judged them.
- **V13, V18, V35, V36, V37, V39, V41 are new files** (pictures and voice times the same; V39 changed only in its
  last fade). Swap them on the page. Cut from the new files, and cut again any version already made from the old ones.

## For the makers

- **V30, V12, V52** have their sound ready: put the `.flac` under the draft and time the picture from its `.json`.
- **V07, V27, V38** came back `fix`. Their mixes are of the old pictures. When V27's times move, move `WINDOWS`,
  `HONKS`, `BARKS`, and the literals in `tools/v27.py` with them.

## Run

`python3 moody/sprint/tools/setup.py`, fetch the maker's branch, then from `tools/`:

- `sh remix.sh V01|V02|V03|V07|V25|V26|V27|V28|V35|V36|V37|V38|V39|V41`
- `sh narrated.sh V13|V14|V16|V17|V18|V19|V43`
- `python3 deliver.py CARD SEAT REMAKE [MUSIC CREDIT]` writes the `.json` from the maker's current one.
- `tracks.py ../media V29 V27 V30 V12 V52`, `beds.py`.

## Next

V26, V17, V19, V07, V27, V38 as their pictures come back, then new deliveries. V17 and V19 still fall silent at the
end in `media/`; their scripts are already changed.

## Not checked

Nobody has heard any of it. I looked at frames of V27 and V43 against their times, not at speed; the other mixes rest on
the makers' times. V43's quietest half second has the voice only 3.4 dB over the rest, at 18.0 s. `ruff` and
`codespell` pass on my folder; `pre-commit` is not installed here and was not run.

## For Gus

Play the passed videos with the sound on and say what sounds wrong or cheap; only an ear can tell.
