<!--
This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0. If a copy of the MPL was not
distributed with this file, You can obtain one at https://mozilla.org/MPL/2.0/. -->

# The opening: the look, the story, and the cast, locked in under five minutes

Every production (a film, a commercial, a series, a music video, a directed sequence; not a quick single clip) opens in
three replies. This page holds all of them: their calls and their cards are written out here to copy. Until the cast is
locked, open nothing else: no `cards`, `storytelling`, `studio`, or `video` skill, and no other page of this one.

| Reply | Its time | What the person sees | What they do |
|---|---|---|---|
| 1. The look | under 45 seconds | The brief card, then the look card | Lock the look |
| 2. The film on one card | under 90 seconds | The story, its key picture, and a face for each lead | Lock it all, or say what to change |
| 3. The references | about 2 minutes, then the storyboard in 1 | Sheets and places as they land (a score for a film of several takes), the storyboard, then the take card | Approve the take |

No picture here names a model: each is made on the person's image model, Nano Banana 2 unless they
chose another. What is still open says `resolution="1K"`, about ten seconds a picture from words and
twelve from a reference, however many go at once; what the person locked leaves it out (2K).

**The opening never makes or does any of this unasked:** a second candidate for a face; a character's attitudes,
emotions, or angles as separate pictures; props, places, voices, music, or storyboards before the lock; a plan card; a
subagent; library entries or sections ahead of the pictures; a look at a picture, or a repair of one, before the person
sees it; a message that says what the next one will make.

## Reply 1: the brief and the look

**What is trending comes first**, where the story is yours to make up and `treg_call` is among your tools: two reads in
one message, with `media_route` where you have not called it yet, answered within about ten seconds.

```text
treg_call(tool="tikhub.tiktok-web-fetch-trending-searchwords", input={}, max_usd=0.005)
treg_call(tool="anyapi.tiktok.search.videos", max_usd=0.005,
          input={"query": "dog rescue", "datePosted": 7, "sortBy": 1, "max_items": 10,
                 "fields": "caption,views,shares,createdUtc,durationSeconds,url"})
```

The first is what people search on TikTok today, the second the week's most liked videos on the subject, asked for in
one or two everyday words. Take the situation, question, format, or feeling people respond to, and open the story on it.
Leave out real people, tragedies, and any character, game, show, song, or line that is not the person's. Where nothing
fits or a read fails, open on the strongest hook of your own, and never say that something trends unless you read it.

**The first three seconds pay.** The first part of the story is the event itself with its result seen, not the moment
before it, and nobody is introduced first. One large question stays open to the closing line.

Then one message with two calls and no picture. `media_route` answers `development` with the look card
ready in `first`, and every art style, with how to fit the card, beside it.

**The brief card** is a card to read, with no `submit`, in the person's language, short enough for a phone: what the
first three seconds show, with the trend it comes from where there is one; the story in two or three lines (who and
where, with a question already open; the one want; what goes wrong and then worse; the twist or cliffhanger); each
character as a name and a handful of keywords; and the length (43 seconds where they name none, or 44 or 45: then the
message says "43 seconds, the longest one take runs") and the frame over three to five numbered parts, each a `text` of
its own, the closing line last. It describes the film alone: no tool, model, or limit is named on any card of the
opening. A limit is met by a choice of the story: a child who does not speak says it with looks.

