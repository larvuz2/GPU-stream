<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A movie of up to three minutes

How a movie in long takes is made in few waits, cut into its shots, and changed afterwards by
time. Its story is story.md's, its cast casting.md's, and each take's prompt prompt.md's; this
file is the order of the work, the assembly, and the changes.

## The plan

One piece, `p1`, and a short name, its slug (`keeper`), which names the edit. Write into
`cast.md` (casting.md, "The cast list") the premise, the frame, and the takes: a movie of up to
43 seconds is one take; a longer one the fewest takes that hold it, each cut where a scene
changes, never shorter to make them easier. Each take has its shots numbered and timed to the
second from its start, and its lines. Five takes of 36 seconds make three minutes. A take of 43 seconds has 10 to 15
shots, each written in full ([shot writing](shot-writing.md)).

```text
P1 C02, 43 s: 1 [0-3] hook, 2 [3-7] establishing, 3 [7-10], 4 [10-14], 5 [14-18], 6 [18-21], 7 [21-25], 8 [25-29], 9 [29-32] turn, 10 [32-35], 11 [35-39], 12 [39-43]
```

Those starts (`0,3,7,10,14,18,21,25,29,32,35,39`) are what `add --shots --expect` is given at assembly: the
SHOTS of the take's prompt are written from this line and say the same seconds. A change to one
is made to the other.

## The work, message by message

Every line below is one message of parallel calls; nothing in it waits on another call of it.

| Message | The calls | Saved as |
|---|---|---|
| 1. The film on one card | The brief card, the key picture, a face for each lead, and the card with the story and look the person locks, at `resolution="1K"` (development.md) | `@style`, `@mara` |
| 2. References | At 2K (casting.md): a character sheet for each lead, one picture a place, each prop a hand holds close, for several takes the score at the movie's length; `cast.md` written, each speaker's voice in words; `update_plan`; the takes written out to read (story.md) | `@mara-sheet`, `@kitchen-night`, `@p1-score` (several takes), `cast.md` |
| 3. Storyboards (several takes) | One storyboard sheet a take, nine panels, made with the sheets and the places (storyboard.md) | `@p1-c01-board` |
| 4. Takes | The take card with every take, its time on it; approved, every take that does not continue the one before it, at once, its beats written from its panels, sent its characters (their sheets) and its places, never a panel, as drafts | `@p1-c01`, `@p1-c02` |
| 5. Bring in, separate (several takes) | `engine_import` of the takes and the score; `audio_stems` a take, by its tag | `library/p1-c01/*.mp4`, `stems/p1-c01-dialogue.wav` |
| 6. Assemble (several takes) | One `workspace` command: `add` every take, `stems` every take, `size`, the score, `glimpse`, `sheet` | `edits/keeper/` |
| 7. Review (several takes) | The sheet with `look=true`, starting with unconfirmed cuts. Inspect the glimpse for sound and critical dialogue. | |
| 8. Show (several takes) | The glimpse with `preview`: the timeline appears on the Screen | |

The person answers two of them: the film card of message 1 and the take card of message 4. Messages 2 and 3 follow
the lock by themselves, each shown as it lands. A camera rehearsal, only where they ask for one, comes between
messages 3 and 4 (motion-guide.md). On the direct route nothing waits: you pick the style, and message 1 has no card.
After message 8, the full render, inspection, and delivery. A film of one take ends at message 4, with its draft
finished and delivered.

A film of several takes has one score, a piece for the whole movie, made as shots.md's "The score" says, with `seconds`
the movie's length plus about ten and more `[instrumental]` tags in its sheet the longer the
movie runs.

**The storyboard** is the take's shots as one sheet of nine panels in the film's look, made
with `@style`, the character sheets, and the plate as references (storyboard.md). It is the plan
the beats are written from, never a reference of the take: each panel is written into its shot's beat
(who enters from where, the composition, the size and lens, the camera move). A film of
one take has none unless they ask. Where the person asks to skip them, the beats are written from the plan alone.

## A film that is one take

A movie of up to 43 seconds (45 on Happy Wan) is one take, and nothing follows it but its
finishing. Its score is written into the take's `music` paragraph by seconds (shot-writing.md,
"Sound and music"), so no score is made beforehand, no stems are separated, and nothing is
assembled. Finish its draft when the person likes it ("Finishing the drafts"), bring it in with
`engine_import`, check it with `cutroom inspect` (its size, its length, `--audio required`), and
deliver that take.

