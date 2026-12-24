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
picture, not the word alone. Then look at frames at the same times in the draft and the take:
who is on which side, how big, whether the faces and clothes are the sheets'. Where the words
matter, get them with their times (`cutroom moments takes/scene.mp4` writes `transcript.json`)
and compare them with the plan's, and ask the person to watch the lips.

Show the film when it holds up, with one line on anything that differs. To fix it:

- One shot wrong: put the take in a `cutroom edit` and make that shot again with `shot_redo`,
  keeping the rest.
- A part wrong: regenerate that part alone, from its own draft.
- Join parts at their cuts, never inside a shot, and look at both sides of each join.
