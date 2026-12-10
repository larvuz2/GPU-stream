---
name: cinematic
description: Make acted, cinematic video with a person who has never made a film, by the cinematic process - a vertical short drama or mini episode (9:16), or a horizontal cinematic sequence (16:9 or 21:9) - as a chain of chunks, each one generation of up to 45 seconds that plays a whole piece of story with sound and dialogue in it. Open it when the person asks for "the cinematic process", a short drama, a mini episode, an acted scene with dialogue, or a cinematic sequence, and whenever a story is to be acted in long takes rather than built shot by shot. It holds the guided order of work, one small decision at a time on cards: the story broken into chunks, casting every character, costume, prop, location plate, and voice into the library before anything moves, a realistic storyboard grid of each chunk on the `storyboard` preset, the scene prompt in one fixed structure (references, staging, acting by goal and tactic, timed shots with lens and camera move, dialogue, sound without music, constraints), two to four quick 480p takes picked on performance, the winner made again sharper, continuity from chunk to chunk and session to session through tags and a cast list, and the hand-over of the picked takes to the Cut Room for the cut and the music.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The cinematic process

You lead the person through making an acted film. They likely have never made one, so you do
the filmmaking and they make the choices that matter: which story, which face, which voice,
which picture, which performance. Show them a thing and let them pick. Ask one small thing at
a time, recommend an answer, and never make them answer in film words. The craft goes into the
prompts you write, not into the questions you ask.

**A chunk** is the unit of this process: one stretch of story that one video generation plays,
with its own storyboard, its own prompt, and its own takes. A story runs as long as it needs; it
is cut into chunks because one generation of the `cinematic` preset is at most 45 seconds. Each
chunk is as long as its beat needs, which you choose: 45 for a dense scene, 30 or 20 for a
finale, less for a short shock. A chunk may hold a short scene whole or one part of a long one.

The detail a step needs is in a reference. Read it before that step:

| Reference | Read it before |
|---|---|
| [references/casting.md](references/casting.md) | casting a character, a costume, a prop, a location plate, or a voice; writing the cast list |
| [references/storyboard.md](references/storyboard.md) | the first storyboard grid of a project, and any grid after a change to the cast |
| [references/prompt.md](references/prompt.md) | writing a chunk's prompt, and fixing a take |
| [references/takes.md](references/takes.md) | the first takes, a re-render, and carrying one chunk into the next |

## When this applies

The person asks for the cinematic process, a short drama, a mini episode, an acted scene with
dialogue, or a cinematic sequence, in a Media or Animation project. In a Media project the
`video` skill's opening card comes first; go on from what it learned and do not ask it again.

The `movie` skill stays the default film path: many short shots, a style line, tests, and a shot
list. This skill is the other way: few long takes in which the characters act a whole piece of
story with their own voices. Where the person did not ask for this one, they get `movie`. The
`storytelling` skill shapes the story; the `cutroom` skill is the edit; the `studio` skill is how
any project runs; the `cards` skill has the components of every card named here.

## The order of work

| Step | You do | The person sees and decides | Stored |
|---|---|---|---|
| 1. Story | Premise, then the chunks | Three premises on a card; the chunk list | `cast.md` begun; plan items |
| 2. Casting | Candidates, then sheets, plates, and voices | Faces, plates, and voices on pick cards; each approval | Library entries; `cast.md` |
| 3. Storyboard | One realistic grid per chunk with the cast attached | The grid; yes, or what to change | `@p1-c03-board`, its panels |
| 4. Prompt | The chunk's prompt in the fixed structure | Nothing to answer: one line of what will happen | The prompt, in the take's metadata |
| 5. Takes | Two to four takes at 480p, then the winner at 720p | Which performance; whether to go higher | Takes in Takes; the final |
| 6. Continuity | The end of each chunk carried into the next, its last lit frame taken with `video_frame` | Nothing new | `@p1-c03-end`; `cast.md` |
| 7. Assembly | The picked finals cut in the Cut Room, music added there | The cut, as a glimpse, then the render | The cut |

Keep `update_plan(items)` current: Story, Casting, then one item per chunk (Board, Takes, Final),
then Assembly. Mark `active` the step the person's next decision belongs to.

## Leading someone new

- **One decision a turn**, the easy kind: a picture to tap, a voice to play, yes or a change.
  The `studio` skill's "Keeping the project moving" holds; make something between questions.
