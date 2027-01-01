<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Moods

`mood.paint {"mood": "<id>"}` paints one over the whole film. Each is written for 32 seconds in four scenes and
is retimed to the film. The figures are its render on a 32-second film with those four scenes; a change to a
sound or a level changes them, so read what `score.render` answers.

| Mood | For | LUFS / true peak |
|---|---|---|
| `warm-hope` | Home, a new start, a good ending | -18.3 / -2.4 |
| `wonder` | Discovery, first light, a reveal | -18.7 / -2.4 |
| `calm-atmosphere` | A slow place, a bed under a talk | -18.7 / -3.4 |
| `tension` | Suspense, a countdown, a threat | -18.4 / -1.5 |
| `epic-nature` | Mountains, ocean, great scale | -16.8 / -2.9 |
| `romance` | Two people, tenderness, evening | -17.4 / -5.0 |
| `grief` | Loss, goodbye, a quiet memory | -19.9 / -1.5 |
| `playful` | A pet, a child, a smile | -18.1 / -1.5 |
| `action-pulse` | A chase, a race, a launch | -19.2 / -1.5 |
| `sci-fi` | Space, machines, the future | -18.4 / -2.0 |
| `comedy` | A mishap, a sneaky plan, a punchline | -18.3 / -2.1 |
| `horror` | Dread, a presence, a scare | -19.8 / -1.5 |
| `trailer` | A threat, a promise, three hits, a title | -18.3 / -1.5 |
| `cosmic-awe` | A planet, a scale that grows | -17.5 / -1.5 |
| `noir` | Rain, a lamp, a secret | -18.0 / -5.9 |
| `heist` | A plan, a vault, an escape | -17.5 / -1.5 |
| `techno-thriller` | Screens, a signal, a deadline | -18.2 / -1.5 |
| `sacred` | Stone, candles, old voices | -18.7 / -3.7 |
| `desert` | Heat, a road, a long distance | -17.5 / -1.5 |
| `underwater` | Weight, slow light, something below | -17.8 / -1.5 |
| `cyberpunk` | Neon, wet asphalt, a bass line | -18.6 / -1.5 |
| `triumph` | The last meter, the flag | -18.6 / -3.0 |
| `product-reveal` | One object, every detail on time | -18.2 / -3.7 |
| `documentary` | Facts, faces, a question under a voice | -18.2 / -5.1 |

## How each is built, and what to change first

- **warm-hope** (G major): fingerpicked guitar and birds, strings from the second scene, bass and horn, the fullest
  last. First change: the horn's notes, to a line that rises where the film turns.
- **wonder** (D lydian): a glass pad bed, a lift, a low floor, stars, and a theme at the peak. First: the theme.
- **calm-atmosphere** (A pentatonic): rain and one held chord, a hearth, a bowl, a breathing flute, crickets last.
  First: the place (waves or a brook for the rain).
- **tension** (C♯ minor): a cluster, a heartbeat, taps, a riser into a hit at the peak, thinning bows. First: where
  the riser and hit fall.
- **epic-nature** (D major): strings, wind and water, a horn call, drum and brass at the peak. First: the horn call.
- **romance** (D♭ major): nylon guitar over waves, strings, a low reed with the melody, bells. First: the reed's line.
- **grief** (A minor): a cello line and piano over rain, strings joining, high piano answering. First: the piano
  phrase, and one silence before the peak.
- **playful** (F major): pizzicato, marimba, clarinet, a shaker, a ping at each turn. First: move the pings to the
  film's small events.
- **action-pulse** (F minor): a sequenced bass and hats, drums, short strings and brass, a heartbeat drop to end.
  First: the hits, onto the cuts.
- **sci-fi** (E dorian): a dark pad, a sequence with delay, a sub, ice chimes, a rubbed gong. First: the sequence.
- **horror** (B minor): a low hum and wind, knocks, a bowed scrape, voices, a held breath and a hit. First: put the
  hit on the scare.
- **comedy** (C major): tiptoe bass, xylophone, a brass sigh, a boing per gag. First: the boings, onto the gags.

The film moods are made of the program's cinematic sounds, so a first change is to take one out, or to put the same
sound elsewhere with `sound.add`: **trailer** (D minor, 90), **cosmic-awe** (E lydian, 60), **noir** (C minor, 84), **heist**
(A dorian, 120), **techno-thriller** (G minor, 120), **sacred** (D dorian, 60), **desert** (E mixolydian, 72), **underwater** (C♯ minor,
60), **cyberpunk** (F♯ minor, 105), **triumph** (B♭ major, 120), **product-reveal** (F major, 120), **documentary** (A minor, 96). Their hits
keep their length when the film is shorter or longer, and land on the moved turn.

