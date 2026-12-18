<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Preproduction: the style, the characters, and the places, in pictures

Every cinematic production (a film, a commercial, a series or a music video, a directed
sequence; not a quick single clip) is made in two halves. **Preproduction** settles everything
the film will look like and be: the art style, the characters, the places, the structure, and
the storyboard. **Production** animates it: the takes, then the edit, the sound, and the
delivery. Nothing moves before preproduction is done, and the person sees their film in
pictures from the first reply.

`media_route` returns the `development` route for a film, a commercial, a series, or a music
video until the person has chosen the art style and locked the cast and the places in pictures
made in it; pictures are made during that route. Then call it again with `developed=true` and
the tags by role:

```text
media_route(intent="film", developed=true, seconds=90, aspect_ratio="9:16",
  media={"style": "@style", "cast": ["@edda-look-b", "@dog-look-a", "@tomas-look-c"], "location": "@lamp-room-night"})
```

## The order

**Preproduction**

1. **The brief and the style, in pictures** (your first reply): a card to read with the story in
   two or three lines, the characters as a list of keywords, and the structure as numbered
   parts; then three or four style options as pictures on one pick card.
2. **The style locked**: the pick saved as `@style`, its look line written into `cast.md`.
3. **The characters, in that style**: candidate faces on pick cards; the person locks one each.
   Then the sheets.
4. **The places, in that style**: one plate a key place. Steps 3 and 4 go out in one message.
5. **The structure and the storyboard**: the parts and scenes confirmed, then each part's
   storyboard made and reviewed (storyboard.md).

**Production**

6. **A camera rehearsal in gray shapes**, optional: only when the person asks to rehearse the
   camera and the timing, after the storyboard is approved (motion-guide.md).
7. **The takes**, then the edit, the sound, and the delivery (movie.md, shots.md).

A plan card for a film lists: style, characters and places, storyboard, takes, edit.

## The double reference

From step 2 on, every picture of the film (a portrait, a sheet, a prop, a plate, a still, a
storyboard) is made with two references to its style: `@style` attached in `references`, and the
look line said word for word in the prompt, after this sentence:

```text
Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
```

The picture shows the model the style; the sentence names it. With both, the characters and the
places are born in the film's style instead of drifting toward a photograph. A take (a video)
carries the style through its storyboard panels and its cast and place pictures, and says the
look line in its prompt; `@style` is not added to a take's references, where it would push out a
cast or place reference.

## 1. The brief and the style, in pictures

Your first reply is short and fits on a phone screen, in the person's language. The brief is a
card to read, the first call of the reply:

- **The story** in two or three lines: who, where, what goes wrong, how it ends.
- **The characters** as a list: each a name and a handful of keywords (age, role, a few traits
  of look and manner).
- **The structure**: the length and the frame in a line, then its parts as three to five numbered
  lines, each what happens in it, the closing line last.
- **The art style, as pictures.** Three or four style options, each the same telling moment of
  this story in the same composition, made in a different type of art, so only the style
  differs: for example live action, 3D animation, hand-drawn 2D or anime, stop-motion, or
  painterly. Choose the ones that suit this story, and always include at least one that is not
  photoreal; photoreal is one option among them, never the default. Each option is named on the
  card with a few keywords of its art and cinematography (the medium, the palette, the light,
  the lens or the line).

The brief describes the film and nothing else: no tool, model, limit, or reason of the making is
named in it, or anywhere in preproduction. A limit is met by a choice of the story and written as
that choice: a child who does not speak is a character who says it with looks and gestures.

Show the brief first, on a card with nothing to lock in, in a call of its own: `show_ui` with
no `submit`, the film's title as its title, every line a `text` component, each numbered part a
line of its own. A card is a call, so the person always sees it; words you only draft before
your calls may never reach them, and a picture of a story the person has not read is held back.

```json
{
  "title": "The Keeper's Dog",
  "components": {"type": "stack", "children": [
    {"type": "stack", "label": "The story", "children": [
      {"type": "text", "text": "On her last winter at the lighthouse, Edda finds a half-drowned dog after a storm. The supply boat could take it to the mainland; she keeps finding reasons to say no. In the last scene the boat leaves without it."}]},
    {"type": "stack", "label": "The characters", "children": [
      {"type": "text", "text": "Edda: 61, the keeper; wiry, weathered, short gray hair, a patched navy sweater; few words, dry."},
      {"type": "text", "text": "The dog: young, brown, one white ear, all ribs; wary, then devoted."},
      {"type": "text", "text": "Tomas: about 45, the boatman; broad, yellow oilskins; loud and kind."}]},
    {"type": "stack", "label": "The film: 90 seconds, vertical 9:16", "children": [
      {"type": "text", "text": "1. The storm, and Edda alone with the lamp."},
      {"type": "text", "text": "2. The dog on the rocks; she carries it up."},
      {"type": "text", "text": "3. The boat comes for it, and she finds a reason to wait."},
      {"type": "text", "text": "4. The boat leaves without it. \"You'll want feeding, then.\""}]}]}
}
```

