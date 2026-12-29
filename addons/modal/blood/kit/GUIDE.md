# Writing a scene with the `moody` kit

Start from the closest template and rewrite its `scene/scene.blood`: `pulse` (audio-reactive, the default),
`product` (an object in studio light), `landscape` (an outdoor place: a height field made in `scene/land.blood`, baked light, water). A scene may span
several `.blood` files in `scene/`. Leave `scene/exports.blood` and
`scene/package.blood` as they are. `moody-blood check NAME` checks the Blood; only `moody-blood look NAME` compiles
the GLSL, so look after every shader change and open the pictures.

## The shape of a scene

```blood
namespace scene

pub struct State {
    ball: moody.MeshId
}

impl moody.Stage for State {
    fn make(mut k: moody.Setup) -> State {          // once: meshes, shaders, camera, lights, look
        k.world.camera = moody.Camera { target: moody.v3(0.0, 1.0, 0.0), radius: 1.6 }
        k.world.floor = moody.Floor { on: true, reflect: 0.4 }
        State { ball: k.mesh(moody.sphere(1.0, 96)) }
    }

    fn step(mut s: State, mut w: moody.World, t: moody.Tick) {   // each frame: move things, change w
        w.post.bloom = 0.05 + 0.04 * t.audio.bass
    }

    fn draw(s: State, mut f: moody.Frame) {          // each frame: list what to show
        f.draw(s.ball, moody.metal(moody.GOLD, 0.2), moody.translate(moody.v3(0.0, 1.0, 0.0)))
    }
}
```

