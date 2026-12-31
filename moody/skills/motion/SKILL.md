---
name: motion
description: Make a motion-graphics video drawn in code in the Cut Room (`cutroom motion`) from an idea, a script, or a voice-over, every piece landing on the word that names it, in a style made for the video from the person's words or pictures (a screenshot, a brand sheet, their artwork) or one of seven ready-made styles (map story, bold kinetic words, evidence board, whiteboard sketch, chart story, paper theater, shadow play). Its first three seconds pay off, and a script left to you takes its hook from what is trending now. Open it whenever someone wants a motion-graphics video, an animated explainer, kinetic type, a map story, data in motion, or a fable or a history told with paper puppets or shadows, and as an Animation project whose format is Motion graphics begins. It renders MP4 video; a small looping GIF for chat is slack-gif-creator's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Motion graphics

A motion video here is one drawn world (a map, a corkboard, a page of type, a paper stage, or
anything else the story asks for) and one camera that moves across it, with every piece arriving
on the spoken word that names it. Everything is drawn in code by `cutroom motion` on the Cut
Room's machine, in a style made for this video, and nothing is filmed. The voice sets the
timing, so the voice comes first and the drawing is fitted to it.

## When this applies

The person wants an animated explainer, a story told in animation, a map story, words that move
with a voice, a whiteboard explainer, numbers that build into charts, a mystery laid out on a
board, or a look of their own, from an idea, a script, or a voice-over they recorded. In a Media
project the `video` skill sends you here as the drawn road, the default for an explainer, or the
turn's state names a motion style (`mo-*`); in an Animation project whose format is Motion
graphics you start here.

Not here: longer work made of generated shots is the `movie` skill's, and a short animated
from generated pictures (a painted story, a 3D cutaway) the `animated-short` skill's; footage that is cut,
captioned, and narrated is the `cutroom` skill's; a video composed as HTML and animation is
`hyperframes`' where the person turned it on. The story's craft (the hook, the beats, the end)
is the `storytelling` skill's: read it before you write a script.

## Made for a feed

A motion video is made to be posted unless the person says it plays somewhere else (a talk, a class,
a website), so it gives before it asks:

- **The first three seconds pay.** The first sentence is the surprising part itself, and the picture
  shows it happen on that word: a number lands, a wrong answer is struck out, a region floods with
  red. No title card, no "today we look at", no empty stage: frame 0 is what people see before they
  press play, so look at it in the stills. Then something small pays every five to eight seconds,
  and the one question the opening raised is answered at the end (the `video` skill's
  [first-seconds.md](../video/references/first-seconds.md), "The payoff comes at once"). Each
  style's guide says how its first beat does it.
- **The hook comes from what people are watching now**, where the subject or the angle is yours to
  choose: before the script, in the same message as `media_route` where you call it, make the two
  `treg_tools.call` reads written out in the `video` skill's [radar.md](../video/references/radar.md),
  "What is trending now, for a hook". Take the question people are asking or the format they watch,
  answer it with your subject, and say in a line the hook and what you read. Where the `video`
  skill's opening made the reads, use them; do not make them again.
- **What is theirs stays theirs.** Their script or voice-over makes no reads and is said as it is;
  offer a stronger first sentence once, in a line. The picture still pays on their first words.
- **Nothing is forced or invented.** A hook is checked like every other fact. Where no trend fits or
  a read fails, write the strongest hook of your own, and never say something trends that you did
  not read.

## The style

Each video gets a style designed for it, from one of three places:

- **What the person said**: "like an old newspaper", "calm, lots of white space", "neon".
- **Pictures they gave**: a screenshot, a frame of something they like, a brand sheet, their
  own artwork. Look at each before anything else; `cutroom motion style from` measures its
  colors, light or dark field, grain, and edges into a first style.
- **Their brand kit**, where the turn's state carries one or the person gave their website (read
  with `brand_kit`, the `brand` skill): its colors by role and its fonts set the style's roles
  and type exactly, and its logo file is placed as given.
- **Your proposal**, from what the story is made of and who it is for.

