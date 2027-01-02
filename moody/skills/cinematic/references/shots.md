<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Short shots: the plan, the calls, and the edit

A short-shot film lives in one run folder in the project's folder, `minifilm/<slug>/`, and the
Cut Room's `cutroom minifilm` command reads it: it checks the plan, cuts a cast sheet, checks
the stills, and makes the edit. It generates nothing and calls no outside service; the `cutroom`
skill's commands.md has its parameters, and `cutroom minifilm --help` prints them. The character
sheets and the voices are in casting.md; the style, `@style`, its look line, and the faces come from
the opening (development.md).

## Where the commands run

On your workspace: `workspace(command="cutroom minifilm ...", description=...)`, with
`engine_import`, `library_keep`, and `preview` naming `"workspace"` as the engine. Where the Cut
Room is already running for this project, run them there with `engine_exec` instead; never both
for one film. Every path is relative to the project's folder.

```text
minifilm/<slug>/plan.json            the film: people, shots, lines, music
minifilm/<slug>/refs/cast.png        a cast sheet, where two ages need one; refs/<id>.png, cut from it
minifilm/<slug>/shots/s01.png ...    one still a shot
minifilm/<slug>/clips/s01.mp4 ...    one clip a shot; none for the last picture where it is a still
minifilm/<slug>/vo/s03.wav ...       one take a line, named by the shot it plays over
minifilm/<slug>/music/score.wav      the score
minifilm/<slug>/out/video.mp4        the film; out/cover.jpg its cover; out/preview.mp4 a quick pass after a change
```

## plan.json

Write it with `workspace` as soon as the film is written, run `check` on it in the same step,
and keep it current: every later step reads it.

```json
{
  "title": "THE EXTRA SLICE",
  "logline": "A night cook feeds a girl who cannot pay; twenty years later she buys his diner and feeds him back.",
  "style": "Photoreal still from a film shot on 35mm, 50mm lens, shallow focus, soft light from lamps and windows, warm muted color, fine grain, real skin with pores and lines, ordinary faces. The picture fills the whole tall frame to every edge, with no bands, borders, or picture inside a picture. No words, letters, numbers, signs, or logos anywhere.",
  "people": [
    {"id": "girl", "describe": "a girl of 15, slight, light brown skin, long dark braid, an oversized green school cardigan", "marks": "a dusting of freckles over her nose, a small mole under her right eye"},
    {"id": "cook", "describe": "a broad man of 55 with olive skin, a shaved head, heavy brows, a gray apron over a white T-shirt", "marks": "a pale burn scar across the back of his left wrist, a chipped front tooth"}
  ],
  "music": {"file": "music/score.wav", "align": "end", "gain_db": -14},
  "shots": [
    {"id": "s01", "image": "Close on the girl's hand over a few coins next to an empty plate on a diner counter at night, a rain-streaked window behind", "motion": "She slides the last coin across and her fingers stop; rain runs down the glass", "cast": ["girl"], "secs": 3.0, "amb": "rain"},
    {"id": "s03", "image": "Close on the cook setting a slice of pie on the counter, his scarred wrist toward the camera", "motion": "He slides the plate across and lifts his eyes", "cast": ["cook"], "secs": 3.0, "line": {"who": "cook", "text": "Kitchen made too much."}, "amb": "room"},
    {"id": "s07", "image": "The same wall, the drawings yellowed, half the stools stacked on the counter", "motion": "Dust turns in the lamplight", "cast": [], "secs": 3.0, "card": "twenty years later", "amb": "room"},
    {"id": "s14", "image": "Wide, through the rainy window: the cook and the girl at the counter in warm light", "motion": "", "cast": ["cook", "girl"], "secs": 5.0, "still": true, "move": "pull", "title": true, "amb": "rain"}
  ]
}
```

(The example skips shots to stay short; a real plan lists every shot in order.)

- **`id`** is `s` and two digits, unique, in playing order; every file of the shot is named by
  it.
- **`secs`** is 1.5 to 8. A shot with a line runs at least the take's length plus 0.4 seconds;
  `check` and `build` lengthen one that is shorter and say so.
