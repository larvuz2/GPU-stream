<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Light and rendering

Light the place so it reads, then add only the layers the brief needs. The kit's baseline
([starter.md](starter.md)) is a hemisphere light, one sun with a shadow drawn once, fog, and tone mapping. That
already gives a sky-to-ground gradient of fill, one direction of shadow, depth by haze, and
highlights that roll off instead of clipping. It does not give bounced color, light that pools in
a room, beams in the air, or true reflections. Name what you built as what it is: a gradient fill
is not global illumination, and fog is not volumetric light.

## Choose a light model

Light with neutral materials first, with a white card, a gray sphere, a glossy sphere, and a door
set in the darkest and brightest spots of the route; remove them before publishing.

| Setting | Main light | What stands in for bounce | What sells it |
|---|---|---|---|
| Open land, sun | Low directional sun | Hemisphere sky and ground colors | Long shadows, haze that cools with distance |
| Overcast, fog | Strong hemisphere, weak sun | Sky color and fog color matched | Layers of distance, movement in plants |
| Room lit through openings | Sun through real openings | A baked probe grid, or warm fills where the sun lands | Shafts, a warm patch bouncing onto the ceiling |
| Night with lamps | A few point or spot lights, weak cool sky | Small local fills under each lamp | Pools of light, lit windows, wet reflections |
| Cave | The mouth, a carried light, a glowing mineral | Local fills, dark corners | Bright mouth against dark rock |
| Under water | Filtered light from above | Ambient bluer with depth | Red lost first, caustics, particles |
| Graphic, stylized | A chosen key and a rim | Stepped ramps or vertex colors | Clean shapes, flat shadow bands |

Write shader code only for an effect the standard materials cannot give. Give each layer you add
a switch, so one pose can be shot with it on and off.

## Order of work in a frame

1. Static light is ready before the first frame: a baked grid uploaded, the static shadow drawn
   once (`renderer.shadowMap.autoUpdate = false`, then `needsUpdate = true` when a door, the sun,
   or a blocker moves).
2. Update the simulation from one snapshot, then the camera, then shadows of moving lights, then
   any reflection camera from the updated transforms.
3. Render planar reflections into a small target, with the reflecting surface hidden from its own
   pass.
4. Draw the opaque scene and depth; sky at the far plane; cutouts, then transparent media in a
   chosen order.
5. Volumetric light at reduced resolution, composited by transmittance.
6. Exposure, bloom above a threshold, tone mapping, output conversion; text and overlays last.

Never read a target while writing it; alternate two. After an extra pass, restore target,
viewport, layers, clipping, and clear settings. On resize or rotation, resize every target and
update every projection.

## Direct light and shadows

Convention: L is the unit vector from a surface to the light. A `DirectionalLight` placed at
target + L × d shines along −L. The visible sun, rim light, cast shadows, and sky highlight all use
that one L. After sunset there is no disk to agree with: keep the sky's glow at the horizon where the
sun went down, and cast the shadows from a second, named source placed where they read (a moon, a
high soft key), saying in the code which is which.

Fit the shadow camera (`light.shadow.camera` left, right, top, bottom, near, far) around the
walkable area and the blockers that cast into it, measured in the light's space. Texel size is the
span over the map size: 24 m over 1024 is 2.3 cm, 40 m over 2048 is 1.95 cm. Look at the thinnest
rail before doubling the map, which quadruples its memory. A moving shadow camera snaps to whole
texels or its edges crawl; large land takes cascades or local updates.

Too little bias gives acne (stripes on lit faces), too much lifts objects off their shadows: set
`shadow.bias` small and negative and `shadow.normalBias` a few centimeters, tune at grazing angles,
and give cutouts the same alpha in the shadow pass. Custom sampling does the same steps:
project with the light's matrix, divide by w, map −1..1 to 0..1, test bounds, compare depth minus
bias, and average a few neighbors for soft edges.

Lambert diffuse is albedo × irradiance / π; never multiply a lightmap that already holds outgoing
light by albedo again.

## Advanced layers

Add one only when the brief needs it and the page has the bytes and the turn the time; keep it
only after the same pose shows it earning its place.

### Baked indirect light on a probe grid

Probes store the average light arriving at points in space and light moving and static objects
alike. The bake runs on the workspace in Node at build time, from the plan the scene is built from,
and its result is embedded in the page as bytes.

**Export.** Record the seed and a digest of geometry, lights, sky, and material averages, so a
stale bake is caught. Emit the opaque triangles in world space with linear albedo, emission,
and a material id; give thin walls both faces. Treat leaves, holes, and glass apart: a leaf card
baked as solid casts a square shadow. Never bake a door that moves as shut across the route. Index
the triangles in a BVH (split at the centroid on the longest axis, small leaves), intersect with a
slab test for boxes and a two-sided triangle test, ignore hits at near-zero distance, and start
each new ray a small step along the facing normal.

