---
name: shader-video-editing
description: Build localized video edits in GLSL and WebGL2. Use for replacing a moving subject, changing the colour or material of something with its own colour, turning a flat surface into water, adding light to a sky or restyling the whole frame of an existing clip. Each frame is a texture and every pixel of the result comes from a fragment shader.
---

# Shader Video Editing

Treat the clip as the locked camera. Each frame is the plate; a fragment shader selects the subject and redraws it. A state pass tracks the subject when it moves and measures the plate, so what is drawn matches the clip. Ask for the clip if it is missing. When a new clip is requested, generate the source separately, then perform the edit in GLSL.

## Choose the video operation

| Desired edit | Starting operator in `assets/studio/shaders/` | Calibrate on the new clip |
| --- | --- | --- |
| Replace a moving, coloured subject | `soap-bubble.glsl` | Key hue and chroma in the state pass, first guess, erased patch and size of the replacement |
| Replace a small bright subject | `ringed-planet.glsl` | Luminance levels, first search window, size relative to the tracked blob and light direction |
| Change the colour or material of a subject | `autumn-tree.glsl` | Oklab hue window and chroma range, the blur that marks the region and the target hues |
| Turn a flat surface into water | `flooded-square.glsl` | Mirror line in plate pixels, ripple size and reflection strength near and far |
| Add light behind silhouettes | `aurora.glsl` | Luminance levels of the sky key, the waterline if it is mirrored and brightness |

For the whole frame, use a selection of 1 and a material that is a function of the plate. `coast-styles.glsl` demonstrates anime cel, neon, ballpoint, thermal, woodblock, pixel art, art nouveau, risograph, chalkboard, pop art and watercolor.

## Author the edit

1. Measure the clip before writing: `python3 assets/studio/tools/inspect_clip.py CLIP.mp4` writes frames across the clip and one frame with a pixel grid. The shipped constants describe the example clips. Refit them for another clip, and prefer a key or a tracker to a fixed position when the camera moves.
2. Implement `float selection(vec2 uv)` and `vec3 material(vec2 uv, vec3 src, float phase)`. The host applies `mix(src, material, selection * mix)` once. `material` returns the fully processed color. See [the host contract](references/host.md) before adding an operator or a state pass.
3. Match the clip's exposure and optical cues in linear light. Measure them in the state pass instead of guessing: the colour of the air or the light, the peak the camera recorded, how soft it drew an edge, its grain. Draw nothing brighter, sharper or cleaner than the plate. For a replacement, erase the original from the surrounding plate before drawing over it, and reflect the cleaned plate. For a reflection, sample the plate itself so its motion carries over. Inspect the selection matte at the first, middle and last frame, then a strip of frames from the rendered clip.
4. Verify zero mix reproduces the clip, protected pixels are unchanged, and the edit acts inside its selection. Inspect the rendered video as well as the stills. The [runnable studio](assets/studio/) includes the examples, sources and browser checks.