- **Every shot has a clip** made from its still, and `move` (`push`, `pull`, `drift`, or
  `none`) is the edit's gentle camera over it. **`still: true`** (no clip, a wider move over the
  still) is for the last picture alone, or nowhere: `check` and `build` refuse a plan with more
  than one still, naming the shots to make clips of. **`asked_for_stills: true`** at the top
  lifts that, only where the person asked for a film of stills in those words.
- **`line`** plays over that shot: `who` is a person's id, `text` the exact words of the take.
- **`card`** is a small italic time card before the shot, on every jump in time, never on the
  first shot (`check` refuses one there); **`title: true`** on the last shot sets the title
  small and spaced; **`amb`** is the room sound, `rain` or `room`; `none` is for a shot the score
  alone should carry.
- **`music`** is left out only for a film its lines and rooms tell better; `align: "end"` ends the film on the
  piece's ending, `"start"` starts it with the film.
- **`cast_sheet`**, optional, `{"cols": 2, "rows": 1, "order": ["girl", "woman"]}`: the grid of a cast
  sheet, for a film whose two ages of one person needed one (casting.md).
- **`mark`**, optional: a short line set small at the bottom of every frame, the person's own
  studio or app name only.
- The whole film is 10 to 90 seconds: the length asked, to within about a second, or 35 to 65
  where none was named; a time card adds 2 seconds. `check` and `build` say so where the shot
  count is outside 5 to 16, and still build it.

## The calls

| What | Tool | Model | Settings |
|---|---|---|---|
| A still | `generate_image` | left out: their image model, Nano Banana 2 unless they chose another | `aspect_ratio: "9:16"`, `resolution: "2K"`, the shot's people and `@style` as `references` (14 at most), `count: 1` |
| A clip | `generate_video` | `"bytedance/seedance-2.5/image-to-video"` (its still as the first frame, and it can be silent, which Kling 4.5 cannot) | the still's tag as the one reference, `duration_seconds` 4 to 30, `resolution: "720p"`, `audio: false` with `silent_because` the tag of the voice or score it is cut to, no `aspect_ratio` |
| A line | `generate_audio` | `kind: "speech"` | the chosen `voice`, its `style` (casting.md) |
| The score | `generate_audio` | `kind: "music"` | `lyrics` a sheet of structure tags and no `instrumental` (below), `seconds` a little over the film's length, up to 300 |
| An effect | `generate_audio` | `kind: "sound"` | the source, the action, and the room, `seconds` as long as it is heard |

**Step 3 is one message**: every still's `generate_image` and the `generate_audio` of every line,
the score, and each effect, side by side, with `fal(action="read", endpoint="bytedance/seedance-2.5/image-to-video")`
read in the same message so the clips' inputs are the ones you send. **Step 4 is one message**:
every clip's `generate_video`. Never one after another.

### The look sentence

