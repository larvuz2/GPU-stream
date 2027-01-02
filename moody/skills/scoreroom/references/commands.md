<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Commands

Every command is `engine_call(engine_id, "<method>", params)`. These are the ones worth knowing, each as it
was run. The program has about 250 more: find one with `engine.commands {"query": "tape"}` (one word, matched
against names and titles), then read its arguments with `engine.describe {"names": ["..."]}`, 12 at most. Never
list every command, and never describe more than you are about to use. A refusal says why: read it and fix the call.

## Moods and batches

```text
mood.list {}                                  the twenty-four moods: id, name, line
mood.paint {"mood": "wonder"}                 a whole piece fitted to the film; answers sounds, strokes, seconds
mood.paint {"mood": "grief", "scenes": [{"atSec": 0, "name": "Harbor"}, {"atSec": 11, "name": "Storm"}], "replace": true}
engine.run {"steps": [{"call": "create_sound", "args": {...}, "as": "bed"},
  {"call": "add_strokes", "args": {"strokes": [{"soundId": "$bed", "startSec": 0, "durationSec": 8}]}}]}
```

`mood.paint` follows the `scenes` given, else the markers, else the cuts found in the film. Over something
painted it is refused without `replace: true`, which starts the piece anew.

## Finding and reading

```text
engine.commands {"query": "stroke"}
engine.commands {"area": "strokes"}
engine.describe {"names": ["add_strokes", "film.fit"]}
engine.guide {}
get_state {}                     audio, tempo, bars, loop, markers, counts
ui.inspect {}                    the film, the piece's length, sounds, strokes, saved or not
ui.screenshot {"data": true}     the page as a picture
get_mix {}                       a strip per painted sound: level, pan, mute, solo, effects
get_channel {"channel": "master"}     each effect with its index and every knob
list_sounds {"source": "made"}
list_sounds {"source": "factory", "kind": "texture", "limit": 5}
get_sound {"soundId": 2000000000}     a made sound's recipe
list_devices {"category": "instrument"}
get_device {"deviceId": "ember"}      its presets and each knob's range
```

`engine.execute {"command": "set_sound_mix", "params": {...}}` runs a command the same as calling it by name.

## The film

```text
film.info {}                     name, seconds, size, playhead, scene markers, pieceSec
film.fit {}                      the piece as long as the film, loop off; keeps the tempo near the present one
film.scenes {"scenes": [{"atSec": 0, "name": "Harbor"}, {"atSec": 8, "name": "Storm"}]}   replaces all markers
film.scenes.find {}              the cuts found in the picture, [{atSec, name}]; {"mark": true} makes them the markers
film.frame {"atSec": 12}         answers {"path": "/frames/12.00.png"}; look at it with preview and look: true
film.sound {"level": 0.5}        the film's own sound while playing, 0 to 1; a render holds the music alone
film.play {"fromSec": 8, "toSec": 12}
film.stop {}
film.clear {}                    takes the film off; the piece stays
```

Set the tempo before `film.fit`, which picks the bars and the tempo nearest it that end on the film's last frame.
When the film changes length, bring the new cut in, run `film.fit` again, and check where the strokes now end.

## Setting the piece

```text
set_start {"space": "hall", "size": 0.7}      plate, hall, wash, tides, expanse, shimmer, bloom, choir, cavern, spring
set_play_tools {"root": 9, "scale": "minor"}  root 0 is C, 11 is B
set_seed {"seed": 302}
set_tempo {"bpm": 90}
set_vibe {"id": "tape", "amount": 0.35}       clean, tape, cassette, dust, radio, crunch, grit, fog, glass
set_depth {"amount": 0.8}                     how much a lower row plays further away
set_length {"bars": 12}                       without a film; with one, film.fit
set_loop {"enabled": false}
set_marker {"marker": 2, "positionSec": 9, "name": "Turn"}
remove_marker {"marker": 2}
```

`set_start` draws a new key and seed: run it first, and set the key after it. Scales: major, minor, dorian,
lydian, mixolydian, major-pentatonic, minor-pentatonic, hirajoshi, in-sen, whole-tone.

## Making sounds

```text
create_sound {"name": "Pad", "instrument": {"deviceId": "ember", "preset": "Warm pad", "params": {"cutoff": 1500}},
  "notes": [{"note": 45, "atSec": 0, "durSec": 16, "gain": 0.5}], "durationSec": 16, "loop": true, "skipSec": 5,
  "effects": [{"deviceId": "fdn-reverb"}]}                          answers soundId
update_sound {"soundId": 2000000000, "notes": [{"note": 50, "atSec": 0, "durSec": 8}]}   every stroke follows
generate_sound {"kind": "drone", "seed": 7}                        in the piece's key
```

