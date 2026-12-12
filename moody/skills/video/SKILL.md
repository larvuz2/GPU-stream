---
name: video
description: Start and steer a video project by its kind. Open it in a Media project (Film & TV, Social Media, Vertical Shows, Commercials, Music Videos, Education, or Other) once the work goes past the kind's opening card, which the first turn's state carries, for the workflow and the reference each kind starts from: a story generated shot by shot and cut in the Cut Room, a music video built on its track, or footage edited by code for social and educational video; for which engine edits by code; and before you choose topics or moments from what is rising on a platform.
disciplines: media
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Starting a video by its kind

A person who starts a video has already told the studio what kind of video it is, on the card
the project opened with. That one answer decides how you open and which workflow you start from.
This skill is the map: what each kind means, the card each opens with, and where its workflow is
written. The reference of the kind has the rest, and the craft is in the skills it sends you to.

## When this applies

A Media project. Your instructions give its format, which is its kind. The project's first turn
is handed that kind's opening card in its state, so the first reply needs neither this skill nor
the kind's reference: open them when the work goes past the card.

If the format is "not chosen yet", the person wrote to you before picking a kind, and the card
that asks it is still open above. Read their words. Where they say what they are making, take
the nearest kind, say in a line which you took, and open with its card, from that kind's
reference. Where they do not, ask in one sentence what kind of video it is and point to the card.

## The kinds

| Kind | What it is | Starts from | Reference |
|---|---|---|---|
| Film & TV | A story told in scenes: a short film, a pilot, an episode, a trailer | The `movie` skill: story, look, library, tests, and shots, all generated; then the edit in the Cut Room; a mini film, the `minifilm` skill | [references/film-tv.md](references/film-tv.md) |
| Social Media | Short clips made to stop a scroll: highlights, reactions, posts for a page | Footage edited by code: moments, hooks, voice, captions, the cut, the check, and what each post teaches; a post with no footage can be drawn by the `motion` skill, or made as a mini film by the `minifilm` skill | [references/social-media.md](references/social-media.md) |
| Vertical Shows | A serial drama in vertical episodes of a minute or two, each ending on a cliffhanger | The `movie` skill, framed 9:16 and built an episode at a time | [references/vertical-shows.md](references/vertical-shows.md) |
| Commercials | An ad for a product, a brand, or an event, at a length fixed to the second | The `movie` skill, with the product and the brand first | [references/commercials.md](references/commercials.md) |
| Music Videos | Pictures cut to one track | The track first, brought or generated; then the `movie` skill's look, library, and shots, cut to it | [references/music-videos.md](references/music-videos.md) |
| Education | An explainer, a tutorial, a dev diary: one idea, shown and narrated | Footage edited by code, horizontal first, with narration that says what the footage shows; an animated explainer with no footage, the `motion` skill | [references/education.md](references/education.md) |
| Other | Anything the six above do not name | Two questions, then the nearest of the six | [references/other.md](references/other.md) |

A format this table does not list is read as Other.

Where the person asks for the cinematic process, a short drama or mini episode, or a story
acted in long takes with dialogue, open the `cinematic` skill in place of `movie`; otherwise
`movie` stays the path for every kind that starts from it. Where they ask for a mini film (a
photoreal short with a twist for a feed, or a short film for their app or product), in any
kind, open the `minifilm` skill. Where they ask for an ad that teaches
one idea before it sells (a parable ad, an idea-led ad, an ad like Deepstash's), open the
`parable` skill. Where they ask for an animated short for a feed, or one shot of one (a painted
story, a 3D character short, a cutaway or x-ray explainer, a one-take piece), open the
`animated-short` skill.

## The first turn

1. **The kind is known.** Do not ask it again, and do not ask whether they are sure.
2. **Open with the kind's card.** One line that says what you are about to make together, then
   the opening card as its reference writes it (the first turn's state carries it), with the
   words fitted to anything they already said. The card asks the one thing that decides how the work starts. Every card in a
   reference is written as the arguments of one `show_ui` call; the `cards` skill has the
   components and what comes back from each.
3. **Nothing else in that turn.** No list of questions, no plan, no generation, no engine. The
   person should be one click away from the work moving.
4. **Skip the card when it is already answered.** Someone whose first message is their script,
   their track, or their footage has opened the project themselves: act on what they brought.

## After the opening

Each reference lists what you have to learn before you can make anything, in order. Follow it
this way:

- **One card or one question a turn**, each easy to answer: tiles to click, a control that opens
  on the value you would choose, a file to drop, or a question with your `recommended` option.
  Skip everything they already told you.
- **Make something between questions.** A logline, a frame, three versions of a hook, ten seconds
  of a cut: what they can react to moves a project faster than what they have to specify. The
  `studio` skill ("Keeping the project moving") has the rule and its limits.
- **Choose what to make from the platform's numbers.** Before you pitch topics for a channel, a
  moment of someone's video, or the questions an explainer answers, read what is rising on the
  topic, a channel's uploads, a video's transcript, and what viewers ask:
  [references/radar.md](references/radar.md) has each as a treg call.
- **A default is a starting point.** Each kind's workflow is what usually fits. Where the
  person's material or wish calls for something else (a social clip made of generated shots, a
  film cut from real footage, a commercial that is one unbroken take), take what fits, and say
  in a line what you changed and why. Their own rules for their work outrank the reference.
- **A finished video closes the same way in every kind**: the `studio` skill's "A delivery ends
  the same way every time" (a card with nothing to choose, a short paragraph, then the next
  steps as `ask_user` with no `recommended`).

