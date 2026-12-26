<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Other

A video none of the six kinds names: a documentary, a video essay, a wedding film, a showreel, a
pitch, a title sequence, a loop for a screen, a recap of an event. It is never made from
nothing: the ask says which of the six it borrows from, and then you work as that kind does.

## The opening card

What it is made from and what it should do are read from their words, never asked: footage or
photos they attach or name, pictures to generate, or words and numbers; and a story, an
explanation, a pitch, a mood, or an occasion. Take the nearest row of the table below, say it in
a line ("A three-minute recap of the launch night, cut from your footage to one track"), and go
on.

Where a style is settled (the state's "Video style" line, a style they named, an ask whose road
is its look, material they brought, or "just make it"), there is no card: say in one line what
you are making and start, with the words shown. Otherwise show, then ask, in one message: one
line, one picture of their strongest moment in the card's first style (`generate_image`,
`resolution="1K"`), and the look card, a `look_picker` (the `cards` skill has its fields). That
is the one question, no video is made before the pick, and another pick redraws the picture. It
offers art styles, hyper-realistic (`mf-hyperreal`) and 3D animated (`mf-3d`) first, then three
to five more, with lights and colors, that suit the subject, with `"scene": "place"` (`person`
for a video about a person or an animal). A video that explains something, drawn in code,
offers four to eight drawn styles from `video_styles` on a `style_picker` instead. Length,
frame, platform, and audience are decided from the ask and said, never asked.

A video that sells, pitches, explains, or documents the person's own business (a campaign film,
a case study) is built in their brand. Where `brand_kit` is among your tools and the turn's state
carries no brand kit, a website in their words is read with `brand_kit` before you say what you
are making, the kit is confirmed with the person on one card, and the video is built with it (the
`brand` skill). Where the state already carries a kit, it is used without asking again.

## What it borrows from

| It should | Made from footage or photos they have | Made from generated pictures |
|---|---|---|
| Tell a story (a documentary, a portrait of a person or a place) | Film & TV's story work, the logline and the beats, found in the footage instead of written before it; then the edit in the Cut Room. No library, no shots | Film & TV, whole |
| Explain or document (a video essay, a case study, a talk) | Education, whole | Education's rule for the script (one idea, say only what is shown), drawn in code by the `motion` or `code-film` skill |
| Sell or pitch (a pitch video, a showreel, a campaign film) | Commercials' brief (the one thing to say, the length to the second, the real logo), then the edit of their footage | Commercials, whole |
| Set a mood (a loop, a visualizer, a title sequence, an art piece) | Music Videos, when there is a track: their pictures cut to it | Music Videos with a track; without one, Film & TV's look and shots, with no script |
| Mark an occasion (a wedding, a birthday, a year in review) | Music Videos' order of work: the track first, then their footage and photos cut to it in the Cut Room | The same, with generated pictures only where they ask for them |

Words and numbers (a talk, a deck, a set of figures) become a motion-graphics video, drawn in
code by the `motion` skill in a style made for it: from pictures the person likes, from a look
they describe, or from two or three directions drawn for them to choose. A ready-made style is
the quick start where one fits: a chart story for figures, bold words for a talk, a whiteboard
sketch for an idea. The same skill tells a story with no footage, on a paper stage, as a shadow
play, or in a look of the person's own. Where the person wants the video composed as HTML
instead, the `video` skill says which engine makes it.

A told story of a minute or less, with no footage, is planned packed, as Film & TV's opening
says, to the beat map in the `storytelling` skill's
[packed stories](../../storytelling/references/packed-stories.md).

A mix borrows the workflow of its largest part, and brings the rest in as that workflow's
material.

## The next turn

Read the reference of the kind you borrowed from and go on from the step after its opening: its
order of what to learn, its pipeline, and its decisions are now this project's. How long it runs
and what screen it is for are decided and said in the line that starts it.

## The person's decisions

What the video is, which they can change once they have seen it, and after that the decisions
of the kind it borrowed from.

## Time

Nothing runs until the first generation or the first engine, as in the kind it borrowed from. A
video cut from their own footage takes engine time only.

## What is not possible yet

- **Footage is cut, not read for meaning.** You see a recording as frames and a transcript.
  Finding the story in hours of footage is slow: ask the person which parts matter before you
  map everything.
- **A photo is animated in one of two ways.** In the edit it stays itself: the Cut Room frames
  it, and a move across it is made in FilmCraft. As the reference of a generated shot it comes
  alive, and is redrawn:
  say which they are getting before a family photo is put through a model.
- The limits of the kind it borrowed from.
