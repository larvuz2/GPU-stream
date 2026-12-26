<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# For Gus: four additions to what Moody knows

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

**4. Videos of words: a word that does what it means.** "Shrinks" shrinks, "half" splits, "fall" falls, where today every word slams in and stays. *Trial: clearly better in both pairs, two and three to one.* It hid nothing, since anyone sees
which version acts. The limits the Gatekeeper asked for are in. A word that splits now breaks between two letters, since it could not be read before; that newer version was not judged again. `gus/acting-word.mp4` has it moving, with sound. One small rule comes along, for told stories: what the ending needs is in the picture from the start.

![Three words that act](gus/acting-word.jpg)

**Tried by agents that had never seen them (first and fourth)**: four agents got only the skills and a request. All four found the right page by themselves, and three made a good
clip; the neon city is the best. The smoke looked like rock, because its agent left the recipe. What confused them is repaired. `fresh-agents.md` has it all.

![Six frames in a row at the end of a slow stretch, and six as it surges](trials/fresh-agents/s1.jpg)

**Not known**: whether a person using Moody gets better films from them. Nobody has tried them in the live product.

## To make one pull request of the four

Run in a fresh clone on 26 December, against `main` at 42d2f06, and pushed nowhere: 16 files, 724 lines added, 13 removed since the last change to two pages. The repository's hooks passed on these files, and so did 280 tests, none skipped: the shader, Blender, and
code-film ones, and those of `test_api.py` on skills. The 197 shader tests that could not run before ran this time. After the last change only 67 were run again: those of `test_shaders.py`, and those of `test_api.py` on skills, motion, and references.

```sh
git clone https://github.com/larvuz2/gpu-stream moody-four && cd moody-four
git fetch origin claude/sprint-12-scout
git switch -c moody-four-recipes origin/main
git checkout FETCH_HEAD -- \
  moody/skills/shaders/CREDITS.md moody/skills/shaders/SKILL.md moody/skills/shaders/references/fast-motion-and-loops.md \
  moody/skills/blender/SKILL.md moody/skills/blender/references/quality.md moody/skills/blender/references/rendering.md \
  moody/skills/code-film/CREDITS.md moody/skills/code-film/SKILL.md moody/skills/code-film/references/story.md \
  moody/skills/motion/SKILL.md moody/skills/motion/references/acting-word.md \
  moody/skills/motion/references/pipeline.md moody/skills/motion/references/words.md \
  moody/control/test_shaders.py moody/control/test_blender_moving_parts.py moody/control/test_api.py
git commit -m "Moody skills: fast motion and loops, a quicker still-camera clip, a vertical story of your own, and words that act"
git push -u origin moody-four-recipes
```

The last two lines were not run. If `main` has changed one of these files since 42d2f06, this would undo that change: `git diff 42d2f06 origin/main --stat -- moody/skills/shaders
moody/skills/blender moody/skills/code-film moody/skills/motion moody/control` has to print nothing first. To take only some, keep only their lines (`test_shaders.py` goes
with the first, `test_blender_moving_parts.py` with the second, `test_api.py` with the fourth).
