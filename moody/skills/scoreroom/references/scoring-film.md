<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Writing to picture

## Spot the film first

Before a sound is made, write one line a scene: its start and end, what happens, how it feels, who speaks, and
the second of anything that must be heard (a door, a reveal, a title). Those are the hit points. A film's cuts are
marked when it is put on (`film.scenes.find`); rename them with `film.scenes` where names help the person. In a very dark
film, look at each mark before you score to it (`film.frame`): fog or light that changes inside a shot can pass for a cut.

## The tension curve

Give each scene a number from 1 to 5 and make the music follow it. Tension rises with more layers, higher and
brighter sounds, nearer rows, dissonance, and a faster pulse; it falls with fewer layers, lower and duller
sounds, further rows, and open fifths. One scene is the peak. A piece that is at 4 from its first second has
nowhere to go.

| Story | Music |
|---|---|
| Set up | the bed and one texture, rows 6 and further |
| Something changes | a second layer enters just before the cut |
| Peak | the low end, the motif, the nearest rows |
| Aftermath | drop to one or two sounds |
| End | resolve, then let it ring |

## Choosing the color

Major and lydian open; dorian is hopeful but serious; minor is sad or grave; `in-sen` and `hirajoshi` are still
and strange; `whole-tone` floats and never arrives. Slow (50 to 70 bpm) for grief and calm, 90 to 100 for wonder
and drama, 110 to 130 for play and chase. Acoustic instruments read as human, synthesized pads and bells as
distance, machines, or memory.

## Silence

- A gap of half a second to two seconds before the biggest hit makes it land: `silence.add {"fromSec": 13.5, "toSec": 14.25}`.
  To erase the strokes is not enough: their tails and the master's room fill the gap. A drone under it ends there: lay another from the hit on, or give `"resume": true`.
- Stop the music for one line that matters. Keep the room or the rain under it, so it is quiet and not broken.
- Where the film's own sound carries a moment (a laugh, a door), leave it alone.

## Room for the voice

A voice sits in the middle of the range. Under speech keep the bed and the low end, drop the motif and the
bright layers, and lower what stays by 6 to 9 dB. Held notes are safer than busy ones. About 10 dB between the
voice and the music in the finished film is the usual distance.

## Cuts and transitions

- A sound that belongs to the next scene starts a moment before the cut and carries the eye across.
- A riser ends exactly where its hit starts: give both the same `landOnSec` in `sound.add`. A reverse crash does the same, more gently.
- Overlap a bed across a cut with a fade out under a fade in, so no cut lands in a hole.
- A change of place is a change of texture: waves, then wind, then a room.

## Endings

End on the key's own chord or on a single low note. Let it ring over the last seconds with a `fadeOutSec` of 2
to 4. A film that loops ends on the sound it began with. Never let the picture's end chop a note that was
still climbing: end the phrase earlier.

## Loudness

| What | Aim |
|---|---|
| The score alone, from `score.render` | -16 to -20 LUFS; its true peak is never over -1.5 dB, but for a piece of an earlier version, which needs `"truePeakDb": -1.5` |
| The finished film, from the Cut Room's edit | -14 LUFS, true peak under -1.5 dB |
| Voice against music where someone speaks | the voice clearly above, about 10 dB |

Quiet music stays quiet: do not push a calm piece to the top of the range. The level is the limiter's `gain`
on the master ([commands.md](commands.md#mixing-and-hearing)). A film's compressed sound peaks up to a decibel over
the WAV it came from, so measure the film itself, and where it passes -1 dB, make the score 1 dB lower.

## Measure

You cannot hear, so read the numbers by the second, not only the average:

```text
library_keep(id, path="/exports/Harbor score.wav", save_to={"section": "Music", "name": "Harbor score", "tag": "@harbor-score"})
engine_import("workspace", ["@harbor-score"])
workspace(command="cutroom listen SCORE --cues '0 harbor, 8 storm, 16 rescue, 24 home'", description="Measuring the score scene by scene")
```

| You read | It means | Do |
|---|---|---|
| Every scene within 1 or 2 dB | it does not follow the story | thin the quiet scenes, bring the peak's rows nearer |
| A scene 10 dB under the rest | it may vanish on a phone | raise its bed, unless it is the silence you planned |
| Much more below 80 Hz than above | rumble that small speakers lose | a lower `gain` on the low sound, or `lowCut` on the master EQ |
| Almost nothing above 4 kHz | dull | add a texture or a bell, or bring one nearer |
| A stretch of silence you did not plan | a stroke ends early | lengthen it, or overlap the next |
