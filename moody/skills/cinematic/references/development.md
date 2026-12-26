<!--
This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0. If a copy of the MPL was not
distributed with this file, You can obtain one at https://mozilla.org/MPL/2.0/. -->

# The opening: their film on the page first, then the look, the cast, and the film

Every production (a film, a commercial, a series, a music video; not a quick single clip) shows, then asks. Until the
cast is locked, open nothing else: no `cards`, `storytelling`, `studio`, or `video` skill, no other page of this one.

| Reply | Its time | What the person sees | What they do |
|---|---|---|---|
| 1. Their moment | under a minute | The brief card, the key picture, then the look card | Keep or change the look |
| 2. The film on one card | under 90 seconds | The story, its key picture, and a face for each lead | Lock it all, or say what to change |
| 3. The film | a few minutes | The references, the storyboard, and the take card (a held video: that clip first) | Press Generate |

No picture here names a model. What is still open says `resolution="1K"` (about ten seconds); what the person locked
leaves it out. The opening has one key picture and at most one picture for each main character.

**The opening never makes or does any of this unasked:** a second candidate for a face; a character's attitudes,
emotions, or angles as separate pictures; props, places, voices, music, or storyboards before the lock; a plan card; a
subagent; library entries or sections ahead of the pictures; a look at a picture, or a repair of one, before the person
sees it; a message that says what the next one will make.

## Reply 1: their moment and the look

One message: the brief card, the key picture, the look card. Your first words are about their scene, never a limit.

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

**The key picture** is the most dramatic moment of this story with its leads in it, at the film's frame, drawn in the
look card's first style and kept as `@style` with the look line as its description. The look line is one sentence of the
medium, the line, and the texture, said word for word in every picture and take; it names no light and no color, which
the card's pick adds by itself. In 90 to 140 words before it: size, lens, and where the camera stands; foreground,
middle, and background; who is in front of whom; the instant of the action; where the light comes from; what is moving;
in a vertical frame, a plain bottom strip for captions.

```text
generate_image(resolution="1K", aspect_ratio="9:16",
  prompt="A lighthouse lamp room on a storm night, vertical medium-wide shot from knee height by the iron door, 28mm. In
  front, soft and large at lower left, a chipped blue enamel bowl on wet planks. In the middle Edda, a wiry, weathered
  woman of 61 with short gray hair, a white scar splitting her left eyebrow, a dark mole high on her right cheekbone, a
  navy sweater with patched elbows, kneels and lifts a young brown dog, soaked and all ribs, one ear white, his nose
  above her forehead. Behind them the great glass lens fills the top right, pouring warm light on them; at top left,
  black panes streaming with rain and a small boat lantern on the blue sea. Water flies from the dog's shaking coat, her
  loose sleeve swings. The bottom strip is plain dark floor. Hyper-realistic live action: true skin and wool, fine film
  grain, sharp where the eye goes. No words, letters, numbers, or logos.",
  save_to={"section": "Archive", "name": "Style", "tag": "@style", "description": "Hyper-realistic live action: true skin and wool, fine film grain, sharp where the eye goes."})
```

**The look card** comes last: hyper-realistic (`mf-hyperreal`) and 3D animated (`mf-3d`) first, then three to five more
art styles that suit this story, three to six lights, and three to six palettes, your recommendation first in lights and
palettes. Say in a line beside it that the picture is in the first style and another pick redraws it.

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

- **A script that says the story, the style, and the length** (the frame is theirs or 9:16), or "just make it": nothing
  is asked. It is the direct route: `media_route(..., direct=true)`, then one message with the key picture, the faces,
  and the story on a card with no `submit`, and, once they land, all of reply 3 (its take card with `look=` their words
  for the style). Their lines stay theirs; a gap you fill is said as your suggestion.
- **A style in words, the project's video style, or "you choose"**: no look card and no brief card. Reply 2 is the first
  reply, since its card holds the story, and it makes the key picture first; a light or colors they left out are yours.
