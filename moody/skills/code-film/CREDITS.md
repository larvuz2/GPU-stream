<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Credits

The styles, their recipes and C++ sources, the stills, the lookup script, and the references in
`references/upstream/` are **C++ 3D Styles** by petergpt and contributors,
<https://github.com/petergpt/cpp-3d-styles>, under the [MIT License](LICENSE) (Copyright (c) 2026
petergpt and contributors), taken at commit `839fc738a85513fc7bd14fb36076029e3d6ac89f`.

| What | Where it is | Taken how |
|---|---|---|
| `skills/code-to-video-cpp/references/{atlas,motion,performance,printing}.md` | `references/upstream/` here | unchanged |
| The repository's `LICENSE` | `LICENSE` here, and beside the library on the workspace | unchanged |
| `skills/code-to-video-cpp/{scripts,library}/`: the lookup script, `index.sqlite`, 630 recipes, the C++ sources, the second-subject sources, the stills, two preview clips | `/opt/cutroom/code-film/` in the Cut Room's image, run by `cutroom codefilm` | unchanged, from the v1.0.0 release's `code-to-video-cpp.zip` (SHA-256 `ae1e2c0af87b3a97db4d59a1a19b29490152afc77a35b8d6502191e5c657a882`), which is that commit's folder byte for byte (`addons/modal/cutroom/install.sh codefilm`) |

Left out: upstream's `SKILL.md` and `agents/` (this folder's `SKILL.md` is Moody's own); the
references `filmmaking.md`, `screening.md`, `direction.md`, `photography.md`, `rendering.md`, and
`sound.md`, which are built on footage and an offline viewer the skill archive does not carry, and
whose review step names an outside model Moody does not use; `references/render-library/` and
`references/sources.csv`; and the rest of the repository: the viewer, the docs, and the longer
films under `films/`, among them `films/parkour`, a reconstruction of another company's
footage, which upstream's license excludes as third-party material.

The `cutroom codefilm` command (`addons/modal/cutroom/scripts/codefilm.py`), `SKILL.md`, and
`references/adapting.md`, `references/commands.md`, and `references/story.md` are Moody's, under the Mozilla Public
License 2.0. Films made from a style are the person's; the code they are drawn by stays under the
MIT License, whose notice goes with any copy of it.
