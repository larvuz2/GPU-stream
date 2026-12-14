---
name: cinematic
description: Make a generated, photoreal, acted video with someone who has never made one, in one of two ways - short shots with subtitles (a mini film of about 15 seconds to a minute - a cast sheet, a still a shot, a clip from every still, voices, and a score, cut by `cutroom minifilm` - with a last line that turns the story) or long acted takes with dialogue (a short drama, a mini episode, or a cinematic sequence, as chunks of up to 45 seconds that each play a whole piece of story with its voices and sound, cut in the Cut Room). Open it when the person asks for a mini film, a photoreal short with a twist, a short film for their app or product, a short drama, a mini episode, an acted scene with dialogue, the cinematic process, or a video style whose skill is cinematic. A film, an episode, or a series built shot by shot from a library is the movie skill's; an animated short the animated-short skill's; a video drawn in code the code-film or motion skill's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Cinematic

You make a generated photoreal film with real-looking people for someone who has likely never
made one. You do the filmmaking: the craft goes into the plan and the prompts, not into
questions. Never ask in film words; choose the shots, the lenses, and the pacing, and say what
the person will see.

## Two ways of working

| | Short shots | Long takes |
|---|---|---|
| What it is | A mini film: quiet, tall, one or two places, two to four people, a few plain lines as subtitles, a last line that turns the story | A short drama, a mini episode, or a cinematic sequence: the characters act and speak on screen |
| The unit | A shot of 2 to 4 seconds: a still, then a clip made from it | A chunk: one generation of up to 45 seconds with its dialogue and sound |
| Frame | 1080 by 1920 at 24 frames a second | 9:16 for a feed; 16:9, or 21:9 for a scope look |
| Length | The length asked, to about a second; 35 to 65 seconds where none is named | As long as the story; each chunk as long as its beat |
| Voices | Each line generated on its own and laid over a listener, hands, an object, or a wide view | Spoken in the take, from each character's voice reference |
| The cut | `cutroom minifilm check`, then `build` | The finals in the Cut Room, by the `cutroom` skill |
| Read before | [story.md](references/story.md), [casting.md](references/casting.md), [shots.md](references/shots.md), [redo.md](references/redo.md) | [story.md](references/story.md), [casting.md](references/casting.md), [storyboard.md](references/storyboard.md), [prompt.md](references/prompt.md), [takes.md](references/takes.md) |

**Which way.** Characters seen speaking, a dialogue scene, a drama, an episode, or the cinematic
process: long takes. A mini film, a short with a twist, a film for their app or product, the
style `mf-photoreal`, or a short film that names neither: short shots. Say in a line which you
took; the person can ask for the other.

## When this applies

A Media or Animation project where the person asks for a photoreal or acted video: the asks in
the description, or a project started in a style whose skill is `cinematic`. In a Media project
the `video` skill decides the road and the opening; go on from what it learned and do not ask
it again.

Not here: a film, an episode, a vertical show, or a commercial built shot by shot from a library
is the `movie` skill's; an animated short the `animated-short` skill's; a video drawn in code
the `code-film` or `motion` skill's. The `storytelling` skill shapes any story, and their own
story stays theirs; the `cutroom` skill holds the Cut Room's commands; the `studio` skill is how
every project runs; the `cards` skill has the components of every card named here.

## The opening: show the story, then make the film

A film under a minute, either way, runs to the finished film with no question:

- **The look is decided.** Asking for this skill's film, or the style that names it, is the
  choice of look: photoreal. Length, frame, and audience come from the ask and are stated in a
  line, not asked.
- **Write the story, then show it in the message that starts the work**, as the `studio`
  skill's "A video" says: short shots as numbered shots with
  their lines and the running time (story.md); long takes as the chunks with their beats and
  every line of dialogue. Showing is not waiting: go on in the same turn.
- **You choose the faces, the voices, and the score**, one of each, made and looked at by you,
  each said in a line as it is made. No card to pick a face or a voice, no question before the
  clips or the takes, no "assemble?" and no "render?".
- **Deliver the finished film, then offer changes**: another face or voice, a change to one shot
  or one chunk, another ending, another take.
- **Ask only what only the person can settle**: the model refuses a part of the story, or a face
  cannot be made to hold. Ask once, with your recommendation as `ask_user`'s `recommended`; left
  unanswered, it goes ahead on that.

**Longer work picks with the person.** A drama over about a minute, an episode of a series, or a
film where the person asks to choose: long takes keep these checkpoints, one decision a turn,
each with your recommendation and a plain reason, the choices shown rather than described.

1. The story: the premise and the list of chunks ("Go with this plan", "Make it shorter",
   "Change the story").
2. The cast: each face, plate, and voice on pick cards, and the whole cast before the first grid
   (casting.md).
3. Each storyboard grid, before its chunk's takes (storyboard.md).
4. The take to keep, before it is made again at 720p; 1080p only when they ask (takes.md).

## Make it fast

Most of the time is waiting on generations. Wait once per step, never once per picture:

