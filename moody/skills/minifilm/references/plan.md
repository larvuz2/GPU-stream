<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The plan and the edit

A mini film lives in one run folder in the project's folder, `minifilm/<slug>/`, and the Cut
Room's `cutroom minifilm` command reads it: it checks the plan, cuts the cast sheet, checks the
stills, and makes the edit. Nothing it does generates or calls an outside service. The `cutroom`
skill's commands.md has its parameters, and `cutroom minifilm --help` prints them.

## Where the commands run

On your workspace: `workspace(command="cutroom minifilm ...", description=...)`, with
`engine_import`, `library_keep`, and `preview` naming `"workspace"` as the engine. Its steps are
short and sit between generations, and the workspace stops itself while you wait. Where the Cut
Room is already running for this project, run them there with `engine_exec` instead; never both
for one film. Every path below is relative to the project's folder.

## The run folder

```text
minifilm/<slug>/plan.json            the film: people, shots, lines, music
minifilm/<slug>/refs/cast.png        the chosen cast sheet; refs/<id>.png, one a person, cut from it
minifilm/<slug>/shots/s01.png ...    one still a shot
minifilm/<slug>/clips/s01.mp4 ...    one clip a shot; none for the last picture where it is a still
minifilm/<slug>/vo/s03.wav ...       one take a line, named by the shot it plays over
minifilm/<slug>/music/score.wav      the score, if there is one (the music model makes WAV)
minifilm/<slug>/out/video.mp4        the film; out/cover.jpg its cover; out/preview.mp4 a quick pass after a change
```

## plan.json

Write it with `workspace` once the person says "Make it", run `check` on it in the same step,
and keep it current: every later step reads it.

```json
{
  "title": "THE EXTRA SLICE",
  "logline": "A night cook feeds a girl who cannot pay; twenty years later she buys his diner and feeds him back.",
  "style": "Photoreal still from a film shot on 35mm, 50mm lens, shallow focus, soft light from lamps and windows, warm muted color, fine grain, real skin with pores and lines, ordinary faces. The picture fills the whole tall frame to every edge, with no bands, borders, or picture inside a picture. No words, letters, numbers, signs, or logos anywhere.",
  "people": [
    {"id": "girl", "describe": "a girl of 15, slight, light brown skin, long dark braid, an oversized green school cardigan", "marks": "a dusting of freckles over her nose, a small mole under her right eye"},
    {"id": "woman", "describe": "the girl at 35, hair cut to the shoulders, a charcoal wool coat", "marks": "a dusting of freckles over her nose, a small mole under her right eye"},
    {"id": "cook", "describe": "a broad man of 55 with olive skin, a shaved head, heavy brows, a gray apron over a white T-shirt", "marks": "a pale burn scar across the back of his left wrist, a chipped front tooth"},
    {"id": "old-cook", "describe": "the cook at 75, thinner, white stubble, reading glasses on a cord, a faded flannel shirt", "marks": "a pale burn scar across the back of his left wrist, a chipped front tooth"}
  ],
  "cast_sheet": {"cols": 2, "rows": 2, "order": ["girl", "woman", "cook", "old-cook"]},
  "music": {"file": "music/score.wav", "align": "end", "gain_db": -14},
  "shots": [
    {"id": "s01", "image": "Wide, through a rain-streaked diner window at night: the girl alone at the counter over a textbook", "motion": "Rain runs down the glass; she turns a page", "cast": ["girl"], "secs": 3.0, "amb": "rain"},
    {"id": "s03", "image": "Close on the cook setting a slice of pie on the counter, his scarred wrist toward the camera", "motion": "He slides the plate across and lifts his eyes", "cast": ["cook"], "secs": 3.0, "line": {"who": "cook", "text": "Kitchen made too much."}, "amb": "room"},
    {"id": "s06", "image": "The wall above the grill, rows of pencil napkin drawings of the diner pinned up, nobody in the frame", "motion": "One drawing stirs in the fan's draft; the camera holds still", "cast": [], "secs": 3.5, "amb": "room"},
    {"id": "s07", "image": "The same wall, the drawings yellowed, half the stools stacked on the counter", "motion": "Dust turns in the lamplight", "cast": [], "secs": 3.0, "card": "twenty years later", "amb": "room"},
    {"id": "s14", "image": "Wide, through the rainy window: the old cook and the woman at the counter in warm light", "motion": "", "cast": ["old-cook", "woman"], "secs": 5.0, "still": true, "move": "pull", "title": true, "amb": "rain"}
  ]
}
```

(The example skips shots to stay short; a real plan lists every shot in order.)

- **`id`** is `s` and two digits, unique, in playing order; every file of the shot is named by
  it.
- **`secs`** is 1.5 to 8. A shot with a line runs at least the take's length plus 0.4 seconds;
  `check` and `build` lengthen one that is shorter and say so.
