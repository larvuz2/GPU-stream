<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A movie of up to three minutes

How a movie in long takes is made in few waits, cut into its shots, and changed afterwards by
time. Its story is story.md's, its cast casting.md's, and each chunk's prompt prompt.md's; this
file is the order of the work, the assembly, and the changes.

## The plan

One piece, `p1`, and a short name, its slug (`keeper`), which names the edit. Write into
`cast.md` (casting.md, "The cast list") the premise, the frame, and the chunks: each up to 45
seconds, as long as its beat, with its shots numbered and timed to the second from the chunk's
start, and its lines. Four chunks of 45 seconds make three minutes.

```text
P1 C02, 45 s: 1 [0-4] hook, 2 [4-10] establishing, 3 [10-17], 4 [17-24], 5 [24-31], 6 [31-38] turn, 7 [38-45]
```

Those starts (`0,4,10,17,24,31,38`) are what `add --shots --expect` is given at assembly: the
SHOTS of the chunk's prompt are written from this line and say the same seconds. A change to one
is made to the other.

## The work, message by message

Every line below is one message of parallel calls; nothing in it waits on another call of it.

| Message | The calls | Saved as |
|---|---|---|
| 1. Pictures, voices, score | Three portraits a person (casting.md, "The look"), a plate a place, a voice clip a speaker, the score at the movie's length; `update_plan`; `cast.md` written | `@mara-look-a`, `@kitchen-night`, `@mara-voice`, `@p1-score` |
| 2. Sheets | Each person's sheet from the face locked on the cast card | `@mara` |
| 3. Storyboards | One storyboard sheet a chunk, nine panels; then one `workspace` command that cuts every sheet into its panels, and the panels kept (storyboard.md) | `@p1-c01-board`, `@p1-c01-board-1` |
| 4. Chunks | Every chunk that does not continue the one before it, at once, each from its panels | `@p1-c01`, `@p1-c02` |
| 5. Bring in, separate | `engine_import` of the chunks and the score; `audio_stems` a chunk, by its tag | `library/p1-c01/01-*.mp4`, `stems/p1-c01-dialogue.wav` |
| 6. Assemble | One `workspace` command: `add` every chunk, `stems` every chunk, `size`, the score, `glimpse`, `sheet` | `edits/keeper/` |
| 7. Look | The sheet with `look=true`, the unconfirmed cuts first | |
| 8. Show | The glimpse with `preview`: the timeline appears on the Screen | |

The movie's one pause (the skill's "The opening") is the cast card, once message 1 has landed,
with the portraits shown; message 2 follows the faces the person locked. After message 8, the
full render and the delivery. A chunk that fails your look (below) is made again in one message
with every other failure, before message 5.

The score is one piece for the whole movie, made as shots.md's "The score" says, with `seconds`
the movie's length plus about ten and more `[instrumental]` tags in its sheet the longer the
movie runs.

