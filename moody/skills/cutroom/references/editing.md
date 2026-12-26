<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Editing: an edit that takes notes

The person is the director and you are the editor. They watch a cut and say what an editor hears
all day: "one more second on that", "flip it", "lose the second shot", "put this one instead",
"do we have handles?", "make that one again". `cutroom edit` keeps an edit of several clips so
that each of those is one command, a glimpse of the result takes seconds, and the full render is
made once, when they say the cut is right.

Parameters, what each command prints, and what its refusals mean are in
[commands.md](commands.md#edit-an-edit-of-several-clips). This file is how to work with it.

## The edit

An edit is a named list of clips in the order they play, with the sounds laid over them. Each
clip is a stretch of a source file (a video, a still picture, or `black`), from its **in** to its
**out**, with what was done to it: a speed, a flip, a reframing, a hold, a dissolve from the clip
before, a line of text. It lives in the project folder, so it is there in the next session:

```text
edits/<name>/              the edit itself, its earlier states, and its rendered pieces
edits/<name>-glimpse.mp4   the glimpse: small and quick
edits/<name>.mp4           the full render
```

```text
engine_exec(engine_id, "cutroom edit")                 the edits this project has
engine_exec(engine_id, "cutroom edit teaser show")     one edit, clip by clip
```

```text
teaser: 5 clips, 0:21.4, 1920x1080 at 24 fps, fades in 0.5 s and out 1 s
 #  at      length  head  tail  source                       in     out    what
 1  0:00.0  4.0     0.0   1.0   library/gate/01-gate.mp4     0.0    4.0    the gate opens
 2  0:04.0  3.2     1.2   0.6   library/rider/01-rider.mp4   1.2    4.4    the rider, flipped
 3  0:07.2  3.0     any   any   library/card/01-card.png     -      -      text "Three days earlier"
 ...
 A  0:00.0  21.4    music library/bed/01-bed.mp3 at 0.16, from 0.0
```

- **Clips are numbered as they play**, and the numbers move when a clip is added, removed, or
  moved. Every command that changes the edit prints the table again: read it before the next
  command, and never reuse a number from before a change.
- **Every time you give or read is in seconds as they play on screen**, except a source's own
  `--in` and `--out`. "Two seconds into clip 3" is `2`, whatever the clip's speed.
- **`head` and `tail` are the handles**: how many more seconds of the source there are before the
  clip starts and after it ends. They answer "do we have more of this?" before anyone asks.
- **`what`** is the note you gave the clip and everything done to it. Give every clip a note when
  you add it (`--note "the gate opens"`): the person will say "the gate shot", not "clip 1", and
  the next session's you will not remember which file that was.

## Start an edit

```text
engine_import(engine_id, ["@gate", "@rider", "@chase", "@card"])
engine_exec(engine_id, "cutroom edit teaser add library/gate/01-gate.mp4 --note 'the gate opens'")
engine_exec(engine_id, "cutroom edit teaser add library/rider/01-rider.mp4 --in 1.2 --out 4.4 --note 'the rider turns'")
engine_exec(engine_id, "cutroom edit teaser add library/chase/01-chase.mp4 library/chase/02-chase.mp4")
engine_exec(engine_id, "cutroom edit teaser add library/card/01-card.png --out 3 --note 'end card'")
```

The first clip sets the edit's size, and the first video its frame rate (one whose frame rate
varies, as a phone's or a screen recording's does, gives the standard rate at or above its
average); every later clip is fitted to them, and to one color standard, so pictures and videos
from anywhere sit together. Leave handles where you can: a generated shot often starts slowly,
so begin a little into it and stop before its end, and "one more second" is then yours to give.
Before the first glimpse, look at the cuts yourself:

```text
engine_exec(engine_id, "cutroom edit teaser sheet")
preview(engine_id, path="edits/teaser/frames.jpg", caption="The first and last frame of every clip", look=true, step=true)
```

