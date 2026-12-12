<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Stills, motion, and the score: the calls

Every generation of a mini film, with the tool, the model, and the settings to use. The cast
sheet and the voices are in casting.md. Tags start with the film's slug (`@slice-s03`).

| What | Tool | Model | Settings |
|---|---|---|---|
| A still | `generate_image` | `best`, the default (Nano Banana Pro, its edit endpoint with references) | `aspect_ratio: "9:16"`, `resolution: "2K"`, the shot's people as `references` (14 at most), `count: 1` |
| A clip | `generate_video` | `"bytedance/seedance-2.5/image-to-video"` (its still as the first frame) | the still's tag as the one reference, `duration_seconds` 4 to 30, `resolution: "720p"`, `audio: false`, no `aspect_ratio` |
| A line | `generate_audio` | `kind: "speech"` (Gemini 3.8 Flash TTS) | the picked `voice`, its `style` |
| The score | `generate_audio` | `kind: "music"` (MiniMax Music 3) | `lyrics` a sheet of structure tags and no `instrumental` (below), `seconds` a little over the film's length, up to 300 |

## The look sentence

One sentence of look words, written into `plan.json` as `style` and pasted word for word at the
end of every still's prompt. It fixes the film stock, the light, and the frame, and it forbids
writing and bands at the edges, which an image model may otherwise add to a tall picture:

```text
Photoreal still from a film shot on 35mm, 50mm lens, shallow focus, soft light from lamps and windows, warm muted
color, fine grain, real skin with pores and lines, ordinary faces. The picture fills the whole tall frame to every
edge, with no bands, borders, or picture inside a picture. No words, letters, numbers, signs, or logos anywhere.
```

Change the light words to suit the film (low sun, overcast, neon at night); keep the last two
sentences in every film.

## A still

In this order, in two to four sentences, then the look sentence:

1. **Framing**: close on a face, hands only, a wide view, from behind, over a shoulder, in a
   mirror.
2. **Who**: each person by tag, then their description and marks as the entry has them. Only
   the people in the shot are named and referenced.
3. **What they do**, frozen at its clearest instant, and **where**: the place in the same words
   in every shot of it.
4. **The light**, and where it comes from.

```text
generate_image(prompt="Close on @slice-cook, a broad man of 55 with olive skin, a shaved head, heavy brows, a pale
  burn scar across the back of his left wrist, a chipped front tooth, a gray apron over a white T-shirt, setting a
  plate with a slice of cherry pie on a worn diner counter, his scarred wrist toward the camera. A small all-night
  diner, chrome stools, a rain-streaked window behind him. Warm light from a lamp over the counter, cold blue night
  in the window. Photoreal still from a film shot on 35mm, ... No words, letters, numbers, signs, or logos anywhere.",
  references=["@slice-cook"], aspect_ratio="9:16", resolution="2K",
  save_to={"section": "Mini film", "name": "The Extra Slice, s03", "tag": "@slice-s03"})
```

- **A shot with nobody in it** (an object, an empty room, the wall of drawings) has no
  references and says "nobody in the frame".
- **A shot that shows a photograph of a person** names who is in the photograph by tag and
  references them: an unnamed face in a photograph comes back as a stranger.
- **Two people in one shot** are told apart in words as well ("the older man on the left, the
  woman in the gray coat on the right"), each with their own reference.
- **The line's shot** shows the listener, hands, the object, or a wide view; the speaker, if in
  frame, is turned away or small.

Make every still in one step, each its own call (or subagents in batches of four or five), then
run `cutroom minifilm stills` (plan.md) before the person sees them.

## A clip

A clip starts on its still and moves a little. Write the one small motion of the shot, then
these motion rules, word for word in every clip:

```text
Slow, small movement, as a real film camera would see it. People breathe and blink. Lips stay together; nobody
speaks. Nobody looks into the camera. Faces, hair, clothes, and the room stay exactly as the first frame shows them.
No writing appears.
```

Where the motion is a look, say where it goes ("she lifts her eyes to the window"): a face told
only to look up turns to the lens.

```text
generate_video(prompt="He slides the plate across the counter and lifts his eyes to the girl. Slow, small movement,
  as a real film camera would see it. People breathe and blink. Lips stay together; nobody speaks. Nobody looks into
  the camera. Faces, hair, clothes, and the room stay exactly as the first frame shows them. No writing appears.",
  references=["@slice-s03"], model="bytedance/seedance-2.5/image-to-video",
  duration_seconds=4, resolution="720p", audio=false,
  save_to={"section": "Mini film", "name": "The Extra Slice, s03 clip", "tag": "@slice-s03-clip"})
```

- **Read the endpoint once first**: `fal_model(endpoint="bytedance/seedance-2.5/image-to-video")`
  at the start of the step, so its inputs are the ones you send.
- **The one reference is the still.** It reaches the endpoint's starting-frame field, so the
  clip opens on the exact still. Give no other reference: a second picture is refused.
- **`duration_seconds`** is the shot's `secs` rounded up, and never under 4: the endpoint makes
  4 to 30 seconds, and the edit cuts each clip to its shot.
- **`audio: false`**: the clip's own sound would bring invented voices and music; the edit lays
  the lines, the score, and the room.
- **No `aspect_ratio`**: the endpoint takes the shape of its still.
- **720p** is what the full film is built from. A quick try of one hard shot can be `"480p"`.
- **A shot marked `"still": true` gets no clip.** The edit moves the camera over its still.

Make every clip in one step, or through `animation` subagents in batches, and look at them
together as a sheet (plan.md) before you go on.

## The score

One instrumental piece in one call, slow and sparse, ending on a real ending. Ask for it with a
lyric sheet of structure tags and no words rather than `instrumental: true`: the music model
sets a piece's length by its sheet, and the one `[instrumental]` tag that `instrumental: true`
sends can stop far short of `seconds` (23 seconds where 52 were allowed, where the sheet below
made 40). The prompt's "no voice" keeps it instrumental.

```text
generate_audio(kind="music", seconds=70,
  lyrics="[intro]\n[instrumental]\n[instrumental]\n[instrumental]\n[outro]",
  prompt="Instrumental, no voice. A slow, tender score for a short film: a soft felt piano alone at first, then low
  strings under it that grow a little and resolve warmly at the end, 66 bpm, quiet and unhurried, with a clear final
  chord and a natural fade.",
  save_to={"section": "Mini film", "name": "The Extra Slice, score", "tag": "@slice-score"})
```

`seconds` is the most it may run: the film's length from `cutroom minifilm check`, plus about
ten; the piece often stops earlier, and its result says how long it is. It comes back as a WAV:
bring it in as `music/score.wav`. With `"align": "end"` in the plan, the edit lines the piece's
ending up with the film's last frame, so the held last picture plays under the final chord; a
piece shorter than the film comes in under the room sound partway through, faded in, which suits
a cold open. One under two thirds of the film is made again with another `[instrumental]` in
the sheet. The person hears it and says
yes, or `count=2` gives two to choose between by ear. A film with no score is `music` left out
of the plan: room sound alone.

Room sound (rain, a quiet room) is made by the edit from each shot's `amb`; nothing is
generated for it.