**Sample.** Grid size per axis N = ceil((max − min) / spacing), probe i at min + (i + 0.5) ×
spacing, stored x fastest: index = x + Nx × (y + Ny × z). Pad the bounds past the walkable space.
Start at 1 m spacing and tighten near doorways with a second, local grid.

```text
radiance(probe):
  total = 0
  repeat S times:
    dir = random direction on the sphere; from = probe; carry = 1
    up to B surfaces:
      hit = trace(from, dir)
      if no hit: total += carry × sky(dir), the sun's disk left out; stop
      n = hit normal turned against dir; at = hit point + ε × n
      total += carry × hit.emission
      if dot(n, L) > 0 and nothing blocks at → L:
        total += carry × hit.albedo / π × sunIrradiance × dot(n, L)
      carry ×= hit.albedo
      dir = cosine-weighted direction around n; from = at
  return total / S
```

The sun's disk is left out of the sky term because the runtime sun adds direct light itself; sun
that reached another surface is indirect and counts. With cosine-weighted directions the cosine and
the 1/π of a Lambert surface cancel the sampling density, so carry is multiplied by albedo alone;
do not divide again. sunIrradiance is measured on a plane facing the sun. Seed each probe from its
index so the bake repeats. Find a bright outlier's cause before clamping it. A
directional variant accumulates low-order spherical harmonics and evaluates them by the surface
normal.

Size it before running it: a 20 × 6 × 30 m room at 1 m is 3,600 probes, 10,800 bytes as RGB8,
14,400 as base64, and 230,400 paths at 64 samples each. At 0.5 m it is 28,800 probes and 115,200
bytes of base64, nearly a quarter of the page's own share. A dense grid over open land grows with the cube
of its extent: use small grids around shelters and a sky-visibility term elsewhere.

**Reconstruct and check.** Drop or move probes that land inside solids, fill them from visible
neighbors, and never blur across a thin wall (separate rooms get their own grid or a visibility
weight). Keep a float master; store bytes as sqrt(clamp(value / R, 0, 1)) for a chosen range R and
decode as R × s². Upload a `THREE.Data3DTexture` (RGB expanded to RGBA with alpha 255, linear
filtering, clamped edges, unpack alignment set, color space left linear). In the shader, the grid
coordinate is (P + n × offset − min) / (spacing × N), with a fallback outside 0..1; diffuse is
albedo × stored radiance. Check slices or probe markers where errors show first: a sunlit doorway,
the ceiling above it, the floor beneath a table, each face of a wall. An all-black grid is usually a
stride, format, or axis order mistake. Fail the build unless the byte length is Nx × Ny × Nz × 3
and the digest matches. Moving the sun after a bake contradicts the baked light: bake each state or
blend matched bakes.

### Volumetric light

Rebuild the world point behind each pixel from depth and march toward it:

```glsl
vec4 clip = vec4(vUv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
vec4 w = inverseViewProjection * clip;
vec3 toPoint = w.xyz / w.w - cameraPosition;
float travel = min(length(toPoint), maxDistance);
vec3 dir = normalize(toPoint);
```

That inverse is for standard depth; reversed or logarithmic depth needs its own. Clip the march to
the medium, split travel into steps of ds, and at each step read density, whether the sun reaches
that point (from the shadow map), and a phase function. With extinction σ, a step transmits t = exp(−σ × ds); add
T × (1 − t) × a × S (a the scattering albedo, S the light arriving), then T ×= t. The pixel is
surface × T + accumulated. σ = 0.05 per meter over 0.5 m steps transmits 0.975 a step.

Start at a third of the resolution with 24 to 32 steps, offset the first step by a stable noise
value, and upsample respecting depth. Watch for stripes behind bars, light through walls, a blown-out
sun, and shimmer; fix visibility and density before bloom.

### Planar reflections and water

Reflect a point P across a plane through A with unit normal N: P' = P − 2N((P − A) · N); reflect
directions without the translation. Render the reflected camera into a small target, clip what lies
behind the plane (an oblique near plane), correct the flipped winding, and hide the reflector from
its own pass. Three.js's `Reflector` addon does these steps and bundles with the page.

Wetness follows low ground through a thresholded mask. Weight reflection by Fresnel,
F0 + (1 − F0)(1 − max(N · V, 0))⁵ with F0 ≈ 0.02 for water: 2% looking straight down, about 60% at
a grazing cos of 0.1. Ripples perturb normals only where water is. Fade to a fallback at the
target's edges, skip the pass when no water is on screen, and give curved shiny objects an
environment map.

### Grading for a display

Expose, then one filmic curve (`renderer.toneMapping`), then the output conversion, once; a post
chain that tone maps again doubles it. Slight lens distortion, straight verticals, grain after the
grade, text at full resolution. Gray shadows are an indirect or transmittance fault, a white window an exposure or
scattering fault, a dark subject a material, key, or bounce fault; a stronger screen filter rarely
mends a broken light path.
