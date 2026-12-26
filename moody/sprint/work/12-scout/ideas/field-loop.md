<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Idea: loop the noise, not the picture

**From**: public documentation, no post. Otago's noise notes on
[animation loops](https://www.cs.otago.ac.nz/graphics/Geoff/NoisePages/Loops.html) (search excerpt only) loop noise by
moving through a circle in two extra dimensions. That needs 4D noise, which our library lacks. The version below is our
own working-out of the same aim from 3D noise; no source was found for it, and none is claimed.

**What it claims.** Smoke, ink, or cloud that drifts one way can loop exactly with no visible dissolve. Take the density
field at `t` and at `t - T`, and mix the two **numbers** before they are colored. With `k = smoothstep(0, 1, t / T)` and
`m` the field's mean: `m + ((1 - k) * (f(t) - m) + k * (f(t - T) - m)) / sqrt((1 - k)^2 + k^2)`. At `t = T` it equals
`f(0)`. The square root keeps the contrast from sinking in the middle. The library's `gradientNoise` and `fbm` are
centered on zero, so there `m` is 0.

The first draft of this card left out `m` and used a straight `k`; the voters found both faults. Without `m`, a field of
mean 0.5 rises 41 % in the middle; with a straight `k`, the motion changes speed at the seam.

**Evidence so far.** Ink in water, 6 seconds, 720x1280, measured on gray frames of 360x640:

| | Crossfade of the last second | Fields mixed |
|---|---|---|
| Lowest contrast (standard deviation of a frame; 44.2 at the start of both) | 26.9 | 35.5 |
| Change from the last frame to the first, against the median step | 4.80, 4.24 | 4.79, 4.34 |

Both join cleanly. The crossfade shows two faded pictures over each other in its last second; the mixed field stays one body
of ink. The field is computed twice throughout, where the crossfade pays double only in its last second.

**Limits.** It is for noise-like fields that stay alike over time. A plume fed from a source was not tried and may ghost. An object, a creature, or a camera path still needs whole turns.

**Already in `moody/skills`?** `shaders` has whole turns and the picture crossfade (`loop: true`). The study
`studies/ice/11_meltwater_channels_incised_into_ice.glsl` (lines 76 to 93) already mixes two moving fields with this square
root and mean, so the mathematics is not new here. The recipe, and when to choose it, is not written down.

**License.** Mathematics written new. Nothing copied.

## Votes: 3 yes of 3, no stop on license or safety

- **Maker, yes.** `shade.ts` suits it, since a frame depends on `iTime` alone. Wanted the smooth `k` and the mean. Weakness:
  it holds only for steady, unrelated, centered fields; a source-fed plume may ghost or morph.
- **Growth, yes.** A cheap trial for V06, not a proven lever: nothing shows views or sign-ups, and viewers may not notice.
  Wanted the mean.
- **Skeptic, yes, once the formula is fixed.** The mathematics is in the ice study; what is missing is the recipe. Noted
  that `blender/references/animation.md` line 139 loops noise on a circle.

## The Gatekeeper's choice

Won: B, "by a modest amount". Written into `moody/skills/shaders`; see `../ready.md`.
