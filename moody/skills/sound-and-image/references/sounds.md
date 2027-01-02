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

**Pick by the thing on screen, not by the family.** Ask what each thing in the picture would say, and give each sound one job.

## Worked: a door that opens into space

The door is heavy metal, and what is behind it is large and empty. Five steps: a close hum, a catch and a seal that
gives, a third of a second of nothing, the blow, and a wide, still sound that stays.

```json
[{"id": "drone-hangar", "land": 0, "until": 4},
 {"id": "door-airlock", "land": 3, "gain": -6},
 {"id": "hit-gates", "land": 4, "silence": 0.3, "opens": 12},
 {"id": "drone-orbit", "land": 4, "until": 14}]
```

```text
moody-sound cinema lay door.json --total 14 --key D --out door.wav --stems --control
cutroom listen door.wav --cues "4 open"
```

**The after has to be larger than the before, or nothing opened.** `"opens": 12` on the hit turns down all that is before it
until what follows is 12 dB louder: 8 for a door, 12 for one into space. Read it in `listen`'s sections: here the hum is near
-35 dB, the blow -14, and what stays -25. In the Score Room it is the same order, with `gainDb` on each `sound.add`: a room
tone, a door, a metal impact, and a wide pad.

Two other answers to the same question: a door of light that opens (`scifi-iris`, which opens at 2.40 s of itself), and true
vacuum, where the blow is cut off with the air, two seconds are empty, and the wide sound comes back small.

## Three places they come from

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

There are 122 sounds and 19 palettes, and 59 recordings beside them (real brass, strings, choirs, pianos, drums, doors), which
`sound.list` marks `recorded`. Take a recording where the instrument has to be a real one, and a made sound where it has to
bend to the film: only those have `settings`. A palette answers the sounds with what each is for, their order, a key, a tempo, and a
mood. `sound.add` also answers `picture.mappings`: give each `mapping` to `stage.map`, to `react`, or to `bake` as it is. The
`scoreroom` skill has every command.

**`moody-sound cinema`**, on the workspace, when there is no tab, or the film is to be finished without them: over a hundred
produced sounds with recorded brass, strings, choirs, drums, and metal in them, and `lay`, which makes the whole effects track
of a film in one go. Ask it the same way, and take its ids from its own answers: **of the Score Room's, only those marked
`recorded` are here too.**

```text
moody-sound cinema list --for "a door opens into space"
moody-sound cinema palette "sci-fi trailer"
moody-sound cinema show hit-colossus
moody-sound cinema make scifi-iris --out iris.wav --land 3 --total 8 --key D
```

`show` has its settings, when to take it and when another, the mappings for its picture, and what its recordings ask. Read
that last part for each one you lay: a few want the makers of their recordings named, and `lay` prints the line to give.

**`moody-sound play`**, when a sound must move with the picture or be this film's own: Moody's eighteen instruments and the
synthesizers ([libraries.md](libraries.md)).

## A trailer, from its cuts to its last boom

1. **Read the cuts off the film**, and look at its sheet: `cutroom sheet film.mp4` prints `scene_cuts` and `black`. Count them
   against the pictures, and read a title's first visible frame off its own frames.
2. **Find the tempo that fits them**, if something pulses: cuts at 5, 9, and 11 s all lie on a beat at 120.
3. **Write the cues**: a bed, one sound on each turn, a rise that ends where the black begins, and the largest hit on the
   title. `land` is the second of the film the sound's moment is on, and it works out the start:

   ```json
   [{"id": "drone-nebula", "land": 0, "until": 14.25, "gain": -4},
    {"id": "braam-tearing", "land": 5, "gain": -4},
    {"id": "riser-voltage", "land": 13.5, "gain": -4},
    {"id": "hit-colossus", "land": 14.25, "silence": 0.75}]
   ```

   ```text
   moody-sound cinema lay cues.json --total 20 --key D --out fx.wav --control --stems
   ```

   That took under a minute, and `listen` found the braam and the title on the sound's own change, within 0.01 s.
4. **Make the silence before the hit.** It is the strongest thing you have, and tails fill it. `"silence": 0.75` on the hit's
   row stops everything that long before it, tails too (`silence.add` in the Score Room); land the rise where the silence begins. Take for the title a sound that
   `show` says hits at 0.00. Where the title stands longer than the hit rings (many are gone after 4 s), lay a quiet drone
   under it, from the hit to the end.
5. **Compare the hits.** `cutroom listen fx.wav --cues` with every hit in it prints how loud each is: the title's is the
   loudest by 3 dB or more, and where it is not, lower the others.
6. **Let the picture hit too.** A title that fades in under a hard hit feels late, however exact the sound is: the hit goes
   on its first visible frame, and a title that arrives whole, a little large, and settles is stronger. Changing their
   picture is theirs to decide, so give them the film with it untouched as well.

## A hit of your own, in five layers

`cinema` and the Score Room have hits that are layered already. For one that is this film's alone: one recording of a boom is
thin. Each layer has its own job, its own place in the spectrum, and is mixed to be noticed only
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

Read the cut's second off the film first ([above](#a-trailer-from-its-cuts-to-its-last-boom), step 1).

- **What begins on it** (a hit, a braam, a bell) is placed there: `12s` at the start of a row of NOTES is its second.
- **What ends on it** (a riser, a reversed note) starts its own length earlier. `landOnSec` in the Score Room and `--land` or
  `land` in `cinema` do this.
- **What peaks on it** (a whoosh, a swell) starts earlier by the time to its peak. The keys of `gong swells` peak after 2.2 s
  (C2), 3.8 s (D2), 6.6 s (E2), 4 s (F2), and 8 s (G2): for a cut at 20 s, G2 at `12s`.
- For any other sound, `moody-sound map it.wav` prints where it is loudest.
- Sound may come before its picture, by up to half a second at a change of scene, and it pulls the viewer through the cut. A
  hit may not: it is on the frame, or one after.
- Check it: `cutroom listen mix.wav --cues "12 logo"` says how far each cue is from the sound's own change.

## Palettes: a sound world in one line

One key, one tempo, and at most six sounds that come back. `sound.palette` in the Score Room and `moody-sound cinema palette`
have these worked out.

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
- **Wider** for what is large: `moody-sound apply 36 pad.wav wide.wav --width 1.35` is safe. At 1.9 the low end drifted apart, and a
  phone, which adds the two sides, loses it.
- **Key.** Everything with a pitch is in the key of the music: read it, or set it first and write the music to it.
- **Loudness.** About -14 LUFS for social, -18 for a film in a room, -23 for broadcast, and peaks at -1 dB or lower.

Then give the picture its half: the hit is a flash of one thing and a shake that falls as long as the hit does, a riser is
exposure and size that climb and let go on the cut, and a drone is fog. [mappings.md](mappings.md) has the numbers.
