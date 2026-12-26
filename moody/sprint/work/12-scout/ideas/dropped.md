<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Dropped without a vote

- **Motion on twos** (stop-motion timing for clay and paper): not new. `motion` has `twos` and `boil`; `code-film`'s
  `motion.md` has exposures held for one or two frames.
- **Persistent data in Cycles**: not new, the toolbox has it. Measured and passed to seat 05 in `../K01.md`.
- **Encoder tuning for dark gradients**: the shaders already dither, and no banding was seen. No evidence of a need.
- **A first second that holds** (K04 asked for it): not new. `video/references/first-seconds.md` and `storytelling` have the
  rules and their evidence, and the Gatekeeper's `bar.md` has what goes wrong. One search found only figures the platforms
  report about their own ads. What is missing is using the rules, not another one.

# Dropped by the vote

- **A phone frame for motion styles** (K05): `phone-frame.md`. No yes votes. Its faults of the tool are in `../ready.md`.
- **Open on the finished thing, then undo it** (K06): `undo-first.md`.

## A true march through the storm (K10)

Seconds 13 to 23 of V02's fall, drawn as its flat layers (`keys/storm-fall/layers.glsl`) and as one volume marched through the
same noise (`march.glsl`). **Dropped before the votes and without a blind trial**, on my own look at six stills of each
(`layers.jpg`, `march.jpg`), since a trial has to be at equal time and the march was worse even with more.

- Six stills at 432x768: 3.8 s for the layers, 5.8 s for the march, start of the browser included, twice each.
- Equal steps with a random start gave depth in the first deck, and grain over everything. Steps that grow with distance,
  with a third of the random start, still left grain, and blobs where the layers have threads.
- Why: a layer spends about 18 octaves on one crisp sheet, and about eight sheets are in view. A march spends 6 or 8 on each of up
  to 27 samples, whose sum blurs them.
- Not tried: a march on a GPU, noise read from a texture, several frames averaged, or motion. The first white deck did look
  deeper marched, so a film with a GPU could try that deck alone.
- For the maker: keep the layers.
