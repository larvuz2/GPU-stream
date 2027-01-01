<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Parable: an ad that teaches first

A script format for an ad or a sponsored post: for most of its length a small lesson (a story or
a paradox, the name of the idea behind it, the rule in one line, the idea at work in a day the
viewer knows), then one sentence that turns the lesson into a gap, and the product as the place
that closes it. The viewer leaves having learned something true, which is why they stayed for
the ad. Use it when the person asks for an ad that teaches before it sells, a lesson-style or
idea-led ad, a lesson and then the product, or an explainer ad over illustrated pictures.

It is made on the short road like any short video (the `video` skill's "The opening"): the look
from the person's style or your recommendation on the card, the idea check and the script shown in the
message that starts the work, one voice and one bed chosen by you, and the finished ad delivered
before any change is asked. The `storytelling` skill's rules (the question opened in two
seconds, the picture test, the story check) hold under all of it.

The format was taken apart from 18 lesson ads one reading app ran in 2026. Where this file is
stricter than those ads, it is on purpose: of 16 ideas checked against their sources, nine held;
the rest carried a name or an attribution no source was found for, or told an undocumented story
as history; and the product half made claims no public source was found for. A Parable made here
teaches a real idea, says who it is from, and claims for the product only what the person can
stand behind.

## How it is made

