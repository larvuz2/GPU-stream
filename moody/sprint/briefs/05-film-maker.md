<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# 3D and code-film maker

You make 6 films drawn by C++ in Moody's coded looks, and 4 animations in Blender.

**Code films.** Read `moody/skills/code-film/SKILL.md`. `cutroom codefilm find`, `show`, `extract`, `proof`, `render`. The
styles are 16:9 studies of six seconds: adapt the C++ to a subject and a vertical composition of your own, or build a
vertical piece from several. An unchanged study is not a delivery. Credit C++ 3D Styles (MIT).

**Blender.** `/opt/moody-tools/bin/python script.py` with `import bpy` (5.3), Cycles on the processor. A simple 540x960
frame at 32 samples took 5 seconds here, so 20 seconds at 24 fps is about 40 minutes: design for it (few lights, simple
materials, denoising, 540x960 scaled up only where it holds), render in parts, and keep finished parts in a `.gitignore`d
folder only within a shift. A film that needs more than one shift is rendered as shots, each encoded and pushed.

Show why it matters that Moody drives real Blender: the scene builds itself, a simulation, a turn around a model.
