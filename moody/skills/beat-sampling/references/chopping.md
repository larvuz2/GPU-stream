<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Chopping and flipping

Read before writing a `pads` track. Pads are numbered in the order of the record; a note's second
value is a pad, its third how many beats it is held.

## Playing the record straight, then flipping it

Sixteen pads of two bars are one pad an eighth note. Played straight, they are the record:

```json
{"patterns": {"straight": {"notes": [
  ["1.1",1,0.5],["1.1.5",2,0.5],["1.2",3,0.5],["1.2.5",4,0.5],["1.3",5,0.5],["1.3.5",6,0.5],["1.4",7,0.5],["1.4.5",8,0.5],
  ["2.1",9,0.5],["2.1.5",10,0.5],["2.2",11,0.5],["2.2.5",12,0.5],["2.3",13,0.5],["2.3.5",14,0.5],["2.4",15,0.5],["2.4.5",16,0.5]]}}}
```

A flip is a new order. Pick from the picture and the notes under the pads: a pad that starts a
phrase, one that answers it, one with the longest tail for the end of the bar. Two flips, one for
the verse and one for the hook, so the hook lifts:

```json
{"patterns": {
  "verse": {"notes": [["1.1",1,1],["1.2",2,0.5],["1.2.5",2,0.5],["1.3",5,1],["1.4",4,1],
                      ["2.1",1,1],["2.2",2,0.5],["2.2.5",6,0.5],["2.3",9,2]]},
  "hook": {"notes": [["1.1",9,0.5],["1.1.5",9,0.5],["1.2",10,1],["1.3",11,1],["1.4",12,1],
                     ["2.1",13,1],["2.2",9,0.5],["2.2.5",9,0.5],["2.3",15,2]]}}}
```

Place them with `{"pattern": "verse", "at": "5", "times": 4}`; `at` is the bar.

## The moves

| Move | How | When |
|---|---|---|
| Repeat a pad | the same number twice, short | to make a stutter before the bar line |
| Hold one pad | a long length | a tail that carries a bar; the next hit cuts it |
| Skip and leave air | no note on a beat | so the drums are heard |
| Pitch up | `"semitones": 2` to `5` on the track | brighter and faster; the score's tempo is the record's times 2^(n/12) |
| Pitch down | `-3` to `-5` | slowed, heavier: a slowed New York boom bap |
| Ask for the key | `read` on each record | two records in the same key, or move one by `semitones` |
| Narrow a flip | `"highpass": 120` while the bass plays | one low end |

`semitones` is faster and higher together, as a record played at the wrong speed: at +3 a 72 BPM
record plays at 85.6, so set `tempo` to that. A record that drifts after a pitch shows as gaps or
cut pads; `score --check` remarks on it.

Choke is on: a pad cuts the one before it, so a sampler's one voice. `"choke": false` lets them
ring, which muddies a flip and suits a single hit.
