<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Prompting with references

How a prompt names its references, the camera language that steers a shot, worked prompts for
stills and shots in every format, and how to fix a result. It serves every `generate_image` and
`generate_video` call, whoever makes it. Which entries exist and how they are made is library.md;
tests, the shot list, and takes are shots.md.

## How references reach the model

You pass library tags in `references` and write the same tags in the prompt. The control plane
sends each tag's newest image (for a video call, a take's video or a track's audio where the
entry has no image), in the order of `references`, and rewrites the prompt for the model, which
knows references only by position:

```text
references: ["@mara", "@kitchen-night"]
prompt:     "Medium shot. @mara turns from the window of @kitchen-night. Static camera."

the model reads:
"Medium shot. @Image1 turns from the window of @Image2. Static camera.

@Image1 is Mara. @Image2 is Kitchen, night."
```

A take given as a reference becomes `@Video1`, and audio `@Audio1`, each kind counted on its own.
So:

1. Write every reference's tag in the prompt where it belongs. A tag in `references` that the
   prompt never names is an image the model was not told what to do with.
2. List `references` in the order the tags first appear in the prompt.
3. Introduce each tag once with its entry's description, word for word: "@mara, a 34-year-old
   woman with close-cropped black hair in a red raincoat". Then refer to it by tag, never by a
   new nickname.
4. A tag that is not in `references` stays in the prompt as plain text and means nothing to the
   model: reference it or describe it in words.

The most references one call takes is in each tool's `references` parameter, and a call over it
is refused with the number. Two to four per shot is the working range: the characters in frame,
the place, and the prop the shot is about. Every extra reference competes for the model's
attention.

## Prompt anatomy for a shot

The standard is the `cinematic` skill's `references/shot-writing.md`: a shot is written until the
model has nothing left to invent, 140 to 220 words (an insert of 2 seconds or less, 80 or more),
present tense, concrete nouns and verbs. In this order:

1. **Camera:** size, lens, angle, where it stands, and its move from start to end with its speed.
   "Close-up, slightly low angle, 85mm, past the kettle; a slow push-in that ends on her eyes."
2. **Frame:** foreground, middle, background, where in the picture each thing is, who is in front
   of whom, what is soft and what is sharp.
3. **Action:** who (tag and description) does what, in order, with times: eyes, head, hands,
   body; one main action, single and clear, and a second in another plane.
4. **World:** where (tag), the time of day, the key light, what it falls on, and three things or
   more moving by themselves, each with its direction and pace.
5. **Style line:** the film's look in one sentence, identical in every shot of the project.
6. **Sound:** each effect tied to what is seen, and dialogue in full: `She says quietly: "You
   said you'd come back."` One or two short sentences a shot.

A locked-off camera is alive inside, and no more than a third of a film's shots are locked off.
An endpoint that reads one paragraph gets all of this as one paragraph. Leave out what the references already show (the color of her coat when @mara is a reference is
fine to repeat as identity; a paragraph of costume detail is not), negations ("no people" works
less well than "empty"), and on-screen text (add it in the edit).

## Camera language

| Shot sizes | |
|---|---|
| Extreme wide (EWS) | the place dominates, figures tiny |
| Wide / full (WS, FS) | whole body with room around it |
| Medium (MS) | waist up |
| Medium close-up (MCU) | chest up |
| Close-up (CU) | face fills the frame |
| Extreme close-up (ECU) | eyes, a mouth, a hand on the locket |
| Insert | an object detail that tells the story |
| Two-shot, over-the-shoulder (OTS) | two people; past one's shoulder to the other's face |

| Angles | |
|---|---|
| Eye level | neutral |
| Low angle | power, threat, heroism |
| High angle | vulnerability, surveillance |
| Overhead / top-down | pattern, isolation, a product on a table |
| Dutch (tilted) | unease, use rarely |
| Point of view (POV) | through a character's eyes |

| Moves | |
|---|---|
| Static, locked off | stillness, tension, dialogue |
| Push-in / dolly in | growing importance or realization |
| Pull-back / dolly out | reveal, isolation |
| Pan, tilt | follow or reveal along an axis |
| Tracking / truck | move alongside the subject |
| Crane or jib up / down | open or close a scene |
| Handheld | urgency, documentary |
| Gimbal follow | smooth pursuit behind or ahead of a character |
| Orbit / arc | around a subject at a turning point |
| Whip pan | energy, a hard transition |
| Rack focus | move attention from one plane to another |

**Lens.** 14-24mm wide (space, distortion close up); 35mm (natural, dialogue masters); 50mm
(eye-like); 85mm (portraits, soft background); 135mm and longer (compression, voyeurism); macro
(product detail); anamorphic (oval bokeh, horizontal flares, a scope look with 21:9).

**Depth of field.** "Shallow depth of field, background soft" isolates; "deep focus" keeps the
room in play.

**Light.** Key, fill, rim; motivated by a practical (lamp, window, screen); golden hour, blue
hour, overcast soft light, hard midday sun; high-key (bright, low contrast, ads and comedy),
low-key (dark, contrasty, thriller); neon and mixed color temperatures for night city.