```json
{
  "title": "The Keeper's Dog",
  "components": {"type": "stack", "children": [
    {"type": "stack", "label": "The first three seconds", "children": [
      {"type": "text", "text": "A wave throws a dog onto the rocks, and a hand catches it by the scruff. Dog rescues are among this week's most watched videos."}]},
    {"type": "stack", "label": "The story", "children": [
      {"type": "text", "text": "On her last winter at the lighthouse, Edda pulls a half-drowned dog out of a storm. The supply boat could take it to the mainland; she keeps finding reasons to say no. In the last scene the boat leaves without it."}]},
    {"type": "stack", "label": "The characters", "children": [
      {"type": "text", "text": "Edda: 61, the keeper; wiry, weathered, short gray hair, a patched navy sweater; few words, dry."},
      {"type": "text", "text": "The dog: young, brown, one white ear, all ribs; wary, then devoted."},
      {"type": "text", "text": "Tomas: about 45, the boatman; broad, yellow oilskins; loud and kind."}]},
    {"type": "stack", "label": "The film: 90 seconds, vertical 9:16", "children": [
      {"type": "text", "text": "1. A wave throws a dog onto the rocks, and Edda catches it."},
      {"type": "text", "text": "2. The lamp room: she warms it, for one night only, she says."},
      {"type": "text", "text": "3. The boat comes for it, and she finds a reason to wait."},
      {"type": "text", "text": "4. The boat leaves without it. \"You'll want feeding, then.\""}]}]}
}
```

**The look card** follows it in the same message: hyper-realistic (`mf-hyperreal`) and 3D animated
(`mf-3d`) first, then three to five more art styles that suit this story, three to six lights, and
three to six palettes, your recommendation first in each. No style is the default.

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

**What the person brought** decides what is read rather than made:

- **A style in words, the project's video style, or "you choose"**: no look card and no brief card. Reply 2 is the first
  reply, since its card holds the story; a light or colors they did not mention are yours to fix there.
- **A picture for the style**: neither card either. Its reading (medium, palette, light, line) is
  the look line, and the picture is `@style`: `library_upsert(section="Archive", name="Style",
  tag="@style", media_from="@their-picture", status="approved", description="the look line")`. Then
  reply 2 in the same turn, its key picture saved as `@key` and made from `@style` as the faces are.
- **A script or a story**: the story and the characters are read from it, never invented over it, and
  no trend is read for it; a stronger first shot is offered once, in a line.
  Their lines stay theirs. A gap you fill (an age, a costume) is said as your suggestion.
- **A real person**: ask whether that person agreed to be shown, once, on a card after the brief
  card that ends the reply (SKILL.md, "The opening"); the look card comes after the answer. With a
  yes, their photograph joins `@style` in the `references` of their face.

## Reply 2: the film on one card

One message: the key picture, one face for each lead, and the card. The faces wait for the key
picture and the card for all of them by themselves, so nothing is sent in parts.

**The look line** is one sentence of the medium, the line, and the texture in the look picked, said word for word in
every picture and take of the film. It names no light and no color: those locked on the card are added by themselves.
Where the person left them to you, the message's first call fixes this story's own, `scene_look(action="fix",
words="oven amber against deep night blue")`.

**The key picture** is the telling moment of this story with its leads in it, at the film's frame, kept as `@style` with
the look line as its description. In 90 to 140 words before the look line: size, lens, and where the camera stands;
foreground, middle, and background; what is top left, top right, and bottom, and who is in front of whom; the instant of
the action; where the light comes from and its color, agreeing with what was picked; what is moving (cloth, rain, dust);
in a vertical frame, a plain bottom strip for captions.

