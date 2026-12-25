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
video until the person has chosen the art style and locked the faces, then the places, in pictures
made in it; pictures are made during that route. Then call it again with `developed=true` and
the tags by role:

```text
media_route(intent="film", developed=true, seconds=90, aspect_ratio="9:16",
  media={"style": "@style", "cast": ["@edda-look-b", "@dog-look-a", "@tomas-look-c"],
         "location": ["@lamp-room-night", "@rocks-storm", "@jetty-dawn"]})
```

## The order

**Preproduction**

1. **The brief and the style** (your first reply): a card to read with the story in
   two or three lines, the characters as a list of keywords, and the structure as numbered
   parts; then the look card, a `look_picker` of art styles, lights, and colors.
2. **The style locked**: one picture of the story's telling moment in the look picked, saved as
   `@style`, its look line written into `cast.md`.
3. **The characters, in that style**: candidate faces on pick cards; the person locks one each,
   and each locked face's character sheet is made at once (casting.md, "The sheet").
4. **The places, in that style**: once the faces are locked, three options a key place on one pick
   card; the person picks one each. Every take is sent its place, so no film is made without them.
5. **The structure and the storyboard**: the parts and scenes confirmed, then each part's
   storyboard made and reviewed (storyboard.md).

**Production**

6. **A camera rehearsal in gray shapes**, optional: only when the person asks to rehearse the
   camera and the timing, after the storyboard is approved (motion-guide.md).
7. **The takes**, then the edit, the sound, and the delivery (movie.md, shots.md).

A plan card for a film lists: style, characters, places, storyboard, takes, edit.

## The double reference

From step 2 on, every picture of the film (a portrait, a sheet, a prop, a plate, a still, a
storyboard) is made with two references to its style: `@style` attached in `references`, and the
look line said word for word in the prompt, after this sentence:

```text
Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
```

The picture shows the model the style; the sentence names it. With both, the characters and the
places are born in the film's style instead of drifting toward a photograph. A take (a video)
carries the style through its characters' sheets and its place pictures, and says the look line
in its prompt; `@style` is not added to a take's references, where it would push out a sheet or a
place. Nor is a storyboard panel: the beats say what each panel shows.

## The light and the colors

The art style says what the film is drawn or photographed as; its light and colors are a second
thing, fixed as the scene's look and held by the tools, not by your memory.

- **The person picks them** on the look card, beside the style: that is the film's look, fixed by
  itself. Where they describe it in words, name a color, or post a picture of the light they want,
  fix it: `scene_look(action="fix", words=..., palette=[...], like="@ref")`. Where the direct route
  leaves it to you, find frames for the story (`scene_look(action="find", words="winter dusk")`) and
  fix one light and one color.
- **It travels by itself.** Every `generate_image`, `generate_video`, and take of the film gets the
  look's pictures and its light and color sentences. The frames the person picked go every time,
  and once a picture of the scene is approved it goes before them. Do not restate the light or the colors in
  your own words, and do not ask for a light that contradicts them.
- **A scene lit differently** (the night on the rocks in a film of warm rooms) is fixed under its
  own short name, `scene_look(action="fix", scene="rocks", light="lt-moonlight-place")`, takes what
  it is not given from the film's look, and is named as `scene` on its pictures and takes. Where the
  person wants to pick it themselves, the look card says `"for": "rocks"` in its `look_picker`, and
  what they lock is that scene's look alone; without `for` a pick is the whole film's. Once a
  scene has a look of its own, every picture and take names its scene, `"film"` for the rest, or `"none"`.
- **A later word changes only what it names**: "make it blue hour" is
  `scene_look(action="fix", light="lt-blue-hour-place")`, and the colors and style stay. A part is
  cleared by giving it empty.
- **A film take** (`model="cinematic"`) is sent no picture of the look, only its sentences: its
  character sheets and places carry it, so make the places in the look first.
- **Outside the look**: character sheets, props on a plain ground, logos, and title art are
  `scene="none"`.
- **The result is measured** against the look. Where the line under a picture says it came out
  brighter, warmer, or in other colors, look at it, and make it again if the eye agrees; never
  report the numbers.

