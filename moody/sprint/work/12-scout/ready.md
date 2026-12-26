<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Skills ready for Gus

**Gus: read `for-gus.md`**, half a page with pictures and the commands. This page has the detail for an engineer.

Two recipes for `shaders` won their blind trials (`work/02-gatekeeper/verdicts/trials-fast-motion-and-ink-loop.md` on
`claude/sprint-02-gatekeeper`; B is the version with the idea in both keys). They are one addition to an existing skill.

## `shaders`: fast motion, and loops of what drifts

- `moody/skills/shaders/references/fast-motion-and-loops.md`, new: a shutter for what moves fast (clearly better in the
  tunnel, slightly in the raymarched balls), and looping a drifting noise field without a dissolve (modestly better).
- `moody/skills/shaders/SKILL.md`: the seamless-loop paragraph, a short "Something fast", and a row of the reference table
  send the agent there. `CREDITS.md` has the sources.
- `moody/control/test_shaders.py`: both shaders of the page pass Moody's own check, and the noise loop joins.

Shift 9 ran the 16 tests of `test_shaders.py` and the 185 of `test_shader_studies.py` with glslang and Mesa installed: all pass.

Checked with Moody's own checker and CPU renderer, not `shade.ts` alone. That found a fault the trial's tunnel has and
`shade.ts` lets through: `smoothstep` with its edges reversed, which `shader_check` refuses. Not checked: a person watching
at full speed (the Gatekeeper judged stills and measurements), and an agent following the page in a project.

## `blender`: a still camera, and little that moves

The trial `moving-tiles`: no difference a viewer would see, and the Gatekeeper says to take the quicker one
(`verdicts/trials-moving-tiles.md`). That was 6.4 times quicker there. Our own code; no outside source to credit.

- `references/rendering.md`: a section with a script that draws the still part once, then only what changes. It is better
  than what was tried: V28's rectangles were set by hand, and a hand-set margin missed a long shadow by 46 of 255 on a new test scene. The
  script finds them from a quarter-size frame (0.8 of 255 at worst), and checks itself against three whole frames.
- `references/quality.md`, "A region again": "identical inside" holds only with the denoiser off. `SKILL.md`: one phrase in its table.
- `moody/control/test_blender_moving_parts.py`: four tests; two need NumPy and are skipped where it is not installed.

**Read against the skill as #155 left it (K12).** Nothing is said twice, but three things did not fit and are repaired: the section
now says that it stands in for a full clip only, after the same yes, and never for a glimpse or a good clip (which makes up frames between
those it renders); the script now renders as the toolbox's `--final` does (Cycles whatever engine the file names, at most 128 samples, the GPU
where there is one; before, a new file would have drawn 4096 samples a pixel); and it says that sound and a borrowed light are not included.
Run again on a small file set to EEVEE and 4096 samples: Cycles, 128, and 1.0 of 255 from whole frames at worst. The GPU branch was never run.

Checked on Blender 5.3.1 as a Python module, on a processor: shadows, motion blur, a glowing mover, a file set to video, a moving camera
(refused), a second run. Not checked: Moody's own Blender 5.2.4, a GPU, or a simulation. Shift 11: an agent that had never seen it followed it, and the
script now says how far it is (`fresh-agents.md`).

## `code-film`: a story of your own, and a vertical film

Won its blind trial: "A is better, clearly: about two to one" (`verdicts/trials-own-story.md`); A was made with the page.

- `references/story.md`, new: a study drawn vertical instead of cropped, a program of your own over the study's, the beats, the actor, and `draw.py`.
  It took in what the trial taught: the face stays in the picture while the character waits, the actor is large in the first second, what costs time.
- `SKILL.md`: a row in the reference table, and "16:9 only" now says that only `cutroom codefilm` is. `CREDITS.md`: the page is ours.

**What it does not prove**: one film of each kind, the Gatekeeper says the same, and the vote was 1 yes to 2 no. The agent without the page found the vertical way by
itself. Where the Product engineer's P28 gives `cutroom codefilm` a `--height`, that sentence and `draw.py` get shorter: whoever comes second adjusts them.
Checked: the skill's tests; `draw.py` compiles as edited, and the trial's film was drawn with it before. Not run on Moody's own workspace.
Shift 11: an agent that had never seen it made a good film with it (`trials/fresh-agents/c1.mp4`); `key` was rewritten after that, and the page's example compiled and drawn again.