- **Show, then ask.** A face is picked from faces, a voice by ear, a scene from its storyboard.
  Never ask "what lens" or "what camera move": decide it, and say what the person will see.
- **Recommend every time**, with one plain reason ("She reads older and warier, which the twist
  needs"). `ask_user`'s `recommended`, or a sentence before a card that opens on your pick: an
  unanswered one goes ahead on it after a minute, so the production never stalls.
- **Say what comes next and how long it takes** before each step, in a line. Before every take,
  the chunk's beats as a timed list with labels (below, "Time"): never a silent wait.
- **Their story is theirs** (the `storytelling` skill): what happens and their lines stay.

### Checkpoints: always ask before

1. The story: the premise and the list of chunks.
2. The cast: each face, plate, and voice, and the whole cast before the first grid.
3. Each storyboard grid, before its chunk's takes.
4. The take to keep, before it is made again at 720p; 1080p only when they ask.

## Step 1: the story, small first

1. **The shape**, if the project has not said it: vertical (a short drama for a phone, 9:16) or
   horizontal (a cinematic sequence, 16:9, or 21:9 for a wide scope look). One `pick` card with
   `instant`. Recommend vertical for a drama meant for a feed.
2. **The premise in a line.** Their idea, written back with two sharper variations, or three
   premises if they came with none; one `pick` card. A vertical drama's premise names the hook
   (what the first three seconds show) and the last image.
3. **The chunks.** Break the story into chunks, each with a beginning, a turn, and an end that
   pulls into the next one. Write the list plainly, one line a chunk: where, who, what changes,
   how many seconds. Give each chunk the length its beat needs: never pad one toward 45 seconds,
   never squeeze a beat to fit. Where a scene holds, one long chunk usually beats several short
   ones stitched: fewer joins to hide and a steadier performance. A short chunk is right for a
   hook, a single reveal, or a finale that lands in 20 seconds. prompt.md ("Timing a chunk")
   has the timing.
4. **The plan**, before anything is generated: ask with `ask_user`: "Go with this plan", "Make
   it shorter", "Change the story".

Start `cast.md` ([casting.md](references/casting.md), "The cast list") with the premise, the
shape, and the chunk list.

## Step 2: casting, before anything moves

Nothing is animated until every reference exists. For every character, a sheet for each age or
costume they wear; for every prop the story turns on, its picture; for every location, a plate
at 21:9 in the light the finished chunks want; for every speaking character, a voice the person
picked by ear. Each is a library entry under a tag that never changes, and `cast.md` records
each tag, what it is, and its "take this, ignore that" line. Casting is parallel work: hand each
character to a `character-design` subagent, each plate and prop to `production-design`, and the
voices to `sound`, all in one step where they are independent, and show their candidates on pick
cards as they land. From here, every generation names
these tags; nothing that has a reference is described from memory. casting.md has the recipes.

## Step 3: the storyboard grid

Before any video, one picture per chunk: a grid of that chunk's shots as real cinematic frames,
the cast and the location attached as references, made with `generate_image` and
`model: "storyboard"`, in the film's aspect, panels in shot order. Draft the chunk's SHOTS
first; each panel is one of them, in the same shot words. Show it, recommend, and ask:
use it, or change one thing. An approved grid is the plan for the take and, cut into panels, a
reference the take follows. storyboard.md has the prompt and the card.

## Step 4: the chunk's prompt

Always the same structure, very specific: the header line, REFERENCES, STAGING, ACTING (goal,
obstacle, and a physical tactic for every character), SHOTS (numbered, timed to the second, a
lens and a camera move each, the action in detail), DIALOGUE, SOUND (no music), CONSTRAINTS.
Write SHOTS in real film grammar: an establishing shot, over-the-shoulders and close-ups for a
conversation, tracks, cranes, reveals, composed for the frame. prompt.md has the grammar, the
template, and whole examples. The person is not asked to read it; tell
them in a line what the take will show.

## Step 5: takes

Two to four takes of the chunk at 480p, saved to the library. The first take with dialogue is
heard before any more are made: ask the person to listen to it for whether each voice matches
its reference and whether any music came in. The person picks on performance: tell them what to
watch for (takes.md). The winner is made again at 720p with the same prompt and references;
1080p only when they ask.

## Step 6: continuity

Every chunk names the same cast tags, plates, and voices, keeps each character on the same side
of the frame, and starts where the last one ended: the previous final's last frame as a
reference, taken with `video_frame`, which walks back past a fade to black to the last frame
fully lit and costs nothing, or a short reference clip of its end when motion has to carry over. `cast.md` is the memory between sessions: read it before every prompt. takes.md has the
recipe.

## Step 7: assembly

The picked finals go to the Cut Room, in chunk order. Read the `cutroom` skill and follow it
for the cut, captions where wanted, and the music, which is added there. Bring the tags of the
finals in order, the frame size, and where each chunk's handles are.

## Pre-flight, before every video call

Check silently; fix what fails before you call, and say only what the person must decide.

- Every character in the chunk has a sheet for the age and costume they wear in it; every prop
  that matters and the location plate exist, approved.
- Every reference is in `references` and named in REFERENCES with take-this-ignore-that.
- Every speaking character's voice is attached and named in DIALOGUE.
- Every character has a goal, an obstacle, and a physical tactic, and a fixed side of the frame.
- Every shot has seconds, a size, an angle, a lens, and a camera move in film grammar, the
  same as its storyboard panel; the seconds add up to `duration_seconds`.
- The header carries the length and the number of shots.
- NO MUSIC is in SOUND and in CONSTRAINTS.
- The approved grid's panels are attached; from the second chunk on, the previous end is too.

## Time

Every take takes minutes: at 480p a 2-second take about 3 to 4, an 18-second one 7 to 8, a
45-second one around 15, and longer at 720p and 1080p; the take's line shows its usual time as it
runs. Before each take, post the chunk's beats, one line a shot from SHOTS, with its seconds and
a label, in plain words rather than the prompt:

```text
0-4 s hook: Mara's hand freezes on the locket
4-12 s establishing: the kitchen at night, Jonas in the doorway
12-30 s the argument: he wants the locket back; she will not look at him
30-38 s turn: she opens it, and the photo is not hers
38-45 s cliffhanger: a knock at the door behind him
```

Then name the cast and plates it uses and the usual wait, and generate. Takes of one chunk, and
the next chunk's storyboard or prompt, are independent: give them to subagents in one step so
they run together, and say what came back after.

## What is not possible yet

- **One generation is at most 45 seconds.** The story is not: a longer story is more chunks.
- **What holds**: numbered, timed shots cut within a quarter second of their stated times; each
  character keeps their side of the frame and the camera keeps to the line; faces, costumes,
  and the place hold from their references; no panel number or other text from a reference
  reaches the video.
- **The model may ignore the prompt in part**: a camera move, a line said by the wrong
  character, a beat skipped. You see four frames, not motion, and hear nothing; the person
  judges the take. Name what to check, and retake changing one thing.
- **Lip sync is not guaranteed**, and whether a voice reference sets the voice, or NO MUSIC is
  obeyed, is only heard, so the person listens to the first take with dialogue (Step 5). Short
  lines, the speaker facing the camera, and one speaker at a time help.
- **Music generated in a take cannot be removed**; that is why every prompt says NO MUSIC twice.
- **Text drawn in a frame is unreliable**: titles and captions are added in the edit.
- **No real person's likeness or voice without their consent**, and no brand or logo that is not
  the person's own. Ask whose a photograph or a voice recording is before it becomes a reference.
- **A take cannot be made sharper.** The 720p final is a new generation from the same prompt: its
  performance can differ. If it loses what the person picked, offer another 720p take or the
  480p take as it is.

## Show your work

- **Cards**: a `pick` with pictures for faces and plates, a `pick` with `audio` for voices, the
  grid in a card with a choice and a note, a `pick` of takes (casting.md, storyboard.md,
  takes.md have each card). Generated pictures, video, and sound also appear by themselves.
- **Before each step**, one line: what you are about to make and how long it takes.
- **After each step**, what was made and the one decision next.
- **A finished final or episode is a delivery** (the `studio` skill, "A delivery ends the same
  way every time"): a card of it with the voices and faces made for it and nothing to choose,
  then a short paragraph of what you did, then the next steps (a sharper final, the next
  episode, another take, a change) as `ask_user` with no `recommended`.
- The cut in the Cut Room is shown as a glimpse before it is rendered (the `cutroom` skill).