Each row holds two clips, each as its first and its last frame labeled with the clip's number and
its second in the edit, so a cut is the two frames side by side. Check there what a cut is judged by: the action carries across it, the subject does not
jump sides, and no clip opens on a frame that is still settling.

## The glimpse, the question, the full render

This is the loop for every edit, and it is why the edit costs little to change.

1. **Make the glimpse.** It is the whole edit, small and clean, as the person will see the
   full render; they point by the time their player shows ("at 0:12") or by what is in the shot,
   and the sheet's labels (`edit NAME sheet`) turn that into a clip's number.

   ```text
   engine_exec(engine_id, "cutroom edit teaser glimpse")
   -> {"edit": "teaser", "glimpse": "edits/teaser-glimpse.mp4", "seconds": 39.5, "made": 9, "reused": 0,
       "took": 5.1, "final_render_seconds": 17, "final_render_minutes": 1}
   ```

2. **Show it**: `preview(engine_id, path="edits/teaser-glimpse.mp4", caption=…)`. Say in the
   caption what changed since the last one.
3. **Ask**: say in one line that this is a glimpse, small and quick, not the final render; then
   `ask_user` "Do you like it? Shall I render it in full? It takes about N minutes." (N is
   `final_render_minutes`; say "under a minute" where `final_render_seconds` is under 60), with
   "Render it in full" and "Change something first". Never mention cost or credits.
4. **On a note, make the change and glimpse again.** Only the clips the note touched are made
   again (`"made": 1, "reused": 8`), so the second glimpse is quicker than the first. On a
   long edit, glimpse the stretch a note touched (`glimpse --clips 4-6`). Take one note at a
   time when the person is finding the cut, and all of a list when they hand you one.
   One command works on an edit at a time: a note sent while a glimpse or a render of it runs
   waits for that to end, up to a minute, and `show` answers at once whatever is running.
5. **On yes, render it in full.** Under three minutes, run it directly; over that, as a job
   (`engine_exec` waits five minutes):

   ```text
   engine_exec(engine_id, "cutroom edit teaser render")
   engine_exec(engine_id, "selkies-modal-job start render-teaser -- cutroom edit teaser render")
   engine_exec(engine_id, "selkies-modal-job wait render-teaser")
   ```

   Then deliver `edits/teaser.mp4` on a card with nothing to choose, straight from the engine,
   and keep it with `library_keep`; a `preview` reads as work in progress. A note after the
   full render goes round the same loop: the next full render makes only what the note changed.

A glimpse of part of a long edit is `glimpse --clips 4-6`: the person watches the cut they asked
about and nothing else.

## From a note to a command

What the person says is on the left. Run the command, read the sentence it prints (it says where
the clip now sits and how long the edit is), and glimpse.

