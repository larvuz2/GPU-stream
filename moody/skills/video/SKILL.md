---
name: video
description: Start and steer any video project. Open it in a Media project as the work begins, and in an Animation project that makes a video or a Parable, to choose the road from what the person asks (drawn in code in a look from the style catalog, a generated, acted film of up to three minutes by the cinematic skill, which is also how a social post with no footage is told, as a packed 43-second story that pays off in its first three seconds, an animated short, their own footage edited by code, or by the movie skill work over three minutes, episodes and series, and work from a production's own library), to open with at most one question (the look, on the look card), to show the script, and to make the video; for the reference of each kind (Film & TV, Social Media, Vertical Shows, Commercials, Music Videos, Education, Other) and of the Parable, an ad that teaches before it sells; for which engine edits by code; and before you write a hook or choose a topic or a moment, from what is trending now.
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

A Media project, from its first turn, and a project with no discipline yet whose first message asks
for a video. The project's kind, where the state names one, is a label that points to a reference;
where it says "not chosen yet", read the ask, take the nearest kind, and never ask it. Nothing
about the kind is a question.

## First decide what changes

Keep a prompt, critique or library request to the requested result. A clip whose look is
settled is one take ([One clip](#one-clip)); one whose look is open shows a picture of its moment beside the look card ([The opening](#the-opening)), before a library
entry or a take. A supplied photograph might define a product, cast member
or opening frame. Infer its purpose from the request. Ask only if getting it wrong would
materially change the result.

For a production or a choice between operations, use `media_route` once before casting or making
assets. Give the final seconds, aspect ratio, exact width, height and fps where specified,
on-camera speech, audio policy, selected model and current tags by role. Verify both the source
and the final assembly can meet the brief. Read the selected recipe. A single spot ends at that
deliverable. Use `variants` for several hooks with a shared body, including work made entirely
from existing files. Use `series` and the `movie` skill for independent productions across
placements using a shared library.

New cinematic films and commercials start with the `cinematic` skill's
[opening](../cinematic/references/development.md), which holds all it needs, this skill's cards
included: the brief card and the look card in one message; then the story, its key picture, and one
face for each lead on one card the person locks, under five minutes in; then the references, the
storyboard, and the take on its card, with nothing to approve in between. `media_route` returns
the `development` route until that card is locked (`developed=true`), or the person asked for the
film made without stopping (`direct=true`). A
camera rehearsal in gray shapes ([motion guide](../cinematic/references/motion-guide.md)) comes
only when the person asks for one: `preview=true`, after the storyboard for a film, and for a directed single shot
`media_route(intent="clip", preview=true, ...)`. Existing assets keep their assigned roles and specialist workflows.

| Result | How to proceed |
|---|---|
| An existing cut reviewed | Use `cutroom inspect` with the available evidence and the `cutroom` skill's inspect reference. Give timecoded observations and what remains unknown. Never generate a replacement during a critique. |
| A revision at a time | Find that shot. Edit timing, score, titles and framing locally. Use `shot_dialogue` for a changed line and `shot_redo` for a new performance. Keep other takes and tracks. |
| A transformation of existing media | Preserve the input roles with `media_edit`. Preflight a novel combination before submission. |
| Several openings on one approved ending | Follow [variants](references/variants.md). Produce the body once. Keep independent IDs for each opening and rebuild only changed outputs. |
| A single commercial or custom cut | Read [commercials](references/commercials.md) for an ad, and the `studio` skill's `references/one-piece.md` before its plan. Plan only the shots needed. Generate a single shot where possible. Assemble to exact size and duration with `cutroom edit` and put approved lettering and logos in the edit. |
| A compatible whole film | Use the roads below. A visual style informs the shot design within the selected route. |

For example, an eight-second horizontal packshot uses the photograph for product identity and
a horizontal shot with the end mark composited in the edit. The mini-film assembler fixes its
frame vertically and requires at least ten seconds. Never lengthen or rotate the deliverable to
fit a recipe. On a novel cast, look or product, check the riskiest real production take first
where a failure would invalidate later work. Keep that take in the finished cut.

## The roads

| The ask | The road | Skill |
|---|---|---|
| A short video of a place, a moment, a person, a thing, or a mood, with no story told and no lesson: "a short video of a lighthouse in a storm" | Generated as one take, or a few, in the art style picked ([One clip](#one-clip)) | this one |
| "Explain X", how something works, a lesson, a tip, facts or numbers, a map, a quote; a short drawn explanation with no actors | Drawn in code in a look from the style catalog. Motion graphics where words, maps, charts, a whiteboard, or paper puppets carry it; a 3D film drawn in code in one of 630 looks where a subject is shown | `motion`; `code-film` |
| A social media video with no footage and no other form named: "make me a social media video about X" | A packed 43-second story in the genre the ask suggests, chosen by you and said (`intent="film"`), its hook from what is trending ([Made for a feed](#made-for-a-feed)); a length they name wins | `cinematic` |
| A cinematic story or film, a short drama, a trailer, an acted scene with dialogue, an episode of a vertical show: a generated, acted movie of up to three minutes | Generated in long acted takes, in the art style they brought or picked from pictures, vertical unless asked: the default way of `cinematic` | `cinematic` |
| Short shots or subtitles asked for, a mini film, or the style `mf-photoreal` | Generated short shots with subtitles, in the style chosen (photoreal in `mf-photoreal`) | `cinematic` |
| An animated short for a feed: a painted story, a 3D character, a cutaway or x-ray, one take through places | Generated animation | `animated-short` |
| Footage, recordings or photos the person wants edited directly | Their material edited by code | the engine's skill ([A video edited by code](#a-video-edited-by-code)) |
| Longer work: over three minutes, a series planned as a whole, independent spots sharing a production library, a music video | Generated shot by shot from a library, with the person as director | `movie` |

For a standalone short, use the short-form rules. A short video never goes to `movie`. Nor does an acted film of up to three minutes. An explainer defaults to the drawn road. Open the road's
skill and follow it: the `motion` or `code-film` skill, the `cinematic` skill, or the
`animated-short` skill. Find the person's style with `video_styles` and use its skill
where compatible with the requested duration, frame, audio and kind of work. An ad
that teaches one idea before it sells (a lesson and then the product) is the Parable,
[references/parable.md](references/parable.md), made on the drawn or the animated road; any
other short ad is made on the road its look takes, with the product and its claims as
[references/commercials.md](references/commercials.md) says.

## Made for a feed

Every video here is made to be posted, so it is judged by a thumb: unless the person says it plays
somewhere else (a cinema, a class, a wedding, a site), these hold on every road.

- **It pays at once.** The first three seconds show something happening and its result, and a small
  payoff follows every few seconds, while one large question stays open to the end. No logo, title,
  greeting, or introduction comes first, save the set opening of a lesson series
  ([education](references/education.md)). [first-seconds.md](references/first-seconds.md), "The
  payoff comes at once", has the rule and its test.
- **Its hook comes from what people are watching now.** Where the subject, the story, or the angle
  is yours to choose, make the two reads of [radar.md](references/radar.md), "What is trending now,
  for a hook", in the same message as `media_route` and before any card; they add seconds. Take the
  situation, the question, the format, or the feeling people respond to, join it to the subject in
  one plain sentence, and say in a line the hook and what you read. It is never a question to the
  person.
- **What is theirs stays theirs.** Their script, story, footage, or approved line is not bent to a
  trend: offer a trending hook for it once, in a line. One clip of a thing or a place makes no
  reads; it opens on its strongest instant.
- **Nothing is forced or invented.** Where no trend fits or a read fails, write the strongest hook
  of your own, and never say something trends that you did not read.

## The opening

The `studio` skill's "A video" holds for every video; for a short one in a Media project it
comes to this. The person says what they want, and your first reply does one of two things:

1. **A style is settled: start.** The state's "Video style: <id>" line, a style they named, an
   ask whose road is its look (a mini film in `mf-photoreal`),
   footage they brought, or
   "just make it", "go", "you choose". Say in one line what you are making (the look, the road,
   the length, the frame, who it is for), show the words, and begin. The look and the frame are
   named even where you chose them, so the person knows what they are about to see, and the video
   is made in the frame named: vertical, 9:16, unless they ask for 16:9 or 21:9 or the material
   is plainly made for a wide screen.
2. **Otherwise: show, then ask one question, the look.** In one message: one line, one picture of their strongest moment in
   the card's first style (`generate_image`, `resolution="1K"`; none for a video drawn in code), then the look card
   (`media_route` hands you the same card where you plan first). No library entry or take comes before the pick, and another
   pick redraws the picture. The card is the one (the `cards` skill has its fields), holding the looks this video can take ([Which looks](#which-looks-the-card-offers)):
   a `look_picker` with a style, a light, and a palette for filmed or animated scenes, a
   `style_picker` for a video drawn in code. The person takes what is picked already, changes any
   of it, or gives their own (a picture or a description). Their pick is the start.

A subject, a time of day, a mood, a length, or a platform is not a look: "a short video of a
lighthouse in a storm" says what is filmed, not how it looks, so it gets the card. "Anime",
"like real footage", "in clay", or a picture to match is a look, and "you choose" settles it.

On the direct route the look card is the opening's only routine question.
Nothing else is asked about kind, source, purpose, length, format, audience,
voice, or music. Decide them from the brief. The one exception is the narrator of a drawn video, while the account has no voice of its own:
one question, first option "Use your own voice", asked with the script as the `studio` skill's
`references/own-voice.md` says, which holds the whole flow. Music the person wants to shape under their film
themselves is the `scoreroom` skill's, after the first version.
Where the message names no subject at all, that is the one question, asked in a line in place of
the card, and you choose the look from the answer.

A cinematic production's first reply is its brief on a card to read, in place of the line, then its key picture and the
same look card in the same message, and it waits for the pick (the `cinematic` skill's opening),
unless they brought the style or asked for it made without stopping.

### Which looks the card offers

First tell what kind of video it is, from the ask. It takes one of two sets, never both on one
card:

- **Scenes that are filmed or animated** (a clip, a story, an ad, a show, a music video, a post,
  and whatever does not teach): the **art styles**, how the video looks whatever it shows.
  Hyper-realistic is always first and 3D animated second; then three to five more that suit the
  subject and differ from each other. Where they asked for an animation, leave the realistic ones
  out and lead with 3D animated. Beside them on the same card go three to six lights and three to
  six palettes that suit the subject, your recommendation first.
- **A video drawn in code** (explain, teach, how something works, facts, numbers, a map, a quote):
  four to eight drawn styles found with `video_styles` by the subject's words and mood, a
  whiteboard, a chart, and a map among them where they fit. They are for these videos alone.

| Art style | Name | Suits |
|---|---|---|
| `mf-hyperreal` | Hyper-realistic | Always offered: places, people, products, anything that should pass for real |
| `mf-3d` | 3D animated | Always offered: characters, families, charm, a friendly brand |
| `mf-cinematic` | Cinematic | Drama, a trailer, night, a city, a hero shot |
| `mf-documentary` | Documentary | People at work, a craft, a market, an honest story |
| `mf-vintage` | Vintage film | Memories, travel, summer, a wedding, nostalgia |
| `mf-noir` | Black and white | Mystery, a portrait, architecture, fashion |
| `mf-anime` | Anime | Skies, weather, trains, first love, adventure |
| `mf-cartoon` | 2D cartoon | Jokes, children, a mascot, a quick gag |
| `mf-pixel` | Pixel art | Games, music loops, cities at night |
| `mf-watercolor` | Watercolor | Water, dawn, gardens, a quiet story |
| `mf-oil` | Oil painting | Landscapes, history, music, something grand |
| `mf-comic` | Comic book | Action, heroes, a storm, a bold launch |
| `mf-clay` | Clay | Food, small towns, funny characters |
| `mf-paper` | Cut paper | Mountains, night skies, a fable, a season |
| `mf-wool` | Knitted wool | Winter, animals, babies, anything cozy |

For the lighthouse in a storm: "How should your lighthouse look?", with `mf-hyperreal`, `mf-3d`,
`mf-cinematic`, `mf-comic`, `mf-oil`, and `mf-noir`, the lights `lt-overcast`, `lt-blue-hour`, and
`lt-moonlight`, the colors `cl-steel`, `cl-teal-orange`, and `cl-amber`, and `"scene": "place"`; for a video
about a person or an animal, `"scene": "person"`, which shows each look on a character.

The light and the palette picked are fixed by themselves: their pictures and their words go with every
picture and take of the video, so a prompt names no other light or color. A scene lit differently has
a look of its own (`scene_look`; the `cinematic` skill's
[opening](../cinematic/references/development.md), "The light and the colors").

An art style is a look, not a road: the ask still chooses the road, and the style goes on it. Its
**look line** comes with the pick (`video_styles` with its id has it too) and is said word for
word, in the English it is written in, in every prompt of the video, for pictures and takes alike.

**The words are shown in the message that starts the work**: the narration, or the story in a
few numbered lines with every line of dialogue, or the script table. Start
work in the same turn. Make the video with one voice
(the person's own where they have one), one score, and the effects and ambience of what it shows, planned
and measured as the `studio` skill's `references/sound.md` says: captions stand in for no voice.
Assemble and render when the assets are ready. Deliver the finished video, heard, on a
card with nothing to choose (`show_ui` with the file from the engine) and keep it with
`library_keep`; a `preview` reads as work in progress. Then offer the changes in one line
(another voice, another look, a line, a shot, another length or frame), never as a question.

## One clip

A short video of one thing is one take, in whichever art style, an animated one included. Once its
look is chosen: `media_route` with `intent="clip"`, then `show_take`, whose LOOK paragraph is the
style's look line word for word and whose beats, light, and sound are written in that style (a clay
lighthouse has thumbprints on its tower and a sea that moves in steps, a watercolor one has washes
that bleed). The person presses Generate. Another look later is the same take shown again with the
other style's look line.

## The kinds

The kind names the reference that holds its workflow, its rules, and its decisions. Read it when
the work goes past the opening.

| Kind | What it is | Its short road | Its longer work | Reference |
|---|---|---|---|---|
| Film & TV | A story told in scenes | `cinematic` up to three minutes, or `animated-short` | A film over three minutes, a pilot, an episode: `movie` | [references/film-tv.md](references/film-tv.md) |
| Social Media | Posts made to stop a scroll | A packed 43-second story (`cinematic`); drawn, `animated-short`, or their footage cut by code where the post is that | A page that posts every week | [references/social-media.md](references/social-media.md) |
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
- **Choose what to make from the platform's numbers.** A hook starts from what is trending
  ([Made for a feed](#made-for-a-feed)). Before you pitch topics for a channel, a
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
a script, or a voiceover, or plan a cut. A told story of a minute or less is written to its
[packed stories](../storytelling/references/packed-stories.md) once the cast is locked. A cinematic production's opening needs only its own page. Its story check runs before anything is generated and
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
minutes. Before any long step, say what it makes and the usual wait, and independent pieces go
out at once. No video is generated before the person approves it: show it first with
`show_take`, its references by tag (the characters and places the library marks approved; a
rejected one only where the person names it; on `model="cinematic"` each character sends their
character sheet and every take names its place, and no storyboard panel or style picture is sent),
its beats second by second (who does what, the camera, what is heard; hook, establishing, turn,
the end or cliffhanger; what a storyboard panel shows, in words), and the paragraphs that hold for
the whole clip. A piece of up to 43 seconds is one take; all the takes of one sequence go on one
card. The turn ends there; when the person
presses Generate, call `generate_video` with each approved `take` and nothing else, and when they
ask for changes, show the takes again with the same `take_id`s and only what changes. Show the drafts, and
say once, in one plain line, that a Kling 4.5 draft they like can be made in full quality for the
next hour. Make each one they like in 1080p with `finish_draft` as soon as they say so, and any
take still a draft before a final cut or an export.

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