`note` is a MIDI number (60 is middle C), times are seconds inside the sound, `durationSec` is 0.25 to 60. A
sound that holds under a scene takes `loop: true` and a `skipSec` of a few seconds, so it starts with its attack
over; one played once takes `fadeOutSec`. Kinds for `generate_sound`: drone, pad, texture, oneshot, melodic.

Instruments that were played, by what they give: `ember` (Warm pad, Slow strings, Glass pad, Dark drone, Airy
pad, Glass Pluck, Acid Line), `drone` (Fog cluster, Deep octaves, Low hum, Saw swarm), `chamber-strings` (Warm
section, Whisper bows, Muted swell, Short bows), `felt-piano` (Intimate, Next room, Soft thud), `choir` (Low
monks), `mallets` (Celesta, Soft marimba, Glockenspiel, Dry xylophone), `modal-bells` (Singing bowl, Rubbed
gong), `harp` (Short dry pluck), `handpan` (Knuckles), `clarinet` (Warm clarinet, Bass clarinet, Subtone tenor),
`flute` (Breath pad), `horns` (Horn swell, Low brass choir, Muted brass swell, Brass band), `fm-glass` (Ice
chimes, Vibes), `fm-bass` (Deep weight, Wooden knock), `double-bass` (Slow solo, Walking pluck),
`acoustic-guitar` (Steel fingerstyle, Nylon lullaby), `bowed-string` (Glass bow, Raspy bow), `dusk` (Soft
strings), `night-drum` (Bare thunder, Talking drum).

Sounds the program ships, painted by number with no create call:

| | |
|---|---|
| Places | 1000000115 hill wind, 116 rain on a window, 117 waves, 119 hearth, 161 brook, 162 wood at dawn, 167 crickets, 169 empty room, 170 radio |
| Cuts and hits | 1000000471 to 474 risers of 2, 4, 8, and 16 s; 478 and 479 reverse crashes; 125 gong; 179 church bell; 201 sub boom; 203 sub thump |
| Beats | 1000000302 slow sub pulse, 303 clock hats, 304 shaker, 310 heartbeat kick, 320 tick, 331 deep slow kit, 414 deep kick in fours, 416 clap on two and four |

## Cinematic sounds

122 sounds with film names, each tuned to the piece's key, and 59 recordings beside them. `sound.add` works out the start: a
riser ends on `landOnSec`, a whoosh peaks there, a hit begins there.

```text
sound.list {"for": "hit when the door opens", "limit": 3}   the nearest, with what each is for and its settings
sound.add {"id": "riser-4", "landOnSec": 8}
sound.add {"id": "impact-trailer", "landOnSec": 8}
sound.add {"id": "braam-monolith", "landOnSec": 4, "gainDb": -3}     a recording; gainDb is over its own level
sound.add {"id": "drone-dark", "atSec": 0, "seconds": 16, "settings": {"tone": -0.5}}
sound.palette {"for": "sci-fi trailer"}       a set for a genre, in order, with key, tempo, chains, and mood
sound.index {"for": "strings"}                the program's own instruments and factory sounds for a purpose
chain.list {"for": "telephone call"}          37 chains of effects, by words
chain.add {"id": "space-cathedral", "soundId": 2000000003}
chain.add {"id": "master-film"}               -18 LUFS; master-social -14, master-broadcast -23
```

- Settings run from -1 to 1. Only a sound that loops (a drone, a pad, a pulse, a place) takes `seconds`.
- A recording (`recorded: true` in `sound.list`) is real brass, strings, a choir, a piano, metal, or a door. It has no
  settings, and comes into the key by being played faster or slower, so its length changes too. `chain.add` works on it.
- Where the answer of `sound.add` has `credit`, give those lines, word for word, to whoever publishes the piece.
- A riser longer than the time before its landing is refused: take a shorter one.
- A pulse follows the piece's tempo: `set_tempo` first.
- A master chain renders the piece twice or more and may outlast the call. Before adding it again, look with
  `get_channel {"channel": "master"}`.
- `rows` in the answer says where each layer lies, and `far`, where it is there, which came to lie dull and what to do.
- **The biggest hit belongs to the biggest picture.** `score.levels {}` renders and answers every moment, the loudest first:
  the logo's leads by 2 dB or more, or lower the others with `update_strokes`. Measure again: the limiter pulls hits
  together, and 3 dB off two braams took 1.5 off here. `covered` names sounds that are lost under others. With many sounds it
  takes a minute or more; where the call runs out of time, ask again and it goes on.