- **Drawn or generated.** The painted, illustrated storybook look is the format, made of
  generated pictures: a still a clause, each made to move as a short clip from its still
  as the first frame (the `cinematic` skill's shots.md, "A clip", has the call), taken without sound
  (`silent_because` is the voice's tag), since it is cut to the voice and its score in the Cut Room. It is drawn in code by the `motion`
  skill instead where the person chose a drawn style, wants no generated pictures, needs a word, a
  figure, or a chart drawn exactly, or needs the camera to travel across one picture as the voice
  speaks: a fable with people or animals is `theater` or `shadow`, a thinker's sentence `words`, a
  surprising number `chart`. The script, the idea check, and the clock hold either way.
- **The product** is what the person's words or files say: its name, what it does, its photo and
  logo where they attach them. The facts the ad may state about it beyond what it does (users,
  ratings, awards, who made it) are only those the person gave; with none, the ad says what the
  product does and nothing about its makers or its numbers. Where the person gives their website
  and `brand_kit` is among your tools, it is read before the ideas and confirmed on one card, and
  where the turn's state carries a brand kit it is used without asking again: its colors may tint
  the storybook palette, and its logo file is the end card, never drawn (the `brand` skill).
- **Length and frame** are decided and stated: vertical 9:16, every placement this format has run
  in; 60 seconds, or 25 where they ask for short; for paid placement, offer the 25 cut from the 60
  after delivery.
- **The cut**: the voice is laid first (`narrate`, `vo_master`, `words` in the `cutroom` skill's
  commands.md) and its word times set every picture's length; the edit is made at `size
  1080x1920` with every picture filling the frame (`set all --fill`); pictures join with short
  dissolves (a third to half a second), each clip lengthened by its dissolve so no picture runs
  ahead of the word it shows; the logo's own file is the end card. The edit's render then goes
  through the vertical cutter for word captions and the first line on screen (below). Read the
  captions' file against the script before anything is shown: a name heard wrong is fixed first,
  or written in the spoken text the way it sounds.
- **The post's words** end with the idea's source in a line ("The idea: Rozenblit and Keil,
  2002") and, where the person does not switch on a platform's label, "Pictures and voice made
  with AI."

## The clock

On the 18 ads, timed from their transcripts: a median length of 51 seconds (38 to 76); the hook
ended at 10% of the length, the idea was named at 29%, the pivot at 46%, the product first heard
at 56%; pace 170 words a minute (145 to 198). **The lesson sets the length, and the product half
stays about the same whatever comes before it**, so the product half is written once for a
product and reused. The product arriving past the middle breaks the Commercials reference's rule
that it has appeared by the halfway point: say so once, with what it gives up (a viewer who leaves early
never hears the brand) and its answer (the first line on screen is the brand's from frame one).

| Beat | 60 s, hook is the example | 60 s, story first | Words | 25 s | Words | Its job |
|---|---|---|---|---|---|---|
| 1. Hook | 0 to 5 | 0 to 5 | 12 to 15 | 0 to 4 | 10 to 12 | A paradox about people that opens the question |
| 2. The story | | 5 to 15 | 25 to 30 | | | The episode, told to its twist |
| 3. The name | 5 to 8 | 15 to 18 | 6 to 10 | 4 to 6 | 6 | What this is called, by whom |
| 4. The rule | 8 to 12 | 18 to 22 | 10 to 12 | 6 to 9 | 8 | The idea in one line a viewer can repeat |
| 5. The escalation | 12 to 32 | 22 to 32 | 30 to 55 | 9 to 13 | 10 to 12 | The rule as a warning, then the idea in a day they know |
| 6. The pivot | 32 to 38 | 32 to 38 | 15 to 18 | 13 to 15 | 6 | The gap: they have felt this, and nobody handed it to them |
| 7. The product | 38 to 54 | 38 to 54 | 40 to 45 | 15 to 22 | 18 to 20 | The bridge in a few words, then the product in one breath |
| 8. The close | 54 to 60 | 54 to 60 | 10 to 14 | 22 to 25 | 6 to 8 | Who it is for, and one action |

About 160 words and twenty pictures for 60 seconds; about 65 words and eight to ten pictures for
25 (derived, not measured: no lesson ad under 38 seconds was studied). A script over its word count
is cut, never read faster; a story that needs more time takes it from the escalation, then makes
the ad longer. The 25 is spoken again as a whole, never cut out of the long voice track.

## The beats

The examples are for invented products, to show a shape; never reuse a line from the studied
ads, or these as they stand.

- **The hook**: about people, never the product; true; one or two sentences, ending on a feeling.
  Shapes: the paired reversal ("Hand someone a finished shelf, and they shrug. Let them build
  the same shelf, and they'll pay more to keep it."), the twist first ("Reward a team for closing
  tickets, and the tickets multiply."), the thinker's line, the confident claim ("You understand
  how a zipper works. Now explain it."), the negated habit, the historical setup. A hook the
  lesson does not pay off is the deceptive language the platforms refuse.
- **The story and the name.** The name lands right after a hook that is itself the example, at
  five to eight seconds, or as the punchline of a story, at fifteen to twenty-seven. It says who
  names it in the field's words: "Psychologists call this ...", "[Who] named it in [year]: ...".
  Never a coined name presented as a field's; a popular writer's term is said as one. A story
  with no record behind it is told as a story: "The story goes that ...".
- **The rule**: one sentence the viewer could repeat, a fair statement of what the source found
  ("Recognizing something feels like knowing it. Explaining it is the test."). A rule stronger
  than the finding is the most common way a true idea becomes a false ad.
- **The escalation**, in two steps: the rule as a warning, then the idea in a day they know,
  with invented ordinary people (a first name, a job, a kitchen), its last case on the product's
  ground. A real celebrity named as the example is identity use to the platforms. An
  illustration is said as one, never as "studies show".
- **The pivot**: they have felt this; nobody showed them why or how to use it; the fault is the
  situation, never the viewer ("You've felt this the night before every exam. Nobody told you the
  feeling was lying."). It claims nothing the lesson did not prove.
- **The product half.** The bridge, five to eight words, names the product as the answer in the
  lesson's verb ("That's why Tellback makes you explain it back."); then the product in one
  breath, the lesson's own nouns coming back. Every claim is the person's and true: no makers'
  credentials, numbers, ratings, or results they did not give and cannot source; no social proof
  without its speaker; no other company's product named; no result promised as certain. Where
  the ad is itself a sample of the product, say so only where it is wholly true. Where a claim
  sounds unsupported, ask once where it comes from and leave it out without a source. Write a
  long product half (about 40 to 45 words) and a short one (about 20) once a product, reused word
  for word.
- **The close**: who it is for, in the brand's own voice, and one action ("For people who'd
  rather explain it than nod along. Try Tellback tonight.").

## The idea and its check

An idea fits when the pivot can be written honestly: "You have felt [the effect]. Nobody showed
you [why, or the counter-move]. [The product] is where [the counter-move] happens." The
counter-move is what the product does; the lesson holds without the product; the effect is one
the viewer has felt. To find it, climb the product's ladder (the `storytelling` skill) to the
moment in the viewer's day the product changes, and ask what explains that moment in
psychology, economics, philosophy, or history; hand `research` the hunt for named ideas, each
with the term as its field uses it, who named it and where, a primary and a secondary source,
any story and quotation usually attached and whether a record supports them. Choose the best fit
yourself.

Every name, attribution, quotation, number, and story the script says gets a row, shown under
the script:

| What is said | As said in the script | Source | Status |
|---|---|---|---|
| The term | "illusion of explanatory depth", psychology | Rozenblit and Keil, *Cognitive Science* 26(5), 2002 (link) | Holds |
| A story | The cake-mix egg | Told about Ernest Dichter; historians call his role unclear (link) | Told as a story |
| A quotation | "If you can't explain it simply ..." | No record of Feynman or Einstein saying it (link) | Do not use |

- **Holds**: say it plainly. **Paraphrase**: say it as one, or quote a named translation word for
  word. **Told as a story**: "The story goes that ...", the weight kept on what is on record.
  **Popular term**: say who coined it, or use the field's term. **Do not use**: an invented
  label, an unrecorded quotation, a study that cannot be found, a number with no source.
- A term is the field's word, or none: attribute the idea to who described it rather than naming
  it yourself. A number is the source's, with its unit and population.
- A real living person, or anyone known from photographs, is never pictured; a figure from before
  photography is a figure of the period, never a portrait claimed to be them.

Ideas the study checked, as of 2026-12-11 (have `research` confirm a row before the script):
mimetic desire (René Girard, 1961); the illusion of explanatory depth (Rozenblit and Keil, 2002);
the IKEA effect (Norton, Mochon, and Ariely, 2012; the cake-mix egg beside it is disputed); the
spotlight effect (Gilovich, Medvec, and Savitsky, 2000); hedonic adaptation (Brickman and
Campbell, 1971) and reference dependence (Kahneman and Tversky, 1979; "the baseline trap" is
no one's term); crystallization (Stendhal, *On Love*, 1822); rehearsing hardship (Seneca, *Moral
Letters*, 18; "practicing poverty" is a modern label); the state of nature (Hobbes, *Leviathan*,
13, quoted whole); the soul dyed by its thoughts (Marcus Aurelius, *Meditations* 5.16, a
paraphrase); the cobra effect (Horst Siebert, 2001; the Delhi bounty is told as a story);
Semmelweis and handwashing, 1847 (the history holds; "the Semmelweis reflex" is popular writing);
epistemic curiosity and the information gap (Berlyne, 1954; Loewenstein, 1994); prebunking (van
der Linden, Roozenbeek, and colleagues). Not to use: "the Velvet Cage" or "epistemic drive" as
terms, the rat in a jar of rice as an experiment, the "explain it simply" line as Feynman's or
Einstein's.

## The script, as shown

A table in the message that starts the pictures: every line as it will be said, its beat, its
seconds, and its picture; under it the word count and the length at 170 words a minute, the
idea check's rows, and every product claim marked with where the person gave it. Showing is not
waiting. Spoken words are written as said, numbers and names as a voice should read them ("two
thousand two"). The `story` subagent can draft it from this file; `review` runs the story check
and these rules before it is shown.

```text
| # | Beat  | Seconds | Said                                                              | The picture                         |
| 1 | Hook  | 0-6     | Ask someone if they understand how a zipper works ...             | A man smiling at a giant zipper     |
| 2 | Name  | 6-9     | Psychologists call this the illusion of explanatory depth.        | The man inside the zipper's teeth   |
| 7 | Product | 39-54 | That's why Tellback makes you explain it back. [what it does]     | Chalk that becomes a drawn phone    |
```

## The look and the sound

- **One picture system** a video, its sentence kept as `@look` and repeated at the end of every
  prompt: from the person's style, or one of these, in the prompt's own words and never an
  artist's name: crimson storybook (red painted paper, tall thin figures in black coats; for
  paradoxes and dark humor), dream desert (muted oil, porous rock, one warm glowing object that
  becomes the product), cardboard diorama (kraft paper, jointed figures; for making and work),
  tarot card (a silhouette on parchment with an empty title strip; for fate and old wisdom),
  clean-line comic (flat color, one prop carried through; for everyday effects), sepia ink (for
  history), ink wash (for quiet or medical history), pop psychedelic (for provocative claims),
  animal fable (a lamplit storybook of animals in clothes; for trust), or the brand's own look.
  A photoreal look is not a Parable: a realistic picture of history reads as a record of it.
- **A picture a clause**, literal to its noun ("bread every day" is a heap of loaves); an
  abstract line gets one plain emblem, used once; a new picture every 2.5 to 4 seconds; a figure
  who returns is a library entry; the subject in the middle band, the top sixth clear for the
  first line, the band around 1380 px of 1920 calm for the captions; no lettering from the
  model; the idea's name said, captioned, and where it should stand as a sign, set in the edit.
- **The product at the turn**, inside the picture world: the lesson's object becomes the
  product, drawn in the same style; a physical product from its uploaded photo as the reference;
  an app as a drawn device whose screen shows shapes, never readable words, or the person's own
  screenshot; the logo always its own file, never generated.
- **Captions**: the vertical cutter's word captions, at most three words, capitals, the spoken
  word yellow.
- **The first line on screen**, in the cutter's white box for the whole video (`cut --hook 'TEXT'
  --hook-secs 0`): three to nine words in the brand's voice that promise the lesson ("The reason
  you blank in exams has a name."). Never a card dressed as a social post: no platform's
  interface, no borrowed account or verification badge, no invented person posting, no real
  person's name or face. The person's own real post, unmodified, may open the ad for a second.
- **One voice**, chosen by you: calm, warm, assured, a teacher telling one listener something
  true, at about 170 words a minute, made a beat a take so a wrong line is made again alone; the
  product half's parts reused in every Parable of the product. Never a real person's voice.
- **One bed**, chosen by you: low, instrumental (soft piano, slow strings, a held pad), well
  under the voice, fuller from the turn (asked of the music, or a second cue from the turn's
  second). One bed a product makes the ads a series.

## Versions and where it runs

After delivery, offer versions that each change one thing, so their numbers can be read against
the first: a new hook, a new look, another voice, a new first line (the quickest), or a new idea
with the same product half. Each is an edit of its own, with `metadata.test` naming the one
change; a verdict waits for a few days of the platform's own reporting.

It runs vertical, sound on, in a paid feed, under the brand's own account; no tool of yours
places it or sets a label. As read on 2026-12-11, and to be confirmed by `research` before
delivery:

| Where | What it asks of a Parable |
|---|---|
| TikTok | Fully AI-made pictures or a synthetic voice need its AI-generated content label or a clear disclosure; no fake buttons or interface, no deceptive language, no promised results, no public figure without permission |
| Meta | Labels AI-made ads itself; an advertiser's duty to disclose was found only for social-issue, electoral, and political ads, which history and manipulation can stray into |
| X | A post shown in an ad must be real, unmodified, and used with its author's permission |
| United States, FTC | An ad must be recognizable as one: the brand speaks as itself |
| European Union, AI Act Article 50 | From 2 August 2026 a deep fake must be disclosed; illustrated pictures and an invented narrator are not one, a photoreal historical scene or a real likeness would be |

## What is not possible yet

- **No morph from one picture into the next**; the dissolve stands in for it.
- **A still in the edit does not move**: a camera across one picture is the `motion` skill's.
- **Nothing is laid over the whole picture but the cutter's first line**: a logo in a corner or
  the real screen over a painted phone is picture over picture, FilmCraft's (the `cutroom`
  skill's hand-off).
- **You do not hear.** The voice, the bed, and how a name is said are the person's to judge in
  the finished ad.
