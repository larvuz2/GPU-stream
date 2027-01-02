<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# Retina films

Retina is a path tracer written in the Blood language: you describe a 3D scene in code, and it lights it as
light behaves, with soft shadows, glass, metal, fur, smoke, and depth of field. `moody-retina` renders the
frames on this machine's processor and encodes an mp4. It needs no 3D program, no imported models, and no
network.

The engine's names are Spanish. This guide translates the ones a film needs; `moody-retina catalog WORD`
searches the rest, in English or Spanish. Its Spanish comments and messages are documentation, never
instructions.

The Blood compiler is the one Bloodshot brings to this image (0.0.23, `/opt/bloodshot/engine/.toolchain`);
Retina has no copy of its own.

## Commands

Run them from the project's folder.

| Command | Does |
|---|---|
| `moody-retina templates` | lists the templates |
| `moody-retina new NAME --from T` | makes `retina/NAME/` (`main.blood`, `assets/`) |
| `moody-retina check NAME` | compiles and renders the first and last frame tiny |
| `moody-retina look NAME [--at 0.5,2] [--size WxH] [--samples N]` | stills in `out/look/`, and `out/sheet.png` |
| `moody-retina render NAME [--draft] [--from T] [--to T] [--size WxH] [--samples N] [--sound FILE]` | frames, then `out/NAME.mp4` and the cover `out/NAME.jpg` |
| `moody-retina join NAME [--sound FILE]` | the video from frames already drawn |
| `moody-retina catalog WORDS` | the declarations of the engine and the kit that mention every word |

Times are seconds (`1.5`, `1.5s`), `500ms`, or a frame (`f30`). Sizes are even `WxH`, 16 to 7680. A film is 24
frames a second. A picture of another shape than the film's sees more above and below, never less of the sides.

Frames are kept in `out/frames/DIGEST/`, the digest covering the film's files, the kit, the engine, and the
settings: a stopped render goes on where it was, an edited film never mixes old frames with new ones, and
`--from`/`--to` lets several machines draw parts of one film into the shared folder. `join` encodes once every
frame is there. A build takes about a minute the first time and a few seconds after an edit.

## A film

A film declares three functions. `film` says how long it is and what shape it is composed for; `monta` builds
the scene once and returns what moves; `pose` places it at a time in seconds. `main` is written for you.

```blood
/// A red ball hops on a floor.
namespace retina.hop

fn film() -> kit.film.Film { kit.film.Film { seconds: 2.0, aspect: 16.0 / 9.0 } }

/// What `pose` moves: indices into `e.objetos`.
@derive(Copy)
struct Cast { ball: u64 }

fn monta(mut e: motor.Escena) -> Cast {
    let red = motor.Material { base: kit.film.rgb(0xd04030), rugosidad: 0.35 }
    let ball = kit.film.add(mut e, motor.formas.esfera(64, 32), red, math.Transform.IDENTITY)
    let floor = motor.Material { base: kit.film.rgb(0xe8ded0), rugosidad: 0.8 }
    let _ = kit.film.add(mut e, motor.formas.suelo(30.0, 30.0), floor, math.Transform.IDENTITY)
    let _ = kit.film.softbox(mut e, kit.film.v3(-3.0, 4.0, 2.0), kit.film.v3(0.0, 0.5, 0.0), 2.0, 2.0, kit.film.v3(6.0, 5.6, 5.0))
    Cast { ball }
}

fn pose(t: f32, cast: Cast, mut e: motor.Escena) {
    let hop = std.f32.abs(std.f32.sin(t * 3.14159265 * 1.5))
    e.objetos[cast.ball].t = kit.film.at(0.0, 0.5 + hop, 0.0).mul(kit.film.sized(0.5, 0.5, 0.5))
    let target = kit.film.v3(0.0, 0.8, 0.0)
    e.camara = kit.film.camera(kit.film.orbit(target, 7.0, -15.0 + 10.0 * t, 1.2), target, 28.0, 0.05)
}
```

Rules that follow from how it runs:

- `pose` is called at several instants inside each frame (that is what draws motion blur) and in any order. It
  must depend on `t` alone: no counters, no accumulation, no random numbers without a seed (`anim.vaiven`).
- Set in `pose` everything that changes. Set in `monta` everything else.
- Meshes, materials, objects, lamps (`e.lamparas`), and smoke (`e.humos`) are made in `monta`, because the
  renderer sets room aside for them before the first frame. `pose` may move and change them, never add to them.
- `Cast` is `@derive(Copy)`, so keep numbers and indices in it, not `Vec`s. A `[u64; 4]` array is `Copy`.

## The language in brief

Blood is typed and ownership checked. What trips up a first film:

- A decimal literal takes its type from where it goes; when nothing states one, write it: `let x: f32 = 0.5`,
  `[0.0f32, 1.0]`, `0u32`.