- One deep sub at a time: two booms with a sub on the same second take each other's front.

## Painting

```text
add_strokes {"snap": false, "strokes": [{"soundId": 2000000000, "startSec": 0, "durationSec": 17, "row": 5,
  "gainDb": -5, "fadeInSec": 3, "fadeOutSec": 2}]}
list_strokes {"fromSec": 16, "toSec": 24}                 ids, times, rows, levels, and what each row does to it
update_strokes {"snap": false, "updates": [{"strokeId": "region-...", "gainDb": -8, "fadeInSec": 1}]}
duplicate_strokes {"strokeIds": ["region-..."], "shiftSec": 2, "shiftRows": 2}
split_strokes {"atSec": 8, "soundId": 2000000000}
remove_strokes {"strokeIds": ["region-..."]}
erase_span {"fromSec": 30, "toSec": 32, "soundId": 2000000001}
edit_span {"action": "mute", "fromSec": 8, "toSec": 16, "soundId": 2000000001}
edit_span {"action": "move", "fromSec": 20, "toSec": 32, "shiftRows": 8}
vary_strokes {"strokeIds": ["region-..."]}                another take of a shipped sound, never of a made one
clear_strokes {}                                          everything off; ask first
undo {"steps": 2}                                         strokes, sounds, and silences, whichever changed last
silence.add {"fromSec": 13.5, "toSec": 14.25}             nothing is heard there, tails and the master's room included;
                                                         a bed that lies across it ends there: `ended` names it
silence.add {"fromSec": 13.5, "toSec": 14.25, "resume": true}   the bed goes on after it
update_strokes {"updates": [{"strokeId": "ID", "fadeOutSec": 0.03}]}   a drone held up to the cut, not fading ahead of it
silence.list {}                                           silence.remove {"atSec": 14} takes one away, {} all; the person has
                                                         them under "Silences". A fresh piece begins without any
```

`snap: false` keeps your seconds exact; left out, starts and lengths move to the beat. `row` 0 is in front, and a
lower row (up to 23) plays quieter, duller, and further into the room. `gainDb` is -36 to 6. A looped sound
repeats for as long as its stroke. `edit_span` also takes unmute, delete, duplicate, copy, crop, split, and reverse.

## Mixing and hearing

```text
set_sound_mix {"soundId": 2000000000, "level": 0.7, "pan": -0.1}      level 0 to 2; also mute and solo
add_effect {"channel": "sound", "soundId": 2000000000, "deviceId": "delay"}
update_effect {"channel": "sound", "soundId": 2000000000, "index": 0, "bypass": true}
remove_effect {"channel": "sound", "soundId": 2000000000, "index": 0}
set_strip_tools {"channel": "sound", "soundId": 2000000000, "eq": true}   an EQ made for long sounds
set_strip_tools {"channel": "master", "comp": false}
update_effect {"channel": "master", "index": 3, "params": {"autoGain": 0, "ceiling": -1.5, "gain": 6}}
update_effect {"channel": "master", "index": 1, "bypass": false, "params": {"lowCut": 45, "low": -4}}   the master's EQ starts off
set_control {"controlId": "reverb.mix", "value": 0.3}
listen {"seconds": 8, "fromSec": 16}
listen {"channel": "sound", "soundId": 2000000000, "seconds": 8, "fromSec": 16}
```

On a new piece the master chain is the space, an EQ (index 1), a compressor, and a limiter (index 3): check with
`get_channel` before naming an index. The limiter starts with `autoGain` at 12 dB and `gain` at 0, which makes a score
far too loud to sit under a voice: set both as above, once, before painting.

`listen` plays for as long as it measures and answers `level` (`lufs`, `peakDb`, `truePeakDb`, `averageDb`,
`loudestDb`, `quietestDb`), `spectrum` (sub to air), `key`, and `silent`. It needs one click of the person's
on the page where the browser holds sound; painting and rendering do not.

## A picture that moves with the music

A page drawn from the piece: one of seven templates, or a page of yours. It lies over the film where there is one.
`strand` is made for that: a title and strands of light with no ground of their own (`"values": {"title": 0, "shade":
0}` leaves the strands alone, where the film has its title; `"hue": 205, "color": 1` gives its white flare a color). The others (`silk`, `swarm`, `words`, `terrain`, `product`,
`echo`) paint the whole picture, so the film is not seen: take them where there is none. Which sound should move what is
in the `sound-and-image` skill.

