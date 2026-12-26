<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Skills ready for Gus

Two recipes won their blind trials (`work/02-gatekeeper/verdicts/trials-fast-motion-and-ink-loop.md` on
`claude/sprint-02-gatekeeper`; B is the version with the idea in both keys). They are one addition to an existing skill.

## `shaders`: fast motion, and loops of what drifts

- `moody/skills/shaders/references/fast-motion-and-loops.md`, new: a shutter for what moves fast (clearly better in the
  tunnel, slightly in the raymarched balls), and looping a drifting noise field without a dissolve (modestly better).
- `moody/skills/shaders/SKILL.md`: the seamless-loop paragraph, a short "Something fast", and a row of the reference table
  send the agent there. `CREDITS.md` has the sources.
- `moody/control/test_shaders.py`: both shaders of the page pass Moody's own check, and the noise loop joins.

Checked with Moody's own checker and CPU renderer, not `shade.ts` alone. That found a fault the trial's tunnel has and
`shade.ts` lets through: `smoothstep` with its edges reversed, which `shader_check` refuses. Not checked: a person watching
at full speed (the Gatekeeper judged stills and measurements), and an agent following the page in a project.

## Waiting for a choice

`word-times` and `one-breath`.
