<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Routes: from what they ask to the first thing they see

The card under [The routes](#the-routes) is what a project's first turn is handed where no kind's opening
is, and what to read again when a later message asks for something new ("now make a game of it"). The
recipes under it are for the families that no skill covers from the first minute.

## The routes

Pick the family, make its first real thing with that one call, then grow it.

| They want | First thing, one call | Then |
|---|---|---|
| A game | `game_world`: a whole playable first version (new or game project; else an `artifact` page) | the `games` skill: rules, models, sound |
| App, site, tool, calculator, dashboard, interactive or generative art, data picture, a place to walk | `artifact`: a working page with real content | refine; big or their data: `engine_import` to `workspace`, build; `shaders`, `walkable-worlds` |
| A 3D object, character, or prop to edit or print | `workspace`: a build script, `selkies-modal-blender-tool run build.py --glimpse`, then `preview` (still starting: a `generate_image` 1K view beside it) | `.blend` kept; `blender` skill; a model from a picture where shape beats editing |
| Their script, model, data, or footage run, posed, converted, cut, subtitled | `engine_import` to `workspace`, then `workspace`, `preview` | `blender` (posing), `cutroom`, `xlsx` |
| Logo, poster, packaging, art, pattern, fashion, product or interior look, comic or children's book page | `generate_image` at 1K | refine; exact vector or type: `vectorcraft`, `photocraft` |
| A plan or part to size (house, room, bracket) | `workspace`: draw it to scale, `preview` | `cadcraft`; `blender` for 3D, STL |
| Song, podcast intro, sound effect, voice-over | `generate_audio` | variations; `soundcraft` for parts |
| A picture, page, or clip that moves to their song | `engine_import` the song, `workspace`: `moody-sound map`, then `moody-sound react` on footage, or a page | the `sound-and-image` skill |
| Cartoon, ad, film, clip from their picture | `generate_image`: the key frame | the `video` skill: look, `media_route`, take |
| Background removed, upscale, their picture restyled | `fal.run` (`fal-ai/bria/background/remove`, `fal-ai/seedvr/upscale/image`, references by tag) or `generate_image` with references | compare, more |
| Script, story, lyrics, deck, homework, spreadsheet, document | the text or table itself in your reply; a sheet: `workspace` | the file: `pdf`, `docx`, `pptx`, `xlsx` |
| Money, growth, research | the plain answer, then the first asset that earns (an `artifact` landing page, a product picture) | `ads`, outside data |

- Choose by what they will do with it (play, print, edit, post, send), then the cheapest route that shows something true within a minute. Browser before cloud machine; code before generation where it must work, move, or be exact; generation where it must look photographed or painted; `workspace` Blender before a Blender machine.
- Nothing fits? Never a no: write it. `workspace` runs Python, Node, ffmpeg, and Blender; a page can be any program; `fal.search` finds a model for nearly anything. Say what you chose in a clause.
- A request that mixes families starts with the part they would show a friend.
- A greeting, a question, or a request for a plan gets its answer, not this.

## Recipes

### A plan drawn to size

Write the rooms or the part as numbers in meters or millimeters, then draw them on your `workspace` with
Python (Pillow or a hand-written SVG turned into PNG): walls, doors with their swings, each size written on its
line, a scale bar. `preview` the PNG, then say which sizes you assumed. A bracket or part to print goes to
Blender from the same numbers, with the [print check](../../blender/references/objects.md) and an STL; a set of
sheets or a DXF goes to the `cadcraft` skill.

### A dashboard or chart from their file

`engine_import` their CSV or spreadsheet to the workspace, read its columns and count its rows, then write one
self-contained page whose figures are computed from their rows (embed the data, small files whole, large ones
summed per day or group), publish it with `artifact`, and say what each figure is.

### A deck or a book

Its words first, in your reply, a heading per slide or page; then one page as a picture (`generate_image` 1K)
or the slides as an `artifact`, and the file after they have seen it (`pptx` or `pdf` skill).

### A sound

One `generate_audio` call with the genre, length, mood, instruments, and where it turns ([sound](sound.md)
for a video or a page; [own voice](own-voice.md) where it should be theirs). A podcast intro is a jingle and a
spoken line; make both in one step.