Y is up, units are free (the templates use about 1 = the subject's half size), angles are radians, colors are
**linear** RGB (`moody.hex(0xff8800)` converts an sRGB code). Values above 1 are light brighter than white.

## Setup, in `make` (`k`)

| Call | Meaning |
|---|---|
| `k.world` | The settings below; `step` gets the same as `w` |
| `k.seed` | A `u32` that differs from visit to visit |
| `k.mesh(mesh) -> MeshId` | Upload a mesh |
| `k.shader(vertex, fragment) -> ShaderId` | Your GLSL hooks on the standard material; either may be `""` |
| `k.batch(mesh, material, capacity) -> BatchId` | Up to `capacity` instances drawn in one call |
| `k.pass(glsl) -> PassId` | Your full-screen (ray-marched) pass |
| `k.environment(glsl)` | What lights and reflects: `moody.GLSL_ENV_STUDIO` (default), `_SUNSET`, `_NIGHT`, `_OVERCAST`, or yours. Baked once |
| `k.sky(glsl)` | Your backdrop `vec3 sky(vec3 dir)`, drawn every frame |
| `k.ground(glsl)` | The floor's hook |
| `k.haze(glsl)` | `vec3 haze(vec3 color, vec3 world)` in place of the fog, on surfaces and floor |
| `k.grade(glsl)` | `vec3 grade(vec3 color, vec2 uv)` on the finished linear picture |

## Frame, in `draw` (`f`)

`f.time` (seconds), `f.audio`, `f.aspect` (width / height).

| Call | Meaning |
|---|---|
| `f.draw(mesh, material, model)` | One mesh |
| `f.swarm(mesh, material, model, count)` | `count` copies your vertex hook places by `id`; cut to 25% / 50% on low / medium |
| `f.instance(batch, model, tint, glow)` | One instance: `tint` multiplies color and emission, `glow` scales emission. A batch starts empty each frame |
| `f.style(batch, material)` | Change a batch's material |
| `f.pass(pass, param)` | Run your pass; it reads `param` (a `Vec3`) as `u_param` |
| `f.particles(moody.Particles { ... })` | A particle system, moved on the GPU |

`Particles`: `kind` `.Dust` (drifting in a ball), `.Sparks` (thrown from a ball on each beat), `.Orbit` (swirling
ring); `count` 2000; `center`; `radius` 2.0; `color`; `intensity` 1.0; `size` 0.012; `speed` 1.0; `stretch` 0.6
(motion streaks); `softness` 0.15 (fade where it meets geometry).

## Tick, in `step` (`t`)

`t.time`, `t.dt` (seconds), `t.aspect`, `t.audio`, `t.input`: `x`, `y` (-1 to 1, y up), `down`, `drag_x`, `drag_y`
(CSS pixels this frame), `wheel`, `coarse` (touch), `reduced_motion`.

Reduced motion is the kit's to handle: the camera does not drift, `t.time`, `t.dt`, and `f.time` run at about a
third, audio levels are under half with no `beat` or `kick`, and `.Sparks` are not drawn. Move things by those
clocks, never by a frame count.

Ease with `v += (goal - v) * moody.damp(rate, t.dt)`.

## `t.audio` / `f.audio` (0 to 1)

`bands[64]` (35 Hz to 16 kHz, spaced by ratio), `bass`, `mid`, `treble`, `level`, `energy` (slow), `presence`
(0 in silence; values still drift so the picture lives), `beat` (quick rise, slow fall), `kick` (true on the beat's
one frame), `phase` (0 to 1 within the beat), `bpm` (not 0 to 1), `beats` (count). Beats are at least 340 ms apart.
Do not flash the whole screen: keep what a beat adds to `exposure` under 0.1.

## World

| Field (type) | Fields with defaults |
|---|---|
| `camera` (`moody.Camera`) | `target` origin, `radius` 1.5 (of the sphere to keep in frame), `yaw` 0, `pitch` 0.2, `pitch_min` -0.1, `pitch_max` 1.2, `fov` 0.6, `drift` 0.12 (idle sway), `drag` true (a drag turns it; a pinch zooms either way), `turn` 0 (the most a drag turns it to each side; 0 is no limit), `lift` 0 (shift the picture up, in screen heights), `far` 0 (0 is from the distance; set it for a wide land) |
| `sun` (`moody.Sun`) | `direction` (toward the light), `color`, `intensity` 2 (0 off), `softness` 3 (shadow edge, 1 to 8), `radius` 0 (shadowed half width; set it to just cover the subject) |
| `lights[0..4]` (`moody.Light`) | `position`, `color`, `intensity` (about `intensity / d²`), `range` (0 off) |
| `backdrop` (`moody.Backdrop`) | `top`, `bottom` (also the fog's color), `glow` 3 (pool of light behind the subject), `environment` false (show the environment), `blur` 0.35 |
| `floor` (`moody.Floor`) | `on` false, `y`, `radius` 12 (fades out there), `color`, `roughness` 0.35, `reflect` 0 (mirror strength), `contact` 0.75, `contact_size` 2.5, `contact_height` 1.5 |
| `post` (`moody.Post`) | `exposure` 1, `bloom` 0.06 (0 to 0.3), `bloom_spread` 1, `vignette` 0.3, `grain` 0.18, `saturation` 1, `contrast` 1.05, `neutral` false (AgX; true keeps colors truer, for products), `aberration` 0, `shadows`, `highlights` (color added to darks / lights), `occlusion` 1, `occlusion_radius` 0.5, `aperture` 0 (depth of field, 4 to 10), `focus` 0 (distance; 0 = the target), `focus_range` 0.8, `fade` 1 |
| `env_rotation`, `env_intensity`, `fog` | 0, 1, 0 (density per unit) |
| `user[0..16]` | Your numbers, read in GLSL as `u_user[i / 4][i % 4]` |

## Materials

`moody.Material { ... }`: `color`, `alpha` 1, `metallic` 0, `roughness` 0.5, `clearcoat` 0,
`clearcoat_roughness` 0.05, `sheen` 0 (cloth), `anisotropy` 0 (brushed), `iridescence` 0 with `film` 420 (nm),
`emission`, `transmission` 0 (glass) with `ior` 1.5 and `thickness` 0.5, `param` (your `param()`), `shader`,
`cast_shadow` true, `receive_shadow` true. Short forms: `moody.metal(color, roughness)`,
`moody.lacquer(color, roughness)`, `moody.glass(tint, roughness)`, `moody.glow(color, strength)`; metals `GOLD`,
`SILVER`, `ALUMINUM`, `COPPER`, `TITANIUM`.

## Meshes and math

`moody.sphere(r, segments)`, `icosphere(r, splits)` (even triangles, for displacement; 6 is fine detail),
`rounded_box(size, radius, steps)`, `cylinder(r, height, bevel, segments)`, `capsule(r, height, segments)`,
`torus(major, minor, segments, sides)`, `plane(width, depth, nx, nz)`, `lathe(profile: [Vec2], segments)` (x is the
radius; repeat a point for a hard edge; `moody.arc(mut profile, cx, cy, r, a0, a1, steps)` adds a curve),
`tube(points: [Vec3], r, sides)`. A `Mesh` of your own: `vertex(p, normal, tangent, uv) -> u32`, `tri(a, b, c)`.

`v3(x, y, z)`, `v2(x, y)`, `splat(s)`; `Vec3` `.add .sub .scale .mul .dot .cross .length .norm .lerp`.
`translate(v)`, `scaling(v)`, `rot_x/y/z(a)`, `place(position, turns, size)`, `basis(position, up, size3)`,
`a.mul(b)` (b first). `sat`, `mix_f`, `smooth(lo, hi, x)`, `fract_f`, `damp`, `hash01(n)`, `hex`, `PI`, `TAU`.

## GLSL hooks

GLSL ES 3.00. Every hook may use: `TIME BASS MID TREBLE LEVEL BEAT PHASE PRESENCE ENERGY PI TAU`, `band(0..1)`,
`u_eye.xyz`, `u_view`, `u_user[4]`, `noise(vec3)` (-1 to 1), `fbm(vec3, octaves)`, `hash1(uint)`, `hash3(uint)`,
`hash_cell(ivec3)`, `ign(vec2)`, `palette(t, a, b, c, d)`, `sat sq luma safe_normalize rot rot_y`. Do not hash with
`sin`, give every loop a constant bound, initialize everything, and never `pow` or `sqrt` a negative.

| Hook | Signature |
|---|---|
| vertex | `vec3 displace(vec3 p, vec3 n, vec2 uv, int id)`: object space; called three times for correct normals |
| fragment | `void surface(inout Surface s)`: fields `base alpha metallic roughness normal tangent emission clearcoat clearcoat_roughness anisotropy sheen iridescence film transmission ior thickness ao transmit unlit`; also `v_world`, `v_local`, `v_uv`, `v_id`, `v_color`, `param()` |
| sky | `vec3 sky(vec3 dir)` |
| ground | `void ground(vec3 p, inout vec3 color, inout float roughness, inout vec3 emission)` |
| pass | `vec4 shade(vec3 ro, vec3 rd, inout float dist)`: world ray; set `dist` to sort against meshes; `u_param`, `u_quality.x` (step scale), `u_quality.y` (tier), `u_screen`, `u_clip.z` (tan of half the field of view) |
| environment | `vec3 environment(vec3 dir)`: also `lamp(dir, toward, half_size, softness)` for soft boxes |

`s.unlit = true` shows `s.emission` as it is, with no lighting and no texture read: for a surface that works out its
own light. A ground hook that starts with `#define OWN_FLOOR` and declares `vec3 floor_color(vec3 p, vec3 view)`
shades the whole floor (water); `mirrored(dir, offset)` in it reads the mirror image, or the sky on a tier without
one.

### Example: a form that breathes with the bass

```blood
const WAVES: str = """
    vec3 displace(vec3 p, vec3 n, vec2 uv, int id) {
        return p + n * noise(p * 2.0 + vec3(0.0, TIME * 0.3, 0.0)) * (0.08 + 0.2 * BASS);
    }
    """

const BANDS_OF_LIGHT: str = """
    void surface(inout Surface s) {
        float stripe = smoothstep(0.45, 0.5, abs(fract(v_local.y * 8.0 - TIME) - 0.5));
        s.emission += vec3(0.1, 0.5, 1.0) * stripe * (0.3 + 2.0 * band(v_local.y * 0.5 + 0.5));
    }
    """

// make:  let skin = k.shader(WAVES, BANDS_OF_LIGHT)
// draw:  f.draw(s.ball, moody.Material { color: moody.splat(0.05), metallic: 1.0, roughness: 0.2,
//            shader: s.skin }, moody.translate(moody.v3(0.0, 1.0, 0.0)))
```

### Example: a ray-marched pass among the meshes

```blood
const ORB: str = """
    vec4 shade(vec3 ro, vec3 rd, inout float dist) {
        vec3 center = u_param;
        float b = dot(ro - center, rd);
        float h = b * b - dot(ro - center, ro - center) + 0.25;
        if (h < 0.0) discard;
        dist = -b - sqrt(h);
        vec3 n = normalize(ro + rd * dist - center);
        return vec4(vec3(1.0, 0.4, 0.1) * (0.2 + 2.0 * pow(1.0 - sat(dot(n, -rd)), 2.0)), 1.0);
    }
    """

// make:  let orb = k.pass(ORB)
// draw:  f.pass(s.orb, moody.v3(1.5, 1.0, 0.0))
```

A pass that fills the screen (a sky and a land) never sets `dist` for the far field, and needs no `discard`.

## Changing the look

- Mood: `post.shadows`/`highlights`, `saturation`, `contrast`, `vignette`; a `sky` with one pool of color behind
  the subject; two point lights of opposing hues.
- Material realism comes from the environment: broad soft lamps for body, thin bright strips for edges, dark
  `flags` (multiply by `1.0 - lamp(...)`) for contrast in glass and metal.
- Phones: `t.aspect < 1.0` is portrait. Raise `camera.pitch` a little, move `target` down or up, narrow wide
  things. The camera already widens its view.

## Compiler mistakes

| Message or symptom | Fix |
|---|---|
| `self` not found | `self` is not a name: `fn f(mut s: State)` |
| no method `.min` on `u32` | `std.num.min(a, b)`; floats have `.min .max .clamp .sin .floor .pow` |
| mismatched `i32`/`f32`/`u64` | Convert: `i.to_f32()`, `x.to_u32()`, `n.to_u64()`; literals `1.0`, `0u32`, `63u64` |
| use after move from `[a, b]` | An array literal moves a `str` or struct that is not `Copy`: `[a.clone()]` |
| parse error in a long call | One statement a line; break only inside brackets |
| many "no method" errors at once | One definition failed to parse; fix the first error shown |
| `look` reports a shader error | It names the stage and line; GLSL needs `.0` on float literals and has no implicit int to float |

## What costs what on a phone

| Cost | Keep it under |
|---|---|
| A ray-marched pass, per pixel | 60 to 100 steps with cheap distance; scale by `u_quality.x`; skip work by bounds |
| `noise`/`fbm` per pixel | A few calls; `fbm` of 3 to 4 octaves |
| Displaced vertices (run 3 times, plus shadow) | An `icosphere` of 5 to 6 splits |
| Transmission (glass) | A few meshes; it copies the screen |
| Particles | Thousands are cheap when small; large overlapping ones are not |
| Meshes and draw calls | Use a batch for anything repeated |

The kit lowers resolution and drops passes by tier. A scene does not check the tier. The page is at most 1 MiB;
the templates use under 200 KiB.

## Passes and texture reads of the templates

Tier 0 is a weak phone, 1 where a phone starts, 2 where a good one climbs to and a computer starts. Reads are texture
samples a pixel of the part named, counted from the shaders, not measured; noise and hashes are arithmetic and come on
top. The mirror image is the opaque scene and sky drawn again at half width and height (a quarter of the pixels).

| | tier 0 | tier 1 | tier 2 |
|---|---|---|---|
| samples a pixel | 1 + FXAA | 4 | 4 |
| `pulse` passes | shadow 1024, contact, main, particles, bloom 4, FXAA | shadow 1024, contact, mirror, main, particles, bloom 5 | shadow 2048, contact, mirror, main, particles, occlusion, depth of field, bloom 6 |
| `pulse` reads: form / floor / bars | 3 / 7 / 7 | 3 / 18 / 11 | 3 / 26 / 19 |
| `pulse` reads: full-screen work after the scene | ~18 | ~11 | ~43 |
| `product` passes | shadow, contact, main, glass, particles, bloom, FXAA | shadow, contact, mirror, main, glass, particles, bloom | the same, plus occlusion and depth of field |
| `product` reads: stone and metal / glass / floor | 7 / 10 / 7 | 11 / 14 / 18 | 19 / 22 / 26 |
| `product` reads: full-screen work after the scene | ~16 | ~9 | ~39 |
| `landscape` passes | main, bloom, FXAA | mirror, main, bloom | mirror, main, bloom |
| `landscape` reads: land / water / sky | 0 / 2 / 1 | 0 / 2 / 1 | 0 / 2 / 1 |
| `landscape` reads: full-screen work after the scene | ~16 | ~9 | ~9 |

What to cut first when a phone is slow, in order of what it saves against what it shows:

1. `post.aperture = 0.0` (depth of field: about 10 reads a pixel and two passes at tier 2).
2. `post.occlusion = 0.0` (about 19 reads a pixel at tier 2; the contact shadow still grounds the subject).
3. `floor.reflect = 0.0` (the whole scene a second time, and 8 reads a floor pixel).
4. `receive_shadow: false` on what no shadow falls on (4 to 16 reads a pixel); `sun.radius` as small as the subject.
5. `post.aberration = 0.0`, fewer particles, fewer meshes with `transmission`.
6. In a scene's own shaders: fewer `noise` calls, then fewer `fbm` octaves.

The `landscape` has nothing of 1 to 4 left to cut except its mirror image; its cost is noise a pixel, 7 calls on the
water, 3 on the land, and 2 in the sky.
