<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Casting: every reference before anything moves

How each person, costume, prop, place, and voice becomes a library entry that every later
generation names. Nothing is animated until every reference of the shot or take exists: a take
made from a guess about a face is minutes lost, and a face fixed first is one picture. Once an
entry exists, every generation that shows it names its tag; you never describe from memory what
a reference can show. Nothing here needs an engine.

## The people

Up to four in a short-shot film. Each has one sentence of plain nouns (age, build, skin, hair,
eyes, what they wear: "a broad man of 55 with olive skin, a shaved head, heavy brows, a gray
apron over a white T-shirt") and **marks**, what makes this face this face, repeated word for
word in every prompt that shows them ("a pale burn scar across the back of his left wrist, a
chipped front tooth"). Two ages of one person are two entries with the same marks, the second
saying whose older or younger self it is.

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
Check `library_list` before you make one, so there is never a second `@mara`. A reference to a
tag sends the entry's newest media, so a variant is always an entry of its own, which names the
entry it is a variant of in `variant_of` and what it is of it in `view` (`sheet`, `portrait`,
`expression`, `costume`, `reference`): the library shows the person one character, or one place,
with every picture of it laid out under it, instead of a tile for each expression.

- **Short shots**: every tag but `@style` starts with the film's short name, its slug, which
  also names the run folder `minifilm/<slug>` (shots.md): `@slice-cook`, `@slice-s03`,
  `@slice-s03-clip`. Its entries go in a `Mini film` section.
- **A movie**: set the sections once the story is settled, then tag by this scheme, which
  holds across sessions:

```text
set_library_sections(sections=["Cast", "Voices", "Props", "Locations", "Storyboards", "Takes", "Music", "Frames", "Archive"])
```

| Entry | Section | Tag |
|---|---|---|
| The film's style, the picked option (development.md) | Archive | `@style` |
| A style option | Archive | `@style-a`, `@style-b` |
| A character: their approved face, the picture the library shows for them | Cast | `@mara` |
| Their character sheet, the reference every take is sent for them | Cast | `@mara-sheet` |
| A costume, age, or state of them, with its own sheet | Cast | `@mara-wet`, `@mara-wet-sheet` |
| A candidate look or voice | Archive | `@mara-look-b`, `@mara-voice-b` |
| A voice | Voices | `@mara-voice` |
| A prop | Props | `@locket` |
| A location plate | Locations | `@kitchen-night` |
| A place option | Locations | `@kitchen-night-a`, `@kitchen-night-b` |
| A take's storyboard, one panel of it, for planning only | Storyboards | `@p1-c03-board`, `@p1-c03-board-4` |
| A take | Takes | `@p1-c03` |
| The score | Music | `@p1-score` |
| The last frame of a take another continues | Frames | `@p1-c03-end` |
| The last frame of an episode the next one begins from | Frames | `@p1-end` |

`p1` is the movie and `c03` the take, in order. A take inserted later takes the next free
number; tags are never renumbered.

## Short shots: one cast sheet, then a sheet a person

One picture with every person side by side, made in one call so they share light and grain,
and so two ages of one person come out as one face, with the double reference: `@style` attached
and the look sentence of `plan.json` at the end of the prompt. Its grid follows the cast:

| People | Grid (`cast_sheet` in `plan.json`) | `aspect_ratio` |
|---|---|---|
| 2 | `cols: 2, rows: 1` | `"3:2"` |
| 3 | `cols: 3, rows: 1` | `"21:9"` |
| 4 | `cols: 2, rows: 2` | `"3:4"` |

`order` lists the ids left to right, then top to bottom, exactly as the prompt places them.

```text
generate_image(prompt="A cast sheet: a 2 by 2 grid of four separate head-and-shoulders portraits, divided by
  thin plain white gaps, the four portraits filling the whole picture to its edges: not a print, a page, or a board
  lying on a surface. Each person alone in their own cell on the same plain warm gray backdrop, soft window light from
  the left, each looking just past the camera with a calm face. Top left: a girl of 15, slight, light brown skin,
  long dark braid, a dusting of freckles over her nose, a small mole under her right eye, an oversized green school
  cardigan. Top right: the same girl at 35, clearly the same face, the same freckles and the same mole under her
  right eye, hair cut to the shoulders, a charcoal wool coat. Bottom left: a broad man of 55 ... Bottom right: the
  same man at 75, clearly the same face, ... the same burn scar and chipped tooth. Style from @style: its medium,
  palette, light, and texture only; ignore its subject, its people, and its framing. [The look sentence, word for
  word.] Every garment is plain and unmarked: no maker's patch, label, tag, or badge. No words, letters, numbers, or
  logos.",
  references=["@style"], aspect_ratio="3:4", scene="none",
  save_to={"section": "Mini film", "name": "The Extra Slice, cast sheet A", "tag": "@slice-cast-a"})
```

Look at it yourself (`library_look(tags=["@slice-cast-a"])`): every cell holds one person, the
two ages read as one face, nobody is lettered, and the grid fills the picture with no table or
paper edge round it. A sheet that fails is made again before any still, with what the two ages
share said first and together, before each age's own differences. Where a film has two ages of
one person, make two sheets in one message (`@slice-cast-a`, `@slice-cast-b`) and keep the one
whose ages read as one face. Say one plain line on what you kept and go on.

**Cut it into one picture a person**, since a whole sheet given as a reference leaks its grid
and its other faces into the still:

1. Bring the sheet you kept into the run folder as `minifilm/<slug>/refs/cast.png` (shots.md,
   "Bringing files in").
2. `workspace(command="cutroom minifilm refs minifilm/slice", description="Cut the cast sheet
   into one picture a person")` writes `refs/<id>.png` for each id of `cast_sheet.order`.
3. Look: `preview(engine_id="workspace", paths=["minifilm/slice/refs/girl.png", ...],
   caption="The cast", look=true, step=true)`. Each piece is one whole face with no edge of its
   neighbor. Where `refs` says it divided the sheet evenly (cells drawn touching), a piece with
   its neighbor's edge means the sheet is made again with plain gaps.
4. Keep each under its person's tag, the description and marks as its description:

```text
library_keep(engine_id="workspace", path="minifilm/slice/refs/cook.png",
  save_to={"section": "Mini film", "name": "The Extra Slice, the cook", "tag": "@slice-cook",
  "description": "a broad man of 55 with olive skin, a shaved head, heavy brows, a gray apron over a white T-shirt; a pale burn scar across the back of his left wrist, a chipped front tooth"})
```

5. **Then each person's character sheet**, all in one message: the turnaround below
   (`@slice-cook-sheet`, its metadata `{"variant_of": "@slice-cook", "view": "sheet"}`), made from
   their piece and `@style`. Every
   still that shows them attaches their sheet; the face stays their picture in the library.

## A movie: a face the person locks, and a sheet a character

The movie skill's library reference has the long form; here it is in short. Every portrait
and prop goes out in one message; the cast card follows when the portraits land;
the moment the faces are locked, every character sheet goes out in one message, then the place
options (below), and the storyboards once the places are picked.

**Two pictures a character, two jobs.** `@mara` holds the approved face: the picture the library
shows for her, which the person reads as who she is. It is never sent to the video model.
`@mara-sheet`, her character sheet, is the reference: every take that names `@mara` with role
`character` is sent the sheet in her place, and every still, storyboard, and place picture that
shows her attaches it. A take whose character has no sheet is refused until it is made.

1. **Describe** in one sentence and make the entry: `library_upsert(section="Cast", name="Mara",
   tag="@mara", description="Mara, 34, close-cropped black hair, a small scar through the left
   eyebrow, a red knee-length raincoat")`.
2. **The look.** Three portraits, head and shoulders, at `aspect_ratio: "3:4"`, made from the
   character's keywords with the double reference (`@style` attached, the look line in the
   prompt), on a plain ground, that differ within the sentence, saved to Archive as
   `@mara-look-a`, `-b`, `-c` with `look: true`, and put on the cast card (below), one pick a
   character, where the person locks one. The locked face becomes `@mara`'s picture
   (`library_upsert(tag="@mara", media_from="@mara-look-a", status="approved")`). Where the
   person left the cast to you, make one, saved into `@mara`.

   ```text
   generate_image(prompt="A head-and-shoulders portrait of Mara, 34: close-cropped black hair, a small scar
     through the left eyebrow, a red knee-length raincoat; wary, she looks just past the viewer. Plain mid-gray
     ground, even soft light. Style from @style: its medium, palette, light, and texture only; ignore its subject,
     its people, and its framing. [The look line, word for word.] Every garment is plain and unmarked: no maker's
     patch, label, tag, or badge. No words, letters, numbers, or logos.",
     references=["@style"], aspect_ratio="3:4", look=true, scene="none",
     save_to={"section": "Archive", "name": "Mara, look A", "tag": "@mara-look-a"})
   ```

3. **The sheet**, right after the face is locked: with `@mara` and `@style` as references and
   the look line in the prompt, a turnaround of front, three-quarter, profile, and back, full
   body, same clothes in every view, plain mid-gray, even light, 16:9, kept as an entry of its
   own, made first so it names her, with `look: true` to check every view is there and no
   garment carries a maker's mark:

   ```text
   library_upsert(section="Cast", name="Mara, character sheet", tag="@mara-sheet",
     metadata={"variant_of": "@mara", "view": "sheet"})
   generate_image(prompt="A character turnaround of Mara, 34, from @mara: front, three-quarter, profile, and back,
     side by side, full body, standing straight, arms relaxed; close-cropped black hair, a small scar through the
     left eyebrow, a red knee-length raincoat, the same clothes in every view. Plain mid-gray ground, even soft
     light. Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and
     its framing. [The look line, word for word.] Every garment is plain and unmarked: no maker's patch, label, tag,
     or badge. No words, letters, numbers, or logos.",
     references=["@mara", "@style"], aspect_ratio="16:9", look=true, scene="none",
     save_to={"tag": "@mara-sheet"})
   ```

4. **Approval**: the person's lock on the card, or your own look where they left it to you.
   The pick on the cast card marks the locked look approved and the other candidates rejected
   by itself; then `status="approved"` on `@mara` and on `@mara-sheet` once you have looked at
   it (`library_upsert`), and on the look too where you chose it yourself. The person's library shows the approved faces; the others stay among
   its proposals.
5. **Each other age, costume, or state** the story uses: from `@mara`, change one thing and say
   what stays ("the same woman, same face and hair, now soaked by rain"), as its own entry in Cast
   with `metadata={"variant_of": "@mara", "view": "costume"}`, so it shows under Mara rather than
   as another character, and a sheet of its own (`@mara-wet-sheet`, `variant_of` `@mara-wet`)
   made the same way.

The cast card: its first line, a `text` component, says which face you recommend and why, and
the `pick` starts on it; the notes say what differs in plain words, never in camera terms. Each
character is one card like this one, sent together, and a face the person picks is locked:

```json
{
  "title": "Who is Mara?",
  "components": {"type": "stack", "children": [
    {"type": "text", "text": "I recommend A: she already looks like someone who has waited too long."},
    {"type": "pick", "id": "mara", "columns": 3, "value": "@mara-look-a", "options": [
      {"value": "@mara-look-a", "label": "A", "image": "a", "note": "Sharper, wary"},
      {"value": "@mara-look-b", "label": "B", "image": "b", "note": "Older, tired eyes"},
      {"value": "@mara-look-c", "label": "C", "image": "c", "note": "Softer, quick to smile"}]}]},
  "submit": "Cast her",
  "waits": true,
  "media": [{"name": "a", "tag": "@mara-look-a"}, {"name": "b", "tag": "@mara-look-b"}, {"name": "c", "tag": "@mara-look-c"}]
}
```

**A prop** the story turns on (what a hand holds, gives, hides, or breaks): clean views on
plain light-gray ground, soft light, no hands, `aspect_ratio: "1:1"`, with the double reference,
saved as `@locket`, with `scene="none"`, as every portrait, sheet, and prop on a plain
ground is made outside the film's light and colors (development.md, "The light and the colors"); one more held in a hand for scale where a take shows it close. A prop that matters
is a library entry, attached to the stills, the storyboards, and the takes with role `prop`.

**A location plate**, one a place and light: on the development route, three options of each key
place, each a different idea of it, saved as `@kitchen-night-a`, `-b`, `-c` and picked on the
places card (development.md, "4. The places"), the pick kept as `@kitchen-night`; where the person
left the places to you, one plate saved as `@kitchen-night`. Each is the place empty, at 21:9
whatever the film's frame, so it shows the whole layout the camera moves through, with the double reference. State
the time of day, the key light and where it comes from, and the practical lights: the takes copy
that light. It is the place's style frame. A 21:9 plate
needs Nano Banana 2 (the default), `best`, or `storyboard`; `quick` returns 16:9. Write into its
metadata which wall is frame left and which frame right: STAGING reads it.

```text
generate_image(prompt="Empty small apartment kitchen at night, third floor. One amber pendant lamp over a worn
  wooden counter is the key light, from above; cold blue light from a rain-streaked window on the right; a back
  door on the left wall. Wide establishing view from the doorway at eye level, 24mm, deep focus. Style from @style:
  its medium, palette, light, and texture only; ignore its subject, its people, and its framing. [The look line,
  word for word.] No people, no text.",
  references=["@style"], aspect_ratio="21:9", look=true,
  save_to={"section": "Locations", "name": "Kitchen, night, option A", "tag": "@kitchen-night-a"})
```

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
seconds together. Make one in the voice you chose, straight into its entry, with the portraits:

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
Style: @style, option A of four, picked.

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

A picture posted as the art style is the film's style, with no options made: the look line in
`cast.md` says its medium, palette, and light in words (its reading, which arrives with the
message, names them), and the picture is kept as `@style` in Archive, as a picked option is
(development.md, "The style locked"), a reference of every portrait, sheet, prop, plate, and
storyboard for its style only. It is never a cast or place reference.

A photograph of a real person, place, or thing that only the person has becomes a reference like a
generated one, through a card with an `upload`. One already in the library, attached to a message
or made here, is used from there and never asked for again: an upload proves no consent. Before a
real person's likeness, ask whose it is and whether they agreed, once, as SKILL.md's "The opening"
says; before a brand's mark, whether it is the person's. A yes is a line under Look in `cast.md`
("Consent: the person has permission for @mara's likeness and voice"), which later sessions read
instead of asking. Without that, make a character of your own instead. A short-shot film's faces
all come from the cast sheet you make, and each person's sheet from their face.