**Motion and time.** "Slow motion" and "time-lapse" are understood; for speed changes you plan
to make in the edit, generate at normal speed and retime there.

## Stills: worked prompts

**A character's face** (`references: ["@look"]` for its style only, `model: "quick"`,
`aspect_ratio: "3:4"`, one call a character, saved into `@mara`):

```text
Portrait photograph of Mara, a 34-year-old woman with close-cropped black hair, an oval face,
dark brown eyes and a small scar through her left eyebrow, wearing a red knee-length raincoat.
Neutral expression, looking at the camera. Soft even studio light, plain mid-gray background,
85mm, natural skin texture.
```

**Turnaround sheet** (`references: ["@mara", "@look"]`, the locked face and the style;
`aspect_ratio: "16:9"`; saved into `@mara`, whose reference it becomes):

```text
Character turnaround sheet of @mara, the same woman as the reference, full body, four views
side by side on a plain mid-gray background: front, three-quarter left, profile left, back.
Same red knee-length raincoat, gray knit, black jeans, ankle boots in every view. Even soft
light, no shadows on the background, no text, no props.
```

**Face** (`references: ["@mara"]`, `aspect_ratio: "1:1"`, saved as `@mara-face`): "Close-up portrait of @mara,
the same woman as the reference, three-quarter view, neutral expression, soft key light from the
left, plain gray background. Keep every facial feature identical."

**Wardrobe variant** (`references: ["@mara"]`, saved as an entry of its own such as
`@mara-wet`): change one thing and say what stays: "... the same woman, same hair and face, now
soaked from rain, raincoat dark with water, hair plastered to her forehead."

