<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: three additions to what Moody knows

Each was made with and without the addition and shown to the Gatekeeper without saying which was which. The Gatekeeper is an agent, judges
stills, and cannot watch at full speed. A yes from you puts them in Moody.

**1. Shader clips: fast things flow, and smoke loops without a fade.** Today a fast flight flickers, its bars jumping from place to place. With this they stretch
as in a camera. Smoke or ink that repeats keeps its color where today it pales before it starts again. *Trial: clearly better in the
tunnel, slightly for flying balls, modestly for the ink loop.* Left is today, right is with it; `trials/fast-motion/` has it moving.

![Two frames of a neon tunnel](gus/shaders.jpg)

**2. Blender: a clip where little moves is ready sooner.** The still part is drawn once and only what moves is drawn again. In the trial that took about a
sixth of the time. *Trial: no difference a viewer would see*, which is the point. It is for a still camera only, on a full render; a new, simpler
script came out of the trial, tested on small scenes and never on a graphics card.

![The same frame made both ways](gus/blender.jpg)

**3. Code films: a story of the person's own, drawn upright.** Today Moody says these films are wide only and offers to crop them. With this it draws a phone-shaped
film with a character that acts. *Trial: about two to one better, for the face you see while it waits.* It is one film of each kind, and the agent without the
page also found out how to draw upright.

![Five moments of the robot at a red light](gus/code-film.jpg)

**Not known**: whether a person using Moody gets better films from them. Nobody has tried them in the live product.

## To make one pull request of the three

Run in a fresh clone on 26 December, against `main` at 42d2f06, and pushed nowhere: eleven files, 602 lines added, 12 removed. `ruff` and `codespell` passed; of the
tests of the shader, Blender, code-film, and copied skills 33 passed, and 197 for shaders were skipped, since that machine has no shader compiler. The
repository's own checks will run those.

```sh
git clone https://github.com/larvuz2/gpu-stream moody-three && cd moody-three
git fetch origin claude/sprint-12-scout
git switch -c moody-three-recipes origin/main
git checkout FETCH_HEAD -- \
  moody/skills/shaders/CREDITS.md moody/skills/shaders/SKILL.md moody/skills/shaders/references/fast-motion-and-loops.md \
  moody/skills/blender/SKILL.md moody/skills/blender/references/quality.md moody/skills/blender/references/rendering.md \
  moody/skills/code-film/CREDITS.md moody/skills/code-film/SKILL.md moody/skills/code-film/references/story.md \
  moody/control/test_shaders.py moody/control/test_blender_moving_parts.py
git commit -m "Moody skills: fast motion and loops, a quicker still-camera clip, and a vertical story of your own"
git push -u origin moody-three-recipes
```

The last line was not run. If `main` has changed one of these files since 42d2f06, this would undo that change: `git diff 42d2f06 origin/main --stat -- moody/skills/shaders
moody/skills/blender moody/skills/code-film moody/control` has to print nothing first. To take only one, keep only its lines (`test_shaders.py` goes
with the first, `test_blender_moving_parts.py` with the second).
