<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Running the multipass studies

The folders under `multipass/` are studies of more than one pass: a simulation, a bake, or a history
that a buffer carries from frame to frame. Each runs here as one `shader_check` or `shader_render`
call with `passes` and `channels`, laid out below. Ten of the eleven run; `duct-smoke` (a fluid
solver of eleven passes that run in a set order several times a frame) does not, since a shader here
has at most eight passes and each runs in the same order every frame.

## Contents

- [How to read a layout](#how-to-read-a-layout)
- [Simulations and feedback](#simulations-and-feedback)
- [Bakes run once](#bakes-run-once)
- [Pipelines of several passes](#pipelines-of-several-passes)

## How to read a layout

- **Sources** are the study's files, joined in the order given, each file whole. "The template up to
  `void mainImage(`" is everything before that line; "from `void mainImage(`" is that line and the
  rest. The library functions they call are brought in by the check, as in any shader.
- **common** puts a file in every pass, after each pass's own opening comments and `#define`s.
- A channel written `A nearest` is `{"pass": "A", "filter": "nearest"}`; `A previous` adds
  `"previous": true`. Every pass is `f32` unless the layout says `f16`, and the frame's size unless
  it gives `size`.
- Look at each study's still at 1 second before you change it: the bakes take seconds to draw here,
  and a pipeline's first frame is its starting state.

## Simulations and feedback

| Study | Sources | Passes | Image channels |
|---|---|---|---|
| `reaction-diffusion`: Gray-Scott patterns growing | image: `image.glsl`; A: `buffer-a.glsl` | A: size [320, 180], steps 5, iChannel0 A nearest | iChannel0 A linear |
| `grass-contact`: a ball rolling through grass that springs back | common: `common.glsl`; image: `image.glsl`; A: `buffer-a.glsl` | A: size [128, 129], step 0.0166667, steps 4, iChannel0 A nearest | iChannel0 A nearest |

The reaction-diffusion call, whole:

```json
{"source": "<image.glsl>",
 "passes": [{"name": "A", "source": "<buffer-a.glsl>", "size": [320, 180], "steps": 5,
             "channels": {"iChannel0": {"pass": "A", "filter": "nearest"}}}],
 "channels": {"iChannel0": {"pass": "A", "filter": "linear"}}}
```

## Bakes run once

Each bake is a pass with `"run": "once"`: it draws when the shader starts, and the image reads it.

| Study | Sources | Pass A | Image channels |
|---|---|---|---|
| `room-radiosity` (with `templates/pigment-chamber.glsl`): a lit room whose walls bleed color | Let C be the template up to `void mainImage(`, then `transport.glsl`. Image: `#define ROOM_RADIOSITY 1`, C, the template from `void mainImage(`. A: C, then `buffer-a.glsl` | size [20, 4], f16, run once, steps 4, iChannel0 A linear | iChannel0 A linear |
| `alpine-cache` (with `templates/alpine-valley.glsl`): the alpine valley reading its heights from a baked texture | Image: `#define ALPINE_CACHE 1`, then the template with its function `alpineHeight` renamed `alpineHeightExact` and followed by `domain.glsl` and `lookup.glsl`. A: `domain.glsl`, the template's functions `alpineValleyMask` and `alpineHeight` as they stand, `buffer-a.glsl` | size [1536, 1536], f16, run once | iChannel0 A linear |
| `curled-leaf` (with `templates/curled-leaf.glsl`): a curled leaf lit through a baked transfer atlas | Let L be the template up to `void mainImage(`. Image: `#define LEAF_TRANSFER_ATLAS 1`, L, `transport.glsl`, the template from `void mainImage(`. A: L, then `buffer-a.glsl` | size [512, 64], f16, run once | iChannel0 A linear |
| `sparse-volume-grid` (with `templates/sparse-fog-transport.glsl`): fog strands marched through a baked brick grid | Image: the template without its functions `sparseFogDensity`, `sparseBrickMajorant`, and `sparseBrickDensity`, and with `domain.glsl` and `lookup.glsl` put just before `float sunShaftProfile(vec3 p)`. A: the template's constants `VOL_MIN`, `VOL_MAX`, `BRICK_DIMS`, and `SIGMA_T_MAX`, its functions `strandCenter1`, `strandCenter2`, and `sparseFogDensityExact`, then `domain.glsl` and `buffer-a.glsl` | size [512, 256], run once | iChannel0 A nearest |
| `mesh-sdf-baker`: a capsule and a cup raymarched from a baked distance atlas | common: `common.glsl`; image: `image.glsl`; A: `buffer-a.glsl` | size [1024, 512], f16, run once | iChannel0 A linear |
| `jfa-2d-slice`: a jump-flood distance field beside the exact one | common: `common.glsl`; image: `image.glsl`; A: `buffer-a.glsl` | size [256, 256], run once, steps 10, iChannel0 A nearest | iChannel0 A nearest |

## Pipelines of several passes

`tidal-inlet`, a tidal inlet with a sluice gate, as a shallow-water simulation: common `common.glsl`,
image `image.glsl`, and three passes from the files of their names, each size [256, 144], step 0.008,
steps 4, every channel nearest.

| Pass | iChannel0 | iChannel1 | iChannel2 | iChannel3 |
|---|---|---|---|---|
| flux (`flux.glsl`) | state | flux | diag | |
| state (`state.glsl`) | state | flux | diag | |
| diag (`diag.glsl`) | state previous | state | flux | diag |
| image | state | diag | | |

`temporal-slate-reed`, wet slate and reeds with a reflection kept steady over frames: common
`common.glsl`, image `image.glsl`, passes A, B, and C from `buffer-a.glsl`, `buffer-b.glsl`, and
`buffer-c.glsl`, each the frame's size, every channel nearest.

| Pass | iChannel0 | iChannel1 | iChannel2 | iChannel3 |
|---|---|---|---|---|
| A | A | | | |
| B | A | A previous | | |
| C | A | C | B | A previous |
| image | C | A | B | A previous |

Both are among the slowest shaders here. On a busy renderer, a still at 320 by 180 took about 8
seconds for `tidal-inlet` and 27 for `temporal-slate-reed`, against under a second for
`reaction-diffusion`, `room-radiosity`, and `jfa-2d-slice`: render the slow ones as a still or a
short, small clip.