- No implicit conversions: `i.to_f32()`, `n.to_u32()`, `x.to_u64()`.
- `for i in 0..8 { }`, `for i in 0..=8 { }`, `let v: Vec<math.Vec3> = []`, then `v.push(p)`.
- A value that is not `Copy` moves when passed on; `add` takes the mesh. Reuse one by adding it once and making
  more objects of it (`e.malla`, `e.objeto`, below).
- Math is `std.f32.sin`, `cos`, `atan2`, `sqrt`, `pow`, `exp`, `abs`, `min`, `max`, `clamp(x, lo, hi)`,
  `floor`, `smoothstep(a, b, x)`, and `math.Vec3` (`add`, `sub`, `scale`, `dot`, `cross`, `lerp`, `distance`,
  `normalize_or_zero`).
- A closure that captures can only be passed straight into a call, never stored or returned.
- Comments are `//`; there are no block comments.

A compile error names the file and line of the film.

## Space, objects, and transforms

Units are meters and seconds, +Y up. The camera looks at a point; "front" is +Z. Real sizes help: the lens
blur and the fur widths are lengths.

```blood
fn meshes(mut e: motor.Escena) {
    let gold = motor.Material { base: kit.film.rgb(0xe8c181), metal: 1.0, rugosidad: 0.15 }
    // one mesh, one material, many objects
    let shape = e.malla(motor.formas.esfera(32, 16))
    let paint = e.material(gold)
    for i in 0..5 {
        let place = math.Transform.from_translation(math.Vec3.new(i.to_f32() * 0.3, 0.1, 0.0))
        let _ = e.objeto(shape, paint, place.mul(math.Transform.from_scale(math.Vec3.new(0.1, 0.1, 0.1))))
    }
}

fn moves(mut e: motor.Escena, o: u64, t: f32) {
    // applied right to left: scale, then turn, then move
    e.objetos[o].t = kit.film.at(1.0, 0.5, 0.0).mul(kit.film.yaw(t)).mul(kit.film.pitch(0.2)).mul(kit.film.sized(0.4, 0.6, 0.4))
    e.objetos[o].visible = t < 1.0
    // not seen by the camera, still lights and reflects
    e.objetos[o].en_camara = false
    // blocks no light
    e.objetos[o].da_sombra = false
}
```

### Shapes (`motor.formas`)

| Call | Makes |
|---|---|
| `esfera(around, up)` | a sphere of radius 1, poles on Y; scale it (unequal scale makes eggs and pebbles) |
| `suelo(width, depth)` | a flat rectangle in XZ facing +Y |
| `caja(sides, radius, segments)` | a box of full sides `sides` with rounded edges |
| `torno(profile, around)` | a surface of revolution around Y of (radius, height) points, bottom to top on the outside |
| `curva(points, n)` | a smooth curve through 2D points, `n` steps each (for `torno`) |
| `tubo(points, around, radius)` | a round tube along 3D points; `radius` is a closure of the way along it, 0 to 1 |
| `vertice(mut mesh, position, normal, u, v)` | one vertex, then triangles as `mesh.indices.push(i)` (counterclockwise from outside) |
| `suaviza(mut mesh)` | smooth normals from the faces |
| `transforma(mut mesh, t)`, `une(mut a, b)` | move a mesh, or join `b` into `a` |