When the card has answered, every option's `generate_image` in one message, at the film's frame,
saved to Archive as `@style-a`, `-b`, `-c`, `-d` with `look: true`. The prompts share every word
but the style's:

```text
set_library_sections(sections=["Cast", "Voices", "Props", "Locations", "Storyboards", "Key frames", "Chunks", "Music", "Frames", "Archive"])
generate_image(prompt="The lamp room of a lighthouse at night. A wiry woman of 61 with short gray hair, in a navy
  sweater, kneels and lifts a soaked brown dog with one white ear into the amber light of the great lamp; rain
  streaks the glass behind her, the sea dark below. Medium shot from low by the door, the woman frame left, the
  dog in her arms at the center, the lamp glowing above them. Hand-drawn 2D animation: ink outlines of varying
  weight, flat watercolor washes on textured paper, slate blue and sea gray against warm amber lamplight, soft
  edges. No words, letters, numbers, or logos.",
  aspect_ratio="9:16", look=true,
  save_to={"section": "Archive", "name": "Style option C, hand-drawn watercolor", "tag": "@style-c",
  "description": "Hand-drawn 2D animation: ink outlines of varying weight, flat watercolor washes on textured paper, slate blue and sea gray against warm amber lamplight, soft edges"})
generate_image(prompt="The lamp room of a lighthouse at night. ... the lamp glowing above them. Live action: 35mm
  lens, low and close, cold blue sea light against warm amber lamplight, soft film grain. No words, letters,
  numbers, or logos.", aspect_ratio="9:16", look=true,
  save_to={"section": "Archive", "name": "Style option A, live action", "tag": "@style-a", "description": "..."})
```

Look at the options when they land: the same moment and framing in each, the styles plainly
different, no writing. Make again together any that fail. Then the card. Its first line, a
`text` component, says which you recommend and why, and that the people in the options are only a
sketch: their faces come next, in the style picked. The `pick` starts on the option you recommend.

```json
{
  "title": "The look of the film",
  "components": {"type": "stack", "children": [
    {"type": "text", "text": "One moment of it, Edda lifting the dog into the lamplight, in four styles. The people in them are only a sketch; their faces come next, in the style you pick. I recommend C: the watercolor keeps it quiet and warm, and the storm reads as weather on paper."},
    {"type": "pick", "id": "style", "columns": 2, "value": "@style-c", "options": [
      {"value": "@style-a", "label": "A", "image": "a", "note": "Live action: 35mm, amber lamp, cold sea, film grain"},
      {"value": "@style-b", "label": "B", "image": "b", "note": "3D animation: soft rounded forms, warm bounce light"},
      {"value": "@style-c", "label": "C", "image": "c", "note": "Hand-drawn 2D: ink lines, watercolor, slate and amber"},
      {"value": "@style-d", "label": "D", "image": "d", "note": "Stop-motion: felt and clay, small practical lamps"}]}]},
  "submit": "This is the look",
  "waits": true,
  "media": [{"name": "a", "tag": "@style-a"}, {"name": "b", "tag": "@style-b"}, {"name": "c", "tag": "@style-c"}, {"name": "d", "tag": "@style-d"}]
}
```

The brief is a card to read and the style the one card to pick: a style is a continuity decision
of the whole project, so it is picked on a card, and the rest of the brief is changed in words.

What the person brought decides what you read rather than make:

- **A picture for the style**: no options. Their picture is the style. Say its reading in
  keywords (its medium, palette, light, and line), keep it as `@style` in Archive (casting.md,
  "The person's own pictures"), and go straight on to steps 3 and 4 in the same turn.
- **A style named in words, or the project's video style**: one style frame of the telling
  moment in it, not options, kept as `@style`, and steps 3 and 4 in the same turn.
- **A script or a story**: the story and the characters are read from it, never invented over
  it. Their lines stay theirs. A gap you fill (an age, a costume) is said as your suggestion.

