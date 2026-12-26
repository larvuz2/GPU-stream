<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Key: fast-motion

A is without the idea (`tunnel_plain.glsl`, then `balls.glsl` with `SHUTTER_SAMPLES` 1). B has the shutter
(`tunnel_shutter.glsl`, 12 samples, then `balls.glsl` with `SHUTTER_SAMPLES` 8). Chosen by a random draw.

Rendered with `shade.ts <shader> --seconds 6 --scale 0.667` (3 seconds for the balls), then joined by ffmpeg.