- **Every shot has a clip** made from its still, and `move` (`push`, `pull`, `drift`, or
  `none`) is the edit's gentle camera over it. **`still: true`**, no clip and a wider camera
  move over the still, is for the last picture alone, or nowhere: `check` and `build` refuse a
  plan with more than one still, naming the shots to make clips of. **`asked_for_stills: true`**
  at the top of the plan lifts that, only where the person asked for a film of stills in those
  words.
- **`line`** plays over that shot: `who` is a person's id, `text` the exact words of the take.
- **`card`** is a small italic time card before the shot, on every jump in time (a flashback
  and its return included, story.md), never on the first shot: the film opens on a picture, and
  `check` refuses a card there; **`title: true`** on the last shot sets
  the title small and spaced; **`amb`** is the room sound, `rain`, `room`, or `none`.
- **`music`** is left out for a film with room sound only; `align: "end"` ends the film on the
  piece's ending, `"start"` starts it with the film.
- **`mark`**, optional: a short line set small and spaced at the bottom of every frame, the
  person's own studio or app name only.
- The whole film is 10 to 90 seconds: the length the person asked for, to within about a
  second, or 35 to 65 where they named none; a time card adds 2 seconds. `check` and `build`
  say so where the shot count is outside 5 to 16, and still build it.

## Bringing files in

Generated files live in the library. Each comes into the run folder in two steps:

```text
engine_import(engine_id="workspace", tags=["@slice-s03"])
  -> library/slice-s03/01-<name>.png
workspace(command="mkdir -p minifilm/slice/shots && cp 'library/slice-s03/01-<name>.png' minifilm/slice/shots/s03.png",
  description="Put the still of shot 3 in the film's folder")
```

Use the path `engine_import` answered with; import every tag of a step in one call and copy them
all in one command. The same for the cast sheet (`refs/cast.png`), each clip (`clips/sNN.mp4`), and
the score (`music/score.wav`, the WAV the music model makes; another format with `music.file` to match). A line is trimmed of the
silence at both ends as it is converted, so the subtitle and the duck start with the voice:

```text
workspace(command="mkdir -p minifilm/slice/vo && ffmpeg -y -loglevel error -i 'library/slice-s03-line/01-<name>' -af 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse' -ac 1 -ar 48000 minifilm/slice/vo/s03.wav",
  description="Trim the cook's line and put it under shot 3")
```

## The steps

```text
workspace(command="cutroom minifilm check minifilm/slice", description="Check the film's plan")
workspace(command="cutroom minifilm refs minifilm/slice", description="Cut the cast sheet into one picture a person")
workspace(command="cutroom minifilm stills minifilm/slice", description="Check the stills for bands and make a sheet")
workspace(command="cutroom minifilm build minifilm/slice --preview", description="Make a quick half-size pass of the film")
workspace(command="cutroom minifilm build minifilm/slice", description="Make the film")
```

1. **`check`**, after the plan is written and again after the lines land: the plan's problems
   in plain sentences, or the timeline (each shot, its seconds, its line), the running time, a
   warning where the shot count is outside the format, and the files still missing. Where it
   lengthens a shot to fit its line, write that length into the plan's `secs` before the shot's
   clip is made, and shorten shots without a line so the running time stays the length asked
   for. Where it says the film is mostly stills, make the clips it names; never answer it by
   setting `asked_for_stills` on your own.
2. **`refs`**, once the sheet is chosen and in `refs/cast.png`: casting.md.
3. **`stills`**, once every still is in `shots/`: it names each still with bands or borders at
   its edges, by shot id, and writes a contact sheet. Look at the sheet with `preview(...,
   look=true)` yourself, make again together what redo.md says to, and show the person the
   sheet as you send the clips, with no question.
4. **The clips**, made and brought into `clips/`, are looked at together before the edit: a
   sheet of their frames, `cutroom sheet minifilm/slice/clips/s03.mp4 --every 1` for one clip,
   or `preview` of several clips with `look=true`.
5. **`build`**, straight after the clips: `out/video.mp4` (1080 by 1920, H.264 and AAC) and
   `out/cover.jpg`; no quick pass first and no question before it.
   Where it would run past the workspace's wait, start it as a job (`selkies-modal-job start
   film -- cutroom minifilm build minifilm/slice`, then `selkies-modal-job wait film`), said
   first. Then `preview(engine_id="workspace", path="minifilm/slice/out/video.mp4", caption="The
   Extra Slice", version="v1")`, and keep the film and its cover with `library_keep` in the
   `Mini film` section.

A note on the film after it is delivered is a change to the plan or one file, then `build
--preview`, a half-size quick pass at `out/preview.mp4`, to show the change, and `build` once
they like it: a shot longer or shorter is its `secs`; a new line is its take in `vo/`; a shot
made again is its still, or its clip, replaced under the same name.