The edit is made only when the person first asks to change a shot by time or to change the music:
`cutroom edit keeper add library/p1-c01/02-p1-c01-9b07d1.mp4 --shots --expect <the shot starts>`. Before
a shot is made again or the music is leveled, `audio_stems` with `music: true` and
`cutroom edit keeper stems` give the take's music a lane of its own, so it runs on unchanged under
the new shot. The separation is rough, so check it by ear; a different score is laid in that lane's
place.

## At once, or one after another

Takes sent in one message run at the same time, so the movie takes about as long as its
longest take. A take that starts from the last frame of the one before cannot be sent until
that one is made, so every such link adds a whole take's wait. Continuity comes from what the
takes share instead: the same character sheets, places, words for each voice, reference lines, and
general part, made beforehand. Chain a take from the one before only where an action
runs through the join (a walk through a door, a fall, a car in motion), and then only that pair
waits: the rest go out in message 4, and the continuing take after its predecessor lands, from
its last lit frame:

```text
video_frame(tag="@p1-c02", save_to={"section": "Frames", "name": "P1 C02 end", "tag": "@p1-c02-end"})
```

`video_frame` walks back past a fade to the last frame fully lit and says which second it took.
Check the small picture it hands you: positions, light, and costume are what the next take
continues from. Name the same room tone and weather in SOUND on both sides of every join.

## A show, episode by episode

