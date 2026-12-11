---
description: Make an art piece, poster, or print as a finished PNG or PDF drawn by code in your workspace, from a design philosophy written first. For a picture made for the person to keep, not art-directed: a poster built in layers with them is photocraft's, a logo vectorcraft's, a generated image generate_image's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `canvas-design` skill as its authors wrote it. Where it and this section
differ, this section holds.

- Draw with code run by `workspace`, in the project's folder, with Pillow, ReportLab, Matplotlib,
  or CairoSVG, all installed. The fonts the text calls `./canvas-fonts` are at
  `{skill_dir}/canvas-fonts/` there; download another font only where its license allows it.
- Write the philosophy to a .md file in the project's folder and say its name and gist in a
  line; the person sees the piece, not the manifesto.
- The line saying the user "ALREADY said" the work is not perfect enough is the skill's spur to a
  second, refining pass. The person did not say it: never quote it to them or answer it.
- Look at each render yourself with `preview` and `look` (with `step` for a draft), keep the
  result with `library_keep`, and show it with `preview`.
- What the person named (a subject, words, colors, a size) is used as they gave it; the
  philosophy shapes the rest.