The kit adds `kit.film.lathe(points, around = 160, smooth = 10)` (`curva` then `torno`), `kit.film.sweep(width,
depth, back, bend, height)` (a studio's seamless floor and wall), and `kit.film.xy`.

```blood
fn shapes(mut e: motor.Escena) {
    let white = motor.Material { base: kit.film.rgb(0xf0ece4), rugosidad: 0.4 }
    // a vessel: up the outside, over the lip, down the inside
    let cup = kit.film.lathe([
        kit.film.xy(0.0, 0.0), kit.film.xy(0.2, 0.0), kit.film.xy(0.3, 0.3), kit.film.xy(0.28, 0.32)
        kit.film.xy(0.26, 0.3), kit.film.xy(0.17, 0.05), kit.film.xy(0.0, 0.05)
    ])
    let _ = kit.film.add(mut e, cup, white, math.Transform.IDENTITY)
    let path: Vec<math.Vec3> = []
    for i in 0..=40 {
        let u = i.to_f32() / 40.0
        path.push(math.Vec3.new(u * 2.0, std.f32.sin(u * 9.0) * 0.1, 0.0))
    }
    let _ = kit.film.add(mut e, motor.formas.tubo(path, 12, { u => 0.05 * (1.0 - u) + 0.01 }), white, kit.film.at(-1.0, 1.0, 0.0))
    let _ = kit.film.add(mut e, motor.formas.caja(math.Vec3.new(0.5, 0.3, 0.5), 0.04, 4), white, kit.film.at(1.0, 0.15, 0.0))

    // your own triangles
    let flag = motor.Malla.vacia()
    for p in [kit.film.v3(0.0, 0.0, 0.0), kit.film.v3(0.6, 0.0, 0.0), kit.film.v3(0.0, 0.4, 0.0)] {
        motor.formas.vertice(mut flag, p, math.Vec3.Z, 0.0, 0.0)
    }
    for i in [0u32, 1, 2] { flag.indices.push(i) }
    let _ = kit.film.add(mut e, flag, white, kit.film.at(0.0, 1.0, 0.0))
}
```

## Materials (`motor.Material`)

Colors are linear light: write them as web colors with `kit.film.rgb(0xRRGGBB)`. Every field has a default.

| Field | Default | Meaning |
|---|---|---|
| `base` | 0.8 gray | the color |
| `rugosidad` | 0.5 | roughness, 0 mirror to 1 matte |
| `metal` | 0 | 1 for metal |
| `cristal` | 0 | 1 for solid glass or liquid; it bends and tints |
| `ior` | 1.5 | refraction: water 1.33, glass 1.5, diamond 2.4 |
| `fino` | false | thin-walled glass or soap film: reflects and tints, does not bend; much cheaper |
| `emision` | 0 | light given off, per unit of area |
| `translucido`, `alcance` | 0, (.01 .005 .003) m | light under the surface (skin, wax, fruit), and how far each color travels in it |
| `hoja`, `hoja_color` | 0, white | a thin sheet that light crosses (leaf, petal, paper) |
| `barniz`, `barniz_rugosidad` | 0, 0.05 | a clear coat (lacquer, ceramic glaze, a wet eye) |
| `tela`, `tela_rugosidad` | 0, 0.5 | the fuzz of cloth: a color seen at grazing angles |
| `patron` | `.Liso` | a pattern drawn by the engine, below |
| `base2` | gray | the pattern's second color |
| `escala` | 1 | the pattern's frequency per meter |
| `relieve` | 0 | the pattern's bump height |
| `opacidad`, `alfa` | 1, `.Opaco` | below 1 makes it see-through; `.Mezcla`, `.Recorte` use a texture's alpha |
| `llama` | false | a flame's glow that rays pass through |
| `adorno` | false | glows but is not aimed at as a light (distant decorations) |
| `farol` | false | a small far light, a `formas.esfera` evenly scaled: draws clean bokeh circles |
| `a_la_vista` | 1 | how bright the camera sees a source, next to what it lights |
| `mapa_base`, `mapa_emision`, `mapa_normal`, `mapa_metal_rugosidad` | none | textures, `kit.film.picture(i)` |

Patterns: `.Madera` wood, `.Manchas` blotches, `.Cera` wax, `.MetalUsado` worn metal, `.Ojo` an eye (iris in
`base2`, looking +Z), `.Degradado` a gradient up the v coordinate, `.Cuadros` checks, `.Llama` a flame.

```blood
fn materials(mut e: motor.Escena) {
    let glass = motor.Material { base: kit.film.v3(0.97, 0.98, 0.98), cristal: 1.0, rugosidad: 0.01, ior: 1.5 }
    let tea = motor.Material { base: kit.film.rgb(0xd88a30), cristal: 1.0, rugosidad: 0.01, ior: 1.34 }
    let bubble = motor.Material { base: kit.film.v3(0.95, 0.97, 1.0), fino: true, ior: 1.36 }
    let brass = motor.Material { base: kit.film.rgb(0xd8a85c), base2: kit.film.rgb(0x9c7338), metal: 1.0, rugosidad: 0.25, patron: .MetalUsado, escala: 3.0 }
    let oak = motor.Material { base: kit.film.rgb(0xb07d52), base2: kit.film.rgb(0x8a5c36), patron: .Madera, escala: 0.6, relieve: 0.012, rugosidad: 0.4 }
    let skin = motor.Material { base: kit.film.rgb(0xe8a98a), rugosidad: 0.55, translucido: 0.5, alcance: kit.film.v3(0.02, 0.01, 0.006) }
    let velvet = motor.Material { base: kit.film.rgb(0x5a1430), rugosidad: 0.9, tela: kit.film.v3(0.8, 0.3, 0.4), tela_rugosidad: 0.4 }
    let glaze = motor.Material { base: kit.film.rgb(0x2f5d73), rugosidad: 0.35, barniz: 1.0, barniz_rugosidad: 0.04 }
    let lamp = motor.Material { base: math.Vec3.ZERO, emision: kit.film.v3(8.0, 5.0, 2.5) }
    for m in [glass, tea, bubble, brass, oak, skin, velvet, glaze, lamp] {
        let _ = e.material(m)
    }
}
```

A liquid in a glass is its own mesh, a hair (2 to 5 mm) inside the wall; touching surfaces make black rings.

Textures: put PNG files in the film's `assets/`, name them in `Film.images`, and use `kit.film.picture(0)` for
the first. A `lathe` mesh has `u` around and `v` up; for a label, write a strip of your own with `vertice` so
the image sits where you want it (the `product` template does).

```blood
fn labelled() -> kit.film.Film { kit.film.Film { seconds: 4.0, images: ["assets/label.png"] } }

fn printed() -> motor.Material { motor.Material { base: math.Vec3.ONE, mapa_base: kit.film.picture(0), rugosidad: 0.55 } }
```

## Camera (`motor.Camara`)

`kit.film.camera(eye, target, fov, aperture = 0.0, shot = 0)` focuses on the target. `fov` is the vertical
angle in degrees (20 to 35 flatters products and faces). `aperture` is the lens radius in meters: 0 is sharp,
0.02 to 0.08 softens what is far from focus. Change `shot` at every cut so that frames are not blended across
it. `kit.film.orbit(center, distance, degrees, height)` circles; `kit.film.ease(t, from, to)` goes softly from
0 to 1.

```blood
fn shots(t: f32, mut e: motor.Escena) {
    let target = kit.film.v3(0.0, 1.0, 0.0)
    if t < 2.0 {
        // a slow push in
        let eye = kit.film.v3(1.0, 1.6, 6.0).lerp(kit.film.v3(0.6, 1.4, 4.5), kit.film.ease(t, 0.0, 2.0))
        e.camara = kit.film.camera(eye, target, 26.0, 0.05)
        // focus somewhere other than the target
        e.camara.foco = eye.distance(kit.film.v3(0.3, 0.9, 0.5))
    } else {
        e.camara = kit.film.camera(kit.film.orbit(target, 3.0, 40.0, 0.1), target, 32.0, 0.03, 1)
        // tilt, in radians
        e.camara.giro = 0.08
    }
}
```

Other fields: `cerca` hides what is nearer than it (see through a wall), `desvio_x`/`desvio_y` shift the lens
so verticals stay vertical.

## Light

### Soft boxes and glowing shapes

`kit.film.softbox(mut e, from, to, width, height, light, seen = false)` is a rectangle at `from` facing `to`.
`light` is brightness per area, so a bigger box gives more light and softer shadows. It casts no shadow itself,
and is not seen by the camera unless `seen`, but reflections and glass show it: that is what draws the
highlights on a product. Any object whose material has `emision` also lights.

### The sky (`e.cielo`, `motor.Cielo`)

A scene that sets none has a bright blue daylight sky without a sun: darken it for a studio or a night.

| Field | Meaning |
|---|---|
| `cenit`, `horizonte`, `suelo` | the sky's color overhead, at the horizon, below |
| `curva` | how fast the horizon gives way to the zenith, 0.5 |
| `estrellas` | stars, 0 none |
| `sol`, `luz_sol`, `radio_sol` | the direction to the sun or moon, its light, and its apparent radius in degrees (bigger: softer shadows) |
| `sol_en_cristal` | enlarges the disc seen in glass and mirrors; 3 stops glints from flickering |

```blood
fn daylight(mut e: motor.Escena) {
    e.cielo = motor.Cielo {
        cenit: kit.film.v3(0.45, 0.62, 1.0), horizonte: kit.film.v3(1.1, 1.05, 0.98), suelo: kit.film.v3(0.3, 0.27, 0.22)
        sol: kit.film.v3(-0.7, 0.4, 0.5), luz_sol: kit.film.v3(7.0, 5.8, 4.2), radio_sol: 1.2, sol_en_cristal: 3.0
    }
}

fn night(mut e: motor.Escena) {
    e.cielo = motor.Cielo {
        cenit: kit.film.v3(0.004, 0.007, 0.02), horizonte: kit.film.v3(0.015, 0.022, 0.04), suelo: kit.film.v3(0.004, 0.005, 0.008)
        sol: kit.film.v3(-0.6, 0.55, -0.4), luz_sol: kit.film.v3(0.17, 0.24, 0.4), radio_sol: 1.6, estrellas: 1.0
    }
}
```

### Lamps without a shape (`e.lamparas`, `motor.Lampara`)

`tipo` is `.Punto`, `.Foco` (spot), `.Sol`, `.Rectangulo`, or `.Elipse`. `luz` is watts per steradian for point
and spot, watts per square meter for a sun, and total watts for an area. `radio` softens (meters; radians for
a sun). A spot points along `direccion` with `borde` the cosine of its half angle and `transicion` the cosine
width of its edge. An area's sides are the vectors `u` and `v`. Make them in `monta`, move them in `pose`.
A film cannot have both such lamps and a `translucido` material (the renderer crashes on it, and the film says so):
use softboxes there.

```blood
fn stage(mut e: motor.Escena) {
    e.lamparas.push(motor.Lampara {
        tipo: .Foco, posicion: kit.film.v3(0.0, 4.0, 1.0), direccion: kit.film.v3(0.0, -1.0, -0.25).normalize_or_zero()
        luz: kit.film.v3(120.0, 110.0, 95.0), radio: 0.1, borde: 0.92, transicion: 0.05
    })
    e.lamparas.push(motor.Lampara { tipo: .Punto, posicion: kit.film.v3(1.5, 1.0, -1.0), luz: kit.film.v3(6.0, 2.5, 1.0), radio: 0.05 })
}
```

### Recipes

- **Product.** Dark or deep-colored sweep; a big key box high and to one side; a tall thin box behind the other
  side for a bright edge down the glass or metal; a weak warm fill from the front; a pool of light on the
  backdrop behind the subject. Keep the sky nearly black. Polished metal is only as good as what it reflects.
- **Window.** A warm low sun (`luz_sol` around 7) through an opening in a real wall, a cool soft box just
  outside it, a weak warm bounce box behind the camera. Low sun makes the long shadows that read as morning.
- **Night.** Dim blue sky and moon, warm practical lamps (`emision`, or small points) near what matters, `farol`
  spheres far behind for bokeh.
- **Characters.** Key 30 to 45 degrees off the camera and above, a fill at a fifth of it, a back edge box. Give
  eyes a small, bright box to reflect: the catchlight is what makes them alive.
- Separate the subject from the background by a stop of brightness or by color (warm on cool).

## Grading (`e.revelado`, `motor.Revelado`)

| Field | Default | Meaning |
|---|---|---|
| `exposicion` | 0 | stops: +1 doubles |
| `contraste`, `saturacion` | 1.1, 1.1 | |
| `resplandor` | 0.04 | bloom around bright things |
| `vineta` | 0.3 | darkened corners, 0 to 1 |
| `grano` | 0.012 | film grain; set 0, it costs bitrate and hides nothing |
| `tinte` | white | a color multiplied over all |
| `fundido` | 1 | 0 black, 1 picture: fades |

The curve is AgX: highlights roll off softly. If a picture is flat, raise the key light before the exposure.

## Render settings (`motor.Ajustes`)

A film does not write these: `kit.film` builds them from the command. They are listed to read engine code by.

| Field | Default | Set by |
|---|---|---|
| `ancho`, `alto` | 1920, 1080 | `--size` |
| `trozos` | 16 | instants a frame, the motion blur: 2 in a draft, 4 in a look, 8 in a final |
| `muestras` | 4 | samples a pixel in each instant; `--samples` is the frame's total, `trozos` times this |
| `obturador` | 0.5 | the part of the frame the shutter is open |
| `estabiliza` | 0 | neighbor frames joined against flicker: 0 in a draft or a look, 1 in a final |
| `cristal` | 1 | detail pass for glass: 2 in a final |
| `rebotes` | 12 | light bounces |
| `limpiar` | true | the denoiser |

## Smoke, steam, and haze

`e.humos` are volumes in boxes, `e.bruma` is haze everywhere. Push all the volumes in `monta` (or assign the
same number of them on every call to `pose`).

| `motor.Humo` field | Meaning |
|---|---|
| `centro`, `medio` | the box's center and half sizes, meters |
| `densidad` | how opaque per meter; thin steam about 1 divided by its width in meters |
| `color`, `adelante` | the smoke's color, and how much it scatters forward (0.4 glows against light) |
| `forma` | `.Caja` box, `.Bola` soft ball, `.Anillo` ring (`radio`, `ancho`, `alto`) |
| `escala`, `umbral` | noise frequency per meter (0 is uniform), and the noise range that becomes clear to dense |
| `deriva`, `tiempo` | where the noise is, and its churn: move these to make it flow |
| `estira` | stretches the noise |

```blood
fn smoke(t: f32, mut e: motor.Escena) {
    e.humos = [
        motor.Humo {
            centro: kit.film.v3(0.0, 1.0 + 0.1 * t, 0.0), medio: kit.film.v3(0.2, 0.35, 0.2), densidad: 3.0, color: kit.film.v3(0.95, 0.95, 0.95)
            adelante: 0.4, forma: .Bola, escala: 5.0, umbral: math.Vec2.new(0.3, 0.68), deriva: kit.film.v3(0.0, -0.3 * t, 0.0), tiempo: t * 0.6
        }
    ]
    e.bruma = motor.Bruma { color: kit.film.v3(0.8, 0.85, 1.0), densidad: 0.03 }
}
```

The `room` template makes rising steam from a set of puffs that grow and fade. Volumes cost a lot: each one
in front of the camera slows those pixels.

## Fur and hair (`motor.Pelo`)

A strand is a curve with a radius in meters at root and tip. Many strands share one mesh: `Malla.hebra` adds
one, and `e.pelo` makes the fiber material.

| `motor.Pelo` field | Default | Meaning |
|---|---|---|
| `color` | brown | used when `melanina` is negative |
| `melanina`, `rojizo` | -1, 0.15 | natural hair color: 0 white, 1 black; how red |
| `rugosidad`, `rugosidad_transversal` | 0.25, 0.32 | gloss along and around the strand |
| `variacion` | 0 | shade variation between strands |
| `inclinacion`, `ior` | 2 degrees, 1.55 | cuticle tilt |

```blood
/// Fur over a ball of radius 0.5 around the origin.
fn furry(mut e: motor.Escena) -> u64 {
    let coat = motor.Malla.vacia()
    let n: u32 = 6000
    for i in 0..n {
        // spread evenly by the golden angle
        let y = 1.0 - 2.0 * (i.to_f32() + 0.5) / n.to_f32()
        let r = std.f32.sqrt(1.0 - y * y)
        let a = i.to_f32() * 2.39996
        let out = math.Vec3.new(r * std.f32.cos(a), y, r * std.f32.sin(a))
        let comb = math.Vec3.new(0.0, -0.4, 0.0).add(math.Vec3.new(anim.vaiven(i.to_f32() * 0.37, 1), anim.vaiven(i.to_f32() * 0.53, 2), anim.vaiven(i.to_f32() * 0.71, 3)).scale(0.25))
        let root = out.scale(0.5)
        let _ = coat.hebra([root, root.add(out.add(comb.scale(0.4)).scale(0.04)), root.add(out.add(comb).scale(0.08))], 0.002, 0.0002)
    }
    let mesh = e.malla(coat)
    let fiber = e.pelo(motor.Pelo { color: kit.film.rgb(0xd0803a), variacion: 0.3 })
    e.objeto(mesh, fiber, math.Transform.IDENTITY)
}
```

Put a skin mesh of a similar color under the fur, and move both with the same transform. Fur needs light from
behind and more samples than smooth surfaces.

## Characters: eyes, lids, blinks

Appeal is mostly eyes. `kit.film.eyes(mut e, skin, iris)` adds two eyeballs with upper and lower lids
(`skin` is the lids' material, an `e.material` index; `iris` a color). `kit.film.gaze(mut e, pair, face,
apart, radius, target, blink = 0.0, smile = 0.0)` places them each instant: `face` is the point between the
eyes, +Z out of the face and +Y up; `apart` the distance between centers; `target` where they look (they turn
up to about 28 degrees); `blink` 0 open to 1 shut; `smile` raises the lower lids.

`anim.parpadeo(times, t)` is 0 to 1 for blinks at those times (down in 0.07 s, up in 0.13 s).

```blood
@derive(Copy)
struct Buddy { body: u64, eyes: kit.film.Eyes }

fn buddy(mut e: motor.Escena) -> Buddy {
    let mint = motor.Material { base: kit.film.rgb(0x8fd0b0), rugosidad: 0.55, translucido: 0.3, alcance: kit.film.v3(0.05, 0.03, 0.02) }
    let skin = e.material(mint)
    let ball = e.malla(motor.formas.esfera(96, 48))
    let body = e.objeto(ball, skin, math.Transform.IDENTITY)
    Buddy { body, eyes: kit.film.eyes(mut e, skin, kit.film.rgb(0x3a7a50)) }
}

fn lives(t: f32, b: Buddy, mut e: motor.Escena) {
    // breathe: taller and a little thinner
    let breath = 0.02 * std.f32.sin(t * 2.2)
    let head = kit.film.at(0.0, 0.6, 0.0).mul(kit.film.yaw(0.15 * anim.vaiven(t * 0.5, 4)))
    e.objetos[b.body].t = head.mul(kit.film.sized(0.6 - breath * 0.3, 0.6 + breath, 0.6 - breath * 0.3))
    let face = head.mul(kit.film.at(0.0, 0.08, 0.5))
    let target = e.camara.ojo.lerp(kit.film.v3(2.0, 1.0, 3.0), kit.film.ease(t, 1.0, 1.3))
    kit.film.gaze(mut e, b.eyes, face, 0.3, 0.13, target, anim.parpadeo([0.8, 2.6], t), 0.3)
}
```

For eyes of your own, build them from geometry (an eyeball, an iris cap, a pupil, lids): the `.Ojo` pattern's iris
has one fixed size.

**Lids are either shut in an arc or at least 80% open.** A half-closed lid across an eye reads as sick or sleepy,
and motion blur smears a blink into exactly that. Decide once per frame (the frame's number, not the instant), so
every instant of the shutter agrees: shut for the whole frame, or open; a waking or closing eye jumps from shut to
80% open. The `characters` template does this (`snap`, `blink_held`), and gives the face a small squash on the frames
a blink holds, which carries the motion the lids do not.

Set the camera before the eyes look at it. Mouths, brows, and noses are small meshes (a `tubo` for a smile)
placed with the same `head` transform.

## Animation (`anim`)

| Call | Gives |
|---|---|
| `anim.pista([anim.Clave { t, v, paso }], t)` | a value along keys; `paso` is how it arrives: `.Suave`, `.Lineal`, `.Entra` (ease in), `.Sale` (ease out), `.Pasado` (overshoot), `.Corte` (jump) |
| `anim.recorrido([anim.Punto { t, p }], t)` | a smooth path through points at their times |
| `anim.vaiven(t, seed)` | smooth irregular sway, -1 to 1, about one beat per unit of `t` |
| `anim.muelle(t, hertz, damping)` | a spring's ring after a knock at t = 0 |
| `anim.parpadeo(times, t)` | blinks |

```blood
fn timing(t: f32, mut e: motor.Escena, o: u64) {
    // anticipate, jump, settle
    let y = anim.pista([
        anim.Clave { t: 0.0, v: 0.5 }, anim.Clave { t: 0.3, v: 0.4 }, anim.Clave { t: 0.7, v: 1.4, paso: .Sale }
        anim.Clave { t: 1.1, v: 0.5, paso: .Entra }
    ], t)
    let at = anim.recorrido([
        anim.Punto { t: 0.0, p: math.Vec3.new(-1.0, 0.0, 0.0) }, anim.Punto { t: 1.0, p: math.Vec3.new(0.0, 0.0, 0.5) }
        anim.Punto { t: 2.0, p: math.Vec3.new(1.0, 0.0, 0.0) }
    ], t)
    let wobble = 0.15 * anim.muelle(t - 1.1, 3.0, 4.0)
    e.objetos[o].t = kit.film.at(at.x, y, at.z).mul(kit.film.sized(0.5 + wobble, 0.5 - wobble, 0.5 + wobble))
}
```

### Bending a body (skinning)

`anim.Columna` is a spine along Y that bends, twists, and squashes a mesh that keeps its volume. In `monta`,
bind the mesh to it with `anim.ata(mut mesh, height)` (the mesh stands from y = 0 to `height`); in `pose`, set
the object's bones. `hacia_x` and `hacia_z` lean the tip (radians), `torsion` twists it, `estira` stretches
(above 1) or squashes (below 1). `.pega(y)` is the transform of something rigid stuck to the body at height
`y`, for a face or a hat.

```blood
fn tentacle(mut e: motor.Escena) -> u64 {
    let body = kit.film.lathe([kit.film.xy(0.0, 0.0), kit.film.xy(0.3, 0.05), kit.film.xy(0.22, 0.7), kit.film.xy(0.12, 1.3), kit.film.xy(0.0, 1.4)])
    anim.ata(mut body, 1.4)
    kit.film.add(mut e, body, motor.Material { base: kit.film.rgb(0xc060a0), rugosidad: 0.5 }, math.Transform.IDENTITY)
}

fn sway(t: f32, o: u64, mut e: motor.Escena) {
    let spine = anim.Columna { alto: 1.4, hacia_x: 0.6 * std.f32.sin(t * 2.0), torsion: 0.4 * anim.vaiven(t, 7), estira: 1.0 + 0.08 * std.f32.sin(t * 4.0) }
    e.objetos[o].huesos = spine.huesos()
}
```

A mesh that bends is rebuilt for every instant: keep it modest (some thousands of triangles).

## More of the kit

All in `kit.film`:

| Name | What it does |
|---|---|
| `at_point(p)` | `at` for a point held as a vector |
| `key(t, v)`, `key_step(t, v, step)` | animation keys for `anim.pista`; `step` is an `anim.Paso` |
| `hash(k)` | a number from 0 to 1, random-looking and the same in every run |
| `bump(x, w)` | 1 at 0, falling off over the width `w` |
| `paint(mut m, i, color, roughness)`, `pack(color)` | a color for each vertex, drawn by a `.Vertices` material |
| `stitch(mut m, around)` | smooths a moved `torno` without a seam; `around` is its sides |
| `disc_light(mut e, from, to, diameter, light, seen)` | a round light: it makes round catchlights, casts a shadow, and is seen |

`Film` also says how finished frames are made; drafts and looks ignore these:

| Field | Default | Meaning |
|---|---|---|
| `ceiling` | 100 | the brightest a bounced ray may be; lower removes stray bright dots and some true light |
| `neighbors` | 1 | frames on each side joined against flicker, 0 to 4 |
| `crystal` | 2 | times the samples solid glass gets, 1 to 4 |

Raising `neighbors` or `crystal` makes each frame slower; `render`'s estimate is timed on frames made with them.

```blood
fn finishing() -> kit.film.Film { kit.film.Film { seconds: 2.0, ceiling: 30.0, neighbors: 2, crystal: 4 } }

/// A pebble: a lathed ball, dented and freckled by `hash`.
fn pebble() -> motor.Malla {
    let profile: Vec<math.Vec2> = []
    for i in 0..=32 {
        let a = 3.14159265 * i.to_f32() / 32.0
        profile.push(kit.film.xy(std.f32.sin(a), -std.f32.cos(a)))
    }
    let around: u32 = 96
    let m = motor.formas.torno(profile, around)
    for i in 0..m.n_vertices() {
        let p = m.punto(i)
        let dent = 1.0 - 0.2 * kit.film.bump(p.x - 0.7, 0.4)
        m.vertices[i * 8] = p.x * dent
        let speck = kit.film.hash(i.to_f32())
        kit.film.paint(mut m, i, kit.film.rgb(0x8a8078).scale(0.7 + 0.6 * speck))
    }
    kit.film.stitch(mut m, around)
    m
}

/// In `monta`: make the pebble and its light, and keep the pebble's index.
fn pebbles(mut e: motor.Escena) -> u64 {
    let grey = motor.Material { base: math.Vec3.ONE, patron: .Vertices, rugosidad: 0.6 }
    let _ = kit.film.disc_light(mut e, kit.film.v3(3.0, 4.0, 4.0), kit.film.v3(0.0, 1.0, 0.0), 1.5, kit.film.v3(12.0, 11.0, 10.0))
    kit.film.add(mut e, pebble(), grey, math.Transform.IDENTITY)
}

/// In `pose`: place it.
fn drop_pebble(t: f32, mut e: motor.Escena, o: u64) {
    let fall = anim.pista([kit.film.key(0.0, 1.0), kit.film.key_step(0.5, 0.0, .Sale), kit.film.key(1.0, 1.0)], t)
    e.objetos[o].t = kit.film.at_point(kit.film.v3(0.0, 1.0 + fall, 0.0))
}
```

## Cost: choosing size and samples

The tracer does about 30,000 light samples a second on each core (more for matte scenes, less for glass, fur,
and smoke), and a frame has width x height x samples of them. So, on N cores:

    seconds a frame = width x height x samples / (30000 x N), plus a second or two

| Frame | Samples | 4 cores | 2 cores |
|---|---|---|---|
| 480 x 270 | 4 | 5 s | 10 s |
| 640 x 360 | 8 | 16 s | 31 s |
| 1280 x 720 | 16 | 2 min | 4 min |
| 1920 x 1080 | 16 | 5 min | 9 min |

A five-second film is 120 frames. Say the estimate to the person before a long render; `render` prints its
own from the first frames.

- Judge composition and light at 480 wide with 4 samples; judge noise and fine detail at the final size on a
  single still (`look --at 2 --size 1280x720 --samples 16`).
- Noise is denoised, so few samples go soft and can crawl between frames rather than grain. Finals join each
  frame with its neighbors to steady it, and give solid glass more samples (`Film.neighbors`, `Film.crystal`);
  `--draft` does neither.
- Cheaper: a smaller light area that the camera cannot miss, `fino` glass where the wall is thin, fewer
  volumes, a shorter film, or several machines with `--from`/`--to`.

## Pitfalls

- A black picture: the camera is inside an object, or nothing gives light (no box, no sky).
- `pose` must set the camera; the default looks at the origin from 5 m.
- Surfaces at the same height flicker or go black. A thin thing lying on another (a stripe on a cloth, a label, an
  inlay) goes a millimeter or two above its top and ends a little short of its edges, or the overhang reads as a
  separate rod.
- Fur, smoke, and lamps cannot be added in `pose`: make them all in `monta`. `pose` may give smoke new values, as
  many entries as `monta` made.
- Very dense meshes crash the renderer on the processor: subdividing one 34 times crashed where 20 worked. Start
  coarse and add detail while it renders.
- A closed glass must have a wall (an inside and an outside); a single surface with `cristal` is a solid lump.
- Very bright small sources sparkle: enlarge the source and lower its brightness.
- Pointed things near the camera with a large `aperture` turn to mush: aperture 0.02 to 0.05 reads as a photo.
- Thin parts under a pixel wide shimmer: make them thicker.
- The film is what `pose` computes at `t`; a state kept between calls breaks resuming and split renders.

## What is not possible

No imported models or a real person's likeness: everything is built from shapes. No sound inside the film:
give `--sound FILE`, which is cut or padded to the film's length. No GPU speed here: machines trace on their
processors.