## `motion`: a word that acts, and an ending that was there all along

- `references/acting-word.md`, new, linked from `SKILL.md` and `words.md`: a project style of some 50 lines with four acts, when to use it, and when not. It won both pairs, clearly (`verdicts/trials-acting-word-and-way-in.md`).
  The Gatekeeper's limits are in the code. The shell block of the page was run as it stands, and two scenes drawn with it: `cutroom motion check` finds nothing. It could become a kind of `words` itself, in `motionkit`; that is the Product engineer's.
- `references/pipeline.md`, step 6: what the ending needs is in the picture from the first shot of its place. One pair, about two to one, and V49. And a drawn mark for a count, or for a comparison
  with something no longer on screen: three pairs of three (`verdicts/trial-claim-mark.md`), clearly for the door, a little for the ditch, whose kind of line is therefore not named.
- `moody/control/test_api.py`: the test that names the skill's references names the new one. Our own code and words; nothing to credit.

## For the sprint, not a skill: word times read from the voice

`word-times` won its blind trial by a lot (`verdicts/trials-word-times-and-one-breath.md`). `tools/read_aloud.py` here takes
the place of `moody/sprint/tools/say.py` with the same arguments (but no `--voices`), the same sound, and the same three files. Proposed: the
makers use it now, and `say.py` takes over its times when `moody/sprint/tools/` is next changed. It refuses a line of
over 510 sounds, which `say.py` splits. Moody's product speaks through another service, so nothing in `moody/skills` changes.

## Waiting for a choice

`one-breath` and `contact-sounds`: the Gatekeeper cannot listen, so they wait for Gus. `trials/acting-word-2/` is judged: the version in the skill won, about four to one, so nothing changes. `line-pictures` showed no
difference, and nothing comes of it.

## For `addons/`: faults of `cutroom motion`, described and not changed

By the Showrunner's queue, 1, 2, 4, and 5 are repaired and 3 is closed for now. Four agents who made films on K13 found the following besides. I did not check them one by one:

- `cutroom check` ends in an error where `faster_whisper` is missing, as on the sprint's machines (all four met it).
- `nth` counts a word whatever its capitals ("The" is a "the"), and the guide does not say so (two agents).
- `phrase`: no field for the space between lines, capitals unless told otherwise, and a `|` does not stop a further break.
- `styles.md` does not explain the `sounds` cue, `ctx.lay`, the range of the canvas's values, or how a world of one's own follows the camera.

Found on K05 in `addons/modal/cutroom/scripts/motionkit/`. The first is the one worth fixing first.

1. **A scene's music stops when the voice does.** `_mix` in `sound.py` ducks the music with `sidechaincompress` keyed by the
   voice, and in FFmpeg 6.1 that filter ends with its key. With a voice of 10.7 s and a video of 11.9 s, the last 1.1 s
   were digital silence (-91 dB) although the scene named music. Reproduced outside the tool with the same filters; an
   `apad` on the key alone brought the music back (-32 dB there). The final `atrim` already bounds the length. It can
   be why videos with music end in silence; a video without music has only its 1.3 s `tail` to blame.
2. **An arriving word ignores its `box`.** `overshoot_room` in `styles/words.py` bounds the arrival by the default safe area.
   A phrase boxed to x = 950 reached about 1012 for a few frames.
3. **The safe area is narrower than an app's buttons on the right.** `core.py` keeps 65 pixels clear at each side; the sprint
   keeps 130 at the right. In the `words` style's own draft, 221 of 358 frames had text there. No platform's page
   was read for the true figure, so check one before changing the constant.
4. **`counter` groups every number by thousands** (`{value:,...}` in `styles/words.py`), so a year reads 1,935. Read in
   the source; the Motion designer saw it.
5. **Peaks**: the mix aims at -1.5 dBTP, then AAC is encoded after it. Here the file came out at -1.3; the Gatekeeper
   measured four of seven examples over -1. An aim of -2 gave -1.8.