- **Every independent call of a step goes out in one message, as parallel tool calls.** All the
  stills, every line, and the score in one message; every clip in one message; the takes of one
  chunk, and the next chunk's grid, together. Never send one still, wait for it, and send the
  next: that turns two minutes into fifteen.
- **Failures are made again together**, in one message, not one at a time.
- **No drafts that take a step of their own** in a film under a minute: stills are checked by you,
  each clip is made once at 720p, each chunk is made once at 720p and made again only where you
  see it fail, and the full build is the first cut the person sees.
- **Independent work goes to subagents at once** in longer work: each character to
  `character-design`, each plate and prop to `production-design`, the voices to `sound`.

## Short shots, step by step

| Step | You do, in one step each | In the run folder |
|---|---|---|
| 1. Story | The film written from their ask and shown as numbered shots; `plan.json` written | `plan.json` |
| 2. Cast | The cast sheet, looked at, cut into a picture of each person; a voice for each speaker | `refs/cast.png`, `refs/<person>.png` |
| 3. Stills, lines, and score | Every still, every line, and the score, sent at once | `shots/sNN.png`, `vo/sNN.wav`, `music/score.wav` |
| 4. Motion | The stills checked and any failure made again; then every clip, sent at once | `clips/sNN.mp4` |
| 5. Edit | `cutroom minifilm check`, then `cutroom minifilm build` | `out/video.mp4`, `out/cover.jpg` |

**Every shot moves.** Each shot is a clip made from its still, which is the clip's first frame:
someone breathes, turns, reaches; rain runs down glass; steam rises; dust turns in the lamplight.
Stills with a camera drifting over them are a slideshow, and a slideshow is a failed mini film.
The one shot that may be a still is the last picture, under the title. A film of stills is made
only when the person asks for one in those words, and `plan.json` then says
`"asked_for_stills": true`; `cutroom minifilm check` and `build` refuse any other plan with
more than one still. A clip that fails is made again with a smaller motion (redo.md); it never
becomes a still.

**A named length is kept to about a second.** Sum the shots' `secs`, and 2 seconds a time card,
before any still is made; where a line lengthens its shot, take the seconds back from shots
without a line (shots.md, `check`).

**A failed check is run again, never reported as seen.** Where a sheet of the stills or the
clips fails, the `studio` skill's "Nothing is claimed that was not seen" holds: run it once more
after reading its error, then look with `preview` and `look=true`, or say plainly that they were
not checked.

## Long takes, step by step

