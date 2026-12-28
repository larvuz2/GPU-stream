# Three.js with Blood

Three.js owns the scene and the drawing. Blood, compiled to WebAssembly, owns what has to be simulated or computed.
Use it only when the person names Blood; a plain Three.js request is written as it is today.

## Choosing

| The person asks for | Kind |
|---|---|
| A full-screen generative picture, a shader piece, a small stylized world, the smallest page | pure Blood (`../kit/GUIDE.md`) |
| Three.js by name, physically based materials, a product, a model file, text and HTML over 3D, a great many moving things, physics | this one |
| Three.js with no mention of Blood | plain Three.js, not this tool |

```sh
moody-blood new NAME --from three          # three | three-particles | three-physics | three-product
moody-blood check NAME                     # blood check, lint, test
moody-blood build NAME                     # one page, under 1 MiB
moody-blood build NAME --site              # a static folder, no limit
moody-blood look NAME                      # pictures at 1280x720 and 390x844
```

A scene is `scenes/NAME/`: `scene.json` (`"kind": "three"`, title, background, `sound`, `media`), `scene.ts`,
`parts/` (yours to read and change), `scene/*.blood` (the module), `sim/`, `kit/`, and `assets/`.

## What to switch on

| Ask | Parts and calls | Blood | Start from |
|---|---|---|---|
| Audio-reactive visual | `studio`, `orbit`, `bloom`, `sound` in `onFrame` | particles, sound analysis | `three-particles` |
| Product showcase, configurator | `studio` with no backdrop, `contactShadow`, `orbit`, `hotspots`, `swatches`, `touchable`, `ao` | sound analysis only | `three-product` |
| Portfolio or landing hero | `studio`, `ground` with `reflect`, `orbit` with `lift`, materials | a particle halo | `three` |
| Physics, toy, pile, pour | `studio`, `ground`, `bodies`, pointer push | bodies and contacts | `three-physics` |
| Fluid | `particles` with `fluid`, small spheres | double density relaxation | `three-particles` |
| Flock, crowd | `particles` with `flock` (and `planar`) | neighbor search | `three-particles` |
| Cloth, flag | `world.cloth`, `drawCloth`, `colliders` | constraints | `three` |
| Scroll or progress story | `camera.path`, `progress()` drives the objects | none needed | `three` |
| Walkable place | `camera.walk`, `sky` or `night`, `colliders`, `world.terrain`, `world.scatter` | walking, terrain, scatter | `three` |
| Cinematic | `camera.shots` | none needed | `three` |
| A model they have | `model(s, 'x.glb', height)` | none needed | `three-product` |
| Generative art, data in 3D | `patch`, `effects.custom`, instanced meshes; add exports in `scene/scene.blood` for heavy layout or sorting | what is heavy | `three` |

Not built here: 3D extruded titles (three's `TextGeometry` and a font file in `assets/` would do it), water, foliage,
positional sound, Draco and KTX2 models, a game-state part. Write them in the scene if asked.

## The division

1. **A shader** moves what is independent: each thing's place follows from its number and the time (drifting dust,
   falling snow, waves, wind in grass, a rotating galaxy). No memory, so hundreds of thousands cost nothing on the CPU.
   Use `patch` or a `ShaderMaterial`.
2. **Blood** does what depends on the step before or on neighbors: collisions, piles, constraints, fluids, flocks,
   cloth, pushes that carry momentum, walking, meshes made from fields, path finding, seeded layout, exact replay.
3. **Three.js** does the scene graph, materials, lights, cameras, passes, and loading.

A scene may use all three. **Do not move independent motion into Blood for speed: it is not faster there** (below).

### Measured: the same particle step in Blood and in plain TypeScript

`node three/bench/run.ts`, on a shared 4-core virtual machine with no GPU. Milliseconds a step, buffer written;
median step, median of three runs. Drift is the largest position difference after ten steps: both did the same work.

