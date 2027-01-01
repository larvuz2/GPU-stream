<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Cinematic sounds: which, when, and on the cut

## Say what the sound does, then name it

| What the picture does | Family | On the cut lies | Notes |
|---|---|---|---|
| something huge is there | braam | its attack | on the two or three biggest pictures of a film, not on every one |
| a shot changes everything | impact | its attack | half a second of silence before it does more than more level |
| the ground goes | sub | its attack | one sub at a time; a phone does not play it |
| it builds | riser | its **end** | 2 s inside a scene, 4 s to a reveal, 8 s to the biggest one |
| it is over | downer | its attack | then leave a hole |
| something passes, a cut flies | whoosh | its **loudest moment** | as long as the move it goes with |
| a memory, a pull toward the cut | reverse | its **end** | where a riser is too much |
| it goes on | pulse, percussion, clock | the bar | fits the film's tempo, and leaves room for words |
| where we are | drone, pad, room, nature | the whole scene | 15 dB or more under a voice |
| a small true thing | bell, glass, interface | its attack | once for each thing the viewer should notice |
| something is wrong | tension, horror | before the picture shows it | one stinger in a film: the second is half as good |
| the name | logo | its loudest moment | short, and the last thing heard |

**Pick by the thing on screen, not by the family.** "A door that opens into space": the door is metal and heavy, so a metal
hit with its weight; what is behind it is large and empty, so the room tone stops on the cut and a wide, still pad or a far
choir begins, with air drawn outward before it. Three sounds, each with one job.

## Two places they come from

**The Score Room**, when their tab is open or the sounds are to be painted over and heard at once. Ask in film words, and let
it work out the offset:

```text
engine_call(engine_id, "sound.palette", {"for": "sci-fi trailer"})
engine_call(engine_id, "sound.list", {"for": "hit when the door opens", "limit": 5})
engine_call(engine_id, "set_play_tools", {"root": 2, "scale": "minor"})
engine_call(engine_id, "sound.add", {"id": "riser-4", "landOnSec": 8})
engine_call(engine_id, "sound.add", {"id": "impact-trailer", "landOnSec": 8})
engine_call(engine_id, "sound.add", {"id": "drone-dark", "atSec": 0, "seconds": 16, "settings": {"tone": -0.5}})
engine_call(engine_id, "chain.add", {"id": "master-film"})
```

There are 122 sounds and 19 palettes. A palette answers the sounds with what each is for, their order, a key, a tempo, and a
mood. `sound.add` also answers `picture.mappings`: give each `mapping` to `stage.map`, to `react`, or to `bake` as it is. The
`scoreroom` skill has every command.

**The workspace**, when there is no tab, when a sound must move with the picture, or when it must be this film's own:
`moody-sound play` with Moody's seventeen instruments and the synthesizers ([libraries.md](libraries.md)).

## A hit in five layers

One recording of a boom is thin. Each layer has its own job, its own place in the spectrum, and is mixed to be noticed only
when it is gone:

| Layer | Its job | Take |
|---|---|---|
| The crack | says when | `metal impacts`, `brass stabs` |
| The body | says how big | `big drum ensemble` |
| The sub | is felt | `sub drone`, short; under 60 Hz |
| The tail | says where | the same hit through `plugin hall`, `Late Level` 45, `Decay` 6 |
| The pull | says it is coming | `tension tremolo` or `gong swells` ending on the cut |

This 20-second logo with its hit at 12 s was made as it stands, and `listen` measured the change on it, 13 dB up, at -19
LUFS. The layers come out quiet, each to its own recording, so mix them up as here, in 32-bit float:

```text
moody-sound play "sub drone" "D2 20s p" --automate "cc1=0:0 12:110 16:30" --seconds 20 --out floor.wav
moody-sound play "tension tremolo" "D3,A3 11.5s p" --automate "cc1=0:10 11:120" --tail 0.3 --seconds 20 --out tremolo.wav
moody-sound play "big drum ensemble" "12s D2 4s fff" --seconds 20 --out boom.wav
moody-sound play "metal impacts" "12s D2 4s f" --seconds 20 --out metal.wav
moody-sound plugin hall boom.wav hall.wav --set "Late Level=45" "Decay=6"
ffmpeg -y -i floor.wav -i tremolo.wav -i boom.wav -i metal.wav -i hall.wav -filter_complex "[0]volume=2dB[a];[1]volume=8dB[b];[2]volume=20dB[c];[3]volume=20dB[d];[4]volume=16dB[e];[a][b][c][d][e]amix=inputs=5:normalize=0:duration=first,atrim=0:20,afade=t=out:st=18:d=2[m]" -map "[m]" -c:a pcm_f32le mix.wav
ffmpeg -y -i mix.wav -af "alimiter=limit=0.8414:level=0:latency=1" trailer.wav
cutroom listen trailer.wav --cues "12 logo"
```

## Landing on a cut

Read the cut's second off the film first: `cutroom sheet film.mp4` prints `scene_cuts`.

- **What begins on it** (a hit, a braam, a bell) is placed there: `12s` at the start of a row of NOTES is its second.
- **What ends on it** (a riser, a reversed note) starts its own length earlier. In the Score Room `landOnSec` does this.
- **What peaks on it** (a whoosh, a swell) starts earlier by the time to its peak. The keys of `gong swells` peak after 2.2 s
  (C2), 3.8 s (D2), 6.6 s (E2), 4 s (F2), and 8 s (G2): for a cut at 20 s, G2 at `12s`.
- For any other sound, `moody-sound map it.wav` prints where it is loudest.
- Sound may come before its picture, by up to half a second at a change of scene, and it pulls the viewer through the cut. A
  hit may not: it is on the frame, or one after.
- Check it: `cutroom listen mix.wav --cues "12 logo"` says how far each cue is from the sound's own change.

## Palettes: a sound world in one line

One key, one tempo, and at most six sounds that come back. In the Score Room `sound.palette` has these worked out.

| Kind of film | The order |
|---|---|
| sci-fi trailer | a drone alone, one braam, a pulse comes in, a riser, half a second of nothing, the hit, the name |
| horror | a bed that does nothing, a clock, less and less, silence, one stinger |
| thriller | a low pulse, a high held note, a clock that doubles, a cut to room tone |
| drama | room tone, one instrument, one answer, and the last word without music |
| product | a soft pulse, a glass hit on each feature, a warm logo; nothing under 60 Hz that matters, for the phones |
| documentary | the place itself, a pad under the thought, a bell at the chapter |
| epic | low strings, drums on the bars, the choir held back until the one picture that needs it |

## Settings worth turning

- **Darker or brighter** before louder or softer. A hit that does not cut through wants less of everything else at that second.
- **Nearer or farther** is the room, not the fader: dry is at your ear.
- **Shorter tails where the cuts are fast.** A tail over the next hit takes its front away.
- **Key.** Everything with a pitch is in the key of the music: read it, or set it first and write the music to it.
- **Loudness.** About -14 LUFS for social, -18 for a film in a room, -23 for broadcast, and peaks at -1 dB or lower.

Then give the picture its half: the hit is a flash of one thing and a shake that falls as long as the hit does, a riser is
exposure and size that climb and let go on the cut, and a drone is fog. [mappings.md](mappings.md) has the numbers.
