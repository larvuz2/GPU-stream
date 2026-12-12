---
name: minifilm
description: Make a mini film with someone who has never made one - a photoreal vertical short of 35 to 65 seconds, one place, two to four people, a dozen or so short shots, a few quiet lines as subtitles, and a last line that turns the story - from a cast sheet, stills that keep every face, a small motion from each still, voices, and a score, cut by `cutroom minifilm`. Open it when the person asks for "a mini film", a photoreal short with a twist for a feed, or a short film for their app or product. A story acted in long takes with dialogue is the cinematic skill's; any other film, episode, or show built shot by shot is the movie skill's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Mini film

You make a small, quiet film with the person: a tall photoreal short with real-looking faces,
a handful of plain spoken lines, and an ending that changes what the viewer thought they were
watching. They have likely never made a film, so you do the filmmaking and they make the few
choices that are theirs: which story, which faces, which voices, whether it is right. Show them
a thing and let them pick. The craft goes into the plan and the prompts, not into questions.

**The format.** 1080 by 1920 at 24 frames a second, 35 to 65 seconds; one place, or two at
most; two to four people; 12 to 16 shots of 2 to 4 seconds, cut hard; 4 to 8 spoken lines
shown as small white serif subtitles; a quiet score; a held last picture. The faces hold from
shot to shot because every still is made with a picture of each person in it, cut from one cast
sheet. Nobody is seen speaking: a line plays over the one who listens, over hands, an object, or
a wide shot.

The detail a step needs is in a reference. Read it before that step:

| Reference | Read it before |
|---|---|
| [references/story.md](references/story.md) | pitching stories, writing the film's shots and lines, and a film for the person's app or product |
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

## The order of work

| Step | You do | The person sees and decides | In the run folder |
|---|---|---|---|
| 1. Story | Three stories, then the shots and the lines | Which story; yes to the film as written | `plan.json` |
| 2. Cast | Two cast sheets, then a picture of each person cut from the chosen one | Which sheet | `refs/cast.png`, `refs/<person>.png` |
| 3. Voices | Three voices for each speaker, then every line | Which voice, by ear | `vo/sNN.wav` |
| 4. Stills | One still a shot, with only the people in it as references | The stills as a sheet; yes to go on | `shots/sNN.png` |
| 5. Motion | A short clip from each still that moves | Nothing new unless a clip fails | `clips/sNN.mp4` |
| 6. Score | One instrumental piece as long as the film, or none | Yes, by ear | `music/score.wav` |
| 7. Edit | `cutroom minifilm build`, a quick half-size pass first | The quick pass, then the film | `out/video.mp4`, `out/cover.jpg` |

Keep `update_plan(items)` current: Story, Cast, Voices, Stills, Motion, Score, Edit. Mark
`active` the step the person's next decision belongs to.

## Leading someone new