| Particles | Neighbors | Chromium: Blood ms | Chromium: TypeScript ms | TS / Blood | Node: Blood ms | Node: TypeScript ms | TS / Blood |
|---|---|---|---|---|---|---|---|
| 10k | no | 0.60 | 0.50 | 0.83 | 0.62 | 0.86 | 1.39 |
| 50k | no | 3.00 | 2.90 | 0.97 | 4.49 | 5.61 | 1.25 |
| 100k | no | 6.20 | 5.90 | 0.95 | 8.81 | 6.86 | 0.78 |
| 250k | no | 15.80 | 14.80 | 0.94 | 21.30 | 18.70 | 0.88 |
| 2.5k | yes | 3.50 | 5.10 | 1.46 | 4.85 | 9.36 | 1.93 |
| 10k | yes | 16.20 | 23.60 | 1.46 | 18.83 | 38.71 | 2.06 |
| 50k | yes | 101.50 | 150.00 | 1.48 | 200.70 | 287.62 | 1.43 |
| 100k | yes | 269.40 | 403.90 | 1.50 | 325.69 | 638.93 | 1.96 |
| 250k | yes | 1013.40 | 1458.50 | 1.44 | 1360.42 | 1697.93 | 1.25 |

Drift stayed under 2e-6. The rows of 100k and 250k with neighbors are one short run each. Node on this machine varied
by up to 40% between runs (an earlier run without neighbors gave 0.94 to 1.10), so read its ratios as rough.

Without neighbor search neither is faster (Chromium favors TypeScript by a few percent). With it Blood is 1.25 to 2.2
times faster, about 1.5 in Chromium. Blood's
other gains here are that it does not pause to collect garbage by construction (not measured), that one seed replays
exactly, and that the same module serves a pure Blood scene and an existing game. Phones were not measured.

## The simulation

`s.world` in a scene. A system is made once; `count` and a neighbor `reach` are fixed then, `configure` changes the
rest. The core steps it at 60 Hz whatever the display does, and each `draw*` mesh needs its `sync()` in `s.onSync`.

| Call | |
|---|---|
| `world.particles(o)` | `count, rate, life, shape, size, center, speed, radius, gravity, drag, swirl, pull, hold, spin, wind, pointer, flock, fluid, maxSpeed, floor, bounce, sound, planar` |
| `world.bodies(o)` | balls or capsules: `count, kind, radius, long, pen, drop, gravity, bounce, friction, pointer, substeps, pull, floor, sound` |
| `world.cloth(o)` | a sheet (with `across: 1` a rope, which you draw yourself from `data()`): `across, down, width, height, at, pinned, wind, gust, passes, flat, floor` |
| `world.colliders(list)` | still shapes everything avoids: `{sphere, radius}`, `{box, half}`, `{plane, normal}` (up to 8 numbers each) |
| `system.configure(part)` | new options while running |
| `system.drop(seed)` | pours bodies again |
| `world.hear(...)` | done by the core: `tick.sound` has `bass, mid, treble, level, energy, beat, phase, bpm, presence, bands[64]` |
| `world.terrain(o, side)`, `world.height(o, x, z)` | a height field's positions and normals, and one height |
| `world.blobs(balls, half, cells, block)` | metaballs as triangles (`world.block(n)` makes the block) |
| `world.scatter(w, d, apart, most, seed)` | points no nearer than `apart`: x, z, turn, size |
| `world.path(blocked, w, h, from, to)` | shortest way over a grid |
| `world.walker`, `world.walk` | a character against colliders and terrain (`camera.walk` uses them) |

`shape: 'braid'` with `hold` and `spin` streams particles along seven strands around a ring
(`size: [ring, tube, strand]`). `hold` keeps a form, `pull` gathers, `swirl` is a curl field, and a positive
`pointer.push` pushes away.

The same seed and the same inputs give the same bytes. Sound multiplies forces by `sound` (0 to 1).

