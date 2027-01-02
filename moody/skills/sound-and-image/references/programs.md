<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Footage, and every program that is not a web page

Two commands do nearly all of it. `react` moves footage to a sound in one go. `bake` writes your mappings as the keyframes
of whichever program draws the picture. Both read the control track of `moody-sound map` ([SKILL.md](../SKILL.md), step 3).

`moody-sound bake --to PROGRAM`, with nothing else, prints that program's own manual.

## The mappings file

One file, used by every target. A name of yours, then a mapping whose `to` is in the units of what it will move:

```json
{"punch": {"from": "drums.kick", "release": 0.25, "to": [1, 1.3]},
 "glow": {"from": "bass", "low": 0.3, "high": 0.8, "release": 0.4, "to": [200, 1200]}}
```

`--map` takes this file, the same as text, or the name of a finished look (`moody-sound maps --looks`). A look has lanes of
its own names, which are what `--bind` then speaks of.

A named cue is a source too, and one lane may have several mappings, in a list, each on top of the one before it:

```json
{"push": {"from": "kick", "release": 0.3, "to": [0, 1]},
 "light": [{"from": "until:drums", "over": 2, "curve": "ease-in", "to": [0.2, 1]},
           {"from": "snare", "release": 0.35, "to": [0, 3], "blend": "add"}]}
```

`until:drums` climbs for `over` seconds to the cue and lets go on it; `since:drums` climbs from it and stays; `hit:drums`
jumps on it and dies away by `release`; `cue:drums` is 0 before and 1 after. `blend` is `set`, `add`, or `multiply`. Curves
are `linear`, `smooth`, `ease-in`, `ease-out`, `pow:2`, `db`, and `steps:4`.

## A passage of a song

Measure the whole song and bake the stretch: it keeps the song's own quiet and loud, and its beats. From 0:16 to 0:24, with
the drums at 0:18:

```text
moody-sound map song.mp3 --cues '18 drums' --sheet song.png
moody-sound bake song.control.json --map moves.json --start 16 --end 24 --fps 24 --to blender --bind 'push=objects["Sound"].location[0]' --bind 'light=objects["Sound"].location[2]' --out sound_keys.py
ffmpeg -y -ss 16 -t 8 -i song.mp3 part.wav
```

Second 16 of the song is then the first frame of the picture and second 0 of `part.wav`, which is what you lay under it and
what `check` is given. The drums are at frame 49 of a scene that begins at frame 1, not 48.
A hit, a beat, or a cue is on the frame nearest to it, with all its strength there.

A whole song keeps its quiet passages quiet, and where one is 6 dB or more under the loudest, many of its snares are not
found at all. To have every hit of such a passage, cut it out first and measure the part alone.

## Footage they gave: `react`

```text
moody-sound react film.mp4 song.wav --preset kick-punch --seconds 20 --quick --out draft.mp4
moody-sound react film.mp4 song.wav --control song.control.json --seconds 20 --map moves.json --out moving.mp4
moody-sound react film.mp4 song.wav --preset club --cut bar:2 --seconds 20 --out cut.mp4
```

- The second word is the **sound**; the track goes to `--control`, without which the sound is measured again with no stems.
- The film comes out as long as the sound, and its picture starts over where it is shorter: give `--seconds`.
- Presets: `punch`, `glow`, `shake`, `dim`, `color`, `echo`, `flash`, `cut`, `club`, `breath`, and the 28 looks. `--amount
  0.5` halves one, and that is often the better film. `--with other.mp4` is more footage to cut to.
- Names for a map of your own: `scale` (1 to 1.06), `x`, `y`, `shake` (0 to 0.008), `rotate` (degrees), `blur` (0 to 0.01),
  `split` (0 to 0.004), `pixelate`, `echo` (0 to 0.8), `glow` (0 to 1), `exposure` (stops), `dim` (1 is as it was),
  `saturation` (1), `hue` (degrees), `contrast` (1), `invert`, `flash`. Places and sizes are shares of the picture's width,
  not pixels. `react --help` lists each with its unit, and a value far outside it is refused.
- A still works as well as a film.

## The Cut Room

