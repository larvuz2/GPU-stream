---
name: parable
description: Make a Parable, a vertical ad of 40 to 75 seconds (or a cut of 20 to 30) that teaches one real idea from psychology, philosophy, economics, or history through a small story over generated storybook pictures, names it as its field does, shows it in everyday life, and only then presents the person's product. Open it in a Media or Animation project when a person asks for a parable ad, a lesson-style or idea-led ad, an ad that teaches before it sells, "an ad like Deepstash's", or an explainer ad over storybook or AI-illustrated pictures. It holds the structure as a clock with its word budget, the check of the idea against its sources, the product half, the look, versions for testing, and what the platforms ask of an ad made with AI pictures and a synthetic voice; the shots are the movie skill's and the cut the cutroom skill's.
disciplines: media, animation
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Parable

A Parable is an ad that gives before it asks. For most of its length it is a small lesson: a
story or a paradox, the name of the idea behind it, the rule in one line, the idea at work in a
day the viewer knows. Then one sentence turns the lesson into a gap ("you felt this all your
life and nobody named it for you"), and the product arrives as the place that closes it. The
viewer leaves having learned something true, which is why they stayed for the ad.

It is a template, and the template is the structure: the same beats in the same order on the
same clock, one look per video, a new picture every few seconds literal to the words, one calm
voice, and captions a few words at a time. What changes from one Parable to the next is the idea,
and with it the story, the pictures, and the length. The product half is written once for a
product and reused.

The format was taken apart from a study of 18 lesson ads a reading app ran in 2026. Where this
skill is stricter than those ads, it is on purpose: of the 16 ideas checked against their
sources, nine held, and the rest were looser than the finding, carried a name or an attribution
no source was found for, or told an undocumented story as history; the product half made team
and data claims no public source was found for. A Parable made here teaches a real idea, says
who it is from, and claims for the product only what the person can stand behind.

The detail a stage needs is in a reference. Read it before that stage:

| Reference | Read it before |
|---|---|
| [references/ideas.md](references/ideas.md) | looking for the idea, and the check every idea passes before a script is written on it |
| [references/script.md](references/script.md) | writing or changing the script, the product half, or a cut of 25 seconds |
| [references/look.md](references/look.md) | the style frames, the pictures, the product in the picture, the voice, the music, and the first line on screen |
| [references/variants.md](references/variants.md) | a second or third version to test, a cutdown, and before delivery: where it runs and what each platform asks |

## When this applies

A Media project of the Commercials kind or the Social Media kind, or an Animation project, where
the person wants an ad or a sponsored post that teaches one idea before it sells: "a parable
ad", "an ad that teaches something", "like Deepstash's ads", "a lesson and then the product",
"an explainer ad with AI illustrations". The kind's opening card in the `video` skill comes
first; go on from what it learned and do not ask it again.

Not here: an ad that shows the product from its first second (the `video` skill's Commercials
reference, with the `movie` skill); an explainer that sells nothing (its Education reference); an
acted story with dialogue (the `cinematic` skill). The craft of the story (the question opened
and held, the picture test, the story check) is the `storytelling` skill's, and this skill adds
only what a Parable does on top of it.

**Generated pictures or drawn in code.** A Parable is made of generated pictures by default:
the painted, illustrated storybook look is the format. It is drawn by the `motion` skill
instead, on the Cut Room, when one of these holds, and you say which in a line:

- the person wants no generated pictures, or a look a ready-made style already is (a fable with
  people or animals is `theater` or `shadow`; a thinker's sentence is `words`; a number that
  surprises is `chart`);
- the product, a word, or a figure has to be drawn exactly (letters, a diagram, a chart with
  its source);
- the camera has to travel across one picture as the voice speaks, which an edit of stills does
  not do.

Generated pictures can also go into a `motion` scene as pieces (its pipeline's "Pictures"); the
script, the idea check, and the clock of this skill hold either way.

## The collaboration loop

Each stage goes the same way: propose with a recommendation and a reason, ask, make exactly what
was chosen, show it, record it (the plan, the library, the script in the repository where there
is one). Write in the reply what a question is about (the three ideas with their sources, the
script as a table) before you ask it, since a card shows only the question and its options.
Recommend with `ask_user`'s `recommended`, never in an option's text.

Checkpoints, always asked first:

- **The idea, with its check shown.** No script is written on an idea before the person has
  seen where it comes from and chosen it ([ideas.md](references/ideas.md), "The check").
- **The script, word for word**, with its clock and every claim about the product marked as the
  person's.
- **The look**, from style frames.
- **The voice and the music**, by ear.
- **The animatic**: the stills cut to the voice, as a glimpse, before any picture is made to
  move. Their yes is the go for the motion clips.
- **The full render**, after its glimpse.
- **Anything that would put a real person's name, face, words, or post into the ad**, and any
  claim, number, award, or credential about the product.

Keep `update_plan(items)` current with one item a stage: Brief, Idea, Script, Look, Voice and
music, Pictures, Animatic, Motion, Cut, Captions, Delivery.

## The questions to ask first

After the kind's opening, learn these in order, one a turn, skipping what the person already said:

1. **The product, as true**, on one card: the Commercials reference's product card with the
   Parable's two lengths, and a field for what the ad may say about the product beyond what it
   does. For a service or an app, leave the photo out.

   ```json
   {
     "title": "The product",
     "components": {"type": "stack", "children": [
       {"type": "field", "id": "name", "label": "What is it called?", "required": true},
       {"type": "field", "id": "promise", "label": "What does it do for the people who use it?", "lines": 2},
       {"type": "field", "id": "facts", "label": "Facts the ad may state (users, ratings, awards, who made it), each one true", "lines": 3},
       {"type": "upload", "id": "photo", "label": "A photo of it", "accept": "image", "section": "Products"},
       {"type": "upload", "id": "logo", "label": "The logo", "accept": "image", "section": "Brand"},
       {"type": "segmented", "id": "length", "label": "Length", "options": [
         {"value": 25, "label": "25 s"}, {"value": 60, "label": "60 s"}], "value": 60},
       {"type": "field", "id": "website", "label": "Your website (optional)", "placeholder": "acme.com"},
       {"type": "text", "tone": "muted", "text": "Moody reads your logo, colors, and fonts from it."}]},
     "submit": "Start the Parable",
     "waits": true
   }
   ```

   Each upload answers with the entry it made, `{"tag", "name", "kind"}`, or null. The `facts`
   are the only claims the product half may make, in the person's words; an empty field means
   the ad says what the product does and nothing about its makers or its numbers
   ([script.md](references/script.md), "The product half").

   The website field and the line under it are there only where `brand_kit` is among your
   tools; leave both out otherwise, and where the turn's state already carries a brand kit,
   which the Parable then uses without asking again. A `website` in the answer is read with
   `brand_kit` before the ideas, the kit is confirmed with the person on one card, and the
   product half, the end card, and the look are built with it (the `brand` skill). The kit's
   colors may tint the storybook palette; the logo is laid over the cut, never drawn.
2. **What it does for the viewer.** Climb the `storytelling` skill's ladder yourself to the
   value, and say it back in a line. The idea is chosen to that line.
3. **Where it runs.** Decide vertical 9:16, which is every placement this format has run in,
   and say so. Where they chose 60 seconds, ask whether it also needs a cut of 25 ("The 60, then
   a 25 from it" is the recommendation for any paid placement).
4. **The idea**: three candidates with their sources ([ideas.md](references/ideas.md)).

Decide yourself and report: the hook's shape, where the name is placed, the picture count, the
caption style, the music's level, file names, and tags.

## The workflow

A Parable rides on skills that already hold every command it needs. This table is the order and
where each step's commands are; read the named reference at the step, not before.

| Stage | What is made | Where the commands are | First engine |
|---|---|---|---|
| 1. Brief | The product, its ladder, what is true about it, the length | The product card above; the `video` skill's Commercials reference for the product's library entry | None |
| 2. Idea | Three ideas that make the product the answer, each with its sources and a status | [ideas.md](references/ideas.md); hand `research` the hunt | None |
| 3. Script | The script on the clock, its story check and idea check | [script.md](references/script.md); the `storytelling` skill's story check; `story` may draft, `review` scores | None |
| 4. Look | Three style frames of the first picture; the style line kept as `@look` | [look.md](references/look.md); the `movie` skill's prompting.md and library.md for the calls; `art-direction` may make the frames | None |
| 5. Voice and music | Three voices reading the hook; the narration in parts; two or three beds | [look.md](references/look.md), "The voice" and "The music"; `sound` makes them with `generate_audio` | None |
| 6. Pictures | One still a clause, the recurring figure and the product as library entries | [look.md](references/look.md); the `movie` skill's library.md (entries, references) and prompting.md (a still's prompt) | None |
| 7. Animatic | The stills cut to the laid voice, shown as a glimpse | The `cutroom` skill: commands.md (`narrate`, `vo_master`, `words`), editing.md (an edit) | The Cut Room, `cpu` |
| 8. Motion | A short silent clip of each picture that moves | The `movie` skill's shots.md (the call, the tests); `animation` runs a batch | Stop the Cut Room while these generate |
| 9. Cut | The clips replace the stills; dissolves; voice, music, end card; the render | The `cutroom` skill's editing.md | The Cut Room |
| 10. Captions and first line | Word captions with the spoken word marked, the first line on screen, the check | The `cutroom` skill's editing.md, "What it does not do" (`moments`, then `cut --layout fill`), and commands.md for `cut` | The Cut Room |
| 11. Delivery | The video, the words of the post, the AI disclosure each platform needs, the versions to test | [variants.md](references/variants.md); the `studio` skill's delivery | Stop the Cut Room |

What each stage adds to the skill it rides on:

- **Stage 3.** Write the narration as the person will hear it and show it as a table: each line,
  its beat, its seconds on the clock, and the picture it names. The idea check's rows sit under
  it ([ideas.md](references/ideas.md)).
- **Stage 6.** The script's table already has a picture a clause: generate each still at 9:16
  with the style line and, in its references, only the recurring figure's tag and, from the
  turn on, the product's. Show
  them as one sheet before anything is cut ([Show your work](#show-your-work)).
- **Stage 7.** The voice is laid first and its word times set every picture's length: each
  still runs from the first word of its clause to the first word of the next. The edit is made
  at `size 1080x1920` with every picture filling the frame (`set all --fill`), so the glimpse
  is the video as it will look, only still. A Parable that stays a slideshow of stills is a
  real option for a cut of 25 seconds; say what it gives up.
- **Stage 8.** Before the batch, test two stills in motion, the first and one with the product,
  as the `movie` skill's tests are run: does the picture stay itself when it moves? Each clip
  is silent (`audio: false`), 4 or 5 seconds, 9:16, with a small physical action the line
  names (a hand passes a key, a figure turns to the window), never a new scene.
- **Stage 9.** `replace` each still with its clip, keeping its place and length; join the
  pictures with short dissolves (a third to half a second), mute the clips' own sound, lay the
  voice and the music, and end on the real logo's file as a clip. A dissolve overlaps two clips
  and makes the edit that much shorter while the voice keeps its time, so lengthen the clip
  before each dissolve by the dissolve's length, and read `show` against the word times before
  the glimpse: no picture may run ahead of the word it shows.
- **Stage 10.** The edit's render becomes footage for the vertical cutter, which burns in word
  captions (three words at most, capitals, the spoken word yellow) and the first line on screen
  in its white box for the whole video (`--hook` with `--hook-secs 0`). Read the captions'
  file it writes against the script before you show the cut: a name or a term heard wrong is
  fixed before anyone sees it ([What is not possible yet](#what-is-not-possible-yet)).

## Taste

- **The lesson is the gift, so it is true and complete without the product.** A viewer who
  stops before the turn still leaves with a real idea and where it comes from. An idea bent to
  sell is a worse lesson and a worse ad.
- **The product arrives after the turn, past the middle.** The measured ads heard it at a median
  of 56% of their length. That is the format, and it breaks the Commercials reference's rule
  that the product has appeared by the halfway point: say so to the person once, with its cost
  (a viewer who leaves early never hears the brand) and the answer to it (the first line on
  screen is in the brand's voice from the first frame).
- **The lesson sets the length; the product half does not move.** A longer story makes a longer
  ad. The product half is written once and stays about the same whatever comes before it.
- **One look a video, one voice a video, one idea a video.** A second idea is a second ad.
- **Every picture is the noun of its sentence.** "Bread every day" is a heap of loaves; "for a
  month" is a calendar crossed off. An abstract line gets one plain emblem, used once.
- **The product inherits the lesson's words**, not its authority by claim: the nouns the lesson
  used come back in the product's sentence, and nothing about who made it or how many use it is
  said unless the person gave it and it is true.
- **Nothing poses as someone else.** No borrowed social post, no platform's interface, no
  verification mark, no real person's name, face, or voice standing in for an endorsement
  ([look.md](references/look.md), "The first line on screen").

## Time

The brief, the idea, and the script are conversation and research: minutes. A style frame and
each still take seconds to a minute; twenty stills, handed to subagents in batches, a few
minutes. The voice and the music take a minute or two each. The Cut Room starts at the
animatic (under ten seconds to start); laying the voice and its word times take seconds, and an
edit's glimpse seconds more. Each motion clip takes from about two minutes, so a Parable of 60
seconds, about twenty clips, is a batch of subagents and tens of minutes: say so before it
starts, stop the Cut Room while it runs, and start it again when the clips are in. The full
render of the edit takes under a minute; the vertical cutter's pass and its check take several
minutes for 60 seconds and run as jobs, as the `cutroom` skill says.

## What is not possible yet

- **No morph from one picture into the next.** The ads this format comes from melt each
  picture into the next. `generate_video` takes no first and last frame, so no recipe here makes
  one; the dissolve between clips stands in for it. Where the person wants the morph itself,
  `fal_models` may list an endpoint that takes two frames: read it with `fal_model` and say what
  it takes before you promise anything (the `studio` skill's generation.md).
- **A clip made from a still does not start on that exact still.** On the `standard` model the
  still is a reference, not the first frame, so a clip may reframe or redraw it. The two tests of
  stage 8 show how far; where it drifts, keep that picture still.
- **A still in the edit does not move.** `--zoom` is one framing held for the whole clip; a
  camera that travels across a picture is the `motion` skill's.
- **The idea's name is not lettered by the image model.** Generated letters are unreliable: the
  name is said, captioned, and, where it should stand as a sign, a line of text on that clip in
  the edit.
- **Captions come from a transcript of the voice.** `cut` can be given the lines written out
  (`--lines`, commands.md), but whether written lines keep the word-by-word highlight has not
  been tried here. Where a word is heard wrong, try it on a glimpse and look before you promise
  it; failing that, write the word in the spoken text the way it sounds so it is heard right.
- **The music is one level under the voice.** A swell when the product arrives is asked of the
  music itself, or laid as a second, fuller cue from the turn's second (`sound ... --as music
  --offset`); the person judges by ear whether the two sit together.
- **Nothing is laid over the whole picture but the cutter's first line.** A card, a logo in a
  corner, or the product's real screen over a painted phone is picture over picture, which is
  FilmCraft's (the `cutroom` skill's hand-off).
- **No tool runs the ad or sets a platform's AI label.** The person places the ad and switches
  the label on in the ads manager; you hand them the file, the words, and what to switch on
  ([variants.md](references/variants.md)).
- **You do not hear.** The voice, the music, and how a name is said are the person's to judge.

## Hand-offs

- **In.** The product's photo, the logo's file, a screenshot of the product's real screen, and
  any review or post the person owns arrive through the product card's uploads or as attached
  files, each a library entry. A real logo and a real screen are used as their files, never
  redrawn.
- **Out.** The finished Parable is the vertical cutter's MP4, 1080 by 1920 at 30 frames a
  second, H.264 with AAC at -14 LUFS. Kept in the library on the person's yes, under Videos.
- **To FilmCraft**, through the `cutroom` skill's hand-off, only for what is picture over
  picture: the real screen laid into a painted phone, a logo over a shot.

## Show your work

- The three ideas and their check as a table in the reply, before the question.
- The script as a table (line, beat, seconds, picture) in the reply, before the question.
- The style frames on one `pick` card, each option its picture (the `cards` skill, "A pick among
  candidates"), with your recommendation in the line before it.
- The voices and the beds on cards whose tiles play (the `cards` skill, "Sounds, compared by
  ear").
- The stills as the edit's sheet with `look: true` and `step: true`, then the animatic as a
  glimpse with no `version`.
- Each motion test, as it lands.
- The finished Parable with a `version`, the words of the post beside it, and what to listen
  for. Then close as the `studio` skill's "A delivery ends the same way every time" says, with
  the versions to test among the next steps.