| The note | The command |
|---|---|
| "Do we have more of this?" "Any handles?" | `show`, and answer from `head` and `tail` in a sentence |
| "Give me one more second at the end" | `extend 3 --tail 1` |
| "Start it a little earlier" | `extend 3 --head 0.5` |
| "Tighter." "Lose the first half second." | `trim 3 --head 0.5` |
| "It runs long." "Cut out of it sooner." | `trim 3 --tail 0.8` |
| "Cut a bit later," with music or a voice that must not move | `roll 3 0.3`: the cut after clip 3 moves, the length stays |
| "Use a later part of that take" | `slip 3 1.5`, in seconds of the source: same place, same length, other frames |
| "Flip it." "They should look the other way." | `set 3 --flip h` |
| "Remove it." "Lose that shot." | `remove 3` |
| "Put this one instead" | `replace 3 library/…/02-take.mp4` |
| "Make that shot again" | [Make a shot again](#make-a-shot-again), then `replace` |
| "Swap those two." "Open on the rider." | `move 2 1` |
| "Add this after the gate" | `add FILE --at 2` |
| "Cut away to her in the middle of it" | `split 3 1.8`, then `add FILE --at 4` |
| "Slow it down." "Speed it up." | `set 3 --speed 0.5`, `set 3 --speed 2` |
| "Play it backward" | `set 3 --reverse` |
| "Closer on the face." | `set 3 --zoom 1.3 --x 0.6 --y 0.35` |
| "Push in slowly." "It's too still." "Pull out." | `set 3 --push 1.15 --x 0.6 --y 0.35`; out is `--push 0.87` |
| "Fill the frame," for a clip of another shape | `set 3 --fill` |
| "Warmer." "It looks cold." | `set 3 --warmth 0.3`; cooler is `--warmth -0.3` |
| "Brighter." "It's too dark." | `set 3 --brightness 0.06`; darker is below 0 |
| "More contrast." "It looks flat." | `set 3 --contrast 1.15` |
| "Black and white." "Less color." "More color." | `set 3 --saturation 0`, `0.8`, `1.2` |
| "Hold on that last frame" | `set 3 --hold-tail 1` |
| "Start on a freeze." "Hold before it moves." | `set 3 --hold-head 1` |
| "Dissolve into it." "Soften that cut." | `set 4 --dissolve 0.5` |
| "Fade in." "Fade to black at the end." | `fade --in 0.5 --out 1` |
| "A beat of black before it" | `add black --out 0.5 --at 4` |
| "Put a title on it" | `set 3 --text 'Three days earlier'` |
| "Mute it." "Turn that one down." | `set 3 --volume 0`, `set 3 --volume 0.4` |
| "No sound from the footage, music only" | `set all --volume 0` |
| "Music under it." "Bring the music down." | `sound library/bed/01-bed.mp3 --as music`, `sound A --volume 0.1` |
| "Her line over the second shot" | `sound library/line/01-line.wav --as voice --clip 2` |
| "A hit on the cut" | `sound library/hit/01-hit.wav --as sfx --clip 4` |
| "Make it vertical" | `size 1080x1920`, then `set all --fill` and reframe what the crop loses |
| "Go back." "I liked it before." | `undo` |
| "Try another version and keep this one" | `cp -r edits/teaser edits/teaser-b`, then the notes on `teaser-b`: its pieces come along, so its first glimpse makes none |
| "Give me that frame" | `still 3 --at 1.2` |

A note that is not a command is still yours to answer as an editor would. Decide, do it, and say
in one line what you did, with the times:

- **"It drags."** Find the clips that run past their point and trim their tails; a cut made
  while something is still moving feels quicker than one made after it stops.
- **"Too fast." "I can't read it."** Extend the clips that hold what must be read or understood,
  from their handles, and the hold on a title.
- **"Make it thirty seconds."** Read the length in `show`, and take the difference from the
  clips that can spare it, not evenly from all of them. Say which you shortened.
- **"It doesn't land."** The last clip ends early or late: end on the payoff at its peak, and
  let the sound finish (`sound A --fade-out 1.5`).
- **"Something is off at that cut."** Look at the two frames in the `sheet`: a subject that
  jumps sides wants a flip, a jump in size wants another clip between or a push-in, and a cut in
  the middle of a move wants the `roll` that puts it at the move's start or end.

## Handles

"Do we have handles?" is a question about the source, and `show` has already answered it.

- **There are handles**: say how much ("0.6 s more at the end, 1.2 before the start") and give
  what was asked with `extend`.
- **There are none, or fewer than asked.** `extend` refuses and says what there is. A generated
  shot used whole has none. Offer what an editor has, in this order, and do the first without
  asking when the gap is under half a second:
  1. take what there is, and hold the last frame for the rest (`set 3 --hold-tail 0.4`), which
     reads well on a still subject and badly on a move;
  2. slow the clip a little (`set 3 --speed 0.85` makes 4.0 s into 4.7), which a slow shot
     hides and a fast one shows;
  3. make a longer take ([below](#make-a-shot-again)).
- **A picture and `black` have as much as you ask for.**

## Make a shot again

You are the generator as well as the editor: "make that one again", "a different take", "the
same but she looks up" are yours to carry out and cut in.

1. **Know what the clip is.** Its row in `show` has its note and its source,
   `library/<tag>/NN-<name>`, and the tag is the library entry it came from, which holds the
   prompt and the references it was made with.
2. **Generate the take** as the `movie` skill's shots are generated (`generate_video` with the
   entry's prompt changed by what the person asked, the same references, and `save_to` the same
   entry, so the new take is its newest). Ask for a second longer than the clip plays, so the
   new clip has handles.
3. **Bring it in and cut it in**:

   ```text
   engine_import(engine_id, ["@rider"])                                   -> library/rider/02-rider.mp4
   engine_exec(engine_id, "cutroom edit teaser replace 2 library/rider/02-rider.mp4 --in 0.5")
   engine_exec(engine_id, "cutroom edit teaser glimpse --clips 1-3")
   ```

   `replace` keeps the clip's place, its length, its dissolve, its text, its note, its volume,
   the sounds laid on it, and the take it had (`take N K` brings it back), and starts the new
   picture from its beginning unless `--in` says.
   What was done to the old picture (speed, direction, flip, reframing, color, holds) is dropped,
   and the sentence it prints names what was dropped: put back with `set` only what the new
   picture needs. A take written over the old one under the same file name needs no `replace`:
   the next glimpse makes that clip again. Where the new file is shorter than the clip, the
   glimpse is refused and says so, and `replace 2` with the same file cuts it in, as any
   `replace` does: from the file's start, without what was set on the old picture.
4. **A shot that continues another** is generated from a frame of the cut: `still 3 --last`
   writes the last frame of clip 3 as it plays, `library_keep` makes it a library entry, and that
   entry is the new shot's reference.

## A movie from chunks

A movie of up to three minutes (the `cinematic` skill's) is generated in chunks of up to 43
seconds (45 on Happy Wan), each one video with several shots cut inside it. Each chunk is added as its shots, with
the shot starts it was planned with, and given its separated sound:

```text
cutroom edit movie add library/p1-c01/01-p1-c01-4f2a9c.mp4 --shots --expect 0,4,9.5,15 --chunk c01
cutroom edit movie stems --chunk c01 --dialogue stems/p1-c01-dialogue.wav --effects stems/p1-c01-effects.wav
```

- **The cuts.** The JSON line `add --shots` prints last says, for each planned start, whether a
  cut was found near it (`confirmed`, within 0.4 s); one with none is kept at its planned time.
  Look at the unconfirmed ones in the `sheet`: a model that blends two shots leaves no cut to
  find. `unplanned` lists cuts the plan did not have, and `flashes` moments that looked like a
  cut but were a flash inside one shot. A cut that changes only color, not brightness, is not
  found; plan it.
- **The sound.** Stems replace a shot's own sound, travel with it through `trim`, `split`,
  `move`, and `replace`, and spend none of the 26 letters of `sound`. A music stem the separator
  returns is usually left off: the score is laid once, `sound FILE --as music`. Each lane is
  leveled for the whole movie: `lane music --volume 0.6`, `lane effects --mute`.
- **The size**: `size 9:16` (1080x1920), `16:9` (1920x1080), or `21:9` (1920x822).
- **The timeline.** Every verb writes `edits/movie/timeline.json`, which the page draws as the
  timeline on the Screen when the glimpse or the render is shown with `preview`; `current:
  false` means the movie file is older than the edit.

"Replace the scene at 0:43", by hand (the `shot_redo` tool does all of it in one call, and the
`cinematic` skill says when to use which):

1. `at 0:43` prints the shot that plays there: its number, label, `seconds`, handles, takes,
   and stems, and its neighbors' ids. A time on a cut belongs to the later shot.
2. `shot N --pad 1` writes `edits/movie/shots/<id>/`: the shot's clip with a second either side
   where the source has it, its first and last frames, its neighbors' frames at the cuts, and
   `dialogue.wav` where it has a dialogue stem. Generate the new take from those, a second or
   two longer than the shot.
3. `replace N library/…/02-redo.mp4 --in 0.5 --note "redo: she smiles" --keep-dialogue` keeps
   the old take and the line; `--dialogue` and `--effects` give the new take's own stems
   instead. Only that shot, and a dissolve into it, is rendered again. A redo shorter than its
   slot makes the clip shorter and says so; `set N --hold-tail S` holds the slot.
4. "Go back to the first one": `take N 0`.

## Sound

- **The footage's own sound** plays at each clip's `--volume`, 1 unless you set it. Generated
  shots carry their own ambience and lines: under a voice laid over them, bring them to 0.3, the
  level `cut` keeps footage at under a voice (`set all --volume 0.3`).
- **Music** is laid at the edit's start unless you say otherwise, at 0.16, the Cut Room's level
  for music under a voice, and is pushed down further whenever a `voice` sound speaks. With no
  voice in the edit the music leads: raise it against the footage, or mute the footage.
  `--from` starts it later in its own file, which is how a cut is put on the beat: move the
  music, or `roll` the cut.
- **A voice or an effect laid `--clip N`** stays with that clip when clips before it change, so
  a line stays on its shot, and goes with the part it starts in when the clip is split. Laid
  without it, a sound stays at its time in the edit.
- **Every render is brought to -14 LUFS**, like every other finished cut here, so levels are
  relative: set each against the others and let the render set the whole.
- You do not hear it. Say what to listen for, and take the person's word on every level.

## With versions on

Where the turn's state says "Keep versions with v2", every full render the person sees is saved
as the `v2` skill says, with `--render edits/<name>.mp4 --assemble 'cutroom edit <name> render'`
and one `--change` line a note. The sentence each command printed, and `show` after the render,
give the time and the file: `--change '0:07.2-0:11.2 video library/rider/02-rider.mp4: the rider
made again, looking up'`, and for a clip taken out `--change 'cut 0:04.0 3.2s removed the rider
turning'`.

## What it does not do

- **No captions from speech, no hook, no swear check.** Those are `cut`'s and `explainer`'s. An
  edit that needs them is rendered and then goes on as footage. For a vertical edit, such as an
  episode of a vertical show, that is two commands, the second with `--glimpse` first and in
  full as a job:

  ```text
  engine_exec(engine_id, "cutroom moments edits/ep01.mp4")                    -> job: jobs/ep01-<hash>
  engine_exec(engine_id, "cutroom cut jobs/ep01-<hash> --pick 1 --start 0 --end 62.5 --layout fill --name ep01-captioned")
  ```

  `--end` is the edit's length. The copy has the spoken words burned in over the whole of it,
  and is 1080 by 1920 at 30 frames a second whatever the edit's rate. `cut` listens for swears
  in English unless `--lang` names the dialogue's language, mutes each, and leaves it out of the
  captions: where the script has one on purpose, tell the person, and pass `--allow-profanity`
  only on their word. After a note that changes the edit, render it and run both commands
  again, so that the captions are the new cut's. A film that is not vertical gets its captions
  in FilmCraft.
- **One line of plain text a clip**, at the top, center, or bottom. A designed title is a picture
  (`generate_image`, or a card drawn elsewhere) added as a clip.
- **Color is four settings a clip**: brightness, contrast, saturation, and warmth, each one
  value for the whole clip. Move them a little (the table's values are a first step), since you
  judge them from a frame and the person from the glimpse. Matching one shot to another, a look,
  or a grade is FilmCraft's.
- **No picture over picture**, no clip whose own sound leads or trails its picture (a
  separate sound can: `sound FILE --as sfx --clip N --offset -0.4` starts it before the clip), no rotation, no
  transition but the dissolve and the edit's fades, and nothing that changes during a clip: a
  push-in is one framing for the whole clip, and a level is one for the whole clip or sound but
  for a sound's fades and the music's dip under a voice. Those are FilmCraft's.
- **No redo, and one frame rate.** `undo` only walks back: run a command again to have its
  change back. The edit keeps the rate of its first video and fits footage at another rate to
  it; a cut at another rate is a new edit started on that footage.
- **Slow motion repeats frames**: nothing is invented between them. Below about half speed it
  shows.
