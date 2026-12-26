---
name: code-film
description: Make a short 3D film drawn entirely by C++ code in one of 630 ready looks from the style catalog (wet streets at night, thumbprint clay, papel picado, luxury watch light, ink wash, and more), adapted to the person's subject - a product, an idea, a place, an animal - and rendered on your workspace. Open it when the person picks a style from the catalog, or asks for a 3D film drawn in code, or wants their product or idea shown in one of these looks. Generated video is animated-short's, motion graphics with words motion's, a live GLSL loop shaders', a model built in an editor blender's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.

  references/upstream/, LICENSE, and the library on the workspace are petergpt/cpp-3d-styles (MIT, Copyright (c)
  2026 petergpt and contributors) at commit 839fc738a85513fc7bd14fb36076029e3d6ac89f, whose v1.0.0 skill archive
  is that commit's skills/code-to-video-cpp byte for byte. Taken in part: four references (atlas, motion,
  performance, printing) here unchanged, and the lookup script, index, recipes, sources, and stills on the
  workspace (`cutroom codefilm`). Left out: upstream's SKILL.md and agents/, its filmmaking, screening, direction,
  photography, rendering, and sound references (built on footage and a viewer the archive does not carry, and on
  a review by a named third-party model, which Moody's own review replaces), render-library/, sources.csv, the
  longer films, and films/parkour, a reconstruction of another company's footage that upstream's license excludes.
  CREDITS.md says the same with the license terms.
-->

# Films drawn in code

A code film is a short 3D film in which every surface, light, lens, and movement is written in
C++ and drawn frame by frame on your workspace: no generation, no model, no editor. The library
behind it has 630 numbered styles. Each is a working program that draws a six-second study (144
frames at 24 fps, 1024 by 576), a recipe that says what makes the look (form, surface, light and
lens, motion, the frame it is judged by), and which parts of the code to keep and which to change
for a new subject. You make the person's film by taking one style's program and changing its
subject, staging, and timing while keeping what makes the look. The catalog shows each style's
film; `cf-503` there is style 503 here.

## When this applies

- The person picks a style from the catalog (the turn's state names it, such as `cf-503`), or
  asks for one of these looks by name.
- They ask for a 3D film drawn in code, a short animated study, or their product, place, or idea
  shown in a look like one of these: a bottle under studio light, a delivery bike on a wet street
  at night, a logo idea in papel picado.

Not here: video generated from pictures by a model is `animated-short`'s (and `movie`'s,
`cinematic`'s for an acted short with people, in any art style); motion graphics where words and icons land on a
voice are `motion`'s; one GLSL fragment shader live in the browser, an abstract loop or a
raymarched scene, is `shaders`'; a model at real size, the person's own 3D file, or a product
rendered from its CAD is `blender`'s. A code film can still be a shot of their work: render it and
hand on the MP4.

## One question, then the film

Ask at most one thing before you make it: what the film is about, and only when you do not know.
When the person came from the catalog with a style, your first message says the style you will
use in a few words and asks that question with `ask_user` (two to four short subjects that suit
the look, as options; free text allowed). When they already said the subject, ask nothing: say
what you will make and make it.

Everything else is yours: which style if they named none, what to keep and change, the staging,
the camera, the timing, the length. A film that will be narrated adds the narrator question
([Sound](#sound)). Say each choice in a line as you make it. Never ask in film or
code words, and say nothing of what it takes to make it.

## The loop

Set `update_plan` to these steps as the work starts, and keep it current.

1. **The look.** With a style chosen, go on. Otherwise find one with `video_styles`, by the
   look's material, light, or movement words, not the person's story ("rain soaked neon
   reflections", not "my bakery opening"), and choose one yourself; show the person its picture
   only if they asked to choose.
2. **The source.** On your workspace:

   ```text
   workspace(command="cutroom codefilm show 503 && cutroom codefilm extract 503",
     description="Read the wet-street style's recipe and take its code")
   ```

   `show` prints the recipe; `extract` writes the working C++ to
   `codefilm/503-wet-streets-at-night/` and prints where it starts, what to keep (`keep`), and what
   to change (`change`) for a new subject. Read those two lines before any code. The folder's
   `README.md` names the files and functions; `recipe.json` has every measurement.
3. **The adaptation.** Read the functions `change` names, then rewrite them for the person's
   subject in the same units (meters) and the same helpers the file already uses; keep everything
   `keep` names exactly. [references/adapting.md](references/adapting.md) is the method, with a
   worked example, and says what to do when the new subject is a different size from the old one.
4. **Prove the hardest moment.** Draw that moment and its neighbors small before any film:

   ```text
   workspace(command="cutroom codefilm proof codefilm/503-wet-streets-at-night --at 0,48,76,110,143",
     description="Draw five frames of the new scene small")
   ```

   Look at `out/proof.jpg` with `preview(..., look=true)`. Then render the hardest second in
   motion at half size (`render ... --width 512 --start 60 --frames 36 --name test`) and look at
   its sheet. Fix what fails and proof again; never render the whole film to find a fault.
5. **The film.** `cutroom codefilm render DIR --name NAME` (references/commands.md): it uses
   every core, writes `out/NAME.mp4`, its cover `out/NAME.jpg`, and `out/NAME-sheet.jpg`, and
   fails, keeping the file, when the first frame is near black.
6. **Review it yourself.** Look at the sheet with `preview(..., look=true)`, and at single frames
   where something moves fast (`cutroom sheet codefilm/DIR/out/NAME.mp4 --at 2.0,2.5,3.0`). Check what the
   recipe's `check` line says to check, that the subject reads at a glance in every frame it is in,
   that nothing pierces or floats (wheels on the ground, feet on the floor), and that the first
   frame is a lit picture. Fix and render again before showing it. The upstream library's own
   instruction to have films reviewed by a particular outside model does not apply here: you are
   the reviewer, and the person is the judge.
7. **Deliver.** Its sound first (below). Then show the film on a
   delivery card with nothing to choose, straight from the engine (never a `preview`, which reads
   as work in progress), keep the film and its cover with `library_keep` in a `Code film`
   section, and end as the `studio` skill's delivery says: a short paragraph of what you made
   and the changes (another look, another subject, a longer cut, another score) offered in one line.

## Sound

A render comes without sound and is never delivered so, unless they asked for a silent film. Its score, the effects of what moves in it,
the sound of its place, and a voice where it has something to say are planned with its shots, as the
`studio` skill's `references/sound.md` says, and laid by the Cut Room's edit, which levels the mix to
-14 LUFS:

```text
generate_audio(kind="music", prompt="...", seconds=8, save_to=...)           a score a little longer than the film
generate_audio(kind="sound", prompt="...", seconds=4)                        an effect, or the place's ambience
generate_audio(kind="speech", prompt="the line", voice=...)                  a voice, where the film needs words
engine_import(engine_id="workspace", tags=["@..."])                          -> library/<tag>/01-<name>.wav
workspace(command="cutroom edit NAME add codefilm/DIR/out/FILM.mp4 && cutroom edit NAME sound 'library/<tag>/01-<name>.wav' --as music --fade-out 1 && cutroom edit NAME render")
                                                                             -> edits/NAME.mp4
```

The voice is the person's own where the account has one; while it has none, who narrates is the
one question asked with the script, its first option "Use your own voice", as the `studio`
skill's `references/own-voice.md` says. Lay a voice with `--as voice` (the music then ducks under it), and a sound effect on its moment
with `--as sfx --offset S`. Say the music's mood in the prompt from the film's (the recipe's `mood`
and light), never a named artist. `cutroom check edits/NAME.mp4 --size 1024x576 --fps 24
--any-length` confirms the sound and the loudness. The `cutroom` skill's
`references/commands.md` has `edit` and `check` in full.

## Time

Measured on a Cut Room workspace (references/commands.md has the measurements):

- Finding and taking a style's code: under a second. Building it: 5 to 10 seconds.
- Proofs: about 10 seconds for three frames at 512 wide.
- A six-second film at 1024 by 576: 15 to 30 seconds with the build (a paper style 15, a lit
  clay figure 21, the wet street at night 29), since `render` draws on every core at once.
- At 1920 by 1080 a frame takes about two and a half times as long: about a minute for six
  seconds.

Say the wait before a render, in plain words ("about half a minute"). A render that could take
more than five minutes (a long `--solo` timeline, or many shots in one command) runs as a job:
`selkies-modal-job start film -- cutroom codefilm render ...`, then `selkies-modal-job wait
film`, said first.

## What is not possible yet

- **No pictures, models, or logos brought in.** Every shape is built in code from boxes, tubes,
  balls, and meshes; the person's product is modeled from its description and photos you look at,
  not imported. A logo is redrawn as simple shapes, and only the person's own.
- **Lettering is limited.** Some styles draw a few block letters as neon or wire (`word`); a
  title or a line of words is set afterwards by the edit (`cutroom edit NAME set 1 --text`).
- **16:9 only.** The studies are composed for 16:9. A vertical film is a crop in the edit
  (`cutroom edit NAME size 1080x1920`, then `cutroom edit NAME set 1 --fill`), which loses the
  sides: say so before.
- **Six seconds a study.** A study draws frames 0 to 143. A longer film is several adapted
  studies joined by `cutroom edit`, or one program of your own with its own timeline (`--solo`,
  references/adapting.md).
- **A story of the person's own can be drawn tall, not cropped.** Its own program takes the height too, once its camera is set for
  it: [references/story.md](references/story.md).
- **No close human faces or hands.** The figures are sculpted from simple solids and read at a
  distance; a speaking face, a hand gripping a tool, or a person's likeness close up is the
  `cinematic` or `animated-short` skill's work. references/upstream/motion.md is upstream's craft
  for figures in motion, where a figure is the point.
- **No real person's likeness, no brand not the person's own, and no named artist's or film's
  look.** Some catalog styles are known by a studio's or a product's name; describe the look in
  your own words and never put the name in the film or its music prompt.
- **You do not watch video.** You judge motion from sheets and frames; the person watches the
  film.

## Show your work

- **Pictures go up without captions** unless the person asks: the proof sheet and the film appear
  by themselves. Where `preview` needs its caption, a few plain words.
- **Every video opens on a lit picture**, never black: `render` refuses a near-black first frame,
  and a night scene opens on its lamps. Its cover is a lit frame of it.
- **Before each step**, one line of what you are about to make and how long it takes; **after
  it**, one line of what was made.
- **The person never sees the code** unless they ask for it; when they do, the folder is theirs
  to keep (`library_keep` the `.cpp` and `.hpp` files you changed, with `asked` true).

## References

| Reference | Read it before |
|---|---|
| [references/adapting.md](references/adapting.md) | changing a style's code for a new subject, and a film longer than six seconds |
| [references/story.md](references/story.md) | a vertical film, or a story of the person's own with a character, in a style's look |
| [references/commands.md](references/commands.md) | the first `cutroom codefilm` command, for every option and what each prints |
| [references/upstream/atlas.md](references/upstream/atlas.md) | choosing between two styles, and carrying a look to a new story (upstream's method) |
| [references/upstream/motion.md](references/upstream/motion.md) | a film whose subject is a person or an animal in motion |
| [references/upstream/performance.md](references/upstream/performance.md) | fixing a figure's movement that looks wrong |
| [references/upstream/printing.md](references/upstream/printing.md) | a film of several shots from one program |

The files in `references/upstream/` are upstream's text unchanged. Where they say `python3
scripts/styles.py`, run `cutroom codefilm` (or that script, at
`/opt/cutroom/code-film/scripts/styles.py` on your workspace); their links into `footage/` and
`render-library/` point at material the library does not carry, so do not look for it; and
`../scripts/` is `/opt/cutroom/code-film/scripts/` on your workspace.
