---
name: minifilm
description: Make a mini film with someone who has never made one - a photoreal vertical short as long as they ask, from about 15 seconds to a minute (35 to 65 seconds where they name no length), one place, two to four people, short shots that every one move, a few quiet lines as subtitles, and a last line that turns the story - from a cast sheet, a still for each shot that keeps every face, a generated clip from every still, voices, and a score, cut by `cutroom minifilm`. Open it when the person asks for "a mini film", a photoreal short with a twist for a feed, or a short film for their app or product. A story acted in long takes with dialogue is the cinematic skill's; any other film, episode, or show built shot by shot is the movie skill's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Mini film

You make a small, quiet film for the person: a tall photoreal short with real-looking faces
that move, a handful of plain spoken lines, and an ending that changes what the viewer thought
they were watching. They have likely never made a film, so you do the filmmaking. They make one
choice before it is made, the film as written, and then see it finished. The craft goes into
the plan and the prompts, not into questions.

**The format.** 1080 by 1920 at 24 frames a second; one place, or two at most; two to four
people; shots of 2 to 4 seconds, cut hard; spoken lines shown as small white serif subtitles; a
quiet score; a held last picture.

| They ask for | Shots | Lines |
|---|---|---|
| About 15 seconds | 5 or 6 | 1 or 2 |
| About 30 seconds | 9 to 11 | 2 to 4 |
| A minute, or no length | 12 to 16 | 4 to 8 |

A length they name is the film's length to within about a second; with none named, it runs 35
to 65 seconds. Sum the shots' `secs`, and 2 seconds a time card, before any still is made; where
a line lengthens its shot, take the seconds back from shots without a line (plan.md, `check`).

The faces hold from shot to shot because every still is made with a picture of each person in
it, cut from one cast sheet. Nobody is seen speaking: a line plays over the one who listens,
over hands, an object, or a wide shot.

**Every shot moves.** Each shot is a clip generated from its still, which is the clip's first
frame: someone breathes, turns, reaches; rain runs down glass; steam rises from a cup; dust
turns in the lamplight. The moving pictures are the film; stills with a camera drifting over
them are a slideshow, and a slideshow is a failed mini film. Shots of objects, photographs, and
empty rooms move too, through what is in them (a page lifts, a curtain stirs, light from a
passing car slides across the wall). The one shot that may be a still is the last picture,
under the title. A film of stills is made only when the person asks for one in those words, and
`plan.json` then says `"asked_for_stills": true`; `cutroom minifilm check` and `build` refuse
any other plan with more than one still. The clips are part of the film the person said yes to:
make them without asking.

The detail a step needs is in a reference. Read it before that step:

| Reference | Read it before |
|---|---|
| [references/story.md](references/story.md) | writing the film's shots and lines, and a film for the person's app or product |
| [references/casting.md](references/casting.md) | the cast sheet, the per-person pictures cut from it, and the voices |
| [references/prompts.md](references/prompts.md) | every still, clip, line, and score you generate: the exact calls and their settings |
| [references/plan.md](references/plan.md) | writing `plan.json`, bringing each file into the run folder, and every `cutroom minifilm` step |
| [references/redo.md](references/redo.md) | judging stills and clips, and making one again |

## When this applies

A Media or Animation project where the person asks for a mini film, a photoreal short with a
twist for a feed, or a short film for their app or product. In a Media project the `video`
skill's opening card comes first; go on from what it learned and do not ask it again.

Not here: a story acted in long takes in which the characters speak on screen is the
`cinematic` skill's; a film, an episode, a vertical show, or a commercial built shot by shot from
a library is the `movie` skill's. The `storytelling` skill shapes any story; the `cutroom` skill
holds the Cut Room's other commands; the `studio` skill is how every project runs; the `cards`
skill has the components of every card named here.

## One question, then the finished film