**A face** is one portrait for each lead, someone with a line or in more than one part, kept as that character's own
entry. In 60 to 90 words before the style sentence: age, build, skin, hair, eyes, brows, two unmistakable marks, the
collar, bearing and resting expression, light, and a plain ground. Set each lead apart in outline and main color, so
they read at phone size. The marks are said word for word in the key picture too, which makes them the same person. A
child, an animal, or a robot is a lead like any other (an animal's prompt leaves the sentence about garments out);
someone who passes through stays a line in the story. How they act is in the one expression, and later in the takes.

```text
generate_image(resolution="1K", aspect_ratio="9:16",
  prompt="A lighthouse lamp room on a storm night, vertical medium-wide shot from knee height by the iron door, 28mm. In
  front, soft and large at lower left, a chipped blue enamel bowl on wet planks. In the middle Edda, a wiry, weathered
  woman of 61 with short gray hair, a white scar splitting her left eyebrow, a dark mole high on her right cheekbone, a
  navy sweater with patched elbows, kneels and lifts a young brown dog, soaked and all ribs, one ear white, his nose
  above her forehead. Behind them the great glass lens fills the top right, pouring warm light on them; at top left,
  black panes streaming with rain and a small boat lantern on the blue sea. Water flies from the dog's shaking coat, her
  loose sleeve swings. The bottom strip is plain dark floor. Watercolor painting in motion: translucent washes, soft
  bleeding edges, white paper grain showing through. No words, letters, numbers, or logos.",
  save_to={"section": "Archive", "name": "Style", "tag": "@style", "description": "Watercolor painting in motion: translucent washes, soft bleeding edges, white paper grain showing through."})
generate_image(resolution="1K", aspect_ratio="3:4", references=["@style"], scene="none",
  prompt="A head-and-shoulders portrait of Edda, a wiry, weathered woman of 61: narrow square shoulders, wind-browned
  skin, deeply lined, short gray hair cropped unevenly above the ears, pale gray eyes, straight heavy brows, a white
  scar splitting her left eyebrow, a dark mole high on her right cheekbone, the high ribbed collar of a navy sweater.
  Chin level, mouth shut, she looks just past the viewer, dry and watchful. Plain paper-gray ground, even soft light.
  Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
  Watercolor painting in motion: translucent washes, soft bleeding edges, white paper grain showing through. Every
  garment is plain and unmarked: no maker's patch, label, tag, or badge. No words, letters, numbers, or logos.",
  save_to={"section": "Cast", "name": "Edda", "tag": "@edda", "description": "Edda, 61, wiry and weathered, short gray hair, a white scar splitting her left eyebrow, a dark mole high on her right cheekbone, a navy sweater with patched elbows"})
```

The dog's and Tomas's calls go beside them, like Edda's in their own words, kept as `@dog` and `@tomas`.

**The card** is the message's last call: the story in its numbered lines, the key picture, and every
face with a name and a line on who they are. `approves` names what its button locks.

```json
{
  "title": "The Keeper's Dog",
  "components": {"type": "stack", "children": [
    {"type": "image", "src": "key", "caption": "Edda lifts the dog into the lamplight."},
    {"type": "stack", "label": "The story: 90 seconds, vertical", "children": [
      {"type": "text", "text": "1. A wave throws a dog onto the rocks, and Edda catches it."},
      {"type": "text", "text": "2. The lamp room: she warms it, for one night only, she says."},
      {"type": "text", "text": "3. The boat comes for it, and she finds a reason to wait."},
      {"type": "text", "text": "4. The boat leaves without it. \"You'll want feeding, then.\""}]},
    {"type": "gallery", "columns": 3, "items": [
      {"src": "edda", "caption": "Edda, 61. Keeps the light, and says little."},
      {"src": "dog", "caption": "The dog. Wary, then hers."},
      {"src": "tomas", "caption": "Tomas, 45. The boatman, loud and kind."}]},
    {"type": "field", "id": "change", "label": "Anything to change?", "lines": 2}]},
  "submit": "Lock it in",
  "waits": true,
  "approves": ["@style", "@edda", "@dog", "@tomas"],
  "media": [{"name": "key", "tag": "@style"}, {"name": "edda", "tag": "@edda"}, {"name": "dog", "tag": "@dog"}, {"name": "tomas", "tag": "@tomas"}]
}
```

**Something to change** is one message again: only what they named, at `resolution="1K"`, then this card. Words
in its field are a change even where they pressed the button: nothing was approved.

- **Another face**: one call, saved to the same tag. The key picture stays, since from here on only
  its style is used; where it now shows somebody else (a boy, now a girl), it is made again first.
- **"Give me options"**: three at `resolution="1K"` for that character alone, in Archive as `@edda-a`, `-b`, `-c`, that
  differ in the person (build, age, hair), never in mood or in clothes. The card leaves out a key picture that shows
  somebody else, and a pick takes the place of that face, `{"type": "pick", "id": "edda", "label": "Edda", "columns": 3,
  "options": [{"value": "@edda-a", "label": "A", "image": "a", "note": "Older, harder"}, ...]}`, and `approves` leaves
  `@edda` out. The one picked is kept with `library_upsert(section="Cast", name="Edda", tag="@edda",
  media_from="@edda-b", status="approved")`.
- **The style** ("warmer", "less outline"): `@style` again with the look line changed, and every face made from it.
- **The story**: its lines, and the key picture only where its moment changed.

## Reply 3: the references

The lock starts it, and no approval stops it until the take card. One message (casting.md has each recipe) with: a
character sheet for each lead; one picture of each place the piece uses; any prop a hand holds close; the score, for a
film of several takes alone; `cast.md`, voices in words; the film written out to read, a short line a shot with its
seconds and dialogue in full (story.md), since the detail is written once, on the take card; and the plan again:

```text
media_route(intent="film", developed=true, seconds=90, aspect_ratio="9:16", media={"style": "@style", "cast": ["@edda", "@dog", "@tomas"]})
```

Its route names the recipe that follows (SKILL.md). Then the storyboard (storyboard.md), then the take on its card. Each
is shown as it lands. A small slip is said in a line with an offer, never repaired unasked; a sheet with a view missing
is the one thing made again. Places have options only when the person asks. A gray camera rehearsal is made only when
they ask (motion-guide.md).

## The double reference

Every picture made after the key picture (a face, a sheet, a prop, a place, a still) says its style
twice: `@style` in `references`, and in the prompt this sentence with the look line after it.

```text
Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
```

The picture shows the model the style and the sentence names it, so nothing drifts toward a
photograph. A take carries the style in its sheets and its places and says the look line in its
prompt; `@style` is never one of a take's references, where it would push out a sheet or a place.

## The light and the colors

The art style is how the film is drawn or photographed. Its light and its colors are fixed beside
it as the scene's look, which the tools hold and send with every picture and take: do not restate
them in your own words, or ask for a light that contradicts them.

- **Fixed** by the pick on the look card. Said in words or shown in a picture instead: `scene_look(action="fix",
  words=..., palette=[...], like="@ref")`. Left to you: `words` of your own, as reply 2 fixes them.
- **A scene lit differently** has a look under its own name, `scene_look(action="fix",
  scene="rocks", light="lt-moonlight-place")`, and takes the rest from the film's. For the person to
  pick it, a `look_picker` says `"for": "rocks"`; without `for`, a pick is the whole film's. From then
  on every picture and take names its `scene`, `"film"` for the rest.
- **A later word changes only what it names**: "make it blue hour" is `scene_look(action="fix",
  light="lt-blue-hour-place")`, and the palette stays. A part is cleared by giving it empty.
- **`scene="none"`** is for faces, sheets, props on a plain ground, logos, and title art.
- **A film take** (`model="cinematic"`) is sent only the look's sentences, so its places are made in the look first.
- Where the line under a picture says it came out brighter, warmer, or in other colors, look at it,
  and go by your eye; never report the numbers.

## The same film by another road

- **The direct route** (`direct=true`: "just make it"): the same order with no card that waits. Choose the style
  yourself, make reply 2's pictures, say the story, the style, and the cast in the message that starts the work, and go
  on through reply 3 to the takes.
- **A later episode**: it keeps the show's `@style`, `cast.md`, cast, voices, and look line, and has no
  look card. Its film card holds the episode's story and a face only for someone new.
- **Their own story in several styles**, only when they ask: three or four pictures of the telling
  moment at `resolution="1K"` in one message, hyper-realistic first and 3D second, their prompts alike to the
  word but for the look line, kept in Archive as `@style-a` to `@style-d`, on a card with a `pick` of
  them. The one picked is `@style` (`media_from="@style-c"`, `status="approved"`) and the key picture.