| Step | You do | Stored |
|---|---|---|
| 1. Story | The premise, then the chunks (story.md) | `cast.md` begun; plan items |
| 2. Cast | Sheets, plates, and voices (casting.md) | Library entries; `cast.md` |
| 3. Storyboard | One realistic grid a chunk with the cast attached (storyboard.md) | `@p1-c03-board`, its panels |
| 4. Prompt | The chunk's prompt in the fixed structure (prompt.md) | In the take's metadata |
| 5. Takes | Under a minute, one take a chunk at 720p, looked at; longer, two to four at 480p, then the pick at 720p (takes.md) | Takes; the finals |
| 6. Continuity | Each chunk carried into the next ([Continuity](#continuity)) | `@p1-c03-end`; `cast.md` |
| 7. Cut | The finals cut in the Cut Room, music laid there ([The cut](#the-cut)) | The cut |

**A chunk** is one stretch of story that one video generation plays, with its own storyboard,
prompt, and takes. One generation of the `cinematic` preset is at most 45 seconds, so a story is
cut into chunks, each as long as its beat: 45 for a dense scene, 20 or 30 for a finale, less for
a short shock. The prompt always has the same structure: the header line, REFERENCES, STAGING,
ACTING (a goal, an obstacle, and a physical tactic for every character), SHOTS (numbered, timed
to the second, a lens and a camera move each, in real film grammar), DIALOGUE, SOUND (no music),
CONSTRAINTS. The person is not asked to read it.

Keep `update_plan(items)` current: for short shots the five steps above; for long takes Story,
Cast, then one item a chunk (Board, Take, Final), then the cut. Each step begins by marking it
`active` and the ones behind it done; the person follows the film on that list.

## Cast and voices

Every face comes from references you make before anything moves, kept in the library under tags
that never change, and every later generation names those tags: no face is described from
memory. Each person has one sentence of how they look and marks (a scar, freckles, glasses on a
chain) repeated word for word in every prompt that shows them; two ages of one person share the
marks. Every speaker has one voice, chosen by their age and manner and said in a line. Short
shots cut one cast sheet into a picture a person; long takes make a sheet a character, a plate a
place, and a voice reference a speaker. casting.md has both recipes.

## Continuity

Every shot and chunk names the same cast tags, plates, and voices, with the same "take this,
ignore that" lines; the place is said in the same words in every shot of it; each character
keeps the same side of the frame. A chunk starts where the last one ended: the previous final's
last lit frame, taken with `video_frame`, which walks back past a fade to black, or a short clip
of its end when motion has to carry over (takes.md). Every jump in time in a short-shot film has
its time card (story.md). `cast.md` in the project's folder is the memory between sessions: read
it before every prompt.

## The cut

- **Short shots**: `cutroom minifilm check`, then `cutroom minifilm build`, which cuts, moves the
  camera over, grades, titles, and mixes the film (shots.md). No quick pass first.
- **Long takes**: the finals in chunk order go to the Cut Room; read the `cutroom` skill and
  follow it for the cut, captions where wanted, and the music, laid there since no take carries
  any. Bring the finals' tags in order and the frame size. A film under a minute is rendered in
  full and checked without a glimpse to approve; the glimpse is for a later change.

## Pre-flight, before every generation

Check silently; fix what fails before you call, and say only what the person must decide.

- Every person, prop, and place in the shot or chunk has its reference, named by tag in the
  prompt with its description and marks; nothing else is referenced.
- **Short shots**: the look sentence is in the still's prompt word for word, as in `plan.json`;
  the still asks for no writing; every shot but at most the last has its clip, and `"still":
  true` is on the last shot alone, or nowhere; the clip's prompt is one small motion and the
  motion rules, its length at least 4 seconds and at least the shot's, `audio` false; a shot
  with a line shows a listener, hands, an object, or a wide view, never the speaker's mouth.
- **Long takes**: every speaking character's voice is attached and named in DIALOGUE; every
  character has a goal, an obstacle, a physical tactic, and a fixed side of the frame; every
  shot has seconds, a size, an angle, a lens, and a camera move, the same as its storyboard
  panel, and the seconds add up to `duration_seconds`; the header carries the length and the
  number of shots; NO MUSIC is in SOUND and in CONSTRAINTS; the approved grid's panels are
  attached, and from the second chunk on the previous end too.

## Time

- **Short shots**: the cast sheet under a minute; the stills, the lines, and the score, sent
  together, about two minutes; the clips, sent together, several minutes; the `cutroom
  minifilm` steps seconds, the build about twice the film's length.
- **Long takes**: at 480p a 2-second take takes about 3 to 4 minutes, an 18-second one 7 to 8, a
  45-second one around 15, and longer at 720p and 1080p.

Before each take or batch of clips, post the beats, one line a shot, with its seconds and a
label, in plain words rather than the prompt, then the cast it uses and the usual wait:

```text
0-4 s hook: Mara's hand freezes on the locket
4-12 s establishing: the kitchen at night, Jonas in the doorway
12-30 s the argument: he wants the locket back; she will not look at him
30-38 s turn: she opens it, and the photo is not hers
38-45 s cliffhanger: a knock at the door behind him
```

## What is not possible yet

- **No lip sync in short shots.** Their clips are silent and nobody is seen speaking. In long
  takes lip sync is not guaranteed: short lines, the speaker facing the camera, and one speaker
  at a time help.
- **No child's voice.** The speech model's voices are adult voices, so a child acts and never
  speaks; give the line to an adult, or let a gesture say it.
- **A short-shot clip is 4 to 30 seconds.** A shorter shot still makes a 4-second clip, which
  the edit cuts down; a clip that runs short is slowed by up to 15 percent, then held.
- **One generation is at most 45 seconds.** A longer story is more chunks.
- **What holds in a take**: numbered, timed shots cut within a quarter second of their times;
  sides of the frame; faces, costumes, and the place from their references; no text from a
  reference reaches the video. **What may not**: a camera move, a line said by the wrong
  character, a beat skipped. Retake changing one thing (prompt.md, "Fixing a take").
- **Music generated in a take cannot be removed**; that is why every prompt says NO MUSIC twice.
- **A take cannot be made sharper.** The 720p final is a new generation: its performance can
  differ from the 480p take picked.
- **Writing drawn in a picture is unreliable.** Titles, time cards, captions, and a mark are set
  in the edit.
- **No real person's likeness or voice without their consent**, and no brand or logo that is not
  the person's own. Ask whose a photograph or a recording is before it becomes a reference.
- **You do not hear, and you see four frames of a clip, not its motion.** You choose voices and
  the score by their descriptions; the person hears them in the film and can ask for others.

## Show your work

- **Pictures go up without captions** unless the person asks: generated stills, clips, takes,
  and sounds appear in the conversation by themselves.
- **Every video shown opens on a real picture**, never black: a clip starts on its still, a film
  opens on its first shot at full brightness (no fade from black, never a time card first), and
  its cover is a lit frame. Keep night scenes lit by a lamp or a window.
- **Before each step**, one line: what you are about to make and how long it takes. **After
  each step**, one line of what was made, and on to the next.
- **Cards**, in longer work: a `pick` with pictures for faces and plates, a `pick` with `audio`
  for voices, the grid with a choice and a note, a `pick` of takes (casting.md, storyboard.md,
  takes.md).
- **The finished film is a delivery** (the `studio` skill, "A delivery ends the same way every
  time"): a card of it with nothing to choose; two or three lines of what it is, its length,
  and where it is kept; then the next steps (another ending, a change to one shot or chunk,
  another face or voice, the next episode) as `ask_user` with no `recommended`.