## 2. The style locked

When the person picks, keep the picked option as `@style`, the look line as its description,
and mark the other options rejected. `media_from` gives `@style` the picked option's picture with
no engine and nothing made again; a picture the person posted as the style is kept the same way,
from its own tag:

```text
library_upsert(section="Archive", name="Style", tag="@style", media_from="@style-c",
  description="Hand-drawn 2D animation: ink outlines of varying weight, flat watercolor washes on textured paper, slate blue and sea gray against warm amber lamplight, soft edges")
library_upsert(section="Archive", name="Style option A, live action", tag="@style-a", metadata={"status": "rejected"})
```

Write `cast.md` (casting.md, "The cast list") with the premise, the frame, and the **look line**:
one sentence of the medium, the palette, the light, the lens, and the texture, the picked
option's own style words. It is said word for word in every picture and take after. A note on
the style ("warmer", "less outline") is a new option made and picked the same way, never a word
changed only in the line.

## 3 and 4. The characters and the places, in that style

In the message after the pick, all at once (casting.md has each recipe):

- **The characters**: three candidate portraits a character, made from the character's
  keywords, each with the double reference, on the pick cards of casting.md. The person locks a
  face for each, or asks for changes; then each locked face's sheet.
- **The places**: one plate a key place, with its light and time of day, with the double
  reference. It shows the place and the style at once.
- The voice clips and the score, which wait on nothing.

One character's call, the double reference in full:

```text
generate_image(prompt="A head-and-shoulders portrait of Edda, 61, a lighthouse keeper: wiry, a weathered face,
  short gray hair, a navy sweater with patched elbows; she looks just past the viewer, dry and watchful. Plain
  paper-gray ground, even soft light. Style from @style: its medium, palette, light, and texture only; ignore its
  subject, its people, and its framing. Hand-drawn 2D animation: ink outlines of varying weight, flat watercolor
  washes on textured paper, slate blue and sea gray against warm amber lamplight, soft edges. No words, letters,
  numbers, or logos.",
  references=["@style"], aspect_ratio="3:4", look=true,
  save_to={"section": "Archive", "name": "Edda, look A", "tag": "@edda-look-a"})
```

A face or a place that misses the style is made again before anything else. Once every face and
key place is locked, call `media_route` with `developed=true` (above).

## 5. The structure and the storyboard

Show the film written out (story.md): its parts and scenes, each with its beats and seconds, and
every line of dialogue in full, for the person to confirm with the locked faces. Then each part's
storyboard sheet, made in the locked look with the cast, the place, and `@style` as references
(storyboard.md), all shown in one message with a plain line inviting changes. The takes start
once the person says the boards are right.

## The direct route

With `direct=true` the order is the same and nothing waits: choose the style yourself, make its
one style frame, keep it as `@style`, and say the style and the characters in the message that
starts the work. The cast (one face a character), the plates, the voices, and the score are made
in it before any take, then the storyboards, then the takes.

## A later episode

A later episode of a show keeps its `@style`, `cast.md`, cast, voices, and look line: its brief is
the episode's own story in a few lines, with no style card, and a new character or place is the
only new picture, made with the double reference.

## The example, as the person sees it

Written here in English; you write it in the person's language. First the brief card:

> **The Keeper's Dog**
>
> **The story.** On her last winter at the lighthouse, Edda finds a half-drowned dog after a
> storm. The supply boat could take it to the mainland; she keeps finding reasons to say no. In
> the last scene the boat leaves without it.
>
> **The characters.**
> Edda: 61, the keeper; wiry, weathered, short gray hair, a patched navy sweater; few words, dry.
> The dog: young, brown, one white ear, all ribs; wary, then devoted.
> Tomas: about 45, the boatman; broad, yellow oilskins; loud and kind.
>
> **The film: 90 seconds, vertical 9:16.**
>
> 1. The storm, and Edda alone with the lamp.
> 2. The dog on the rocks; she carries it up.
> 3. The boat comes for it, and she finds a reason to wait.
> 4. The boat leaves without it. "You'll want feeding, then."

Then, once the four pictures are made, the style card:

> **The look of the film**
>
> One moment of it, Edda lifting the dog into the lamplight, in four styles. The people in them
> are only a sketch; their faces come next, in the style you pick. I recommend C: the watercolor
> keeps it quiet and warm, and the storm reads as weather on paper.
>
> The four pictures, A to D, each with its keywords; C is marked.
>
> **This is the look**

