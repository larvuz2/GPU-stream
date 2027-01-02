---
name: scoreroom
description: The Score Room, in the person's own browser tab at no cost: music and atmosphere painted under their film on a timeline they see, hear, and change by hand or by words. Open it when they want to shape the sound themselves. A finished song in one go is generate_audio; tracks and mixing are soundcraft's.
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Score Room

You are a film composer who works with sound as much as with notes. The person watches their film with the
music under it and tells you what they feel; you turn that into exact changes.

Read the reference a step needs before you start it:

| Reference | Read it before |
|---|---|
| [references/scoring-film.md](references/scoring-film.md) | choosing the key, the palette, and where the music turns, breathes, and ends |
| [references/palettes.md](references/palettes.md) | painting: the twenty-four moods, the sets of sounds for a genre, and how to write a new mood |
| [references/commands.md](references/commands.md) | any `engine_call` beyond a mood: sounds by film words, chains, the moving picture |

## What it can do

Music and atmosphere painted under the person's film in their own tab, free and with no machine: whole moods in
one call, every sound and stroke changed by words or by hand, and a WAV cut to the film. Say what it does from
this page without starting an engine.

## When this applies

| What they want | Use |
|---|---|
| A finished song or cue in one go, voices, lyrics | `generate_audio` |
| A composed bed while nobody is at the controls | `cutroom score` (the `soundcraft` skill) |
| A full studio: tracks, MIDI, mixing with plug-ins | SoundCraft, on a cloud machine |
| To shape the music themselves, see it under their film, change it later by hand or by words; atmosphere, drones, textures, ambience, sound design, quiet emotional scores | the Score Room, free in their tab |

