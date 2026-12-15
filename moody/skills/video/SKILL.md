---
name: video
description: Start and steer any video project. Open it in a Media project as the work begins, and in an Animation project that makes a video or a Parable, to choose the road from what the person asks (drawn in code in a look from the style catalog, a generated, acted film of up to three minutes by the cinematic skill, an animated short, their own footage edited by code, or by the movie skill work over three minutes, episodes and series, and work from a production's own library), to open with at most one question (the style, on the style picker card), to show the script, and to make the video; for the reference of each kind (Film & TV, Social Media, Vertical Shows, Commercials, Music Videos, Education, Other) and of the Parable, an ad that teaches before it sells; for which engine edits by code; and before you choose topics or moments from what is rising on a platform.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Starting a video

The person says what they want; you choose how it is made, ask at most one thing, show the
words, and make it. This skill is the map: which road a video takes, how it opens, and where
each kind's workflow is written. The craft is in the skills it sends you to.

## When this applies

A Media project, from its first turn. The project's kind, where the state names one, is a label
that points to a reference; where it says "not chosen yet", read the ask, take the nearest kind,
and never ask it. Nothing about the kind is a question.

## The roads

| The ask | The road | Skill |
|---|---|---|
| "Explain X", how something works, a lesson, a tip, facts or numbers, a map, a quote; any short video with no people acting | Drawn in code in a look from the style catalog. Motion graphics where words, maps, charts, a whiteboard, or paper puppets carry it; a 3D film drawn in code in one of 630 looks where a subject is shown | `motion`; `code-film` |
| Cinematic picked, a cinematic story or film, a short drama, a trailer, an acted scene with dialogue, an episode of a vertical show: a generated, acted movie of up to three minutes | Generated in long acted takes, in the art style they brought or photoreal, vertical unless asked: the default way of `cinematic` | `cinematic` |
| Short shots or subtitles asked for, a mini film, or the style `mf-photoreal` | Generated photoreal, short shots with subtitles | `cinematic` |
| An animated short for a feed: a painted story, a 3D character, a cutaway or x-ray, one take through places | Generated animation | `animated-short` |
| Footage, a recording, or photos they attach or say they have | Their material edited by code | the engine's skill ([A video edited by code](#a-video-edited-by-code)) |
| Longer work: over three minutes, a series planned as a whole, a commercial with a brand library, a music video | Generated shot by shot from a library, with the person as director | `movie` |

A short video never goes to `movie`. Nor does an acted film of up to three minutes. An explainer defaults to the drawn road. Open the road's
skill and follow it: the `motion` or `code-film` skill, the `cinematic` skill, or the
`animated-short` skill. A style the person chose names its skill (`video_styles` with its id says which): that is the road. An ad
that teaches one idea before it sells (a lesson and then the product) is the Parable,
[references/parable.md](references/parable.md), made on the drawn or the animated road; any
other short ad is made on the road its look takes, with the product and its claims as
[references/commercials.md](references/commercials.md) says.

## The opening

The `studio` skill's "A video" holds for every video; for a short one in a Media project it
comes to this. The person says what they want, and your first reply does one of two things:

1. **A style is settled: start.** The state's "Video style: <id>" line, a style they named, an
   ask whose road is its look (a cinematic story: the art style they brought, else photoreal; a
   mini film: photoreal), footage they brought, or
   "just make it", "go", "you choose". Say in one line what you are making (the look, the road,
   the length, the frame, who it is for), show the words, and begin. The look and the frame are
   named even where you chose them, so the person knows what they are about to see, and the video
   is made in the frame named: vertical, 9:16, unless they ask for 16:9 or 21:9 or the material
   is plainly made for a wide screen.
2. **Otherwise: one question, the style.** One line, then the `style_picker` card (the `cards`
   skill has its fields), with the ids of four to eight styles from `video_styles` that fit the
   subject, found by a search of its words and mood. The person picks one, browses for more, or
   gives their own (a picture or a description). Their pick is the start.

Nothing else is asked: not the kind, not what it is made from, not what it should do, not the
length, the format, the audience, the voice, or the music. Decide each from the ask and say it.
The one exception is the narrator of a drawn video, while the account has no voice of its own:
one question, first option "Use your own voice", asked with the script as the `studio` skill's
`references/own-voice.md` says, which holds the whole flow.
Where the message names no subject at all, that is the one question, asked in a line in place of
the picker, and you choose the style from the answer.

**The words are shown in the message that starts the work**: the narration, or the story in a
few numbered lines with every line of dialogue, or the script table. Showing does not mean
waiting. Then make the video: one voice (the person's own where they have one), one score,
chosen by you; no "assemble?" and no
"render?" for a video under a minute or a `cinematic` movie. Deliver the finished video on a
card with nothing to choose (`show_ui` with the file from the engine) and keep it with
`library_keep`; a `preview` reads as work in progress. Then offer the changes in one line
(another voice, another look, a line, a shot, another length or frame), never as a question.

## The kinds

The kind names the reference that holds its workflow, its rules, and its decisions. Read it when
the work goes past the opening.

| Kind | What it is | Its short road | Its longer work | Reference |
|---|---|---|---|---|
| Film & TV | A story told in scenes | `cinematic` up to three minutes, or `animated-short` | A film over three minutes, a pilot, an episode: `movie` | [references/film-tv.md](references/film-tv.md) |
| Social Media | Posts made to stop a scroll | Drawn, `cinematic`, `animated-short`, or their footage cut by code | A page that posts every week | [references/social-media.md](references/social-media.md) |
| Vertical Shows | A serial drama in vertical episodes | Episode by episode in long takes, each from the last frame of the one before: `cinematic` | A season planned as a whole: `movie` | [references/vertical-shows.md](references/vertical-shows.md) |
| Commercials | An ad for a product, a brand, or an event, its length to the second | The road its look takes; a Parable ([references/parable.md](references/parable.md)) | A campaign with a brand library: `movie` | [references/commercials.md](references/commercials.md) |
| Music Videos | Pictures cut to one track | | `movie`, on the track | [references/music-videos.md](references/music-videos.md) |
| Education | An explainer, a tutorial, a dev diary: one idea, shown and narrated | Drawn in code (`motion`, `code-film`); their recording cut by code | A series with a set opening | [references/education.md](references/education.md) |
| Other | Anything else | The road its ask takes | As the nearest kind | [references/other.md](references/other.md) |

A format this table does not list is read as Other.

## After the opening

- **Make before you ask.** What the person can react to moves a project faster than what they
  have to specify; the `studio` skill's "Keeping the project moving" has the rule and its limits.
- **Longer work asks more**, one card or question a turn, each easy to answer and with your
  `recommended` option, as the `movie` skill and the kind's reference say.
- **Choose what to make from the platform's numbers.** Before you pitch topics for a channel, a
  moment of someone's video, or the questions an explainer answers, read what is rising on the
  topic, a channel's uploads, a video's transcript, and what viewers ask:
  [references/radar.md](references/radar.md) has each as a treg call.
- **A default is a starting point.** Where the person's material or wish calls for something else
  (a social clip made of generated shots, a commercial that is one unbroken take), take what
  fits, and say in a line what you changed and why. Their own rules outrank the reference.
- **A finished video closes the same way in every kind**: the `studio` skill's "A delivery ends
  the same way every time".

## The story

Every road tells a story, and the `storytelling` skill is how: read it before you write a hook,
a script, or a voiceover, or plan a cut. Its story check runs before anything is generated and
before a cut is shown. The `story` agent writes concepts, scripts, and storytelling passes to it,
and `review` scores its check.

**When the person brings their own story, stick to it.** Their script, premise, true event,
footage, or format is theirs: what happens, who, how it ends, their lines, and their voice stay as
they are. A change to what happens is a suggestion offered once, and made only when they say yes.

## A video edited by code

Footage the person brings is edited by code: an engine with no application to click, driven by
commands. There are two such engines, and which one a project uses is the person's setting, not
a question. The turn's state names the one that applies. Use that one, read its own skill before
your first command (`cutroom` for the Cut Room, `hyperframes` for HyperFrames), and never ask
the person to pick between them.

The Cut Room cuts existing footage: it finds the moments, crops, captions, and lays voice and
music with FFmpeg, and it keeps an edit of several clips (generated shots among them) that takes
the person's notes one command at a time. HyperFrames composes a video from HTML, CSS, and
animation, with footage as one of its layers, which suits titles, diagrams, and motion design.
Where the job is a poor fit for the engine the state names, tell the person so in a line, say
that Settings, under Video editing, changes it, and do the job with the engine the state names.

The takes of a film, an episode, a commercial, or a music video are no part of that choice: they
are cut in the Cut Room whichever engine the state names. Nor is a motion-graphics video: the
`motion` skill draws it on the Cut Room. A short-shot film is built by `cutroom minifilm` (the
`cinematic` skill). Where HyperFrames is the person's setting and they ask for a video composed
as HTML, compose it there.

## Time

The opening is words and one card, and answers at once. From there a video takes the time its
road does: a code film or a motion video minutes, generated pictures seconds to minutes, video
minutes. Before any long step, say what it makes and the usual wait; before any video is
generated, its beats go to the person as a timed, labeled list (hook, establishing, turn, the end
or cliffhanger), as the `studio` skill's "Never silent before long work" says, and independent
pieces go out at once.

## What is not possible yet

- **The kind does not change the work's road.** A project's kind is a label; when the work turns
  out to be another kind, work as that kind and say so.
- **Nothing is posted unless the person asks.** `social_post` posts to a social connected in the
  project (Discord, Instagram, TikTok, YouTube, X; the + of the Socials panel), each post approved
  by them. A platform's public numbers are treg calls ([references/radar.md](references/radar.md));
  what a post earned privately, they bring back.
- **You do not hear.** Sound reaches you as its facts and its waveform. You choose one voice (or
  narrate in the person's own) and one score by their descriptions; the person hears them in the finished video and can ask for
  others, compared on a card that plays them.
