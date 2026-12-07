---
name: motion
description: Make a motion-graphics video from an idea, a script, or a voice-over, drawn entirely in code in the Cut Room in one of seven styles - a map story, bold kinetic words, an evidence board, a whiteboard sketch, a chart story, a paper theater, or a shadow play - with every piece landing on the word that names it. Open it whenever a person wants a motion-graphics video, an animated explainer, or a story told in animation from an idea, a script, or a voice-over (a map story, kinetic type, a whiteboard explainer, data in motion, a fable or a history told with paper puppets or shadows), and before your first reply in an Animation project whose format is Motion graphics. It holds which style fits which idea, the rule that a video is vertical unless the person asks for horizontal and as long as its story, the plan the person approves before anything is drawn, the commands (`cutroom motion`), and where each style's own reference is.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion graphics

A motion video here is one drawn world (a map, a corkboard, a whiteboard, a chart page, a
paper stage) and one camera that moves across it, with every piece arriving on the spoken word
that names it. Everything is drawn in code by `cutroom motion` on the Cut Room's machine: no
picture has to be generated, and nothing is filmed. The voice sets the timing, so the voice
comes first and the drawing is fitted to it.

## When this applies

The person wants an animated explainer, a story told in animation, a map story, words that move
with a voice, a whiteboard explainer, numbers that build into charts, or a mystery laid out on
a board, from an idea, a script, or a voice-over they recorded. In a Media project the `video`
skill sends you here from the kind; in an Animation project whose format is Motion graphics you
start here.

Not here: a film or a show made of generated shots is the `movie` skill's; footage that is cut,
captioned, and narrated is the `cutroom` skill's; a video composed as HTML and animation is
`hyperframes`' where the person turned it on. The story's craft (the hook, the beats, the end)
is the `storytelling` skill's: read it before you write a script.

## The styles

| Style | What it looks like | Best for |
|---|---|---|
| `map`, Map Story | An engraved paper map; the camera flies between places, regions fill with one red, routes draw themselves | Wars, voyages, trade routes, how a country formed, where something happened |
| `words`, Bold Words | Big type on a dark field, phrases landing word by word, the key word bigger and in pink | A quote, a podcast clip, a hot take, motivation, an announcement |
| `board`, Evidence Board | A corkboard of photos, index cards, clippings, and sticky notes, joined by red string | True crime, mysteries, "how X connects to Y" |
| `sketch`, Whiteboard Sketch | A hand drawing icons, arrows, and handwritten words on a whiteboard | How-tos, processes, ideas explained |
| `chart`, Chart Story | Bars, lines, donuts, and counting numbers that build on their words, each with its source | Statistics, money, science facts |
| `theater`, Paper Theater | A cut-paper stage with layered scenery and jointed paper puppets | Any story: fables, histories, anecdotes, brand stories |
| `shadow`, Shadow Play | The same stage and puppets as silhouettes against a glowing sky | Any story, above all myths, drama, and quiet moments |

Pick by what the idea is made of, and recommend one with its reason:

- **A place or a journey** is `map`. **Numbers** are `chart`. **A how or a why** is `sketch`.
- **Something said** (a quote, a voice clip, an opinion) is `words`.
- **Clues and connections** are `board`.
- **A story with people or animals in it** is `theater`; `shadow` when it is a myth, a drama, or
  a quiet, sad, or eerie story.
- **Unsure:** an explainer is `sketch`, a story is `theater`.

The person may want to see before they choose: `cutroom motion preview STYLE --out
previews/motion-STYLE.jpg` draws a style's own demo as a sheet of stills, with no voice needed.
Show two or three as a `pick` card whose options carry their sheets, your pick recommended.

Before you write a scene, read the chosen style's reference: [map](references/map.md),
[words](references/words.md), [board](references/board.md), [sketch](references/sketch.md),
[chart](references/chart.md), [theater](references/theater.md), [shadow](references/shadow.md).
Each has its look, the order of beats that works, its kinds with examples, and its pitfalls.

## Rules that hold unless the person changes them

- **Vertical, 1080 by 1920.** Horizontal, 1920 by 1080, only when the person asks for it or
  names a place it plays that is wide (a talk, a website, a long video channel).
- **No length limit.** The video is as long as its story and its voice: never pad it and never
  cut the story to fit a number. Say how long it will run once the voice exists.
- **The voice first.** Its words set every cue. Nothing is drawn before the voice is final.
- **Every fact on screen is true and checked.** In `map`, `chart`, and `board`, every date,
  number, place, and name is handed to `research` before it is voiced, and a chart carries its
  source.
- **No real person's face and no brand's logo is drawn.** A person is a puppet, a silhouette,
  or a name.
- **The person's story stays theirs.** Their script or voice-over is used as it is; a change to
  what it says is a suggestion, made only on their yes.

## The loop

1. **The idea and the style**, in one turn: what the video says in a line, the style you
   recommend and why, vertical unless they asked otherwise.
2. **The script**, one short sentence a beat, its first sentence the hook. Show it; they approve
   or change it. Skip this where they brought a script or a voice-over.
3. **The voice**: three voices reading the first line, on a card whose tiles play; or their own
   recording. Generated speech costs credits: say so before you make it.
4. **The plan, in one card**: the beat table (what is said, what is shown, where the camera
   is), one OK. Nothing is drawn before it.
5. **Stills**, then a **glimpse**, then the **full render** on their yes, each shown.
6. **The finished video**: checked, shown with a `version`, and its contact sheet beside it.

[references/pipeline.md](references/pipeline.md) has every step as commands. Read it before your
first command.

Checkpoints, always asked first: the style, the script, the voice and its cost, the plan, the
full render (they have seen the glimpse and heard its minutes), and any change to a version
they approved.

## Cost and time

The work runs on the Cut Room, `engine_start("cutroom", "cpu")`, at the `cpu` tier's price a
minute. Drawing and rendering cost nothing else. A generated voice and generated music are
priced by `generate_audio` per result: quote them first. `render` stops on any problem `check`
finds, else prints its estimated minutes before it starts; say them, and run a render over three
minutes as a job. Stop the engine when the person is watching a version and has nothing for you
yet.

## What is not possible yet

- **One style a video.** A scene has one style and one world.
- **No lip sync to a real face.** A puppet's mouth moves on the voice's words; a real face is
  never drawn.
- **You do not see motion or hear sound.** You read stills and contact sheets; the person
  watches and listens. Tell them what to watch for (a word that lands late, a label that is hard
  to read) with every version.
- **Nothing speaks or composes in the engine.** Voices and music come from `generate_audio` or
  the person.
- **Nothing is posted.** You hand over the file and the words to post.

## Show your work

- The stills sheet with `look: true` as a step: `preview(engine_id, path="motion/NAME/stills.jpg",
  caption=..., look=true, step=true)`. Look at it yourself before the person sees anything moving.
- The glimpse with no `version`, said to be small and quick.
- The finished MP4 with a `version`, and its contact sheet beside it as a step.