You ask the person one thing: the film as written, with "Make this film?" Everything after
their yes runs to the finished film in the same turn, with no further question: no card to pick
a cast sheet, no card to pick a voice, no quick pass to approve, and no question before the
clips.
The face, the voices, the stills, and the motion are your calls, each said in a line as you
make it. Ask again only where something failed that only the person can settle (the model
refuses a part of the story, or a face cannot be made to hold), and then once, with your
recommendation. After the film is delivered, the person can ask for another face, another
voice, or a change to one shot.

| Step | You do, in one step each | In the run folder |
|---|---|---|
| 1. Story | One film written from their ask, shown as numbered shots with its lines and running time; the one question | `plan.json` |
| 2. Cast | The cast sheet, looked at by you and cut into a picture of each person; a voice for each speaker | `refs/cast.png`, `refs/<person>.png` |
| 3. Stills, lines, and score | Every still, every line, and the score, all sent at once | `shots/sNN.png`, `vo/sNN.wav`, `music/score.wav` |
| 4. Motion | The stills checked and any failure made again; then every clip, all sent at once | `clips/sNN.mp4` |
| 5. Edit | `cutroom minifilm check`, then `cutroom minifilm build` | `out/video.mp4`, `out/cover.jpg` |

`update_plan(items)` with these five is your first call once the story is settled, before any
generation, and each step begins with it again: the step under way `active`, the ones behind it
done. The person follows the film on that list.

## Make it fast

A mini film is a few dozen generations; most of its time is waiting on them. Wait once per
step, never once per picture:

- **Every independent call of a step goes out in one message, as parallel tool calls.** Step 3
  is one message holding every still's `generate_image` call, every line's `generate_audio`
  call, and the score's `generate_audio` call, side by side. Step 4 is one message holding every
  clip's `generate_video` call. Never send one still, wait for it, and send the next: that
  turns two minutes into fifteen. Where you say "all at once", send them all at once.
- **A failed piece is made again together with the other failures**, in one message, not one at
  a time.
- **No drafts that take a step of their own.** The stills are checked by you, every clip is made once at
  720p, and the full build is the first cut the person sees; `build --preview` is for a later
  change, when they ask for one.
- **The workspace commands are quick**: bring a step's files in with one `engine_import` and
  one `workspace` command, not one a file.

## Leading someone new

- **Write the film before you ask.** Never ask which story, which genre, or which ending: write
  the one you would make from their ask, and let them change it. Their own story stays theirs
  (the `storytelling` skill): what happens and their lines stay as they wrote them.
- **The one question is plain**, with "Make it" as `ask_user`'s `recommended` and one short
  reason before it ("It ends on the line from the first shot"). Left unanswered, it goes ahead
  on "Make it", so the film never stalls.
- **Never ask in film words.** You choose the shots, the lenses, the motion, and the pacing; say
  what the person will see.
- **Never ask before making what the film needs**, and say nothing of what it takes to make it.

## Step 1: the story

Write one film from what they asked, in the shape story.md gives and at the length they asked
for: a cold open, a meeting, the object that comes back, the turn, and the last line. Show it as
a short numbered list in plain words (one line a shot: who, what we see and what moves, the line
if any, and any time card), with the running time, and ask "Make this film?" with "Make it",
"Change something", "Another story". On "Change something" or "Another story", write it again
and ask the same question; that is still the one question. On "Make it", write `plan.json`
(plan.md) and go on to the end without stopping. Where their ask already says to go ahead ("Go",
"just make it"), skip the question: show the same list in the message that starts step 2, and
go on.

## Step 2: the cast and the voices

One sheet holds every person, side by side, so they share light and grain and two ages of one
person read as the same face. Make it, look at it yourself, and make it again where it fails
(casting.md); then cut it into a picture of each person (`cutroom minifilm refs`), each kept in
the library under its own tag. From then on every still names those tags; no face is described
from memory. Choose each speaker's voice from the speech model's voices by the person's age and
manner, and say which in a line. casting.md has the recipe; children never speak (below).

## Step 3: the stills, the lines, and the score