## The parts

| Module | Calls | Cost on a phone |
|---|---|---|
| `core.ts` | `scene3d(setup)`; `s.onFrame`, `onSync`, `onResize`, `onTier`, `s.count(desktop, phone)`, `s.tier()` | one pass at 4 samples, one full-screen pass |
| `stage.ts` | `studio`, `sky`, `night`, `fog`, `ground`, `contactShadow` | shadow: one pass; reflection: the scene twice |
| `camera.ts` | `orbit`, `path`, `shots`, `walk` | nothing |
| `materials.ts` | `glass, metal, plastic, carPaint, fabric, skin, iridescent, clay, glow, patch` | glass is a tinted stand-in on phones |
| `adapter.ts` | `drawParticles`, `drawBodies`, `drawCloth`, `splice` | one instanced draw and its shadow |
| `interact.ts` | `hotspots`, `swatches`, `touchable` | one ray a frame |
| `model.ts` | `model(s, name, height)`, `.play(clip, fade)` | the model's own |
| `post.ts` | `s.effects`: `toneMapping, exposure, bloom, ao, dof, motionBlur, grade, fade, wipe, custom` | ambient occlusion, focus, and motion blur only at tier 2 and up |
| `assets.ts` | `s.assets.bytes(name)`, `.text`, `.url` | |

A part a scene does not import is not in its page.

`scene.json` `media` names library files (`{"clip": "<asset id>"}`); `s.assets.url('clip')` gives the address. Load it
with `crossOrigin = 'anonymous'`. Such files are not read into the page.

## Two changes, worked

**Gold rain that piles on the product.** In `three-product`'s scene, after the speaker:

```ts
import * as THREE from 'three';
import { drawBodies } from './parts/adapter.ts';
import { metal } from './parts/materials.ts';

s.world.colliders([{ sphere: [0, 0, 0], radius: 0.66 }]);
const beads = s.world.bodies({ count: s.count(300, 120), radius: [0.035, 0.05], pen: 1.4, drop: 3, floor: -0.68 });
const rain = drawBodies(THREE, beads, new THREE.SphereGeometry(1, 16, 12), metal('#ffffff', 0.25), ['#e8b95c', '#d9993a']);
s.scene.add(rain.mesh);
s.onSync(() => { rain.sync(); });
```

**The hero's halo becomes a flock of birds at dusk.** In `three`'s scene, swap `studio` for
`sky(s, { elevation: 8 })` and the halo's options for:

```ts
const birds = s.world.particles({
    count: s.count(2500, 900), shape: 'shell', size: 2.4, radius: [0.02, 0.035], drag: 0.4, hold: 1.2, spin: 1.4,
    flock: { reach: 0.35, separation: 0.06, alignment: 2, cohesion: 1 }, maxSpeed: 2.5, pointer: { push: 8, reach: 0.9 },
});
```

## The two builds

`build` puts the script (compressed), the module, and `assets/` (base64) in one page under 1 MiB. A plain scene is
270 to 345 KiB of that, so assets have some 500 KiB. The page's frame may fetch nothing.

`build --site` writes `scenes/NAME/site/`: `index.html`, `app-<hash>.js`, `sim-<hash>.wasm`, `assets/` as they are,
and `_headers`. There is no size limit; `assets/` are fetched when asked for, with a percentage while they load.
Addresses are relative, so any static host and any folder work, and a host that does not send `application/wasm` still
works. Netlify and Cloudflare read `_headers`; elsewhere send what it says. The policy must allow
`'wasm-unsafe-eval'` in `script-src`, or the module does not start.

Moody does not serve a site. With a repository linked, `github_save` with `from: "scenes/NAME/site"` puts the folder,
binary files included, on the project's branch; save the scene's source too. It refuses a file over 25 MB, more than
100 MB or 1,000 files in all, and names the largest.

## Adding Blood to an existing Three.js game

