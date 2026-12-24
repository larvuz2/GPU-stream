<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Studying a style

"Make it like that film" comes out as the average of every film. Numbers from real shots do not.

```bash
cutroom study footage/first.mp4 footage/second.mp4 footage/third.mp4 --out style/scene
```

One to five videos of the project, each up to 20 minutes; about three of the same kind show what
is shared. It writes `style.md` (read it whole), `style.json`, and `sheet.jpg`, one frame a shot.
`style.md` gives the cuts a minute and how long a shot lasts, the share of time each camera move
takes, the palette with its shares, the light in words, the picture shape, and which of the
numbers the shots share and which vary.

Turn it into the film:

- **Shot lengths** become the plan's: a middle of 2.5 s means six shots in 15 s.
- **Camera shares** become moves: mostly still with slow push-ins is a different film from
  handheld pans.
- **Palette and light** go into `scene_look(action="fix", words="low key, cool, soft contrast ...",
  palette=["#17385e", "#63502a"])` and into the plan's `style` in one sentence.
- **The picture shape** says whether to draft in 16:9 or 21:9.

The videos are studied, never sent to a model: no frame of them is a reference, a still, or a
start frame. A video the person has no right to use is not studied for them to copy; its manner in
words is enough.