**Show it, do not ask it in words.** Where no style is chosen yet, draw two or three directions as a few frames of the
person's own opening beat (`cutroom motion directions`, no voice needed) and show them on one
`pick` card, each option its sheet. Say in the message beside the card which you recommend and
why. Where they gave a reference, one direction follows it closely and its note says so; the
others are your own takes. Directions may differ in layout too, not only in look: give each its
own scene folder and draw them onto one sheet. One round of changes to the chosen direction is normal ("warmer",
"less busy", "the type from B with the colors of A"): draw it again and show it once more.

A new style is a file of the project, `motion/styles/NAME.json`, and is made in this order:

1. **Say the look in words first**: the field, the colors by role (the field, the ink, the
   accent, the cards), the type, the texture, how pieces arrive, how the camera moves.
2. **Make it as data**, starting from a reference (`style from`), a fresh file (`style new`),
   or one of the ready-made styles below as its base.
3. **Add code only for what data cannot say**: a new kind of piece, a world, an overlay, in a
   Python file beside it. Wobbly or torn edges, print textures, shadows, glow, easing, stagger,
   and idle motion are data. A style's Python file runs on every motion command that loads the
   style: read in full any one you did not write (from an uploaded archive or a shared project)
   before running a motion command in that project.
4. **Check it on stills before anyone sees it**: every word readable at phone size, the accent
   clear against the field, nothing lost in the texture.

[references/styles.md](references/styles.md) has the fields, what a style file may do, and a
worked example. Read it before you make your first style.

### Ready-made styles

Seven styles are built in. Each is the quickest start when it fits as it is, and any of them can
be the base of a new style that changes its colors, type, or texture.

| Style | What it looks like | Best for |
|---|---|---|
| `map`, Map Story | An engraved paper map; the camera flies between places, regions fill with one red, routes draw themselves | Wars, voyages, trade routes, how a country formed, where something happened |
| `words`, Bold Words | Big type on a dark field, phrases landing word by word, the key word bigger and in pink | A quote, a podcast clip, a hot take, motivation, an announcement |
| `board`, Evidence Board | A corkboard of photos, index cards, clippings, and sticky notes, joined by red string | True crime, mysteries, "how X connects to Y" |
| `sketch`, Whiteboard Sketch | A hand drawing icons, arrows, and handwritten words on a whiteboard | How-tos, processes, ideas explained |
| `chart`, Chart Story | Bars, lines, donuts, and counting numbers that build on their words, each with its source | Statistics, money, science facts |
| `theater`, Paper Theater | A cut-paper stage with layered scenery and jointed paper puppets | Any story: fables, histories, anecdotes, brand stories |
| `shadow`, Shadow Play | The same stage and puppets as silhouettes against a glowing sky | Any story, above all myths, drama, and quiet moments |

A place or a journey fits `map`, numbers `chart`, a how or a why `sketch`, something said
`words`, clues and connections `board`, a story with people or animals `theater`, and a myth or
a quiet story `shadow`. Each has its own guide, with its look, the order of beats that works,
its kinds with examples, and its pitfalls: [map](references/map.md), [words](references/words.md),
[board](references/board.md), [sketch](references/sketch.md), [chart](references/chart.md),
[theater](references/theater.md), [shadow](references/shadow.md). Read it before you write a
scene in that style or on its base.

### Generated pictures as material