- **A picture for the style**: neither card either. Its reading (medium, palette, light, line) is the look line, and the
  picture is `@style`: `library_upsert(section="Archive", name="Style", tag="@style", media_from="@their-picture",
  status="approved", description="the look line")`. Then reply 2, its key picture saved as `@key`, made from `@style`.
- **A script or a story**: it is read, never invented over, and no trend is read for it; a stronger first shot is
  offered once, in a line.
- **A famous character or star**: cast original ones and never ask. No prompt has their name, their film, or their
  outfit, pose, and props together; each face differs from theirs in three named ways, in specifics of bone and hair.
- **Themselves or someone they know**: ask whether that person agreed to be shown, once, on a card after the brief card
  that ends the reply; with a yes, their photograph joins `@style` in the `references` of their face.

## Reply 2: the film on one card

One message: one face for each lead and the card. The faces wait for the key picture and the card for all of them by
themselves. Where the look picked is another than the key picture's, make the key picture again first in this message,
saved to the same tag with the new look line. Where the person left light and colors to you, the message's first call
fixes this story's own, `scene_look(action="fix", words="oven amber against deep night blue")`.

**A face** is one portrait for each lead, someone with a line or in more than one part, kept as that character's own
entry. In 60 to 90 words before the style sentence: age, build, skin, hair, eyes, brows, two unmistakable marks, the
collar, bearing and resting expression, light, and a plain ground. Set each lead apart in outline and main color, so
they read at phone size. The marks are said word for word in the key picture too, which makes them the same person. A
child, an animal, or a robot is a lead like any other (an animal's prompt leaves the sentence about garments out);
someone who passes through stays a line in the story. How they act is in the one expression, and later in the takes.

```text
generate_image(resolution="1K", aspect_ratio="3:4", references=["@style"], scene="none",
  prompt="A head-and-shoulders portrait of Edda, a wiry, weathered woman of 61: narrow square shoulders, wind-browned
  skin, deeply lined, short gray hair cropped unevenly above the ears, pale gray eyes, straight heavy brows, a white
  scar splitting her left eyebrow, a dark mole high on her right cheekbone, the high ribbed collar of a navy sweater.
  Chin level, mouth shut, she looks just past the viewer, dry and watchful. Plain paper-gray ground, even soft light.
  Style from @style: its medium, palette, light, and texture only; ignore its subject, its people, and its framing.
  Hyper-realistic live action: true skin and wool, fine film grain, sharp where the eye goes. Every
  garment is plain and unmarked: no maker's patch, label, tag, or badge. No words, letters, numbers, or logos.",
  save_to={"section": "Cast", "name": "Edda", "tag": "@edda", "description": "Edda, 61, wiry and weathered, short gray hair, a white scar splitting her left eyebrow, a dark mole high on her right cheekbone, a navy sweater with patched elbows"})
```

The dog's and Tomas's calls go beside them, like Edda's in their own words, kept as `@dog` and `@tomas`.

**The card** is the message's last call: the story in its numbered lines, the key picture, and every face with a name
and a line on who they are. `approves` names what its button locks.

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

**Something to change** is one message again: only what they named, at `resolution="1K"`, then this card. Words in its
field are a change even where they pressed the button: nothing was approved. **Another face** is one call, saved to the
same tag (the key picture is made again first only where it now shows somebody else). **"Give me options"** is three for
that character alone, in Archive as `@edda-a`, `-b`, `-c`, differing in build, age, and hair, on a `pick` in place of
that face (`"options": [{"value": "@edda-a", "label": "A", "image": "a"}, ...]`, `@edda` left out of `approves`); the
one picked is kept with `library_upsert(section="Cast", name="Edda", tag="@edda", media_from="@edda-b",
status="approved")`. **The style** ("warmer", "less outline") is `@style` again with the look line changed, and every
face from it.

## Reply 3: the references and the film

The lock starts it, and no approval stops it until the take card. One message (casting.md has each recipe) with: a
character sheet for each lead; one picture of each place; any prop a hand holds close; the score, for a film of several
takes alone; `cast.md`, voices in words; the film written out to read, a short line a shot with its seconds and dialogue
(story.md); and the plan again:

```text
media_route(intent="film", developed=true, seconds=90, aspect_ratio="9:16", media={"style": "@style", "cast": ["@edda", "@dog", "@tomas"]})
```

Its route names the recipe that follows (SKILL.md). Then the storyboard (storyboard.md), then the film's take on its
card. Each is shown as it lands. A small slip is said with an offer, never repaired unasked (a sheet with a view missing
is made again); places have options and a gray camera rehearsal is made (motion-guide.md) only when they ask.

**Where the state says one short clip with sound is held for them**, it is one clip of the strongest moment, made before any
sheet, place, or score: in place of the message above, one 10-second take that animates `@style` (role `frame`), with no
`model` and no `film`, on its card:

```text
show_take(title="Edda lifts the dog", takes=[{"take_id": "first-shot", "title": "Into the lamplight",
  "duration_seconds": 10, "aspect_ratio": "9:16", "references": [{"tag": "@style", "role": "frame", "note": "The first frame"}],
  "beats": [{"start": 0, "end": 10,
    "camera": "Medium-wide from knee height, 28mm, a slow push-in that ends close on the two faces.",
    "frame": "Foreground lower left, soft: the blue bowl. Center: the woman and the dog. Top right: the great lens.",
    "action": "She lifts the dog higher into the light; it shakes, water flying, then licks her chin, and she laughs once.",
    "world": "The lens turns and sweeps warm light across them; rain runs down the black panes; her loose sleeve swings.",
    "sound": "Storm wind, rain on glass, the dog's shake, one low laugh, a single cello note rising."}],
  "standing": {"look": "Hyper-realistic live action: true skin and wool, fine film grain, sharp where the eye goes."}}])
```

On Generate, `generate_video(take="first-shot")`; the work goes on with what is open (references, storyboard, the rest
of the film prepared), with no more video.

## The double reference

Every picture made after the key picture (a face, a sheet, a prop, a place, a still) says its style twice: `@style` in
`references`, and in the prompt "Style from @style: its medium, palette, light, and texture only; ignore its subject,
its people, and its framing." with the look line after it, so nothing drifts toward a photograph. A take carries the
style in its sheets and its places and says the look line in its prompt; `@style` is never one of a take's references,
where it would push out a sheet or a place (only a held clip animates it).

## The light and the colors

Beside the art style, its light and its colors are fixed as the scene's look, which the tools send with every picture and
take: do not restate them, or ask for a light that contradicts them.

- **Fixed** by the pick on the look card; said in words or shown in a picture instead, or left to you: `scene_look(
  action="fix", words=..., palette=[...], like="@ref")`. **A later word changes only what it names** (`light=...`).
- **A scene lit differently** has a look under its own name, `scene_look(action="fix", scene="rocks",
  light="lt-moonlight-place")`, and every picture and take names its `scene` from then on, `"film"` for the rest. For
  the person to pick it, a `look_picker` says `"for": "rocks"`.
- **`scene="none"`** is for faces, sheets, props on a plain ground, logos, and title art. A film take (`model=
  "cinematic"`) is sent only the look's sentences, so its places are made in the look first. Where a picture's result says
  it came out in other light or colors, go by your eye; never report the numbers.

## The same film by another road

- **A later episode** keeps the show's `@style`, `cast.md`, cast, voices, and look line, with no look card: its film
  card holds the episode's story and a face only for someone new.
- **Their own story in several styles**, only when they ask: three or four pictures of the telling moment at
  `resolution="1K"`, hyper-realistic first, alike but for the look line, as `@style-a` to `@style-d`, on a `pick`; the
  one picked is `@style` (`media_from="@style-c"`, `status="approved"`) and the key picture.
