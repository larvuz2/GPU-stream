---
name: sound-and-image
description: Sound and picture that move as one. Open it when a picture, page, 3D scene, title, or cut should follow music; when a sound has to land on, or move with, something seen; or when a cinematic sound, an instrument, or a sound library has to be chosen or made: hits, risers, drones, whooshes, pads. It has the 78 mappings and the tool for each.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Sound and image

Nearly every tool for sound has a twin for pictures: a fader is an exposure, a filter is a blur, an echo is a trail, a
side-chained pad is a background that dims. You measure a sound once, into a **control track**, and everything you draw
with reads it: a page, a shader, Blender, an edit, a game, TouchDesigner. Going the other way, the numbers that move a
picture move a sound.

## When this applies

- A picture is to follow a sound: a page that moves to their song, a visualizer, a title on the beat, a cut on the drums.
- A sound is to follow a picture: a hit when the door opens, a filter that opens as the camera nears.
- A sound has to be chosen or made, for a film, a page, or a game: what it is, where it comes from, when it starts.
- The person wants to understand a sound idea by seeing it, or a picture idea by hearing it.

Not here: the plan of a film's whole sound (the `studio` skill's `references/sound.md`), painting music under a film in
the person's own tab (`scoreroom`), tracks and a mix (`soundcraft`), one fragment shader with a library sound (`shaders`).
Each of those comes here for its mapping.

**One reference is enough to begin**, the one of the thing you make: a page is `web.md`, a render or footage is `programs.md`,
a trailer's sounds are `sounds.md`. In the Score Room it is the `scoreroom` skill and its `commands.md`, which holds the film
sounds and the moving picture, and none of these. Open a second one only for a question the first cannot answer.

| Read | When |
|---|---|
| [references/mappings.md](references/mappings.md) | step 4 below is not enough to choose what moves what: from an intention ("heavier", "a memory") to the pair and its numbers |
| [references/web.md](references/web.md) | the picture is a web page, in whichever library, or a film drawn by one |
| [references/programs.md](references/programs.md) | it is footage, the Cut Room, Blender, Unreal, a code film, HyperFrames, FilmCraft, TouchDesigner, MIDI, or OSC |
| [references/sounds.md](references/sounds.md) | before you pick or layer a cinematic sound, or land one on a cut |
| [references/libraries.md](references/libraries.md) | you need an instrument, a synthesizer, an effect, or a texture, or are asked what there is and under which license |
| [references/experiments.md](references/experiments.md) | the person asks to see and hear an idea, or wants to try something |

## The way of working

1. **Say what the sound means for the picture**, in one line: "the kick is her heartbeat, so the light is, too". A mapping
   that means nothing looks like a screen saver. Where the story is calm and the music is not, follow the story.
