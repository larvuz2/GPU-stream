---
description: Make a small animated GIF or animated emoji drawn frame by frame in Python in your workspace, sized and checked for Slack (128x128 emoji, 480x480 message). A video, motion graphics, or a generated clip is the motion, cutroom, or hyperframes skills' or generate_video's.
disciplines: all
---

<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

## In Moody

Below is Anthropic's `slack-gif-creator` skill as its authors wrote it. Where it and this section
differ, this section holds.

- Run the Python with `workspace`, in the project's folder, with the skill's folder on the path so
  `from core.gif_builder import GIFBuilder` imports: `PYTHONPATH={skill_dir} python make_gif.py`.
  It needs Pillow, imageio, and numpy (`{skill_dir}/requirements.txt`); where one is missing and
  cannot be installed, say so.
- An image of the person's comes in with `engine_import` (engine `workspace`), under
  `library/<tag>/`.
- Show the GIF with `preview`, and keep it with `library_keep`. Posting it to Slack is the
  person's to do; where they ask you to and keep a Slack key in their Secrets, `http_request`
  posts it, asking them first.