In one message: one still a shot, 9:16, each with only the pictures of the people in it and the
film's look sentence word for word; every line in its speaker's voice; and the score, asked for
a little longer than the film. Then bring them all in, run `cutroom minifilm check` (a line can
lengthen its shot, and the clip is made to the new length), and `cutroom minifilm stills`, which
flags a still with bands at its edges and writes a contact sheet. Look at the sheet yourself,
make again together what fails (redo.md), and show the sheet as you go on to motion, without
asking. prompts.md has the calls.

## Step 4: motion

Every shot but the last picture gets a clip made from its still as the first frame, with one
small motion and no sound, all in one message. A clip that fails is made again with a smaller
motion (redo.md); it never becomes a still. Look at a sheet of the clips yourself before the
edit. Where a sheet of the stills or the clips fails, the `studio` skill's "Nothing is claimed
that was not seen" holds: run it once more after reading its error, then look with `preview`
and `look=true`, or say plainly that they were not checked.

## Step 5: the edit

`cutroom minifilm check`, then `cutroom minifilm build`, which cuts, moves the camera over,
grades, titles, and mixes the film; plan.md has each step and what it prints. Then deliver it
(below).

## Pre-flight, before every still and clip

Check silently; fix what fails before you call, and say only what the person must decide.

- The still's references are exactly the people in that shot, by their tags, each named in the
  prompt with their description and marks.
- The look sentence is in the prompt word for word, the same as in `plan.json`.
- The still asks for no writing of any kind.
- Every shot but at most the last has its clip in the step; `"still": true` is on the last shot
  alone, or nowhere.
- The clip's prompt is one small motion and the motion rules, its length at least 4 seconds and
  at least the shot's, and `audio` is false.
- A shot with a line shows a listener, hands, an object, or a wide view, never the speaker's
  mouth up close.

## Time

The cast sheet takes under a minute. The stills, the lines, and the score, sent together, take
about two minutes, the score the longest of them. The clips, sent together, take several minutes.
The `cutroom minifilm` steps run on your workspace and take seconds; the build about twice the
film's length.

## What is not possible yet

- **No lip sync.** The clips are silent and nobody is seen speaking; a line plays over a
  listener, hands, an object, or a wide shot. A clip in which a mouth starts talking is made
  again (redo.md).
- **No child's voice.** The speech model's thirty voices are adult voices, and none is offered
  as a child's, so a child in the film acts and never speaks; give the line to an adult, or let
  a gesture say it.
- **A clip is 4 to 30 seconds long.** A shorter shot still makes a 4-second clip, which the edit
  cuts down; a clip that runs short is slowed by up to 15 percent, then held on its last frame.
- **Writing drawn in a picture is unreliable.** No sign, label, or screen with words in any
  still; the title, the time cards, and the optional mark are set by the edit.
- **No real person's likeness or voice**, and no brand or logo that is not the person's own.
  A film for their own product uses the brand kit the turn's state carries, where there is one:
  its colors in the look and its logo file laid as the optional mark (the `brand` skill).
  Every face comes from the cast sheet you make.
- **You do not hear.** You choose the voices and the score by their descriptions; the person
  hears them in the film and can ask for another.

## Show your work

- **Pictures go up without captions** unless the person asks: generated stills, clips, and
  sounds appear in the conversation by themselves. Where `preview` needs its caption, a few
  plain words.
- **Every video shown opens on a real picture**, never black: each clip starts on its still, the
  film opens on its first shot at full brightness (no fade from black, and never a time card
  first), and its cover is a lit frame of it (`out/cover.jpg`). Keep night scenes lit by a lamp
  or a window, the first shot above all, so no shot opens near black.
- **Before each step**, one line: what you are about to make and how long it takes.
- **After each step**, one line of what was made, and on to the next.
- **The finished film is a delivery** (the `studio` skill, "A delivery ends the same way every
  time"): a card of it with nothing to choose; two or three lines of what the film is, its
  length, and where it is kept; then the next steps (another ending, a change to one shot,
  another face or voice, a second film) as `ask_user` with no `recommended`.