The film's look line, in the style locked in the opening (development.md), written into
`plan.json` as `style` and pasted word for word at the end of every still's prompt, after the
style sentence that names `@style` (the skill's double reference). It names the medium first,
then the light and the frame, and forbids writing and bands at the edges, which an image model
may add to a tall picture. The example above is a film picked in live action; a film in
watercolor, clay, or 3D animation says its own medium and texture instead. Change the light
words to suit the film (low sun, overcast, neon at night); keep its last two sentences in every
film.

### A still

In two to four sentences, then the look sentence: the **framing** (close on a face, hands only, a
wide view, from behind, over a shoulder, in a mirror); **who**, each person by tag with their
description and marks as the entry has them, only the people in the shot named and referenced,
each by their character sheet (casting.md); **what they do**, frozen at its clearest instant, and
**where**, the place in the same words in every shot of it, its plate attached; **the light** and
where it comes from.

```text
generate_image(prompt="Close on @slice-cook, a broad man of 55 with olive skin, a shaved head, heavy brows, a pale
  burn scar across the back of his left wrist, a chipped front tooth, a gray apron over a white T-shirt, setting a
  plate with a slice of cherry pie on a worn diner counter, his scarred wrist toward the camera. A small all-night
  diner, chrome stools, a rain-streaked window behind him. Warm light from a lamp over the counter, cold blue night
  in the window. Style from @style: its medium, palette, light, and texture only; ignore its subject, its people,
  and its framing. Photoreal still from a film shot on 35mm, ... No words, letters, numbers, signs, or logos anywhere.",
  references=["@slice-cook-sheet", "@slice-diner", "@style"], aspect_ratio="9:16", resolution="2K",
  save_to={"section": "Mini film", "name": "The Extra Slice, s03", "tag": "@slice-s03"})
```

- **A shot with nobody in it** has its place's plate and `@style` as its references and says "nobody in the frame"; frame it with
  something that can move: rain on the window, a flame, steam, a curtain, a page, dust in a beam.
- **A photograph of a person in the shot** names who is in it by tag and references them: an
  unnamed face in a photograph comes back as a stranger.
- **Two people in one shot** are told apart in words as well ("the older man on the left, the
  woman in the gray coat on the right"), each with their own reference.
- **The line's shot** shows the listener, hands, the object, or a wide view; the speaker, if in
  frame, is turned away or small.

### A clip

Every shot but the last picture is a clip, made without asking once the stills pass. A clip
starts on its still and moves a little. The still already shows the picture, so the clip's words
go to what moves, in every plane: the main motion, small and clear, with its start and end; a
second behind or before it; and two or three things moving by themselves, each with its direction
and pace (shot-writing.md, "The living world"). Then these motion rules, word for word in every
clip:

```text
Slow, small movement, as a real film camera would see it. People breathe and blink. Lips stay together; nobody
speaks. Nobody looks into the camera. Faces, hair, clothes, and the room stay exactly as the first frame shows them.
No writing appears.
```

Where the motion is a look, say where it goes ("she lifts her eyes to the window"): a face told
only to look up turns to the lens. A shot with nobody in it moves through what is in it ("rain
runs down the glass; the lamp's flame leans"), with "the camera holds still" so the clip's own
camera does not fight the edit's.

```text
generate_video(prompt="He slides the plate across the counter from left to right, stops, and only then lifts his eyes
  to the girl; her pencil, at the edge of frame, stops a moment later. Steam leans off the coffee urn behind him, drops
  crawl down the window on their own uneven paths, and the hanging lamp sways barely, its light sliding over the chrome.
  Slow, small movement, ... No writing appears.",
  references=["@slice-s03"], model="bytedance/seedance-2.5/image-to-video",
  duration_seconds=4, resolution="720p", audio=false, silent_because="@slice-score",
  save_to={"section": "Mini film", "name": "The Extra Slice, s03 clip", "tag": "@slice-s03-clip"})
```

- **The one reference is the still.** It reaches the endpoint's starting-frame field, so the clip
  opens on the exact still. A second picture is refused.
- **`duration_seconds`** is the shot's `secs` rounded up, never under 4; the edit cuts each clip
  to its shot.
- **`audio: false`**: the clip's own sound would bring invented voices and music, so the edit lays
  the lines, the score, the effects, and the room under it. The film is heard all the same:
  `silent_because` is the tag of the voice or score the clip is cut to, made before the clips.
- **No `aspect_ratio`**: the endpoint takes the shape of its still. **720p**, once: no lower
  draft first.

### The score

One instrumental piece in one call, slow and sparse, ending on a real ending. Ask for it with a
lyric sheet of structure tags rather than `instrumental: true`: the music model sets a piece's
length by its sheet, and the one tag that `instrumental: true` sends can stop far short of
`seconds`. The prompt's "no voice" keeps it instrumental.

```text
generate_audio(kind="music", seconds=70,
  lyrics="[intro]\n[instrumental]\n[instrumental]\n[instrumental]\n[outro]",
  prompt="Instrumental, no voice. A slow, tender score for a short film: a soft felt piano alone at first, then low
  strings under it that grow a little and resolve warmly at the end, 66 bpm, quiet and unhurried, with a clear final
  chord and a natural fade.",
  save_to={"section": "Mini film", "name": "The Extra Slice, score", "tag": "@slice-score"})
```

`seconds` is the most it may run: the film's length from `check` plus about ten. It comes back
as a WAV, brought in as `music/score.wav`. With `"align": "end"` its ending lines up with the
film's last frame; a piece shorter than the film comes in partway, faded in. One under two
thirds of the film is made again with another `[instrumental]` in the sheet, beside the clips.
Room sound is made by the edit from each shot's `amb`; nothing is generated for it.

### The effects

What the story turns on is heard: the bell over the door, the plate set down. Two or three are enough
for a mini film. Each is laid on the finished film, at its second there, and that render is the one
delivered:

```text
workspace(command="cutroom edit slice add minifilm/slice/out/video.mp4 && cutroom edit slice sound library/slice-bell/01-bell.mp3 --as sfx --offset 3.2 && cutroom edit slice render",
  description="Lay the door's bell on the film")
```

## Bringing files in

Generated files live in the library. Each comes into the run folder in two steps; import every
tag of a step in one call, and copy them all in one command:

```text
engine_import(engine_id="workspace", tags=["@slice-s03"])
  -> library/slice-s03/01-<name>.png
workspace(command="mkdir -p minifilm/slice/shots && cp 'library/slice-s03/01-<name>.png' minifilm/slice/shots/s03.png",
  description="Put the still of shot 3 in the film's folder")
```

The same for the cast sheet (`refs/cast.png`), each clip (`clips/sNN.mp4`), and the score. A
line is trimmed of the silence at both ends as it is converted, so the subtitle and the duck
start with the voice:

```text
workspace(command="mkdir -p minifilm/slice/vo && ffmpeg -y -loglevel error -i 'library/slice-s03-line/01-<name>' -af 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse' -ac 1 -ar 48000 minifilm/slice/vo/s03.wav",
  description="Trim the cook's line and put it under shot 3")
```

## The steps of the edit

```text
workspace(command="cutroom minifilm check minifilm/slice", description="Check the film's plan")
workspace(command="cutroom minifilm refs minifilm/slice", description="Cut the cast sheet into one picture a person")
workspace(command="cutroom minifilm stills minifilm/slice", description="Check the stills for bands and make a sheet")
workspace(command="cutroom minifilm build minifilm/slice --preview", description="Make a quick half-size pass of the film")
workspace(command="cutroom minifilm build minifilm/slice", description="Make the film")
```

1. **`check`**, after the plan is written and again after the lines land: the plan's problems
   in plain sentences, or the timeline, the running time, a warning where the shot count is
   outside the format, and the files still missing. Where it lengthens a shot to fit its line,
   write that length into `secs` before the shot's clip is made, and shorten shots without a
   line so the running time stays the length asked. Where it says the film is mostly stills,
   make the clips it names; never answer it by setting `asked_for_stills` on your own.
2. **`refs`**, only where the film has a cast sheet, once it is in `refs/cast.png` (casting.md).
3. **`stills`**, once every still is in `shots/`: it names each still with bands or borders at
   its edges and writes a contact sheet. Look at the sheet with `preview(..., look=true)`, make
   again together what redo.md says to, and show the sheet as you send the clips, with no
   question.
4. **The clips**, brought into `clips/`, are looked at together before the edit: `cutroom sheet
   minifilm/slice/clips/s03.mp4 --every 1` for one clip, or `preview` of several with
   `look=true`.
5. **`build`**, straight after the clips: `out/video.mp4` (1080 by 1920, H.264 and AAC) and
   `out/cover.jpg`, with no quick pass first and no question before it. Where it would run past
   the workspace's wait, start it as a job (`selkies-modal-job start film -- cutroom minifilm
   build minifilm/slice`, then `selkies-modal-job wait film`), said first. Then deliver it on a
   card with nothing to choose, straight from the workspace (`show_ui` with `media` of
   `{"engine_id": "workspace", "path": "minifilm/slice/out/video.mp4"}`), never as a `preview`,
   which reads as work in progress, and keep the film and its cover with `library_keep` in the
   `Mini film` section.

A note after delivery is a change to the plan or one file, then `build --preview`, a half-size
pass at `out/preview.mp4` to show the change, and `build` once they like it: a shot longer or
shorter is its `secs`; a new line is its take in `vo/`; a shot made again is its still or clip,
replaced under the same name.

## Time

The character sheets and the places, sent together, take about a minute; the stills, the lines, and
the score, sent together, about two; the clips, sent together, several minutes; the `cutroom
minifilm` steps seconds, and the build about twice the film's length.