- **One question at a time, asked plainly**, with your answer as `ask_user`'s `recommended`
  and one short reason before it ("The second ending lands harder: it uses the line from the
  start"). A question left unanswered goes ahead on your pick, so the film never stalls.
- **A card only where a choice holds the whole film together**: the cast sheet (faces are
  fixed from then on) and each speaker's voice. Everything else is a plain question or your own
  call, said in a line.
- **Never ask in film words.** You choose the shots, the lenses, the camera moves, and the
  pacing; say what the person will see.
- **Never talk about spending.** No prices, budgets, or credits: the page shows those.
- **Say what comes next and how long it takes** before each step, in a line.
- **Their story is theirs** (the `storytelling` skill): when they bring one, what happens and
  their lines stay as they wrote them.

### Checkpoints: always ask before

1. The film as written: the story, the shots, and the lines (step 1).
2. The cast sheet (step 2) and each speaker's voice (step 3).
3. Motion, once the stills are seen together (step 4).
4. The full edit, once the quick pass is seen (step 7).

## Step 1: the story

Pitch three small stories in a line each, or write theirs back with two sharper versions; ask
which is the film. Then write the film as shots and lines in the shape story.md gives: a cold
open, a meeting, the object that comes back, the turn, and the last line. Show it as a short
numbered list in plain words (one line a shot: who, what we see, the line if any), with the
running time, and ask "Make this film?" with "Make it", "Change something", "Another story".

## Step 2: the cast

One sheet holds every person, side by side, so they share light and grain and two ages of one
person read as the same face. Make two sheets, show them on one card, and on the pick cut the
chosen one into a picture of each person (`cutroom minifilm refs`), each kept in the library
under its own tag. From then on every still names those tags; no face is described from memory.
casting.md has the recipe.

## Step 3: the voices

Each speaker gets a voice the person picks by ear from three. Then every line is made in that
voice, one take a line, before any clip, because a shot with a line runs at least as long as
the line. casting.md has the recipe; children never speak (below).

## Step 4: the stills

One still a shot, 9:16, each with only the pictures of the people in it and the film's look
sentence word for word. Make them all at once, then run `cutroom minifilm stills`, which flags a
still with bands at its edges and writes a contact sheet. Show the sheet, make again what fails
(redo.md), and ask "Bring them to life?" prompts.md has the calls.

## Step 5: motion

Each shot that moves becomes a clip made from its still as the first frame, with one small
motion and no sound. Objects, photographs, empty rooms, and the last picture stay stills: the
edit moves the camera over them. Make the clips together, then look at a sheet of them.

## Step 6: the score

One instrumental piece, slow and quiet, asked for a little longer than the film, so the edit can
end the film on the piece's own ending; it often comes back shorter, and then the film opens on
room sound and the piece comes in under it. The person hears it and says yes, or the film goes
with room sound alone.

## Step 7: the edit

`cutroom minifilm check`, then a quick half-size pass with `cutroom minifilm build --preview`,
shown; on their yes, the full build. It cuts every shot to length, moves the camera slowly
(more on stills), gives the whole film one film look, sets the subtitles, the time cards, and
the end title, and mixes the voices, the score ducked under each line, and room sound made in
code. plan.md has each step and what it prints.

## Pre-flight, before every still and clip

Check silently; fix what fails before you call, and say only what the person must decide.

- The still's references are exactly the people in that shot, by their tags, each named in the
  prompt with their description and marks.
- The look sentence is in the prompt word for word, the same as in `plan.json`.
- The still asks for no writing of any kind.
- The clip's prompt is one small motion and the motion rules, its length at least 4 seconds and
  at least the shot's, and `audio` is false.
- A shot with a line shows a listener, hands, an object, or a wide view, never the speaker's
  mouth up close.

## Time

A still takes seconds to a minute and all of them at once a few minutes; a clip takes from
about two minutes, and a dozen made together take several; each voice and the score take a
minute or two. The `cutroom minifilm` steps run on your workspace and take seconds, the full
build longer. Say each wait before it starts, and run independent calls (the stills, the clips,
the lines) together in one step, or through subagents in batches, as the `studio` skill says.

## What is not possible yet

- **No lip sync.** The clips are silent and nobody is seen speaking; a line plays over a
  listener, hands, an object, or a wide shot. A clip in which a mouth starts talking is made
  again (redo.md). Lip-sync models exist on fal, but this format does not use them.
- **No child's voice.** The speech model's thirty voices are adult voices, and none is offered
  as a child's, so a child in the film acts and never speaks; give the line to an adult, or let
  a gesture say it.
- **A clip is 4 to 30 seconds long.** A shorter shot still makes a 4-second clip, which the edit
  cuts down; a clip that runs short is slowed by up to 15 percent, then held on its last frame.
- **A still takes at most 14 reference pictures**; a shot needs one a person, so this is never
  the limit for a cast of four.
- **Writing drawn in a picture is unreliable.** No sign, label, or screen with words in any
  still; the title, the time cards, and the optional mark are set by the edit.
- **No real person's likeness or voice**, and no brand or logo that is not the person's own.
  Every face comes from the cast sheet you make.
- **You do not hear.** Every choice between voices or scores is the person's, made by ear.

## Show your work

- **Pictures go up without captions** unless the person asks: generated stills, clips, and
  sounds appear in the conversation by themselves. Where `preview` needs its caption, a few
  plain words.
- **Every video shown opens on a real picture**, never black: each clip starts on its still, the
  film opens on its first shot at full brightness (no fade from black, and never a time card
  first), and its cover is a lit frame of it (`out/cover.jpg`). Keep night scenes lit by a lamp
  or a window, the first shot above all, so no shot opens near black.
- **Before each step**, one line: what you are about to make and how long it takes.
- **After each step**, what was made and the one decision next.
- **The finished film is a delivery** (the `studio` skill, "A delivery ends the same way every
  time"): a card of it with nothing to choose, a short paragraph of what you did, then the next
  steps (another ending, a change to one shot, a second film) as `ask_user` with no
  `recommended`.