**Environment plate** (no people, at the film's aspect ratio):

```text
Empty small apartment kitchen at night, third floor. A single amber pendant lamp over a worn
wooden counter, a window on the right with rain streaks and blurred city lights, a back door
on the left wall. Wide establishing view from the doorway at eye level, 24mm. Cinematic,
muted palette of amber and blue, no people.
```

Then the reverse angle with `references: ["@kitchen-night"]`: "The same kitchen as the
reference, seen from the window looking back toward the back door ..."

**Prop or product sheet:** "Product photograph of @locket, the same object as the reference:
front, open, and side views on a plain light-gray background, soft box lighting, macro detail
of the engraving, no hands." Add one "held between a thumb and forefinger for scale".

**Composite test** (before any video): `references: ["@mara", "@kitchen-night"]`,
"@mara standing at the counter of @kitchen-night, medium shot ..." If identity or place drifts
here, it will drift in video.

## Shots: worked prompts

**Drama, establishing** (`["@mara", "@kitchen-night"]`, 6 s, 9:16, 720p):

```text
Wide shot, 24mm, eye level, from the hall through the kitchen doorway; a slow push-in that ends
just past the table. Foreground left, soft: the dark door frame and a coat on a hook. Center:
@mara, a 34-year-old woman with close-cropped black hair in a red raincoat, at the counter of
@kitchen-night, her back half to us. Top right: the rain-streaked window, blurred city lights
beyond. Bottom center: a chair pulled out from the table. She stands still, then her head turns a
little toward the chair, then her hand lifts off the counter. The amber pendant sways barely, its
light sliding across the table; rain runs down the glass in crooked lines; steam rises from the
kettle and leans left; a calendar page stirs late in the draft. Cinematic, muted amber and blue,
soft film grain. Rain on glass, the hum of the refrigerator, the pendant's small creak.
```

**Drama, dialogue single with lip-sync** (`["@jonas", "@kitchen-night"]`, 5 s):

```text
Medium shot, 35mm, eye level, across the kitchen table; the camera holds still. Foreground bottom
right, soft: the back of a chair and the rim of a mug. Center: @jonas, a man in his forties,
soaked through, a fresh cut above his left eye, in the open back door of @kitchen-night. Behind
him, top left: the dark yard and one far lit window. He steps onto the mat, his eyes find the
counter before his head does, he wipes his mouth with the back of his hand, catches his breath,
and says flatly: "You kept it." Warm light from inside on his face, cold blue on his shoulders.
Rain slants right to left behind him; drops fall from his sleeve at uneven moments; a paper on the
table lifts at one corner in the draft; the door swings an inch and stops. Cinematic, muted amber
and blue, soft film grain. Rain loud through the open door, water ticking on the mat.
```

**Reaction close-up** (`["@mara", "@locket"]`, 5 s, 1080p):

```text
Close-up, slightly low angle, 85mm, shallow depth of field, from just above the counter; a slow
push-in ending on her eyes. Foreground bottom center, sharp: her hand and @locket, a small
tarnished silver locket, its chain hanging over the edge. Upper middle: @mara, a 34-year-old woman
with close-cropped black hair in a red raincoat. Behind, top right, soft: the blue window. She does
not look up; her eyes stay on the locket, her fingers close around it one by one, the chain stops
swinging, her throat moves, and she says quietly: "You said you'd come back." The pendant's warm
key on her left cheek flickers once; rain shadows crawl down the other; a loose thread on her cuff
trembles; steam drifts across the background from left to right. Cinematic, muted amber and blue,
soft film grain. Rain on glass, the chain's tick on wood.
```

**Vertical show hook** (`["@ava", "@ballroom"]`, 5 s, 9:16, 720p):

```text
Close-up, eye level, 50mm, vertical frame; a short snap push-in as the wine lands, then still.
Upper middle: @ava, a young woman in a white satin gown with her hair pinned up, in @ballroom, a
crowded chandelier-lit ballroom. Foreground bottom left, soft: a waiter's tray of glasses. Top:
chandelier drops, blurred bright. Behind her right: two guests turning to look, one raising a hand
to their mouth. Her eyes drop to the red wine splashing across her dress, then her chin, then her
hand lifts away from the stain; she gasps, holds, and her face hardens as she looks up at the
camera. Chandelier light glitters unevenly on the satin; wine creeps down the fabric; a loose curl
swings at her ear; far dancers drift right to left and slow to a stop. Glossy, high-contrast,
saturated drama look. The music of the glasses and chatter drops to silence; a single gasp.
```

**Commercial hero** (`["@bottle", "@studio-sweep"]`, 5 s, 9:16, 1080p):

```text
Close-up product shot, three-quarter front, 100mm macro, a little below the cap; a slow orbit left
that reveals the side and ends with the cap in the upper third. Center: @bottle, a frosted glass
bottle with a matte black cap, sharp, on @studio-sweep, a seamless warm-white set. Foreground
bottom right, soft: one wet pebble. Background: the sweep's gentle gradient, brighter at top left.
Droplets bead and run down the glass at different speeds; a thread of cool mist drifts across the
base from left to right; its shadow lengthens slowly; a soft band of reflected light climbs the
side as the camera turns. Soft overhead key, crisp rim light outlining the bottle. Premium, clean,
minimal. A soft low whoosh, one drop ticking onto the set.
```

Plan the label to be replaced: models redraw text unreliably. The real label is laid over the
pack shot in FilmCraft, and the end card is a clip of its own in the edit.

**Insert** (`["@locket"]`, 4 s):

```text
Extreme close-up, overhead, macro; a barely perceptible push toward the photograph. Center: @locket,
a small tarnished silver locket, open in a palm; inside, a faded photograph of a boy. Top left, soft:
the edge of a red cuff. Bottom right: wet wood grain. The fingers curl in a little, stop, and the
thumb wipes the glass once. A rain shadow crawls across the palm; a drop falls beside it and spreads;
the chain slides off the heel of the hand, late. Cinematic, muted amber and blue, soft film grain.
Rain, the chain's small slide.
```

**Multi-shot take** (when the person wants the model to cut, or for a montage; 10-15 s): "Shot
1: wide ... Cut to shot 2: close-up ... Cut to shot 3: ..." Write each part in full, its main
action single and clear; you can still cut inside it in the edit.

**Continuing a shot:** give the previous take's tag as a reference, where it reaches the model as
`@Video1`, and say what continues: "Continuing @s01-sh20-t1: @jonas steps inside and closes the
door behind him ...". Where the new shot has to start on the exact picture the take ended on
(the same positions, light, and costume), give its last frame as an image reference instead or
beside it: `video_frame(tag="@s01-sh20-t1", save_to={"section": "Frames", "name": "S01 SH20 T1 end",
"tag": "@s01-sh20-t1-end"})` takes the last frame fully lit, past a fade to black, with no generation.

## Fixing a take

| Problem | Fix |
|---|---|
| The face drifts from the reference | Fewer references; add the face entry (`@mara-face`) as a reference; repeat the description word for word; a closer shot size |
| Two characters blend | One reference image per character, both described with their difference ("the older man", "the woman in red"); stage them apart in the frame |
| Wrong or extra camera move | Put the move right after the size and lens, once, with its start, end, and speed; two phases are said in order |
| Extra people appear | "@mara alone in the frame"; describe the empty space |
| Garbled text or logos | Remove text from the prompt; add it in the edit |
| Hands or objects morph | Simplify the action, keep hands still or out of frame, a wider or tighter size |
| Too static, nothing happens | A strong verb with a start and end inside the duration, a second action in another plane, and three things moving by themselves |
| Lip-sync off | Shorter line, closer shot, the speaker facing the camera |
| The look drifts between shots | The same style line in every prompt; fix the rest in the grade |
| The action is too fast for the duration | Lengthen by a second or two, or cut the action into two shots |

Change one thing per retake and say which, so the person learns with you what moves the result.

## What the tools take

The aspect ratios, the resolutions, the model choices, the shortest and longest clip, and the
most references are in the parameters of `generate_image` and `generate_video`, and a call
outside them is refused with the limit. Every prompt
here ends with the film's style line (`@look`'s `style_line`), the same words in every call.
