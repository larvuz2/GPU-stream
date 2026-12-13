<!--
  Distilled from prompt.md of gokayfem/glsl-studies (MIT License, Copyright (c) 2026 Gökay Aydoğan) at commit
  1dd7db63d48a661fd8d94471dfb5574ec6803c52, in Moody's words. The speedups are upstream's measurements: A/B renders
  on an Apple M4 through ANGLE Metal at 1200 by 900, one warm-up and the median of three. The failure cases come from
  upstream's validation with glslang and headless WebGL2 on SwiftShader. License: ../studies/LICENSE.
-->

# GPU pitfalls: a shader that is slow, or breaks on a real GPU

Open this when a shader renders too slowly, a render is refused as too slow, or a frame shows black
rings, NaN holes, bands, or speckle that the code does not explain. The studies in `studies/`
already follow these rules, so a study you start from keeps them unless an edit breaks them.

## Contents

- [It breaks: black, NaN, rings, bands](#it-breaks-black-nan-rings-bands)
- [It is slow: the levers, biggest first](#it-is-slow-the-levers-biggest-first)
- [Volumes](#volumes)
- [What does not pay, and what an optimization breaks](#what-does-not-pay-and-what-an-optimization-breaks)
- [Measuring](#measuring)

## It breaks: black, NaN, rings, bands

| Symptom | Cause | Fix |
|---|---|---|
| Black rings or holes on SwiftShader and some GPUs, fine elsewhere | `pow(x, 2.0)` with `x < 0` is undefined in GLSL ES 3.00 and gives NaN | Square by multiplying (`float d = expr; d * d`); for other exponents `pow(max(x, 1e-6), y)` |
| Normals flat or noisy at small scales | A tetrahedral normal that multiplies by `eps` twice: `eps * eps` underflows | Weights of unit sign: `normalize(k.xyy * map(p + k.xyy * e) + ...)` with `k = vec2(1.0, -1.0)` |
| Concentric rings on curved surfaces | A minimum march step larger than the hit threshold slices the surface into depth contours | Keep the minimum step under half the hit threshold; on a displaced or bent distance, step by 0.30 to 0.55 of it, and bisect 4 to 5 times between the last two `t` once the distance goes negative |
| Zebra bands in soft shadows | The improved (`ph`) soft-shadow formula on a scaled or non-unit distance field | `res = min(res, k * h / t)` over the hero object only, starting at `p + N * 0.014`, `t` from 0.025, `t += max(h, 0.015)` |
| Speckled floor at the object's foot | Floor hits told apart by exact distance equality | Compare with a margin: `p.y <= dHero + 0.001` |
| Sparks or stars cut flat at grid lines | A particle drawn in its own cell runs past the cell's edge | Keep it inside the cell's margins, or evaluate the 2x2 or 3x3 neighbor cells |
| Halftone stipple on flame edges, smoke rims, close-ups | Coarse screen-space dithering with large steps | Step `dt = base + scale * t` with no jitter, or jitter under 0.35 of `dt` |
| A loop that jumps where it repeats | Motion not periodic over the loop | `phase = fract(iTime / LOOP)` and only whole harmonics, `sin(n * 6.28318 * phase)` |
| Burnt or murky dark scenes | Exposure set by eye on one screen | Under 2% of pixels black and under 1% clipped, a faint floor or ambient bounce, a filmic tonemap |
| A volume turns to white fog in a close-up | The camera sits inside a dense additive volume | Put the camera outside the dense part, and frame the detail from there |

Also undefined, and so different from one device to another: `smoothstep` whose first edge is not
below its second (`shader_check` refuses it with literal edges), `atan(0.0, 0.0)`, `sqrt` of a
negative, and `normalize` of zero.

## It is slow: the levers, biggest first

1. **Large local arrays.** An array like `vec3 S[81]` spills out of registers into slow memory, and
   that dwarfs the arithmetic. Keep only the best few candidates in plain variables during the scan
   and recompute a neighbor's position from its hash when you need it again. Upstream's fracture
   study ran 2.01 times faster this way (2093 to 1043 ms).
2. **An exact lower bound before expensive geometry.** Before a Newton solver, a 5x5 cell shell, or
   a nested branch, compute a bound that cannot be beaten by what it skips (plus the smooth-min
   radius `k`), and skip when it cannot win. Searching a Voronoi's inner 3x3 cells first and pruning
   the outer ring against the best so far made upstream's mud cracks 1.23 times faster; a box bound
   around a Bezier tail 1.06 to 1.37 times; tighter bounding volumes on other studies 1.10 to 1.24
   times.
3. **Distance only while marching.** The march calls the distance tens to hundreds of times a pixel,
   but only the hit needs tangents, ids, `atan`, or masks. Give the march a distance-only path and
   compute the rest once at the hit (1.17 times on upstream's feather pass).
4. **Hoist what does not depend on `p`.** An anchor, a stack height, or a spline end computed inside
   the distance is recomputed at every step, normal tap, and shadow sample. Compute it once per
   pixel.
5. **Search order and early exits.** Visit the center cell before its neighbors so the bound
   tightens early; stop a Newton iteration once the residual is under 1e-6; skip a `sin`, `cos`, or
   `pow` block whose amplitude is zero.
6. **Small algebra.** Reuse `i = floor(p)` as `f = p - i`; compare squared lengths only when the
   threshold is positive (`thr > 0.0 && dot(v, v) > thr * thr`), since squaring a negative threshold
   culls what it should keep.

In Moody, a render answers with how long a frame took: that is the number to bring down. Steps,
volume samples, and AA multiply every cost above.

## Volumes

- Intersect an analytic bound first (sphere, box, cone) and march only between its entry and exit,
  with the exit clamped to the first solid hit, so the volume never marches empty space or bleeds
  over the foreground.
- Stop once transmittance is under 0.02. A budget of 48 to 64 steps is typical; fade the density
  toward the bound so its edge never shows a straight clip line.
- Make the step finer only inside thin features (a ribbon of energy, a shock shell, a lightning arc)
  rather than raising the step count everywhere.

## What does not pay, and what an optimization breaks

- Rewriting math that is already fast does not pay: upstream's rewrites of fiber shading and of six
  other studies' hot paths were neutral or slower (one cost 200 ms and changed the picture), and
  were reverted. Keep a change only when it is measurably faster.
- In a field with several cells, keep the second and third nearest distances: bevels, gaps, and the
  continuity of the field need them. Folding them into the early exit tore upstream's fracture.
- Keep a loop's cell index moving on every iteration, also on `continue`, so it still names the
  cell it counts.
- When a bound skips a branch, set every output of that branch to a valid default, so what reads it
  downstream stays exact.
- Skip `smin(a, b, k)` only when `b >= a + k`; a tighter skip creases the fillet.

## Measuring

Change one thing at a time and compare frames before and after at the same time and size: the
same picture, and a repeatable gain over a warm-up and several runs. A gain inside the noise is no
gain.
