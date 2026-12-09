# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Motion graphics drawn in code: one world, one camera, and elements that land on the words of a voice.

The modules, each with its mechanism in its own docstring:

- `core`: sizes, palettes, fonts by role, paper and specks, compositing,
  halftone and cut-outs, rough shapes, text, handmade motion, curves, ink,
  and the `World` and `Style` types.
- `camera`: camera keys, punches and shakes, the world's mip pyramid.
- `spec`: the scene file, its validation, and its cues resolved to frames.
- `timing`: word times from the voice, aligned to the written script.
- `elements`: the kinds every style shares and the registry styles add to.
- `sound`: foley synthesized at element events, mixed under the voice.
- `render`: single frames, contact sheets, checks, and the full render.
- `pictures`: any picture made a cut-out piece.
- `styles`: one module per built-in style, found by looking, and the
  lookup that falls through to the project's own.
- `project`: a project's own styles, `motion/styles/NAME.json` with an
  optional `NAME.py`, loaded over a base or the shared kinds.
- `reference`: a first style measured from reference pictures.

`cutroom motion` (`scripts/motion.py`) is the command over all of it.
"""