**The storyboard** is the chunk's shots as one sheet of nine panels in the film's look, made
with the locked cast and the plate as references (storyboard.md), and cut into its panels. Its
first panel is the chunk's key frame, and each shot's panel is that shot's reference for framing
and staging ("@p1-c02-board-3 - Storyboard panel 3. The framing and staging of shot 3 only;
ignore its number and edges."). Only where the person asks to skip the storyboards is a chunk
made from a key frame alone: its first shot as a still, `generate_image` at the movie's
`aspect_ratio` with the cast and the plate, saved as `@p1-c02-key`.

## At once, or one after another

Chunks sent in one message run at the same time, so the movie takes about as long as its
longest chunk. A chunk that starts from the last frame of the one before cannot be sent until
that one is made, so every such link adds a whole chunk's wait. Continuity comes from what the
chunks share instead: the same cast, plates, voice clips, and "take this, ignore that" lines,
and a key frame each, made beforehand. Chain a chunk from the one before only where an action
runs through the join (a walk through a door, a fall, a car in motion), and then only that pair
waits: the rest go out in message 4, and the continuing chunk after its predecessor lands, from
its last lit frame:

```text
video_frame(tag="@p1-c02", save_to={"section": "Frames", "name": "P1 C02 end", "tag": "@p1-c02-end"})
```

`video_frame` walks back past a fade to the last frame fully lit and says which second it took.
Check the small picture it hands you: positions, light, and costume are what the next chunk
continues from. Name the same room tone and weather in SOUND on both sides of every join.

## A show, episode by episode

A vertical show made here is a movie an episode: each its own piece (`p1`, `p2`, ...) and edit,
in the same `cast.md`, with the same locked cast, voices, plates, and look line, so only the
first episode has a cast card. An episode is as long as the person asks, often one take of up to
45 seconds. Each episode begins from the last frame of the one before: once that episode is
made, its last chunk's last lit frame is the first reference of the next episode's storyboard
and of its first chunk ("@p1-end - The last frame of the episode before. Begin from it: the
same positions, light, and costume."):

```text
video_frame(tag="@p1-c01", save_to={"section": "Frames", "name": "P1 end", "tag": "@p1-end"})
```

## The chunks

`generate_video(model="cinematic", ...)` with the prompt in prompt.md's structure,
`duration_seconds` the chunk's length, `aspect_ratio` the movie's, and `resolution` left out
(720p) unless the person asked for 1080p. One take a chunk. NO MUSIC in SOUND and CONSTRAINTS:
the score is laid in the edit. Save each as `@p1-c02` in a Chunks section, its prompt and
references in its metadata, and write it into `cast.md`'s chunk row.

Look at each with `library_look`: a wrong face, a crossed line, text, music, or a missing
character is the chunk made again with one change (prompt.md, "Fixing a take"), said in a line.
Anything else is the person's to judge in the movie, where any shot can be made again.

## Assembly

```text
engine_import(engine_id="workspace", tags=["@p1-c01", "@p1-c02", "@p1-c03", "@p1-c04", "@p1-score"])
audio_stems(tag="@p1-c01")    audio_stems(tag="@p1-c02")    ...    (one message)
```

`engine_import` prints each file's path; the newest file of an entry is `01-…`. Then one
command, with those paths and the shot starts from the plan:

```text
workspace("cutroom edit keeper add library/p1-c01/01-p1-c01.mp4 --shots --expect 0,5,12,20,28,36 --chunk c01
  && cutroom edit keeper add library/p1-c02/01-p1-c02.mp4 --shots --expect 0,4,10,17,24,31,38 --chunk c02
  && ...
  && cutroom edit keeper stems --chunk c01 --dialogue stems/p1-c01-dialogue.wav --effects stems/p1-c01-effects.wav
  && ...
  && cutroom edit keeper size 9:16 && cutroom edit keeper sound library/p1-score/01-p1-score.wav --as music --fade-out 3
  && cutroom edit keeper glimpse && cutroom edit keeper sheet")
```

- **The cuts.** Each `add` prints a JSON line last: every boundary with `planned`, `detected`,
  and `confirmed`, plus `unplanned` (cuts found that the plan did not have) and `flashes`. A
  planned start with no cut found near it is kept at its planned time, unconfirmed: the model
  may have blended two shots, or cut only in color. Look at every unconfirmed one in the sheet
  before you show anything; where the shot plainly runs on past it, say so in a line, since
  that shot will change with its neighbor.
- **The sound.** Stems replace each shot's own sound and travel with it. `audio_stems` names a
  lane it found nothing for in `missing`: leave that flag off the `stems` command.
- **The size**: `9:16`, `16:9`, or `21:9`, the movie's frame.
- **Look** at `edits/keeper/frames.jpg` with `preview(..., look=true, step=true)`: faces, sides
  of frame, and the cuts. Then show the glimpse with `preview(engine_id="workspace",
  path="edits/keeper-glimpse.mp4", caption=...)`: it carries the timeline (Picture, Dialogue,
  Effects, Music, and the timecode) onto the Screen.
- **The render**, at delivery, with nothing asked: `cutroom edit keeper render`, then `preview`
  with a `version`.

## Changing it by time

A message written while the person looks at the movie arrives with a line such as:

```text
[On the Screen as they wrote: the movie "keeper", playhead 0:43.2, shot c7]
```

That is their context: "this", "here", and "that shot" mean that shot at that time; the shot is
always the one playing at that time, so pass it to `shot_redo` as `shot`. The edit's name is in
quotes. With no such line, `cutroom edit keeper at 0:43` says which shot plays there.

| They say | You do |
|---|---|
| "Make her smile here", "slower", "change his jacket" | `shot_redo(edit="keeper", shot="c7", how="change", prompt=..., references=[...])`: the same shot, edited |
| "Replace this scene", "something else here" | `shot_redo(..., how="new", prompt=..., references=[...])`: the shot made again from words, the cast, and the frames around it |
| "Hold on this longer", "extend it", "start it earlier" | First `at 0:43.2`, which gives the shot's number N and its handles: within them, `extend N --tail S` (or `--head`) needs no generation. Past them, `shot_redo(..., how="extend", seconds=S, prompt=...)` |
| "The action should flow from the shot before into the next" | `shot_redo(..., how="between", prompt=...)` |
| "Tighter", "cut that", "swap these two" | The editor's own verb: `trim`, `remove`, `move` (cutroom's editing.md); no generation |
| "Go back", "I liked the first one" | `take N K`: take 0 is the original |
| "The music is too loud", "no effects" | `lane music --volume 0.5`, `lane effects --mute` |

`shot_redo` keeps the old take, swaps the new one in at the same length (`extend` excepted),
separates its sound, makes the glimpse, and shows it with the timeline. Where the line in the
shot was right, give `keep_dialogue: true`. Two different shots may be made again in one
message; one shot twice at once is refused. After the swap, look at the new shot (`still N`,
then `preview` with `look=true`) before you say what changed, in one line with its time. The
full render waits until they say it is right or ask for it.

## A new line in a shot already made

Changing a line without making the picture again is worth trying; it is not sure to hold, so
say so before and judge it after.

1. `cutroom edit keeper shot N` writes `edits/keeper/shots/<id>/` with `clip.mp4` and, where
   the shot has a dialogue stem, `dialogue.wav`. Keep the clip in the library (`library_keep`).
2. Find the endpoints with `fal_models`: a speech-to-speech or voice-clone endpoint, or a
   dubbing one, that says the new words in the character's voice (their voice clip as the
   reference), and a lip-sync endpoint (`lipsync`). Read each with `fal_model`.
3. Make the new line, then `fal_run` the lip sync on the kept clip and the new line.
4. Bring the result in and `replace N FILE --dialogue new-line.wav --note "new line"`; for the
   effects, `audio_stems` on the new file, or on `clip.mp4`, and `--effects` that file.
5. Glimpse, look at the mouth in `still N`, and show it. Where the mouth does not hold, say so
   and offer `shot_redo` with `how="new"` and the new line in its prompt.

## Across sessions

A new session starts from `cast.md` and the edit, never from memory: read `cast.md`, check with
`library_list` that every tag it names still has its media, and read the edit with `cutroom
edit keeper show`. A character whose look changed mid-story is a new entry and a new row.

## Time

At 720p a 45-second chunk takes upward of a quarter of an hour, and chunks sent together take
about as long as the longest. Assembly is seconds a chunk, the first glimpse well under a
minute, and the full render a minute or so for three minutes of movie. A `shot_redo` takes the
generation's minutes and seconds more. Before message 4, post the beats of every chunk, one line
a shot with its seconds and a label, and the usual wait.