A vertical show made here is a movie an episode: each its own piece (`p1`, `p2`, ...) and edit,
in the same `cast.md`, with the same `@style`, locked cast, voices, plates, and general part
(casting.md, "The cast list"): a new episode's take is `like` the first episode's, which gives it the
reference notes, look, staging, lighting, camera, and acting, and writes new shots, with `music` and
`continuity` following them. So only the
first episode has a look picker on its film card, and a later one shows a face only for someone new. An episode is as long as the person asks, often one take of up to
43 seconds. Each episode begins from the last frame of the one before: once that episode is
made, its last take's last lit frame is the first reference of the next episode's storyboard
and of its first take ("@p1-end - The last frame of the episode before. Begin from it: the
same positions, light, and costume."):

```text
video_frame(tag="@p1-c01", save_to={"section": "Frames", "name": "P1 end", "tag": "@p1-end"})
```

## The takes

`generate_video(model="cinematic", ...)` with the prompt in prompt.md's structure,
`duration_seconds` the take's length, `aspect_ratio` the movie's, and `resolution` left out:
the takes are drafts until they are finished. A film of one take carries its score in `music`; in a
film of several takes `music` is empty and `avoid` says "No music", since the score is laid in the edit. Save each as `@p1-c02` in a Takes section, its prompt and
references in its metadata, and write it into `cast.md`'s take row.

**Show each take the moment it lands**, before you check it. Then look at its sampled frames once
(`library_look`) for the wrong face, unwanted writing, or a missing character, and say in a line
what is off, with an offer to make it again. Repair only what the person asks for. A take that is
unusable, its story broken by a missing character or a stranger's face, is the one kind made again
unasked, with one change (prompt.md, "Fixing a take"), said in a line. Sound and critical lines are
checked on the imported clip or the assembled glimpse, as below; after assembly, a fault confined to one shot
is repaired in that shot.

## Assembly

```text
engine_import(engine_id="workspace", tags=["@p1-c01", "@p1-c02", "@p1-c03", "@p1-c04", "@p1-score"])
audio_stems(tag="@p1-c01")    audio_stems(tag="@p1-c02")    ...    (one message)
```

`engine_import` prints each file's path. It numbers an entry's files from the oldest, so the newest
is the highest number, and a file keeps its name when newer media are added. Then one command, with
the newest paths and the shot starts from the plan:

```text
workspace("cutroom edit keeper add library/p1-c01/01-p1-c01-4f2a9c.mp4 --shots --expect 0,5,12,20,28,36 --chunk c01
  && cutroom edit keeper add library/p1-c02/01-p1-c02-8d13e5.mp4 --shots --expect 0,3,7,10,14,18,21,25,29,32,35,39 --chunk c02
  && ...
  && cutroom edit keeper stems --chunk c01 --dialogue stems/p1-c01-dialogue.wav --effects stems/p1-c01-effects.wav
  && ...
  && cutroom edit keeper size 9:16 && cutroom edit keeper sound library/p1-score/01-p1-score-c60b7a.wav --as music --fade-out 3
  && cutroom edit keeper glimpse && cutroom edit keeper sheet")
```

- **The cuts.** Each `add` prints a JSON line last: every boundary with `planned`, `detected`,
  and `confirmed`, plus `unplanned` (cuts found that the plan did not have) and `flashes`. A
  planned start with no cut found near it is kept at its planned time, unconfirmed: the model
  may have blended two shots, or cut only in color. Look at every unconfirmed one in the sheet
  before you show anything; where the shot plainly runs on past it, say so in a line, since
  that shot will change with its neighbor.
- **The sound.** Stems replace each shot's own sound and travel with it. Leave off any
  `stems` flag that `audio_stems` lists in `missing`. Use the mix and playback to check for
  expected sounds when a lane is missing.
- **The size**: `9:16`, `16:9`, or `21:9`, the movie's frame.
- **Look** at `edits/keeper/frames.jpg` with `preview(..., look=true, step=true)`: faces, sides
  of frame, and the cuts. Then show the glimpse with `preview(engine_id="workspace",
  path="edits/keeper-glimpse.mp4", caption=...)`: it carries the timeline (Picture, Dialogue,
  Effects, Music, and the timecode) onto the Screen.
- **The render**, at delivery: `cutroom edit keeper render`, inspect the actual export, then
  `preview` with a `version`.

## Finishing the drafts

Finish every take the person likes as soon as they say so ("I love it", "go on", an approval of
the cut), all in one message, without waiting for the cut or the render. Before the full render or
an export, finish any take that is still a draft:

```text
finish_draft(draft="@p1-c01")    finish_draft(draft="@p1-c02")    ...
```

Within an hour of the draft this is full quality; later the draft is enlarged instead, a little
softer, and the result says so: pass that on in one short line. `finish_draft(draft="last")` names
the project's newest draft, for a clip that was not saved as a take.

Each finished video is the newest media of its take's entry, at the draft's exact length. Where the
edit was built from the draft, `engine_import` the takes again and copy each new file over that one
(both paths are printed): the next glimpse and render use it, with the cuts, the stems, and the
changes kept. A later import of that take writes every file afresh, the draft included, so copy the
newest over it again. A take on another model than Kling 4.5 draft needs none of this.

```text
workspace("cp library/p1-c01/02-p1-c01-9b07d1.mp4 library/p1-c01/01-p1-c01-4f2a9c.mp4 && ...")
```

## Inspect the sound and words

Use `cutroom inspect` on the actual movie export with its expected format and duration. Use the
same checks on an imported take or glimpse when deciding whether it needs repair. This example
checks a 43-second vertical movie at 24 fps with audio.

```sh
cutroom inspect edits/keeper.mp4 --size 1080x1920 --aspect 9:16 --fps 24 --duration 43 --audio required \
  --out review/keeper-mix.json
```

Use the audio report to locate decode failures, quiet spans, and level problems. The mix report
measures the signal. Whether it contains music, the intended effects, or the correct speaker
requires listening to the relevant passage. `library_look` and contact sheets show sampled
frames. Leave claims about the contents or delivery of the audio unverified when playback
evidence is unavailable.

For word checks, save the approved spoken text as plain text. Compare it with a timed transcript
from the same render or take, using the language spoken in the clip.

```sh
mkdir -p review
cutroom words edits/keeper.mp4 --lang en --vad --out review/keeper-words.json
cutroom inspect edits/keeper.mp4 --transcript review/keeper-words.json \
  --script drafts/keeper-approved.txt --out review/keeper-dialogue.json
```

For one line, give a script containing that line and the edit interval, such as
`--dialogue-range 42.8:45.2`. Use the transcript for the exact video being checked. Report a
mismatch with its timecode and confirm important words by listening. Leave speaker identity,
pronunciation, delivery, and lip sync open for playback review. If the transcript or approved
text is missing, report the words as unverified. See the Cut Room skill's inspection reference
for check statuses and options. [Inspect a cut or shot](../../cutroom/references/inspect.md)

## Changing it by time

A message written while the person looks at the movie arrives with a line such as:

```text
[On the Screen as they wrote: the movie "keeper", playhead 0:43.2, shot c7]
```

That is their context: "this", "here", and "that shot" mean that shot at that time; the shot is
always the one playing at that time, so pass its ID as `shot` to the tool for the requested
change. The edit's name is in quotes. With no such line, `cutroom edit keeper at 0:43` says which
shot plays there.

| They say | You do |
|---|---|
| "Make her smile here", "slower", "change his jacket" | `shot(action="redo", edit="keeper", shot="c7", how="change", prompt=..., references=[...])`: the same shot, edited |
| "Have her say this line here" | `shot(action="dialogue", edit="keeper", shot="c7", audio="@new-line")` with the approved recording and the timing below |
| "Replace this scene", "something else here" | `shot(action="redo", ..., how="new", prompt=..., references=[...])`: the shot made again from words, the cast, and the frames around it |
| "Hold on this longer", "extend it", "start it earlier" | First `at 0:43.2`, which gives the shot's number N and its handles: within them, `extend N --tail S` (or `--head`) needs no generation. Past them, `shot(action="redo", ..., how="extend", seconds=S, prompt=...)` |
| "The action should flow from the shot before into the next" | `shot(action="redo", ..., how="between", prompt=...)` |
| "Tighter", "cut that", "swap these two" | The editor's own verb: `trim`, `remove`, `move` (cutroom's editing.md); no generation |
| "Go back", "I liked the first one" | `take N K`: take 0 is the original |
| "The music is too loud", "no effects" | `lane music --volume 0.5`, `lane effects --mute` |