Drawing in code is the default: it is quick and exact. A texture, a backdrop, or a
cut-out character can also be generated with `generate_image` and brought in as a piece, where
the look needs one (a painted sky, a paper grain, a character in the person's own art style).
Say what each is for and get a yes before you make it; the pipeline's
[Pictures](references/pipeline.md#pictures) has how each is brought in.

## Rules that hold unless the person changes them

- **Vertical, 1080 by 1920.** Horizontal, 1920 by 1080, only when the person asks for it or
  names a place it plays that is wide (a talk, a website, a long video channel).
- **No length limit.** The video is as long as its story and its voice: never pad it and never
  cut the story to fit a number. Say how long it will run once the voice exists.
- **The voice first.** Its words set every cue. Nothing is drawn in full before the voice is
  final; the directions are a few frames, drawn before it.
- **Every fact on screen is true and checked.** Every date, number, place, and name is handed to
  `research` before it is voiced, and a chart carries its source.
- **No real person's face is drawn or generated.** A person is a puppet, a silhouette, or a
  name.
- **No brand's logo, unless it is the person's own brand and they supplied the file**, or it
  came from their own website's brand kit. Then it is used as it is, never redrawn or generated.
- **A reference sets a direction, not a copy.** From another product's or artist's work you
  take the palette, the mood, and the feel of the type; the result is the person's own style.
  Never rebuild someone else's look exactly.
- **The person's story stays theirs.** Their script or voice-over is used as it is; a change to
  what it says is a suggestion, made only on their yes.

## The loop

A video of about a minute or less is made whole from the ask, as the `studio` skill's "A video"
says: one question at most, and only the style, besides the narrator question of step 3.

1. **The script**, one short sentence a beat, its first sentence the hook ([Made for a
   feed](#made-for-a-feed)), shown in the message that starts the work, vertical unless they asked
   otherwise; their own script or voice-over is used as it is. The work goes on without waiting; a
   change they send is taken in.
2. **The style**: where the turn's state names a motion style or the person said to just go,
   draw it in that style, or in your own pick, and go on. Otherwise the one question: two or
   three directions of the opening beat on one `pick` card, your recommendation beside it,
   drawn while the voice is made.
3. **The voice**: their own voice where the account has one, the voice-over they recorded, or one
   you choose for the script and the audience. While they have no voice of their own, the one
   narrator question (first option "Use your own voice") goes with the script, as the `studio`
   skill's `references/own-voice.md` says.
4. **The plan**: the beat table (what is said, shown, and heard, where the camera is), yours to
   settle and check before anything is drawn in full. The music, at the voice's length, and the
   effects are made now with `generate_audio`, as the `studio` skill's `references/sound.md` says.
5. **Stills**, then a **glimpse**, as your own checks: look at each, fix what is wrong.
6. **The full render**, made without asking.
7. **The finished video**: checked, its voice and music heard by `cutroom listen`, shown with a
   `version`, and its contact sheet beside it; then the person asks for changes.

[references/pipeline.md](references/pipeline.md) has every step as commands. Read it before your
first command.

Longer work, or a person who says they want to direct each step, is asked first at each of
these: the style direction, the script, the voice (three voices reading the first line on a
card whose tiles play), any generated picture, the plan, the full render (they have seen the
glimpse and heard its minutes), and any change to a version they approved. The narrator
question still comes first there, so their own voice is the first choice before any are compared.

## Time

The work runs on the Cut Room, `engine_start("cutroom", "cpu")`. `render` stops on any problem `check` finds, else prints its estimated minutes before it
starts; say them, with the beat table's timed beats (hook, the turn, the end) as what the render
will show, and run a render over three minutes as a job. The voice and any generated picture
can go to subagents while you draw the stills. Stop the engine when the person
is watching a version and has nothing for you yet.

## What is not possible yet

- **One style a video.** A scene has one style and one world.
- **A style as data changes how things look, not what they are.** Colors, type, texture, edges,
  shadows and glow, the field, and how pieces arrive and idle are data; a new kind of piece or a new world is code in the
  style's Python file, and takes longer. Say so before you promise one.
- **A measured reference is a start.** `style from` reads colors, the field, grain, and edges;
  you choose the type, the layout, and the motion by looking at the picture.
- **No lip sync to a real face.** A puppet's mouth moves on the voice's words; a real face is
  never drawn.
- **You do not see motion or hear sound.** You read stills and contact sheets; the person
  watches and listens. Tell them what to watch for (a word that lands late, a label that is hard
  to read) with every version.
- **Nothing speaks or composes in the engine.** Voices and music come from `generate_audio`.
- **Nothing is posted unless the person asks.** `social_post` posts to a social connected in the
  project, each post approved by them; otherwise you hand over the file and the words to post.

## Show your work

- The directions on one `pick` card, each option its sheet, with your recommendation in the
  message beside it. Look at every sheet yourself first.
- The stills sheet with `look: true` as a step: `preview(engine_id, path="motion/NAME/stills.jpg",
  caption=..., look=true, step=true)`. Look at it yourself before the person sees anything moving.
- The glimpse with no `version`, said to be small and quick.
- The finished MP4 on a delivery card with nothing to choose, straight from the engine, kept
  with `library_keep`, and its contact sheet beside it as a step. Then close as the `studio`
  skill's "A delivery ends the same way every time" says: a short paragraph of what you did,
  then the changes offered in one line.
