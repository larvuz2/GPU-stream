<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Drums and bass

## The kit

Single hits from a generated break, never the break looped: then each bar can differ. Hits are
pads named `kick`, `snare`, `hat`, `clap`, at velocity 100 as recorded; a softer velocity is a
quieter hit, as a ghost note is. A `level` on the track sets the kit against the chops.

A boom bap bar and its turnaround, at 86 BPM with swing:

```json
{"patterns": {
  "drums": {"notes": [
    ["1.1","kick",0.5],["1.2","snare",0.5],["1.2.5","kick",0.25,70],["1.3","kick",0.5],["1.4","snare",0.5],
    ["1.1","hat",0.25,80],["1.1.5","hat",0.25,60],["1.2","hat",0.25,80],["1.2.5","hat",0.25,60],
    ["1.3","hat",0.25,80],["1.3.5","hat",0.25,60],["1.4","hat",0.25,80],["1.4.5","hat",0.25,60]]},
  "drums-turn": {"notes": [
    ["1.1","kick",0.5],["1.2","snare",0.5],["1.3","kick",0.25],["1.3.5","kick",0.25,70],["1.4","snare",0.5],["1.4.5","snare",0.25,55],
    ["1.1","hat",0.25,80],["1.1.5","hat",0.25,60],["1.2","hat",0.25,80],["1.2.5","hat",0.25,60],["1.3","hat",0.25,80],["1.4","hat",0.25,80]]}}}
```

Swing on the track: `"feel": {"swing": 58}` (50 is straight). Alternate the patterns every
fourth or eighth bar with `{"pattern": "drums", "at": "5", "times": 3}` and `drums-turn` in bar 8,
and drop the kick for one bar before a hook.

## The bass out of the record

The record already has a bass under its chords. A track of its own plays the pads that hold the
low notes through a steep low pass with saturation, so it is heard on a small speaker too:

```json
{"name": "Bass", "pads": "chops/a/pads.json", "semitones": 3, "lowpass": 140, "drive": 12,
 "notes": [{"pattern": "bassline", "at": "5", "times": 8}]}
```

with its pattern:

```json
{"patterns": {"bassline": {"notes": [["1.1",1,2],["1.3",5,2],["2.1",9,2],["2.3",5,2]]}}}
```

Follow the roots: the note under each pad in `pads.png` names it. Keep the chops' `highpass` at
120 while the bass plays. With no bass in the record (a solo voice, a keyboard), generate one with
`model="loop"` ("solo electric bass, one note pattern, 86 BPM") and chop it.

A long sub for a trap beat is one pad held and pitched per note: tune with `semitones` per bar
(`"semitones": [["1", 0], ["3", -2, "step"]]`).
