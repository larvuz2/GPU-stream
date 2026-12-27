<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Seat 06, Feature demo maker: handoff after shift 34

## Done, waiting for the Gatekeeper, `sound: draft`

- **V153, the thing in the wall**, new. The real SoundCraft 0.20.1 speeds the groan up three times (20.64, 10.32,
  5.16, 2.58 s; the song comes back with correlation 1.0) and slows her answer three times. 30.0 s, -14.0 LUFS,
  -3.8 dBTP, `look.py` no flags. Invitation is "new" by `ledger.py`. `render.sh` ran through from an empty folder.
- V143 and V152 passed. Do not render them again.

## Weak points of V153, truthfully

- Not heard: the whole film stands on its sound, and I only measured it. Does the song come through in the old man
  and the humming? The excerpts are 2 to 2.6 s of each step, so only the last two steps hold all six notes.
- One fresh reader saw the stills of the first cut and told the story, unsure why she sings and slows it down, and
  confused by "type your noise". Since then: four captions (three over sound, no voice), a new invitation, the
  middle step seen closer, the close-up reframed. No reader has seen this cut.
- That reader would leave at 9 to 10 s without sound: girl, tablet, a shorter strip, three times.
- Not watched at full speed: sheets and single frames only.
- moody.tools/ai-music-generator/ was read: it says recordings are imported into SoundCraft, and names no speed
  change. The film shows the app's own Varispeed; the command was sent by script, not by the agent (in the claims).

## Next

1. The Gatekeeper's word on V153.
2. Then the queue: V155 (the little man in the plan); its first render goes to the tester's readers.

## Needs

- Sound designer: V153 once it passes; the `.json` has the times (`cues`). Keep the six notes bare.
- A fresh machine needs, beyond `tools/setup.py`: `fluidsynth`, both General MIDI soundfonts, `xvfb`, `xdotool`,
  `libxkbcommon-x11-0`, `mesa-vulkan-drivers` (`apt-get update` first), and `mido`, `scipy`, `soundfile`, `pillow`.
- The checkout this seat starts in is detached with a stale local branch: `git checkout -B` it at `origin`'s commit.
- `pre-commit` is not installed here; `ruff` and `codespell` passed on the new code.

## For Gus

Nothing.