It cuts on the beat and holds each piece at one value (size, light, color); movement inside a piece is `react`'s.

```text
moody-sound bake song.control.json --map '{"zoom": {"from": "bass", "low": 0.3, "high": 0.8, "to": [1, 1.08]}, "brightness": {"from": "level", "low": 0.35, "high": 0.8, "to": [-0.04, 0.04]}}' --to cutroom --cut bar:2 --end 20 --out cuts.sh
cutroom edit beat add film.mp4
sh cuts.sh beat 1
cutroom edit beat sound song.wav --as music --volume 1
cutroom edit beat glimpse
```

`--end` is the film's length, or it cuts for the whole song. `sh cuts.sh beat 1` cuts clip 1 of the edit named `beat`.
`--cut` takes `bar`, `beat:4`, `cue`, `kick`, `onset:0.6`. Music in an edit lies under a voice by default, so give `--volume 1`
where it leads.

## FilmCraft, and any editor with markers

`moody-sound bake song.control.json --to srt --out cues.srt` writes sections and cues as subtitles, which an editor shows on
its timeline to cut against. Anything that should move inside a shot is done to the shot with `react` first, then brought in.
FilmCraft itself was not run with one here.

## FFmpeg alone

```text
moody-sound bake song.control.json --map '{"zoom": {"from": "kick", "release": 0.25, "to": [1, 1.06]}}' --to ffmpeg --into film.mp4 --fps 24 --out film.cmd
ffmpeg -i film.mp4 -i song.wav -vf "$(cat film.filter)" -map 0:v -map 1:a -shortest -pix_fmt yuv420p moved.mp4
```

## Blender

```text
moody-sound bake song.control.json --map moves.json --to blender --bind 'punch=objects["Cube"].scale' --bind 'glow=lights["Light"].energy' --out sound_keys.py
blender scene.blend --background --python sound_keys.py -- --save
```

A place is the data path Blender shows (right-click a field, Copy Full Data Path, without `bpy.data.`). The keys sit at their
seconds by the scene's own frame rate, cues become markers, and a second run writes them anew. Set the scene's last frame to
the song's length and put the sound in yourself; a Glow or a value inside a node tree takes
`materials["Glow"].node_tree.nodes["Emission"].inputs["Strength"].default_value`. This was run in Blender's own Python, not in
its window.

For many things at once, bake into one empty, a lane to each part of its place, and let drivers read it. Each thing then has
its own share of the hit:

```python
import bpy
sound = bpy.data.objects.new("Sound", None); bpy.context.scene.collection.objects.link(sound)
def follow(thing, path, index, expression):
    """`k` in the expression is the kick's lane, `g` the light's."""
    driver = thing.driver_add(path, index).driver
    for name, lane in (("k", "location[0]"), ("g", "location[2]")):
        place = driver.variables.new(); place.name = name
        place.targets[0].id, place.targets[0].data_path = sound, lane
    driver.expression = expression
for n, one in enumerate(o for o in bpy.data.objects if o.type == "MESH"):
    follow(one, "location", 2, f"{one.location.z:.3f} + {0.2 + 0.1 * (n % 3):.2f} * k")
bpy.ops.wm.save_mainfile()
```

Run it before `sound_keys.py`, which needs the empty. Look first at stills: the frame of the turn, the one before it, and one
in the quiet. On a processor, 640 by 360 with motion blur took about 5 s a frame at 9 samples and 10 s at 16, so 8 seconds of
film is a quarter of an hour or more: say so, and run it as a job.

## Unreal Engine

```text
moody-sound bake song.control.json --map moves.json --to unreal --out SongMoves.csv
```