A question about light or color alone is a `look_picker` with that tab alone (`lights` or `colors`).

## 1. The brief and the style

Your first reply is short and fits on a phone screen, in the person's language. The brief is a
card to read, the first call of the reply:

- **The story** in two or three lines: who, where, what goes wrong, how it ends.
- **The characters** as a list: each a name and a handful of keywords (age, role, a few traits
  of look and manner).
- **The structure**: the length and the frame in a line, then its parts as three to five numbered
  lines, each what happens in it, the closing line last.
- **The art style, on the look card**: hyper-realistic (`mf-hyperreal`) and 3D animated (`mf-3d`)
  first, then three to five more that suit this story (the `video` skill's "Which looks the card
  offers"). Each plays an example at once, so nothing is made before the pick. Hyper-realistic is one
  option among them, never the default.

The brief describes the film and nothing else: no tool, model, limit, or reason of the making is
named in it, or anywhere in preproduction. A limit is met by a choice of the story and written as
that choice: a child who does not speak is a character who says it with looks and gestures.

Where the story names a real person, the consent question (SKILL.md, "The opening") follows the
brief card and ends the reply; the look card comes after the answer.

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

When the card has answered, show the look card in the same reply, a call of its own that ends it.
Its lights and colors are frames that suit the story (`scene_look(action="find", ...)`), three to
six of each, of the `person` kind where someone is in the film and the `place` kind where not:

```json
{
  "title": "How should The Keeper's Dog look?",
  "components": {"type": "look_picker", "id": "look", "scene": "person",
                 "styles": ["mf-hyperreal", "mf-3d", "mf-watercolor", "mf-oil", "mf-wool", "mf-anime"],
                 "lights": ["lt-overcast-person", "lt-window-person", "lt-practicals-person", "lt-blue-hour-person"],
                 "colors": ["cl-steel-person", "cl-natural-person", "cl-amber-person", "cl-faded-person"]},
  "submit": "Use this look",
  "waits": true
}
```

The brief is a card to read and the look the one card to pick: a look is a continuity decision
of the whole project, so it is picked on a card, and the rest of the brief is changed in words.

What the person brought decides what you read rather than make:

- **A picture for the style**: no look card. Their picture is the style. Say its reading in
  keywords (its medium, palette, light, and line), keep it as `@style` in Archive (casting.md,
  "The person's own pictures"), and go straight on to step 3 in the same turn.
- **A style named in words, or the project's video style**: no look card, and step 2 in the same
  turn as the brief.
- **A script or a story**: the story and the characters are read from it, never invented over
  it. Their lines stay theirs. A gap you fill (an age, a costume) is said as your suggestion.

## 2. The style locked

When the person picks on the look card, make one style frame: the telling moment of this story in the
style picked, its look line in the prompt, at the film's frame. The light and colors locked on the card are
added by themselves, so the look line says the medium, line, and texture; where the person locked no light
or colors, it says this story's own too. Look at it, keep it as `@style`, and go on to step 3 in the same turn:

```text
generate_image(prompt="The lamp room of a lighthouse at night. A wiry woman of 61 with short gray hair, in a navy
  sweater, lifts a soaked brown dog with one white ear into the amber light of the great lamp. Watercolor
  painting in motion: translucent washes, soft bleeding edges, white paper grain showing through; slate blue
  and sea gray against warm amber. No words, letters, numbers, or logos.", aspect_ratio="9:16", look=true,
  save_to={"section": "Archive", "name": "Style", "tag": "@style", "description": "Watercolor painting in motion: ..."})
```

### Their own story in several styles

Where the person wants to see their own story in several styles before they choose, or cannot choose
on the look card, make three or four options: each the same telling moment of this story in the same
composition, so only the style differs. The first is hyper-realistic live action and the second 3D
animation; the one or two after them are the ones that suit this story best. Every option's
`generate_image` goes in one message, at the film's frame, saved to Archive as `@style-a`, `-b`,
`-c`, `-d` with `look: true`. The prompts share every word but the style's:

```text
set_library_sections(sections=["Cast", "Voices", "Props", "Locations", "Storyboards", "Takes", "Music", "Frames", "Archive"])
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

When the person picks one of the options, keep it as `@style`, approved, with the look line as its
description. The pick itself marks the picked option approved and the others rejected in the
library, so the person's library shows the one style the film is made in and keeps the others
among its proposals; a style chosen in words is marked the same way with `status`. `media_from`
gives `@style` the picked option's picture with no engine and nothing made again, and records
where it came from; a picture the person posted as the style is kept the same way, from its own
tag:

```text
library_upsert(section="Archive", name="Style", tag="@style", media_from="@style-c", status="approved",
  description="Hand-drawn 2D animation: ink outlines of varying weight, flat watercolor washes on textured paper, slate blue and sea gray against warm amber lamplight, soft edges")
library_upsert(section="Archive", name="Style option A, live action", tag="@style-a", status="rejected")
```

### The look line

Write `cast.md` (casting.md, "The cast list") with the premise, the frame, and the **look line**:
one sentence of the medium, the palette, the light, the lens, and the texture: the picked
style's own line with this story's palette, or the picked option's own style words. It is said
word for word in every picture and take after. A note on the style ("warmer", "less outline") is
a new `@style` picture made and shown, never a word changed only in the line.

## 3. The characters, in that style

In the message after the pick, all at once (casting.md has each recipe):

- **The characters**: three candidate portraits a character, made from the character's
  keywords, each with the double reference, on the pick cards of casting.md. The person locks a
  face for each, or asks for changes.
- The score, which waits on nothing, and each speaker's voice set in words (casting.md).

One character's call, the double reference in full:

```text
generate_image(prompt="A head-and-shoulders portrait of Edda, 61, a lighthouse keeper: wiry, a weathered face,
  short gray hair, a navy sweater with patched elbows; she looks just past the viewer, dry and watchful. Plain
  paper-gray ground, even soft light. Style from @style: its medium, palette, light, and texture only; ignore its
  subject, its people, and its framing. Hand-drawn 2D animation: ink outlines of varying weight, flat watercolor
  washes on textured paper, slate blue and sea gray against warm amber lamplight, soft edges. Every garment is
  plain and unmarked: no maker's patch, label, tag, or badge. No words, letters, numbers, or logos.",
  references=["@style"], aspect_ratio="3:4", look=true,
  save_to={"section": "Archive", "name": "Edda, look A", "tag": "@edda-look-a"})
```

A face that misses the style is made again before anything else.

## 4. The places, in that style

In the message after the faces are locked, all at once: each locked face's character sheet
(casting.md, "The sheet"), and three options for each key place, each a different idea of it (its layout, its light and time of day,
its mood), the place empty, with the double reference, in the frame of casting.md's "A location
plate", saved to Locations as `@lamp-room-night-a`, `-b`, `-c` with `look: true`. A film with more
than three key places has options for the three that hold the most screen time; each other place
is one plate, made after the pick in the picked places' look.

Look at the options when they land and make again together any that miss the style or show a
person. Then one card for all the places. Its first line, a `text` component, says which option you
recommend for each place and why; each place's `pick` is labeled with its name and starts on that
option:

```json
{
  "title": "The places",
  "components": {"type": "stack", "children": [
    {"type": "text", "text": "Three ideas of each place, in the watercolor. I recommend B for the lamp room: the lamp is the only warmth in a blue dark. A for the rocks: the lighthouse high above makes the climb look long. C for the jetty: the gray dawn leaves the boat small against the sea."},
    {"type": "pick", "id": "lamp_room", "label": "The lamp room, at night", "columns": 3, "value": "@lamp-room-night-b", "options": [
      {"value": "@lamp-room-night-a", "label": "A", "image": "lamp-a", "note": "Small and round, the lamp close overhead"},
      {"value": "@lamp-room-night-b", "label": "B", "image": "lamp-b", "note": "Blue dark, the lamp the only warm light"},
      {"value": "@lamp-room-night-c", "label": "C", "image": "lamp-c", "note": "Wide, the storm filling every window"}]},
    {"type": "pick", "id": "rocks", "label": "The rocks, in the storm", "columns": 3, "value": "@rocks-storm-a", "options": [
      {"value": "@rocks-storm-a", "label": "A", "image": "rocks-a", "note": "Low on the rocks, the lighthouse far above"},
      {"value": "@rocks-storm-b", "label": "B", "image": "rocks-b", "note": "Close, waves breaking over black stone"},
      {"value": "@rocks-storm-c", "label": "C", "image": "rocks-c", "note": "From above, the beam sweeping the spray"}]},
    {"type": "pick", "id": "jetty", "label": "The jetty, at dawn", "columns": 3, "value": "@jetty-dawn-c", "options": [
      {"value": "@jetty-dawn-a", "label": "A", "image": "jetty-a", "note": "Pink first light, a calm sea"},
      {"value": "@jetty-dawn-b", "label": "B", "image": "jetty-b", "note": "Mist, the jetty fading into it"},
      {"value": "@jetty-dawn-c", "label": "C", "image": "jetty-c", "note": "Gray and wide, the sea all around"}]}]},
  "submit": "These are the places",
  "waits": true,
  "media": [{"name": "lamp-a", "tag": "@lamp-room-night-a"}, {"name": "lamp-b", "tag": "@lamp-room-night-b"}, {"name": "lamp-c", "tag": "@lamp-room-night-c"},
            {"name": "rocks-a", "tag": "@rocks-storm-a"}, {"name": "rocks-b", "tag": "@rocks-storm-b"}, {"name": "rocks-c", "tag": "@rocks-storm-c"},
            {"name": "jetty-a", "tag": "@jetty-dawn-a"}, {"name": "jetty-b", "tag": "@jetty-dawn-b"}, {"name": "jetty-c", "tag": "@jetty-dawn-c"}]
}
```

When the person picks, keep each picked option under its place's own tag, approved, as `@style` is
kept, its description and frame sides with it; the pick has marked the other options rejected
(a place chosen in words is marked with `status`). Another plate of the same place (another
angle, another time of day) is an entry of its own with `variant_of` naming the place, so the
library shows one place with all its pictures:

```text
library_upsert(section="Locations", name="Lamp room, night", tag="@lamp-room-night", media_from="@lamp-room-night-b", status="approved", description="...")
library_upsert(section="Locations", name="Lamp room, night, option A", tag="@lamp-room-night-a", status="rejected")
```

A person who wants something else for a place gets three new options for it, as for a face. Once
every face and key place is locked, call `media_route` with `developed=true` (above).

## 5. The structure and the storyboard

Show the film written out (story.md): its parts and scenes, each with its beats and seconds, and
every line of dialogue in full, for the person to confirm with the locked faces and places. Then
each part's storyboard sheet, made in the locked look with the character sheets, the place, and
`@style` as references (storyboard.md), all shown in one message with a plain line inviting changes. The
takes start once the person says the boards are right, or says go before they are made, which skips them.

## The direct route

With `direct=true` the order is the same and nothing waits: choose the style yourself, make its
one style frame, keep it as `@style`, and say the style and the characters in the message that
starts the work. The cast (one face a character and then its sheet), the places, the voices,
and the score are made in it before any take, then the storyboards, then the takes.

## A later episode

A later episode of a show keeps its `@style`, `cast.md`, cast, voices, and look line: its brief is
the episode's own story in a few lines, with no look card, and a new character or place is the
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

Then the look card:

> **How should The Keeper's Dog look?**
>
> A tab of art styles (hyper-realistic, 3D animated, watercolor, oil painting, knitted wool, anime, each
> playing its example), a tab of lights, and a tab of colors, each shown as pictures.

Then, with the watercolor picked, Edda lifting the dog into the lamplight in it, a cast card for each character, and, once the faces are locked, the places card:

> **The places**
>
> Three ideas of each place, in the watercolor. I recommend B for the lamp room: the lamp is the
> only warmth in a blue dark. A for the rocks: the lighthouse high above makes the climb look
> long. C for the jetty: the gray dawn leaves the boat small against the sea.
>
> The lamp room, the rocks, and the jetty, each with its three pictures, A to C; the recommended
> one marked.
>
> **These are the places**

Then the film written out, and its storyboards.