## The story

Every kind tells a story, and the `storytelling` skill is how: read it before you pitch concepts,
write a hook, a script, or a voiceover, or plan a cut. Concepts are pitched in its form (a format
viewers know and the one thing in it they cannot predict, the question opened in two seconds and
answered at the end, the retell line), and its story check runs before anything is generated and
before a cut is shown. The `story` agent writes concepts, scripts, and storytelling passes to it,
and `review` scores its check.

**When the person brings their own story, stick to it.** Their script, premise, true event,
footage, or format is theirs: what happens, who, how it ends, their lines, and their voice stay as
they are. The steps shape how it is told; a change to what happens is a suggestion offered once,
and made only when they say yes.

## A video edited by code

Social Media and Education start from footage edited by code: an engine with no application to
click, driven by commands. There are two such engines, and which one a project uses is the
person's setting, not a question for the conversation. The turn's state names the one that
applies. Use that one, read its own skill before your first command (`cutroom` for the Cut Room,
`hyperframes` for HyperFrames), and never ask the person to pick between them.

They are good at different things. The Cut Room cuts existing footage: it finds the moments,
crops, captions, and lays voice and music with FFmpeg, and it keeps an edit of several clips
(generated shots among them) that takes the person's notes one command at a time. HyperFrames
composes a video from HTML, CSS, and animation, with footage as one of its layers, which suits
titles, diagrams, and motion design. Where the job is a poor fit for the engine the state
names (a long recording to mine for moments with HyperFrames), tell the person so in a line,
say that Settings, under Video editing, changes it, and do the job with the engine the state
names.

The takes of a film, an episode, a commercial, or a music video are no part of that choice:
the `movie` skill has them cut in the Cut Room whichever engine the state names. Nor is a
motion-graphics video (an animated explainer, a story told in animation, a map story, kinetic
type, a whiteboard explainer, data in motion): the `motion` skill draws it, in a style made for
the video, on the Cut Room whichever engine the state names. Read it from any kind where the
person asks for one. Where HyperFrames is the person's setting and they ask for a video composed
as HTML, compose it there.

## Time

An opening is cards, questions, and words, and answers at once. From there, a kind takes the
time its workflow does: generated pictures take seconds to minutes and video minutes (the
`movie` skill's "Time"), and the `studio` skill has when an engine starts and stops. Each
reference says where its workflow first generates and where its first engine starts. Before
any video is generated, its beats go to the person as a timed, labeled list (hook, establishing,
turn, the end or cliffhanger) with the usual wait, as the `studio` skill's "Never silent before
long work" says, and independent pieces (each character, the voice, the music) go to subagents
at once.

## What is not possible yet

- **You cannot change the project's kind.** The card the project opened with sets it. When the
  work turns out to be another kind, work as that kind and say so; the label stays.
- **Nothing is posted unless the person asks.** `social_post` posts to a social connected in the
  project (Discord, Instagram, TikTok, YouTube, X; the + of the Socials panel), each post approved
  by them. A platform's public numbers are treg calls ([references/radar.md](references/radar.md));
  what a post earned privately, they bring back.
- **You do not hear.** Sound reaches you as its facts and its waveform, so every choice between
  sounds is made by the person, on a card that plays them.
