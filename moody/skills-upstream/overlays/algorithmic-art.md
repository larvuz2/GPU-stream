---
description: Make generative art in p5.js (flow fields, particles, seeded randomness) as an interactive page with seed and parameter controls, published with artifact. A GLSL shader, a Shadertoy, or a rendered still or loop is the shaders skill's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `algorithmic-art` skill as its authors wrote it. Where it and this section
differ, this section holds.

- Read `templates/viewer.html` and `templates/generator_template.js` with the Read tool, under
  the base directory the Skill tool names, and publish the finished viewer with `artifact`: p5.js
  from cdnjs and fonts from Google Fonts load there, everything else is inline, and the page stays
  under 1 MB.
- The template's look is Anthropic's branding, and the page is the person's: keep its layout,
  seed controls, and parameter controls, and give it the project's look or a quiet neutral one.
  Never present it as Anthropic's.
- `artifact`'s frame allows no downloads, so leave out the template's download or save button.
  A still as a file is a screenshot of the viewer with your workspace's Chrome
  (`/opt/hyperframes/chrome/chrome --headless=new --screenshot=previews/art.png --window-size=1200,1200 file://$PWD/art.html`);
  a loop is the `shaders` skill's (a GLSL version of the piece).
- Write the philosophy as a .md file only where the person wants it kept; otherwise say its
  gist in a line.