```text
stage.templates {}
stage.open {"template": "words", "words": {"words": "Salt & sea"}}
stage.open {"path": "/files/mine.html"}       a page brought in with engine_import; changed, bring it in and open it again
stage.open {"html": "<!doctype html>...", "name": "Ring"}   the page itself; changed, it is a file of its own, and `page` names it
stage.map {"bindings": {"size": {"from": "Wonder bed.level", "to": [0.5, 2], "attack": 0.05, "release": 0.3}}}
stage.look {"atSec": 12}                      a picture of that second, the film's frame under it: preview it with look: true
stage.export {"name": "Salt", "sound": true}  one page that plays by itself, in /exports
stage.info {}                                 what is open, its knobs, its errors, its pace
visuals.suited {"purpose": "night"}           the program's own visuals that suit
visuals.look {"atSec": 6}
visuals.film {"name": "Snow", "fromSec": 8, "toSec": 14}   recorded as it plays, 90 s at most
control.export {"name": "Cut"}                the piece as numbers, with its WAV, for a render elsewhere
```

- `from` names a channel of the mix (`level`, `bass`, `mid`, `high`), one sound (`Wonder bed.level`), its notes
  (`Wonder stars.note`, exact, where a sound heard is an estimate), or a marker (`until:Logo`, `hit:Logo`).
- Read `driven` and `errors` in each answer. `driven: false` means that the page does not follow the music.
- `waiting` in `stage.info` names a page the piece was saved with that is not shown, and why. It stays with the piece.
- A page can tell others what it is given. Give no picture of the project (`files`) to a page that somebody unknown wrote.
- The person has the same knobs under "Moving picture" on the page. Tell them.
- `visuals.film` holds only the frames their computer managed: read `drawnPerSecond`.

**A page of yours**, over the film: no ground, `live: 'parent'`, and its knobs named, each with what moves it. Save it, keep it
in the library, and bring it in with `engine_import`. This one was run as it stands; `Logo` is a marker of the piece:

```html
<!doctype html>
<meta charset="utf-8"><title>Ring</title>
<style>html, body { margin: 0; height: 100%; background: none; overflow: hidden }
#ring { position: fixed; inset: 0; margin: auto; width: 60vh; height: 60vh; border: 0.4vh solid #bfe3ff; border-radius: 50% }</style>
<script src="soundmap.js"></script>
<div id="ring"></div>
<script type="module">
const sm = (window.sm = await SoundMap.open({ live: 'parent' }));
sm.expose(
  { size: { min: 0.5, max: 2, value: 1, label: 'Size' }, light: { min: 0, max: 1, value: 0.2, label: 'Light' } },
  { size: { from: 'hit:Logo', release: 1.5, to: [1, 1.4] }, light: { from: 'level', low: 0.3, high: 0.9, release: 0.6, to: [0.05, 1] } },
);
sm.onFrame(() => { ring.style.transform = `scale(${sm.values.size})`; ring.style.opacity = sm.values.light; });
</script>
```

**The page, the film, and the score as one finished cut**: `stage.export` and `score.render`, `library_keep` for each, and
`engine_import` of both into your workspace with the film. Then, at the paths the import answered:

```text
moody-sound film PAGE.html still.png --over FILM.mp4 --at 2.5,14                 look at these first
moody-sound film PAGE.html moving.mp4 --over FILM.mp4 --sound SCORE.wav          no frame missed; a minute or more for 20 s: a job
cutroom edit trailer add moving.mp4 && cutroom edit trailer render               edits/trailer.mp4, at -14 LUFS
cutroom listen edits/trailer.mp4 --cues "14.25 logo"
```

`--sound` takes the place of the film's own sound. Where that is to be heard as well, leave `--sound` out and lay the score
with `cutroom edit trailer sound SCORE.wav --as music --volume 1` before the render.

## Finishing

```text
score.levels {"limit": 5}                the score's moments, the loudest first: lufs, underLoudest, rises
score.render {"name": "Harbor score"}    answers {"path": "/exports/Harbor score.wav", "seconds", "loudnessLufs", "truePeakDb", "turnedDownDb"}
score.render {"truePeakDb": -1.5}        a piece of an earlier version is not turned down by itself: this holds its peak
file.save {}                             notKept names each page or film the library does not have yet, with why
file.saveAs {"path": "/projects/second.ambient"}
```

A piece opens again with the files the library has. Where an answer has `notKept`, send `file.save {}`
once more after a few seconds, and tell the person if a file is still refused.

A render takes about as long as the piece. It is cut to the film's exact length with a short fade. A
`score.render` that answers "A sound is still loading" is run again after a few seconds.