It writes the table and `SongMoves_import.py`. Bring both in, run the script (Tools, Execute Python Script; through the
`unreal` skill's Python, with its path), and the asset is at `/Game/Sound/SongMoves`. A Blueprint reads a row with Evaluate
Curve Table Row at the second the sound is at. For a render, have your own Python read the CSV and key a Sequencer track at
those seconds. No Unreal machine was open where this was written: look at the first key before you build on it.

## HyperFrames

```text
moody-sound bake song.control.json --map moves.json --to js --fps 30 --out lanes.js
```

Put `lanes.js` and the song in the composition's folder, `<script src="lanes.js"></script>` above GSAP's, and give the timeline
the lane as keyframes, so that any frame can be asked for:

```js
const seconds = 20, fps = 30;
const lane = (name) => Array.from({ length: seconds * fps + 1 }, (_, n) => SoundLanes.value(name, n / fps));
tl.to('#title', { keyframes: { scale: lane('punch'), easeEach: 'none' }, duration: seconds, ease: 'none' }, 0);
```

The song is `<audio id="song" data-start="0" data-duration="20" data-track-index="1" data-volume="1" src="song.wav"></audio>`.
Rendered with release 0.10.86: 20 seconds of 1920 by 1080 in 44 s, its kicks 26 ms late.

## A code film (C++), or any program of your own

One row a frame, then a header the shot includes:

```text
moody-sound bake song.control.json --map moves.json --to csv --fps 24 --out lanes.csv
awk -F, 'NR == 1 { n = NF; for (i = 2; i <= n; i++) name[i] = $i; next } { for (i = 2; i <= n; i++) v[i] = v[i] $i "," } END { for (i = 2; i <= n; i++) print "inline constexpr float " name[i] "[] = {" v[i] "};" }' lanes.csv > lanes.hpp
```

`punch[frame]` is then the value at that frame. Keep the style's own light and motion, and give the sound one thing of them.

## Remotion, Lottie, a Three.js clip, a shader

| To | The command | Then |
|---|---|---|
| Remotion | `--to js --fps 30 --out lanes.ts` | `import { SoundLanes } from './lanes'` and `SoundLanes.frame(useCurrentFrame())` |
| Lottie | `--to lottie --out disc.json` | `animation.goToAndStop(audio.currentTime * 1000)` |
| Three.js, no kit | `--to three --bind punch=.scale --bind glow=Lamp.intensity --out clip.json` | `mixer.setTime(audio.currentTime)` |
| a shader with no kit | `--to glsl --fps 60 --out lanes.png` | `sound(track, SOUND_punch, seconds)` of `lanes.glsl`; load the picture with no flip, no color conversion, nearest, and no mipmaps |

A page has the kit ([web.md](web.md)) and needs none of these.

## Live programs: TouchDesigner, MIDI, OSC

```text
moody-sound bake song.control.json --map moves.json --to touchdesigner --fps 60 --out lanes.chan
moody-sound bake song.control.json --map moves.json --to midi --bind punch=cc:74 --bind glow=cc:75 --out song.mid
moody-sound bake song.control.json --map moves.json --to osc --bind punch=/cube/scale --bind glow=/lamp --out cues.jsonl
```

- **TouchDesigner:** a File In CHOP reads `lanes.chan` at a sample rate of 60; read it at the sound's second with a Lookup
  CHOP. It runs on the person's machine: give them the file and these two steps.
- **MIDI:** controllers, drum notes on channel 10, and the song's own tempo, for a synthesizer or a light desk.
- **OSC:** `cues_send.py HOST:PORT` beside the file plays it at its seconds. Start it and the sound together.

## A sound that follows a picture

The picture's own numbers move the sound when you have them: the second of a cut, a camera's keys, a slider. Write them as
points `second:value` and give them to an instrument's parameter:

```text
moody-sound play "sub drone" "D2 20s p" --automate "cc1=0:0 12:110 16:30" --out floor.wav
```

Where you have only the film, its light can be read, four times a second, and here opens a filter from 200 to 4,000 hertz:

```text
ffprobe -v error -f lavfi -i "movie=film.mp4,fps=4,signalstats" -show_entries frame=pts_time:frame_tags=lavfi.signalstats.YAVG -of csv=p=0 | awk -F, '{printf "%s:%d ", $1, 200 + $2 * 20}' > light.txt
moody-sound play "Aero" "D3,A3,F4 18s mp" --automate "A Filter 1 Cutoff=$(cat light.txt)" --out follows.wav
```

Movement in the film is not measured into a track by any command: watch it with `cutroom sheet`, and write the seconds down.
To put a hit on a cut, [sounds.md](sounds.md).