The game keeps its own three.js, renderer, and loop. Nothing is bundled and no build step is added.

```sh
node --experimental-strip-types /opt/moody-blood/three/module.ts blood-module
```

Run it in the project's folder. This writes `blood-sim.js` (a plain ES module that imports nothing), `blood-three.js` (instancing that uses the
three.js you hand it, so there is never a second copy), and `blood-sim.wasm` (no imports). All three go into the game's repository: read the game with `github_read`, then
`github_save` with `from: "blood-module"` and the folder of the game they belong in (binaries are saved too), and
`github_save` each changed file of the game. It writes only to the project's branch; the person opens the pull
request.

```js
import * as THREE from 'three';
import { World, loadBlood } from './blood/blood-sim.js';
import { drawBodies } from './blood/blood-three.js';

const world = new World(await loadBlood(new URL('./blood/blood-sim.wasm', import.meta.url)), 1);
const balls = world.bodies({ count: 16, kind: 'ball', radius: [0.057, 0.057], pen: [1.27, 0.635], drop: 0.1 });
const drawn = drawBodies(THREE, balls, new THREE.SphereGeometry(1, 32, 24), new THREE.MeshStandardMaterial(), colors);
scene.add(drawn.mesh);
// in the game's own loop:
world.step(delta, { down: false });
drawn.sync();
```

To drive the game's own objects rather than instances, read `balls.data()`: 8 numbers a body, `x, y, z, radius,
qx, qy, qz, qw`. A page with a Content-Security-Policy needs `'wasm-unsafe-eval'` in `script-src`.

This is a toy-grade rigid solver (position based, round pens, spheres and capsules). It is right for debris, piles,
crowds, and effects. It is not a billiards physics engine: do not replace a game's tuned ball physics with it.

## Budgets

Measured, median step in Node on the machine above (one thread, no GPU; drawing is not included):

| What | Step ms |
|---|---|
| 300 / 550 / 1300 capsules piled | 0.4 / 1.1 / 4.8 |
| 9k / 24k / 90k braid particles, no neighbors | 1.0 / 2.6 / 9.9 |
| cloth of 40 by 40 | 1.3 |

A frame has 16.7 ms for everything, so keep the step under about 5. What follows is a **guess** from those numbers,
not a measurement on any device (a recent phone's single core is taken to be one to two times slower):

| | Desktop | Phone |
|---|---|---|
| particles without neighbors | 100k | 25k |
| particles with neighbors (flock, fluid) | 3k | 1.2k |
| solid bodies | 1500 | 500 |
| cloth points | 3600 | 1600 |

Use `s.count(desktop, phone)`. Drawing costs as much again: a particle as an octahedron is 8 triangles, drawn once
more for its shadow. The core lowers its resolution tier when frames are slow; counts do not change after start.

## Common mistakes

- Forgetting `sync()` in `s.onSync`: the mesh never moves.
- A neighbor system with tens of thousands of particles: it will not reach 60 frames a second.
- A lathe profile drawn top to bottom: its faces point inward. Draw it from the bottom up.
- Colors brighter than 1 without raising the bloom threshold: metal and white wash out.
- `toneMapping: 'neutral'` with a very dark background: it comes out nearly black.
- A `pen` much smaller than the pile: an invisible wall shapes it into a drum.
- Fetching anything, or a texture loader that fetches, in the one-page build.
- Changing `count` or a `reach` with `configure`: they are fixed when the system is made.

## Security

Three.js and esbuild are the machine's locked copies; nothing is fetched to build or to run. The module has no imports
(it can reach nothing but its own memory), and release builds keep bounds checks. The one page runs under Moody's
policy with no network at all.

## Only a device can confirm

Frame rate on any real GPU and any phone, memory use, thermal behavior, Safari 16.4 and later (shadows, half-float
targets, the depth texture passes), touch feel of `walk` and `orbit`, and sound from a real microphone or file.