`shot.redo` is made on Happy Wan, from the shot's own clip and frames. It keeps the old take,
swaps the new one in at the same length (`extend` excepted),
separates its sound, makes the glimpse, and shows it with the timeline. Where the dialogue stem
was right, give `keep_dialogue: true`. Two different shots may be made again in one message.
Apply one revision at a time to the same shot. After the swap, look at the new shot (`still N`,
then `preview` with `look=true`) and inspect the affected sound when relevant. Say what changed
and what was verified, with its time. The full render waits until they say it is right or ask
for it.

## A new line in a shot already made

Verify permission to use the recording, voice and likeness for this change.
Use `shot(action="dialogue", edit="keeper", shot="c7", audio="@new-line", confirmed=true)` when one approved recording
replaces the shot's dialogue. Use `at=43.2` in place of the shot id when all you have is the
edit time. Give `offset` when the line starts later in the shot. Measure it from the shot's
start. The full recording must fit inside the slot.

Use the approved library recording or make one with `generate_audio` in an authorized voice.
Read the shot before spending. It must play forward at normal speed without holds. If the
source has audible mixed sound, run `audio_stems` on the shot's full source file. Attach its
dialogue and effects to that shot using `cutroom edit keeper stems N --dialogue FILE --effects FILE`.
Include `--music FILE` if a music stem was separated and should be kept. If the shot has other
lines to keep, the approved recording must include them in their intended positions.

`shot.dialogue` makes a lip-sync take, keeps the cut and picture treatments, carries the original
effects and music stems through the swap, and shows the glimpse. `take N K` restores the
prior take using the returned `previous_take` as K. Compare the dialogue in the updated glimpse
with the approved words using the shot's edit-time range. Look at sampled frames of the mouth
and both joins. Use playback to review delivery and sync. If the tool reports that the glimpse
could not be shown, run `cutroom edit keeper glimpse` and preview `edits/keeper-glimpse.mp4`.
If review confirms a sync problem, say where it happens and offer `shot.redo` with `how="new"`
and the approved line in its prompt.

## Across sessions

A new session starts from `cast.md` and the edit, never from memory: read `cast.md`, check with
`library_list` that every tag it names still has its media, and read the edit with `cutroom
edit keeper show`. A character whose look changed mid-story is a new entry and a new row.

## Time

The references, sent together, take about a minute, the score up to two, and the storyboards another
minute. A Kling 4.5 draft takes three to twelve minutes by its length, and finishing it in 1080p about
a minute and eleven seconds a second. On Happy Wan a 45-second take takes about 26 minutes at
720p and about 45 at 1080p. Takes sent together take about as long as the longest. The take card says
the time.

**A fast first version** stands beside a film take expected to take more than ten minutes (a long
one on Happy Wan, or on Kling 4.5 straight at 1080p; never a draft, which is itself the quick first
look), and the take card offers it: the same beats on `long` (Muse Video 2, 720p with sound, 4 to 30
seconds a take), ready in a minute or two, so a 45-second film is two takes sent at once. It shows
whether the story plays before the final is made, and the final is made from the same beats and
references. It is made only where the person takes the offer.

Assembly is seconds a take, the first glimpse well under a minute, and the full render a minute or
so for three minutes of movie. A `shot.redo` takes the generation's minutes and seconds more. Before
message 4, post the beats of every take, one line a shot with its seconds and a label; the take card
holds each shot in full.