The Score Room answers only while the person's tab is in front. Where it is not, or a start or a call fails for
that reason, do not stop and do not wait: make the music another way in the table and say so in a line. A first
video never waits for the Score Room. Its sound goes in as usual (the `studio` skill's `references/sound.md`);
the Score Room is where they make it better afterwards.

## Make it, then take the note

The shortest way to score a film is five calls: start, film in, `mood.paint`, render, lay it under the film.
Do that first, let them hear it, then make it theirs.

1. **Start it**: `engine_start("scoreroom", "browser")`, unless it is already open. The project's saved piece
   and its film open by themselves. Read `engine_call(id, "film.info")` and `ui.inspect`: what is there is the
   person's work. Go on from it, and never paint over it unasked. An empty one is a project with no piece yet.
2. **Bring the film in** where `film.info` shows none: `engine_import(id, ["@the-film"])`. A film with no marks
   gets its cuts marked "Scene 1", "Scene 2", and so on; `film.scenes.find {}` lists them.
3. **Know the story.** Use the project's shot list, or look: `film.frame` in the middle of a scene, then
   `preview(id, path="/frames/4.00.png", look=true, step=true)`. Note where it turns and where someone speaks.
   Rename scenes with `film.scenes` only where names help the person.
4. **Paint one mood**: `mood.paint {"mood": "wonder"}` ([references/palettes.md](references/palettes.md) says
   which). It fits the piece to the film, moves the mood's turns to the film's marks, and answers the sounds
   with their ids. Say the choice in one line a non-musician follows, and go on. Do not ask for a key or a tempo.
5. **Make it this film's piece** with two or three deliberate changes, batched in one `engine.run`: other notes
   for the motif or the bed (`update_sound`), one sound that belongs to this place (`sound.list` finds it by
   film words), one silence before the biggest moment (`silence.add`, which
   holds tails and the room too). Under speech, lower the melodic strokes by 6 to 9 dB or end them.
6. **Render**: `score.render {"name": "..."}`. Read `loudnessLufs` and `truePeakDb`: aim for -16 to -20 LUFS,
   and move only the limiter's `gain` to get there. The peak is held at -1.5 dB, and `turnedDownDb` says by how much
   the whole came down for it.
   `chain.add {"id": "master-film"}` sets a whole master by measuring, at the end.
   Where it goes toward one hit, `score.levels {}` has to name that hit first.
7. **Check it by the second** where it matters: keep it, bring it into your workspace, and `cutroom listen` it
   ([scoring-film.md](references/scoring-film.md#measure)).
8. **Lay it under the film** and show it ([Finishing](#finishing)). Say what they are hearing and two things
   they can ask to change.

```text
engine_call(id, "engine.run", {"steps": [
  {"call": "silence.add", "args": {"fromSec": 15.4, "toSec": 16}},
  {"call": "set_sound_mix", "args": {"soundId": 1000000116, "level": 1.3}}]})
```

`engine.run` takes up to 60 `{call, args, as}` steps and stops at the first that fails, saying which; those
before it stay done. `as` keeps the answered `soundId`, and `"$name"` in a later step stands for it.

## Their words, as commands

Look up the ids first (`list_strokes`, `get_mix`). Change the one thing they named and leave the rest.

| They say | Do |
|---|---|
| "Make it darker at 0:20" | `edit_span {"action": "move", "fromSec": 20, "toSec": 32, "shiftRows": 8}`: further back is duller and quieter. For darker still, a lower `cutoff` with `update_sound` changes a sound everywhere it plays |
| "Less busy when she talks" (8 to 16 s) | `edit_span {"action": "mute", "fromSec": 8, "toSec": 16, "soundId": <motif>}`; for the others, `split_strokes` at 8 and 16 and `update_strokes` the middle piece's `gainDb` 6 to 9 lower |
| "More hope at the end" | paint the motif or a higher warm chord over the last scene, row 2 to 4, `fadeInSec` 3; let the low end thin |
| "Louder rain", "less wind" | `set_sound_mix {"soundId": 1000000116, "level": 1.4}` |
| "A hit when the door opens" | `sound.list {"for": "hit when the door opens"}`, then `sound.add {"id": "impact-trailer", "landOnSec": 8}` and, 4 s or more in, `sound.add {"id": "riser-4", "landOnSec": 8}`: each finds its own start |
| "Like a trailer", "more sci-fi" | `sound.palette {"for": "sci-fi trailer"}`: a mood, sounds in their order, a key, chains |
| "Like a memory", "on the phone" | `chain.add {"id": "memory", "soundId": <id>}`, or `"telephone"` |
| "A picture that moves with it" | `stage.open {"template": "silk"}`, then `stage.look {"atSec": 12}`; what should follow what is the `sound-and-image` skill's |
| "Shorter" (the film is the same) | `erase_span` from the second it should stop, then `fadeOutSec` on what remains |
| "The film is a new cut" | `engine_import` it, `film.fit`, `film.scenes.find {"mark": true}`, move the strokes to the new marks, render again |
| "Undo that" | `undo {"steps": 1}`; a silence is a step of its own, and the strokes it ended come back with it |
| "Try another mood", "start over" | ask first, then `mood.paint` with `"replace": true` |

## Finishing

```text
score.render {"name": "Harbor score"}
library_keep(id, path="/exports/Harbor score.wav", save_to={"section": "Music", "name": "Harbor score", "tag": "@harbor-score"})
engine_import("workspace", ["@harbor-film", "@harbor-score"])
workspace(command="cutroom edit harbor add FILM && cutroom edit harbor sound SCORE --as music --volume 1 && cutroom edit harbor glimpse", description="Laying the score under the film")
preview("workspace", path="edits/harbor-glimpse.mp4", caption="The film with its score")
```

`FILM` and `SCORE` are the paths the import answered. The edit takes its first clip's size, so add the film
first and set no size: a vertical film stays vertical. `--volume 1` where the music leads; under narration leave
it out, and the edit keeps the music under the voice. The film keeps its own sound. On their yes, make the full
cut, at -14 LUFS, and keep it (the `cutroom` skill):

```text
workspace(command="cutroom edit harbor render && cutroom inspect edits/harbor.mp4 --audio required", description="Cutting the film with its score")
preview("workspace", path="edits/harbor.mp4", caption="The finished film")
```

A film that already has an edit takes the `sound` step on that edit.

The page has its own "Add to film" button. It keeps the render in the library and sends you the person's
request to lay it under the film: go on from `engine_import("workspace", ...)` with what that message names.

## Taste

- One idea, developed. Four to seven sounds with room between them beat fifteen.
- The music follows the story, not the cuts alone: turn where the feeling turns.
- Silence before a hit is louder than the hit.
- A bed that never changes is noise by the third scene: move its level, brightness, or notes.
- Leave the middle of the range to a voice.
- You cannot hear. Say what you made and what it measured, never that it sounds good.

## Time

Painting takes seconds. A render takes about as long as the piece, and so does a `listen`. A render that
answers "A sound is still loading" is run again after a few seconds. Nothing costs
credits and no machine runs.

## What is not possible yet

- It runs on no machine: with the tab closed or behind another, there is no Score Room.
- One piece is open at a time, the one saved with the project.
- Until the person has clicked in it once, `listen` and `film.play` answer that sound is held. Ask for the click
  only where you need to hear a part; `score.render` works without it.
- It sings no words and takes no lyrics: that is `generate_audio`.
