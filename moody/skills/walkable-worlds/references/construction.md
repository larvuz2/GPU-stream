<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Building the place

Turn the plan into geometry and surfaces that hold up at arm's length, inside a page whose own
share is about half a megabyte. The kit's files are named in [starter.md](starter.md).

## Data contracts

- **One source of truth.** Every dimension lives in the plan (`plan.mjs`); the scene, the
  collision, the route test, and the interaction read it. A door's hinge and opening angle drive
  its mesh, its blocker, what it hides, and how much sound passes. Two copies of a number drift.
- **Space apart from the GPU.** A zone is data (bounds, floor, openings, acoustic character, a
  landmark, test poses), and so is an object (a stable id, a transform, material ids, an optional
  blocker and reach volume, its state). Meshes are made from it, so Node tests it without a browser.
- **One root seed, independent streams.** Derive a random stream from the root seed and each
  object's stable id, one for layout, one for plants, one for debris. Adding a cup to a table must
  not move a tree. Keep the seed and any bake's parameters in the plan.

## Large to small

Build in passes and look at the named test poses after each before starting the next.

| Pass | What you add | Inspect |
|---|---|---|
| Mass | Ground, floors, roofs, terrain, cliffs, the water plane | Scale, silhouette, every way in and out |
| Structure | Posts, beams, frames, corners, joints | Weight, thickness, how parts meet |
| Use | Furniture, tools, signs, paths, pipes and wires | How people actually used the place |
| History | Repairs, replaced parts, stains, breaks, growth | Which event left which trace |
| Close range | Seams, cables, labels, contact shadows, small decals | Credibility at arm's length |
| Motion | Cloth, particles, ripples, machines, living things | Direction, mass, timing, and what stays still |

Model what changes a silhouette, depth, or what hides what; texture the rest. A rail near the hand
has a profile and end caps, an opening shows the wall's thickness, a lamp hangs from something, and
near edges are beveled so a highlight runs along them.

## Construction methods

| Method | How | Watch |
|---|---|---|
| Arch or span | Sample points x = cx + rx·cos t, y = cy + ry·sin t for t over the arc; join neighbors with beams; repeat at a smaller radius and tie the two curves with alternating diagonals | Enough segments that the nearest view sees a curve; both ends land on something that carries load |
| Beam between A and B | Length \|B − A\|, center (A + B)/2, rotate local +Y onto normalize(B − A) (a quaternion from unit vectors) | Skip zero-length pairs; give an asymmetric profile a fixed second axis so it does not twist |
| Cable | Point at t: lerp(A, B, t) − up · 4s·t(1 − t), which sags s meters at the middle | A catenary for long drops; same slack on neighbors; above head clearance (2.1 m) on the route |
| Stairs | Risers n = round(rise / 0.17), then exact riser = rise / n; treads 0.28 to 0.30 m | The last riser meets the landing exactly. The kit's flat-ground collision does not climb: add a ramp support or a step-up controller ([presence.md](presence.md)) |
| Terrain | Sum a broad low-frequency shape, a ridged or eroded middle band, and fine detail; flatten a walkable band first | Collision and planting sample the same heightfield the mesh is built from; needs height-sampled ground, beyond the kit |
| Cliff or ruin | Choose the break planes first; pile fallen pieces under the missing part; give fracture faces the parent's color and grain | Not random cubes on every face |
| Plants | Species by light, moisture, and slope; clusters of adults with young around them; vary height, lean, and hue within a species | Branches in 3D near the route, alpha-cut leaf cards farther, flat silhouettes in the distance; wind sway grows with height up the stem |
| Vista | Layers: near geometry, middle meshes, far terrain, sky; horizon and haze match across them | The sky layer turns with the view and never translates; near layers show parallax; blockers stand where the real geometry ends |

Example stair: a 1.2 m rise gives 1.2 / 0.17 = 7.06, so 7 risers of 0.171 m.

## The surface pipeline

Every surface here is a canvas the page draws at load, or one of a few small images embedded at
build time ([starter.md](starter.md) has the build). Nothing is fetched.

1. **Physical scale.** Give each texture the width in meters it depicts, and set its repeat from
   that: a 12 m wall in a 3 m sample repeats four times. On boxes, map by face: tops in XZ, sides
   in ZY, fronts in XY. Irregular terrain takes world-space or triplanar projection.
2. **Color versus data.** Color and emissive textures are sRGB (`texture.colorSpace =
   THREE.SRGBColorSpace`); roughness, metalness, ambient occlusion, height, normals, and masks
   stay linear. Color is converted to linear once on read, lit there, and converted for the screen once at the end.
3. **Materials that differ.** Roughness spreads a reflection; bare and painted metal differ; rust
   is not a metal; a wet film darkens diffuse and sharpens reflection. Vary roughness and normal
   detail before pushing saturation.
4. **Relief.** Without a real normal map, derive a small bump from a plausible structure (mortar
   lines, grain, cracks) drawn on its own canvas. A photo's brightness is often its lighting, not
   its height. Check under a grazing light that moves, and check the normal's sign.
5. **Breaking repetition.** Blend a broad mask across several repeats, and a second layer where
   wear collects: bases, seams, runoff, paths, sheltered corners. Keep joints aligned across
   neighboring pieces; rotate only materials without a direction.
