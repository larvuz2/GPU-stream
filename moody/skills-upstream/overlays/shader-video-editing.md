---
description: Edit an existing clip with GLSL shaders on your workspace: replace a moving subject with something drawn, change one color or material, turn a flat surface to water, light a sky, or restyle the whole frame (cel, neon, risograph, watercolor). A shader drawn from nothing is shaders'; cuts and captions are cutroom's.
disciplines: media, animation, art
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Başak Özsoy's `shader-video-editing` skill as its author wrote it. Where it and this
section differ, this section holds.

- **Work in a copy of the studio.** Run every command with `workspace`, in the project's folder.
  The skill's folder there is `{skill_dir}`, read-only, so copy its studio once for the project,
  with the folder its renders go to, which `render.py` makes only for a render it names itself:
  `cp -r --no-preserve=mode {skill_dir}/assets/studio shader-studio && mkdir -p shader-studio/renders`.
  Every path the text below starts at `assets/studio/` is then under `shader-studio/`, and its
  tools run from inside it with your workspace's Chrome named first:
  `cd shader-studio && CHROME=/opt/hyperframes/chrome/chrome python3 tools/render.py shaders/NAME.glsl --fps RATE`.
  Read the operators and `references/host.md` with the Read tool, under the base directory the
  Skill tool names.
- **The example clips are not here.** `originals/` holds each example's `.json` (the prompt that
  made its clip) and no `.mp4`, so an example operator has nothing to run on until a clip is beside
  it, and its constants fit only the clip it was written for. Never show an example as a result.
- **The clip.** One from the library comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`; a new one is `generate_video`'s, kept in the library first, and a camera that
  does not move (five of the six examples' prompts open "Locked-off static tripod") keeps a
  tracker and a mirror line simple. Measure it:
  `python3 shader-studio/tools/inspect_clip.py library/TAG/FILE.mp4 -o shader-studio/look/NAME`
  prints its size, frame rate, and frame count, and writes `sheet.jpg` and `grid.jpg` there: look
  at both (`preview` with `look` and `step`). Then put it beside its operator, so
  `shaders/NAME.glsl` finds it: `cp library/TAG/FILE.mp4 shader-studio/originals/NAME.mp4`. A clip
  over 1920 pixels on a side is scaled down as it is copied, since every pixel is drawn on the
  CPU:
  `ffmpeg -v error -y -i library/TAG/FILE.mp4 -vf "scale='min(1920,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2" -c:a copy shader-studio/originals/NAME.mp4`.
- **Give every render the clip's frame rate.** `render.py` assumes 24 frames a second: without
  `--fps RATE`, with the rate `inspect_clip.py` printed, a 30 fps clip comes out slower and no
  longer fits its sound.
- **The operator.** Copy the nearest one of the table and its `.state.glsl` under the clip's name
  and refit its constants, or, where the edit is a key and a color, write a short one against the
  host contract (an Oklab hue key and a new hue is thirty lines; take the color functions from an
  operator). Write a file in one command with a quoted heredoc (`cat > shaders/NAME.glsl <<'GLSL'`).
  A shader that does not compile ends the render with the compiler's line, like
  `ERROR: 0:73: 'lenght' : no matching overloaded function found`: its line number counts the lines
  of `shaders/common.glsl` first (`wc -l`) and one for each `--define`.
- **Stills before the clip.** Render the matte and the edit at the first, a middle, and the last
  frame, each under a name of its own, since both views write `<out>_<frame>.png`:
  `--still 0 MID LAST --view matte -o renders/NAME-matte`, then the same without `--view` and with
  `-o renders/NAME-edit`. With a state pass a still draws every frame before it, and the rest of the
  clip after it unless `--frames 0:N` ends the run one past the last still. Look at them yourself
  (`preview` with `look` and `step`), fix what the matte takes that it should not, and then run
  `tools/verify.py shaders/NAME.glsl --frame MID`: its three checks have to say `ok`. Its compile
  checks say `skip`, since glslangValidator is not installed, and without `--frame` it reads
  frame 80, which a clip under 81 frames does not have.
- **The render and its sound.** `tools/render.py shaders/NAME.glsl --fps RATE` writes
  `renders/NAME.mp4`: H.264 with no sound. Put the clip's own sound back, from the project's folder:
  `mkdir -p exports && ffmpeg -v error -y -i shader-studio/renders/NAME.mp4 -i shader-studio/originals/NAME.mp4 -map 0:v -map 1:a? -c copy -shortest exports/NAME.mp4`.
- **Show and keep.** `preview` the result beside the clip it came from (both paths, `compare`), and
  keep it with `library_keep`. `--view wipe` splits every frame down the middle, the clip on the
  left and the edit on the right, where one picture tells it better.
- **Time.** Every frame is drawn on the CPU. Measured on a workspace, a frame of 1344 by 768 took
  0.3 s for a tracked replacement and 0.5 s for the anime cel style, and a frame of 1080 by 1920
  took 0.4 s for a color key, 0.5 s for the risograph style, and 1.4 s for the anime cel style: a
  six-second clip takes from under a minute to about four. Time 24 frames first
  (`--frames 0:24`), say how long the clip will take, and give the command `seconds` to fit.
- **Not here.** One clip in, one clip out: a second picture laid over the clip, a cut, captions,
  and a grade over a whole film are the `cutroom` and `filmcraft` skills'. The result is a new 8-bit
  H.264 encode of every frame, so the unchanged pixels are exact in the stills and the checks, and
  close in the clip. Keep the working copy out of what you deliver: nothing under `shader-studio/`
  is shown or kept but through `exports/` and `preview`.
