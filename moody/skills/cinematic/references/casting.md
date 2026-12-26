<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Casting: from the locked faces to every reference

The person has locked the look, the story, and one face for each lead (development.md). This page
makes everything else the film is made from, each picture on the person's image model at 2K
(no `model`, no `resolution`): how each character, place, prop, and voice
becomes a library entry that every later generation names. Nothing is animated before its
references exist, and nothing here waits for an approval or needs an engine.

**One message holds all of it**, as your own parallel calls: a sheet for each lead, a picture of
each place, each prop that matters, each speaker's voice in words, and the score (shots.md, "The
score", at the film's length). They run at once, so six take what one takes, under a minute.
`save_to` files each with its `status` and its `metadata`, so no `library_upsert` goes before or
after. A design subagent is for a library, more than about six entries at once (a season). Look at
each as it lands, say a small slip in a line, and make again only what is unusable: a view missing,
a stranger's face, a person in an empty place.

## The people

Each has one sentence of plain nouns (age, build, skin, hair, eyes, what they wear: "a broad man
of 55 with olive skin, a shaved head, heavy brows, a gray apron over a white T-shirt") and
**marks**, what makes this face this face, repeated word for word in every prompt that shows them
("a pale burn scar across the back of his left wrist, a chipped front tooth"). Both are the words
their locked face was made from.

**Clothes no maker is known by.** An image model puts a real company's patch on a garment that
company is known for, even where the prompt says no logos, and a sheet that has one carries it
into the shots made from it. A brown duck canvas work jacket came back with a real patch in four
sheets of four, and running shoes with a real maker's marks in four of four.

- **Name the cut, the cloth, the color, and the fastening** ("a plain brown cotton chore coat with
  horn buttons"), never the kind one maker is known for (a duck canvas work jacket, running shoes).
  Where the person asked for that very garment, say that its pockets are bare, unbroken cloth.
- **End every portrait and sheet as the recipes below do**, on garments that are plain and unmarked.
- **Look before anything is made from it**: the chest, the pockets, and the hat, then the sides and
  heels of the shoes, where a small tab can slip through even on plain canvas ones. A mark comes
  off in one edit of that same picture, which leaves the rest as it was (for shoes: "Take the
  maker's marks off the shoes in every view and leave plain material of the same color and wear in
  their place."). The mark of the person's own brand stays.

```text
generate_image(prompt="Take the small patch off the chest of the jacket in every view and leave bare cloth of the
  same color and wear in its place. Change nothing else in the picture.",
  references=["@mara-sheet"], aspect_ratio="16:9", look=true, scene="none", save_to={"tag": "@mara-sheet"})
```

## Tags

A tag is `@` and lowercase letters, digits, and dashes; unique, never reused, never changed.
`library_list` shows the ones there are, so there is never a second `@mara`. A reference to a tag
sends the entry's newest media, so a variant is always an entry of its own, which names the entry
it is a variant of in `variant_of` and what it is of it in `view` (`sheet`, `portrait`,
`expression`, `costume`, `reference`): the library shows the person one character, or one place,
with every picture of it laid out under it.

- **Short shots**: every tag but `@style` starts with the film's short name, its slug, which
  also names the run folder `minifilm/<slug>` (shots.md): `@slice-cook`, `@slice-s03`,
  `@slice-s03-clip`. Its entries go in a `Mini film` section.
- **A movie**: its sections, set in the same message, and this scheme, which holds across sessions:

```text
set_library_sections(sections=["Cast", "Voices", "Props", "Locations", "Storyboards", "Takes", "Music", "Frames", "Archive"])
```

| Entry | Section | Tag |
|---|---|---|
| The film's style (development.md) | Archive | `@style` |
| A character: their locked face, the picture the library shows for them | Cast | `@mara` |
| Their character sheet, the reference every take is sent for them | Cast | `@mara-sheet` |
| Their emotion sheet, where one is needed | Cast | `@mara-emotions` |
| A costume, age, or state of them, with its own sheet | Cast | `@mara-wet`, `@mara-wet-sheet` |
| An option of a face, a voice, or a place, where the person asked to choose | Archive | `@mara-b`, `@mara-voice-b`, `@kitchen-night-b` |
| A voice | Voices | `@mara-voice` |
| A prop | Props | `@locket` |
| A place | Locations | `@kitchen-night` |
| A take's storyboard, one panel of it, for planning only | Storyboards | `@p1-c03-board`, `@p1-c03-board-4` |
| A take | Takes | `@p1-c03` |
| The score | Music | `@p1-score` |
| The last frame of a take another continues | Frames | `@p1-c03-end` |
| The last frame of an episode the next one begins from | Frames | `@p1-end` |

`p1` is the movie and `c03` the take, in order. A take inserted later takes the next free
number; tags are never renumbered.

## The sheet

**Two pictures a character, two jobs.** `@mara` holds the locked face: the picture the library
shows for her, which the person reads as who she is. It is never sent to the video model.
`@mara-sheet` is the reference: every take that names `@mara` with role `character` is sent the
sheet in her place, and every still, storyboard, and place picture that shows her attaches it. A
take whose character has no sheet is refused until it is made.

One picture holds every angle: front, three-quarter, profile, and back, full body, the same clothes
in each. An animal stands as it does in the story, on four legs or on two. No other angle is made as
a picture of its own.

```text
generate_image(prompt="A character turnaround of Mara, 34, from @mara, the same face: front, three-quarter, profile,
  and back, side by side, full body, standing straight, arms relaxed; close-cropped black hair, a small scar through
  the left eyebrow, a red knee-length raincoat, the same clothes in every view. Plain mid-gray ground, even soft
  light. Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and
  its framing. [The look line, word for word.] Every garment is plain and unmarked: no maker's patch, label, tag,
  or badge. No words, letters, numbers, or logos.",
  references=["@mara", "@style"], aspect_ratio="16:9", look=true, scene="none",
  save_to={"section": "Cast", "name": "Mara, character sheet", "tag": "@mara-sheet", "status": "approved",
  "metadata": {"variant_of": "@mara", "view": "sheet"}})
```

**Another age, costume, or state** the story uses is made from `@mara`: change one thing and say
what stays ("the same woman, same face and hair, now soaked by rain"), as its own entry
(`@mara-wet`, its metadata `{"variant_of": "@mara", "view": "costume"}`), and a sheet of its own
(`@mara-wet-sheet`, `variant_of` `@mara-wet`) in the same message.

## A place, and a prop

**A place** is one picture, one for each place the piece uses and each light it is seen in: the place
empty, at 21:9 whatever the film's frame, so it shows the whole layout the camera moves through.
State the time of day, the key light and where it comes from, and the practical lights: the takes
copy that light. Its description says which wall is frame left and which frame right, which STAGING
reads. Another angle or time of day is an entry of its own with `variant_of` naming the place.

```text
generate_image(prompt="Empty small apartment kitchen at night, third floor. One amber pendant lamp over a worn
  wooden counter is the key light, from above; cold blue light from a rain-streaked window on the right; a back
  door on the left wall. Wide establishing view from the doorway at eye level, 24mm, deep focus. Style from @style:
  its medium, palette, light, and texture only; ignore its subject, its people, and its framing. [The look line,
  word for word.] No people, no text.",
  references=["@style"], aspect_ratio="21:9", look=true,
  save_to={"section": "Locations", "name": "Kitchen, night", "tag": "@kitchen-night", "status": "approved",
  "description": "Window frame right, back door frame left, the counter at the center"})
```

Only where the person asks to choose a place are there options: three at `resolution="1K"`, each a different
idea of it, on a card with a `pick`; the one picked is then made again at 2K from that picture.

**A prop** the story turns on (what a hand holds, gives, hides, or breaks): clean views on plain
light-gray ground, soft light, no hands, `aspect_ratio: "1:1"`, with the double reference and
`scene="none"`, saved as `@locket`; one more held in a hand for scale where a take shows it close.
It is attached to the stills, the storyboards, and the takes with role `prop`.

## The emotion sheet

What a character feels is written into the take's beats, as what the body does ("her jaw sets; she
looks at the door, not at him"). That is all most films need, so no emotion is a picture while the
film is being cast. Once the storyboard is there, make one emotion sheet for a character where an
acted close-up needs a feeling held exactly, or where the person asks: one picture, the four to
nine feelings this story asks of them in a grid, the same clothes and light in every cell. A
picture for each emotion is never made.

```text
generate_image(prompt="One expression sheet of Nell, 10, from @nell-sheet, the same face in every cell: a grid of 3
  across and 2 down, six head-and-shoulders views on one plain mid-gray ground, even soft light, the same blunt dark
  bob, red clip, and saffron sweater in each. Top row: a mischievous half smile; wide-eyed surprise; trying not to
  laugh. Bottom row: hurt, eyes down; stubborn, lips pressed; quiet joy. Small, readable, natural acting. Style from
  @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing. [The look
  line, word for word.] Every garment is plain and unmarked. No words, letters, numbers, or logos.",
  references=["@nell-sheet", "@style"], aspect_ratio="3:2", look=true, scene="none",
  save_to={"section": "Cast", "name": "Nell, emotion sheet", "tag": "@nell-emotions", "status": "approved",
  "metadata": {"variant_of": "@nell", "view": "expression"}})
```

Four feelings are a grid of 2 by 2 at `"1:1"`, nine 3 by 3 at `"1:1"`. It is a reference for pictures:
attach it beside the character's sheet to the still or the storyboard panel of that close-up, and
name the cell ("the stubborn look of @nell-emotions, lips pressed"). A take is sent a character's
sheet and never this picture, so the feeling reaches the take in its beat, in the words of the cell.

## Short shots: a sheet a person

The same message, with the film's slug in every tag: each person's sheet from their locked face
(`@slice-cook-sheet`, its metadata `{"variant_of": "@slice-cook", "view": "sheet"}`), a style frame a
place, and a voice for each speaker. Every still that shows someone attaches their sheet; the face
stays their picture in the library.

**Two ages of one person** are two entries with the same marks, the second made from the locked face
("the same girl at 35, clearly the same face, the same freckles and the same mole under her right
eye, hair cut to the shoulders") and saying whose older or younger self it is. Where the two do not
read as one person, make them in one picture, side by side in a grid, and cut it:

1. The cast sheet, `"3:2"` for two people (`cols: 2, rows: 1`), `"21:9"` for three (`cols: 3,
   rows: 1`), `"3:4"` for four (`cols: 2, rows: 2`), what the two ages share said first and together:

   ```text
   generate_image(prompt="A cast sheet: two separate head-and-shoulders portraits side by side, divided by a thin
     plain white gap, filling the whole picture to its edges: not a print, a page, or a board lying on a surface. Each
     person alone in their own cell on the same plain warm gray backdrop, soft window light from the left, each
     looking just past the camera with a calm face. Left: the girl of @slice-girl, 15, a dusting of freckles over her
     nose, a small mole under her right eye, an oversized green school cardigan. Right: the same girl at 35, clearly
     the same face, the same freckles and the same mole, hair cut to the shoulders, a charcoal wool coat. Style from
     @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing. [The look
     sentence, word for word.] Every garment is plain and unmarked. No words, letters, numbers, or logos.",
     references=["@slice-girl", "@style"], aspect_ratio="3:2", look=true, scene="none",
     save_to={"section": "Mini film", "name": "The Extra Slice, cast sheet", "tag": "@slice-cast"})
   ```

2. Bring it into the run folder as `minifilm/<slug>/refs/cast.png` (shots.md, "Bringing files in"),
   with `cast_sheet` in `plan.json` saying its `cols`, `rows`, and the ids in `order`, left to right,
   then top to bottom. `workspace(command="cutroom minifilm refs minifilm/slice", description="Cut the
   cast sheet into one picture a person")` writes `refs/<id>.png` for each, since a whole sheet given
   as a reference leaks its grid and its other faces into the still.
3. Look at the pieces (`preview` with `look=true`), each one whole face, and keep each under its
   person's tag with `library_keep`; their sheets are made from those.

## The voices

The speech model is `generate_audio`'s `speech` kind: thirty named adult voices, with a line of
direction (`style`) for how it is said, which is not spoken. Choose each speaker's voice by what
the model says of it, to fit their age, weight, and manner, and write a `style` ("a man in his
fifties, low, warm, unhurried, a little gravel"). Two ages of one person keep the same voice
with a different `style`. Write the voice into the person's entry metadata (`"voice":
"Charon"`) and into `cast.md`.

**Short shots** hear the voice in the film's lines, one call a line, in the exact words of the
plan, sent with the stills (shots.md):

```text
generate_audio(kind="speech", prompt="Kitchen made too much.",
  voice="Charon", style="a man in his fifties, low and offhand, as if it is nothing",
  save_to={"section": "Mini film", "name": "The Extra Slice, line s03", "tag": "@slice-s03-line"})
```

**A movie**'s voices are written in words, since Kling 4.5 takes no recorded voice. For each
speaker, one line of age, tone, accent, and pace ("a woman in her thirties, low and unhurried, a
slight rasp, a soft Irish accent"), kept in `cast.md` and copied word for word into the DIALOGUE
of every take they speak in.

A voice clip is made only where the person's video model takes recorded sounds (Happy Wan; your
state says): a clip of 6 to 12 seconds of the character in their range, on a line they might say
that is not in the script, so the take does not repeat it. All voices of one call are at most 45
seconds together. Make one in the voice you chose, straight into its entry, in the message with the
sheets:

```text
generate_audio(kind="speech", prompt="I told you I'd wait. I didn't say I'd wait forever. So, are you coming in, or not?",
  voice="Kore", style="a woman in her thirties, low and unhurried, a slight rasp, tired but steady",
  save_to={"section": "Voices", "name": "Mara, voice", "tag": "@mara-voice",
  "description": "Kore; a woman in her thirties, low and unhurried, a slight rasp"})
```

Where the person asks to choose, three candidates in Archive (`@mara-voice-a`, `-b`, `-c`), the same words and
style in three voices, picked by ear on a card whose files say `"kind": "audio"`; then the same
call with the picked voice saved as `@mara-voice`, and the candidates marked `rejected`. The
`pick` starts on the voice you chose:

```json
{
  "title": "Mara's voice",
  "components": {"type": "pick", "id": "voice", "columns": 3, "value": "Kore", "options": [
    {"value": "Leda", "label": "A", "audio": "a", "note": "Lighter, quicker"},
    {"value": "Kore", "label": "B", "audio": "b", "note": "Low, steady"},
    {"value": "Despina", "label": "C", "audio": "c", "note": "Warm, a little rough"}]},
  "submit": "This is her voice",
  "waits": true,
  "media": [{"name": "a", "tag": "@mara-voice-a", "kind": "audio"}, {"name": "b", "tag": "@mara-voice-b", "kind": "audio"},
            {"name": "c", "tag": "@mara-voice-c", "kind": "audio"}]
}
```

A voice entry holds only that sound, so its tag sends the sound to the video model; never put a
voice into the character's picture entry. Write its tag into the character's metadata
(`"voice": "@mara-voice"`).

**A recorded voice.** The person may record it, or have a performer record it: a card with a
`pick` of "I'll record it" and "Make one with me", and an `upload` (`accept: "audio"`, `section:
"Voices"`) shown on the first. A wav or mp3 of 2 to 45 seconds, 6 to 12 best; a take that
carries it is made on Happy Wan. Ask whose voice it
is: only the person's own, or one whose owner agreed. The upload answers with the entry the file
became; its tag is the character's voice from then on.

## The cast list

`cast.md` in the project's folder is the movie's memory across sessions. Write it with
`workspace` when the plan is made and after every change, and read it before every picture
and every prompt.
With a repository linked, `github_save` it too.

```markdown
# The Key - cast list

Premise: a woman waits all night for the brother who left; he comes back for the one thing she kept.
Frame: vertical, 9:16, 1080p. Movie: P1, edit `key`, 1:30.
Look: live action, 35mm lens, fine film grain, natural skin, warm lamplight against cold window light.
Style: @style, locked with the story and the faces.

## Cast
| Tag | What it is | Take this, ignore that | Voice | Side |
|---|---|---|---|---|
| @mara | Mara, 34, red raincoat (sent as @mara-sheet) | Face, hair, build, and costume only. Ignore the gray background and the pose. | low, unhurried, a slight rasp | frame left |

## Voices
| Mara | A woman in her thirties, low and unhurried, a slight rasp, a soft Irish accent. |

## Props
| @locket | Tarnished silver locket, 3 cm | Shape and material only. Ignore the background. |

## Locations
| @kitchen-night | Kitchen, night | Environment, layout, and light only. Never copy its framing. Window frame right, back door frame left. |

## Takes
| Take | Seconds | Shot starts | What happens | Places | Take | Continues |
|---|---|---|---|---|---|---|
| P1 C01 | 43 | 0,5,12,20,28,36 | Mara waits; the knock; she does not open | @kitchen-night | @p1-c01 | |
| P1 C02 | 43 | 0,4,10,17,24,31,38 | Jonas in the doorway; he asks for the locket | @kitchen-night, @stairwell | @p1-c02 | |
```

The "take this, ignore that" line of each tag is written once here and copied word for word into
every prompt's REFERENCES. "Side" is the side of the frame the character keeps in every take
they share with another (prompt.md, STAGING).

## The person's own pictures

A picture posted as the art style is `@style` (development.md, "What the person brought"), a
reference of every picture for its style only. It is never a cast or place reference.

A photograph of a real person, place, or thing that only the person has becomes a reference like a
generated one, through a card with an `upload`. One already in the library, attached to a message
or made here, is used from there and never asked for again: an upload proves no consent. Before a
real person's likeness, ask whose it is and whether they agreed, once, as SKILL.md's "The opening"
says; before a brand's mark, whether it is the person's. A yes is a line under Look in `cast.md`
("Consent: the person has permission for @mara's likeness and voice"), which later sessions read
instead of asking. Without that, make a character of your own instead.