To change notes, read the sound's recipe (`get_sound`) and send `update_sound {soundId, notes}`: every stroke of
it follows. To swap a sound, make another and point its strokes at it, or `set_sound_mix` the old one mute.

## A set of sounds for a genre

`sound.palette {"for": "sci-fi trailer"}` answers a dozen sounds in the order they come, what each is for, the
chains, a key, a tempo, and the mood to paint first. The sets: `sci-fi-trailer`, `action-trailer`, `horror-trailer`,
`thriller`, `drama`, `romance`, `epic-fantasy`, `documentary`, `nature-film`, `product`, `social`, `cyberpunk`,
`noir`, `sacred`, `desert`, `underwater`, `sport-triumph`, `comedy`, `fashion`. Take four to seven of a set, not all
of it: one drone or pulse, one or two hits, the riser before the largest, and one sound of the place.

## A new mood from nothing

A slow harbor at dusk, for a 32-second film. One `engine.run` builds it: space, key, and tempo; `film.fit`; the
limiter; three sounds; their strokes over a shipped sound of waves. It rendered at -18.6 LUFS, peak -1.5, and
its scenes measured -22, -20, -16, and -23 dB. On an empty piece:

```text
engine_call(id, "engine.run", {"steps": [
  {"call": "set_start", "args": {"space": "wash", "size": 0.6}},
  {"call": "set_play_tools", "args": {"root": 4, "scale": "dorian"}},
  {"call": "set_seed", "args": {"seed": 19}},
  {"call": "set_tempo", "args": {"bpm": 72}},
  {"call": "film.fit", "args": {}},
  {"call": "set_strip_tools", "args": {"channel": "master", "comp": false}},
  {"call": "update_effect", "args": {"channel": "master", "index": 3, "params": {"autoGain": 0, "ceiling": -1.5, "gain": 13}}},
  {"call": "create_sound", "args": {"name": "Harbor bed", "instrument": {"deviceId": "ember", "preset": "Warm pad", "params": {"cutoff": 1600}}, "notes": [{"note": 40, "atSec": 0, "durSec": 12, "gain": 0.6}, {"note": 52, "atSec": 0, "durSec": 12, "gain": 0.5}, {"note": 59, "atSec": 0, "durSec": 12, "gain": 0.5}, {"note": 66, "atSec": 0, "durSec": 12, "gain": 0.4}], "durationSec": 12, "loop": true, "skipSec": 4}, "as": "bed"},
  {"call": "create_sound", "args": {"name": "Harbor bell", "instrument": {"deviceId": "modal-bells", "preset": "Singing bowl"}, "notes": [{"note": 64, "atSec": 0, "durSec": 6, "gain": 0.5}, {"note": 71, "atSec": 2.5, "durSec": 5, "gain": 0.35}], "durationSec": 8, "effects": [{"deviceId": "hall-reverb"}], "fadeOutSec": 3}, "as": "bell"},
  {"call": "create_sound", "args": {"name": "Harbor motif", "instrument": {"deviceId": "felt-piano", "preset": "Intimate"}, "notes": [{"note": 71, "atSec": 0, "durSec": 2, "gain": 0.5}, {"note": 73, "atSec": 1.5, "durSec": 2, "gain": 0.45}, {"note": 76, "atSec": 3, "durSec": 4, "gain": 0.55}], "durationSec": 8, "fadeOutSec": 2}, "as": "motif"},
  {"call": "add_strokes", "args": {"snap": false, "strokes": [{"soundId": "$bed", "startSec": 0, "durationSec": 16, "row": 8, "gainDb": -6, "fadeInSec": 4, "fadeOutSec": 2}, {"soundId": "$bed", "startSec": 15, "durationSec": 17, "row": 4, "gainDb": -3, "fadeInSec": 2, "fadeOutSec": 4}, {"soundId": 1000000117, "startSec": 0, "durationSec": 24, "row": 14, "gainDb": -12, "fadeInSec": 3, "fadeOutSec": 6}, {"soundId": "$bell", "startSec": 8, "durationSec": 8, "row": 6, "gainDb": -8}, {"soundId": "$motif", "startSec": 16, "durationSec": 8, "row": 2, "gainDb": -4}, {"soundId": "$motif", "startSec": 24, "durationSec": 8, "row": 5, "gainDb": -8, "fadeOutSec": 2}]}},
  {"call": "set_sound_mix", "args": {"soundId": "$bed", "level": 0.8}}
]})
engine_call(id, "score.render", {"name": "Harbor score"})
```

The order that matters: `set_start` first (it draws a key and a seed), `set_tempo` before `film.fit`, the limiter
before judging levels, and every `"as"` before the step that names it. Keep stroke ends within `pieceSec`
(`film.info`), which can be a hair short of the film.