6. **Contact.** Grime under fixtures, drips below their source, darker indirect light near a
   grounded prop. Keep the sun separate, so a contact shadow never becomes black paint in sunlight.
7. **Decals.** Place in local space with a small offset or polygon offset. Check grazing views for
   flicker, bleed, and visible square edges; use mipmaps and anisotropic filtering.

An embedded image: make it with `generate_image` ([direction.md](direction.md) has the prompt), bring it to the
workspace with `engine_import` and engine `workspace`, scale it to 256 or 512 px, and compress it
as JPEG or WebP. A data URL is base64, a third larger than the file: a 40 KB JPEG takes 53 KB of
the page.

## Steam, water, and animals, worked through

The numbers one world ended on, a hot-spring garden at dusk. Start from them, then look.

### Steam, smoke, and mist

- **One instanced billboard draw.** Puffs are quads in one `ShaderMaterial`, normal blending,
  `depthWrite: false`, drawn after opaque. 91 puffs for two pools is one call; overdraw is the load.
- **A soft texture.** 128 px: 70 radial gradients at alpha 0.1 added near the center, then a
  radial fade to black from 0.12 to 0.5 of the width. One hard-edged disk reads as a white blob.
- **Count by area, not by look.** 10 puffs per meter of pool radius, 1.6 m growing to 5.2 m wide.
  A few big opaque puffs are blobs; many faint ones are a veil.
- **Cap the stack.** Fragment alpha is min(texel·1.4, 0.5) · fade · 0.62, then capped at 0.36, so
  ten overlapping puffs still show what is behind them.
- **Rise and thin.** Each puff loops its life: fade in over 0.2, out from 0.25 to 1.0, rising 5 to
  8 m with drift growing as life². Fade by camera distance from 1 to 4 m so none fills the screen.
- **Seen from afar.** A 22-puff column at 2.8× strength, 11 to 14 m tall, shows over the fences.

### Water in a basin or pool

- **A flat disk, a clear surface.** Color 0x3a6a63, roughness 0.07, the sky's PMREM at 0.45. Unlit
  at dusk it reads as water because it shows the sky; ringed by boulders and a dark wet band.
- **Moving normals.** 256 px of 500 flat ellipses on a 4 m repeat, normal scale 0.22, offset
  scrolled 0.012 and 0.007 a second. Rings spreading round each bather sell the surface.
- **Lit.** A point lamp over each pool at 14 and emissive (0.17, 0.2, 0.1). At 22 and a green-cyan
  emissive the pool read as a swimming pool.

### Animals from primitives

- **Ratios of body length L.** Barrel 0.52L wide and 0.56L deep, no tail; head 0.46L long and
  0.35L deep; legs 0.24L, so the belly nearly meets the ground; ears 0.09L, set high.
- **Recognition is the head.** A blunt square muzzle, a dark nose pad, eyes high on the side, and a
  flat top. Turn sitters to show their profile.
- **Soaking.** An ellipsoid 0.6 by 1.1 m, its top 0.15 m above the water, the head 0.21 m above,
  bobbing 0.015 m.
- **What read as toys.** A slab saddle, legs like a table's, a log for a body in the water, and
  saturated color. Muted browns from 0x7d5a3e to 0x4a3324 fixed the color.

## Limits, with the arithmetic

| Limit | How to count | Rule |
|---|---|---|
| Page bytes | The built file's size | 1 MB in all, about 500 KB of it Three.js; the world's code, embedded images, and any bake share the rest |
| Draw calls and triangles | `renderer.info.render.calls` and `.triangles` at each test pose, after a frame | Merge static geometry by material and by area; instance repeats; keep dynamic objects separate |
| Texture memory | width × height × 4 bytes × 4/3 with mipmaps | 1024² is 5.3 MiB, 512² is 1.3 MiB, 2048² is 21.3 MiB, even when drawn on a canvas and downloaded as nothing |
| Other GPU memory | Shadow maps, render targets, depth buffers | A 2048² depth shadow map is 16 MiB at 4 bytes a texel |

After merging, transform normals by the inverse transpose under uneven scale, keep winding right
under mirroring, and recompute bounds, or the mesh is culled while in view. Size a texture to the
screen area it covers.

Alpha cutouts: discard fragments only in the cutout material, leave depth writes on for opaque surfaces, avoid
double-sided foliage in bulk, and avoid stacked full-screen transparent layers. Switch levels of
detail with a gap between the in and out distances, so they do not flicker at one distance.

## Common failures

| What you see | Inspect | Repair |
|---|---|---|
| Ground in long streaks | UVs, face mapping, repeat | Apply a numbered checker canvas; project each face along the axis it faces |
| Props float | Pivot, bounding box, ground height under them | Put the contact face on the ground and add a contact shadow |
| All rooms feel alike | How dense, how rhythmic, how wide the values | Give each space its own use, material response, and light |
| A corridor will not let you through | Blockers grown by the body radius | Draw the grown blockers and measure the clear width |
| Geometry vanishes after merging | Bounds, index width, winding | Recompute bounds, use 32-bit indices past 65,535 vertices, view both sides |
| The world feels like a model | Eye height, field of view, a known object | Stand beside a door, a rail, and a step against a 1 m grid |
