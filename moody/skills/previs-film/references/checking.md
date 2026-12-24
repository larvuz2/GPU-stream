<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Checking and joining

Before you show a film, check it against the plan:

```bash
cutroom study takes/scene.mp4 --out checks/scene
```

Read its table: each cut within about half a second of the plan's, and each shot's camera move the
kind the draft had. A sideways move reads as a pan, and a tilt may appear in a push-in: judge the
picture, not the word alone. `grows` is how many times larger the picture ends than it starts:
study the draft the same way and compare the two, since a push the draft has at ×1.13 may come back
at ×1.00, a camera that never moved. Then look at frames at the same times in the draft and the take:
who is on which side, how big, whether the faces and clothes are the sheets'. Where the words
matter, get them with their times (`cutroom moments takes/scene.mp4` writes `transcript.json`)
and compare them with the plan's, and ask the person to watch the lips.

Show the film when it holds up, with one line on anything that differs. To fix it:

- A push missing or too small: add it in the edit, which is quicker than another take and keeps
  this one. `cutroom edit film add takes/scene.mp4 --shots --expect 0,3,5.5` cuts it into the plan's
  shots, and `cutroom edit film set 1 --push 1.13 --x 0.4 --y 0.4` moves shot 1 in by what is
  missing, around the point given (0 to 1 from the left and the top): the face, or what the shot is
  about. A push that ran too far is taken back the same way with a number below 1. It enlarges the
  picture, so nothing slides behind the person as it does for a real camera, and past about 1.2 it
  softens.
- One shot wrong: put the take in a `cutroom edit` and make that shot again with `shot_redo`,
  keeping the rest.
- A part wrong: regenerate that part alone, from its own draft.
- Join parts at their cuts, never inside a shot, and look at both sides of each join.