2. **Have the sound**: theirs, or one you make ([which way](#which-way)). Separate parts are worth having: one song
   had 20 kicks, and the mix showed 28 (the bass answers too) where the drum part showed 20. `audio_stems` separates a
   finished song.
3. **Measure it**, on the workspace, and look at the sheet:

   ```text
   engine_import("workspace", ["@their-song"])
   workspace(command="moody-sound map song.wav --stems stems --tempo 120 --cues '8 drums, 18 drop' --sheet song.png", description="Measuring the song")
   preview("workspace", path="song.png", look=true, step=true)
   ```

   It writes `song.control.json` and prints the tempo, the sections, each channel's `low` and `high`, and how many kicks,
   snares, and hats it found. Leave out `--stems` and `--tempo` where you have neither. **Count before you bind**: at 120
   beats a minute, twenty seconds of a kick on every beat is 40. Where a name is far off, take the stem's, `onset` with a
   `low`, or `beat`. One wrong hit is mended with `moody-sound map song.control.json --drop "snare@18.255" --add
   "hat@18.255"`. A kick with a hard front counts as a hat too.
4. **Choose two or three mappings, one to a layer**, and leave the rest of the picture still:

   | Layer | The sound | The picture |
   |---|---|---|
   | The hit | `kick`, `snare`, or one drum's stem | size, a cut, a flash of one thing |
   | The weight | `bass`, `sub`, `level` | light, glow, a slow swell |
   | The detail | `high`, `air`, `bright`, `hat` | grain, sparkle, fine lines, color |
   | The scene | a section, a cue, `until:drop` | the camera, the palette, another shot |

5. **Bind it live or bake it** ([which way](#which-way)). One mapping is the same object everywhere:

   ```json
   {"from": "bass", "low": 0.3, "high": 0.8, "attack": 0.02, "release": 0.4, "to": [1, 1.15]}
   ```

   `low` and `high` are the quiet and the loud of that channel in this sound, as `map` printed them, `attack` and
   `release` are seconds, and `to` is the picture's own two values.
6. **Measure the lag**: `moody-sound check FILM.mp4 song.wav`, or a page. It prints one lag, then how many hits of
   each kind the picture answered: read the line of what you bound. Within 45 ms it reads as together, and a late
   picture is noticed sooner than an early one. Leave a picture that is under that. Where it says to move one, look at
   the frame of a hit first: on an even beat, another beat can fit as well. Where it says that the lag was not
   measured, the film has too few hits for it: compare the title's first frame with the cue's second in `cutroom
   listen`.
7. **Look**, at a frame on a hit, one just before it, and one in the quietest stretch. Then show the person, and say what
   follows what, so they know what to watch for.

## Which way

**The picture**

| It will be | Then |
|---|---|
| a page the person opens, or a game | live, with the web kit: [web.md](references/web.md) |
| footage they gave, that should move to a song | `moody-sound react`, one command: [programs.md](references/programs.md) |
| a finished film drawn by a program | `moody-sound bake --to` that program: [programs.md](references/programs.md) |
| under music in the Score Room | `stage.open` and `stage.map` there, and `stage.export` for the page |
| one abstract shader with a library sound | the `shaders` skill |

**The sound**

| They need | Take |
|---|---|
| a whole song or cue, a voice | `generate_audio` (the `studio` skill's `references/sound.md`) |
| film sounds (a hit, a riser, a drone, a logo), and their tab is open | the Score Room: `sound.add` puts one on the second it must land |
| film sounds, with no tab, or a whole trailer's at once | `moody-sound cinema`: `list --for` a scene, `lay` a list of them on their seconds |
| one instrument, a synthesizer, a texture, an effect, with a parameter that moves with the picture | `moody-sound play`, `grain`, `stretch`, `plugin` on the workspace |
| a real place or thing (a door, rain) | `cutroom sounds`; where it finds nothing, or a library says its limit is reached, do not search on: `generate_audio` with `kind: "sound"`, or a `cinema` sound that does the same job |
| parts they will change by hand | `soundcraft`, where the same instruments are plug-ins |

## One worked from start to finish

Their song and a 20-second film; the film is to move to it, and no more than a viewer would feel:

```text
workspace(command="moody-sound react film.mp4 song.wav --preset kick-punch --seconds 20 --quick --out draft.mp4 && moody-sound check draft.mp4 song.wav --seconds 15", description="A quick draft of the film moving to the song")
```

Then by your own mappings, one to a layer, at full size (`--control` takes the track of step 3, with its stems):

```text
workspace(command="moody-sound react film.mp4 song.wav --control song.control.json --seconds 20 --map '{\"scale\": {\"from\": \"drums.kick\", \"release\": 0.25, \"to\": [1, 1.06]}, \"exposure\": {\"from\": \"bass\", \"low\": 0.3, \"high\": 0.8, \"release\": 0.4, \"to\": [-0.2, 0.25]}}' --out film-moving.mp4", description="The film moving to the kick and the bass")
```

## What good looks like

- A hit is seen on its own frame, quick up and slow down, and the picture rests between hits.
- Two things that move apart are on two sounds. Size on the kick and light on the snare read as two; both on `level` read
  as one thing shaking.
- The quiet part is quiet to look at. Save the largest move for the largest moment, and hold still just before it.
- Turned to silence, the picture still tells the story; turned to black, so does the sound.

## The common mistakes

| You see | The cause | Do |
|---|---|---|
| everything pulses together | all of it is on `level` | one source to a thing, and fewer things |
| it barely moves | no `low` and `high` | the channel's own, as `map` prints them |
| it jitters | no `release`, or one sample read in a frame | `release` 0.2 to 0.4; the control track has the loudest since the last frame already |
| one big hit lands late in the picture | it is on `level`, which peaks well after a boom's front (0.3 s in one) | `kick` or `onset`, or the cue |
| it swims behind the drums | an `attack` over 0.05 on a hit, or a library's own easing on top | `attack` 0, and the easing off |
| a frame late, and later as it goes | the page counts its own time, or beats rounded to frames | read the sound's second; a beat at 128 is 11.25 frames at 24 |
| the glow goes gray or burns out | light added to screen values | add in linear light, then roll off, then convert |
| white flashes | a flash on every hit | three a second at most over the whole picture, one thing rather than all of it |
| it fights the scene | the music was followed, not the story | map the scene's one tension to one thing, and drop the rest |

Flashing harms some people. The kit and `react` hold whole-picture flashes to three a second, and `check` counts them: only
the person lifts that, for a film that will carry a warning, and never you.

## Time

`map` takes seconds for a song, and a bake under a second. `react` drew 34 seconds of film at 1280 by 720 in 43 seconds on
four cores, and a page drawn into a film took about 21 seconds for 336 frames: say so first, and make a short or `--quick`
draft to judge by.

## What is not possible yet

- **You do not hear.** You measure: when, how loud, how bright. Never say that a sound is good; say what it measures and
  ask the person to listen.
- **Nothing measures a picture's movement into a control track.** A sound follows a picture by numbers you have: the cut's
  seconds, a camera's keys, or the picture's light ([programs.md](references/programs.md#a-sound-that-follows-a-picture)).
- A live sound has no future: a build toward a drop needs a track or a cue.
- A mix hides its parts: kicks under a loud bass are missed. A separated stem helps and is not the original part.
- TouchDesigner is not on any machine here: you hand over the file and the steps.

## Show your work

Show the moving result with its sound (`preview` with a `version`, or the published page), never a still of it alone. **Asked
only for a sound** ("which sound for this?", "let me hear it"), give a short film in which it meets a plain picture of its
moment, and the sound's own file beside it: one version, or two that answer the question differently, and never more. Say
in one line which sound moves what, what `check` measured, and the one knob they might want to turn. Name a recording whose
license asks for it ([libraries.md](references/libraries.md#who-has-to-be-named)).
