# 3D and simulation films

Read `GUIDE.md` first for the loop (`new`, `check`, `look`, `render`), the anatomy of a film, and text. Start a 3D
film from `product` (modeled object, soft boxes, lens) or `sim` (cloth, recorded once, path traced):

```sh
moody-bloodshot new reveal --from sim
```

The snippets below come from one film that passes `check`; names such as `r.ball` are fields of its rig.

## Two ways to draw depth

| | 2D layer | Path tracer |
| --- | --- | --- |
| Call | `draw_panel`, `stage.tri`; you project the points yourself (`loop`) | `stage.scene3d` with meshes, materials, and lights |
| Gives | Flat shading, instant drafts | Shadows, reflections, soft light, lens focus, motion blur |
| Cost | Seconds a frame at most | Seconds to minutes a frame |

Use the 2D layer for graphic loops and backgrounds, and the path tracer where material and light are the point. Text
and panels draw over the traced picture. On Linux the tracer runs on the CPU; no GPU is used.

## Scene and camera

Meshes are built once, in `build_scene`, and drawn every frame by id:

```blood
let g = bloodshot.Geometry3D {}
let rig = Set {
    drape: record(mut g)?
    ball: g.add(bloodshot.Mesh3D.sphere(0.16, 4))
    sweep: g.add(bloodshot.Mesh3D.cyclorama(30.0, 10.0, -5.0, 2.5, 12.0))
    card: g.add(bloodshot.Mesh3D.panel())
}
```

Put `geometry: move g` in the `Scene`. Other shapes: `Mesh3D.lathe`, `lathe_scalloped`, `ring`, and
`mesh.push_mesh(other, bloodshot.Transform3D.at(p))` to merge many small parts into one mesh (`product`). A
`cyclorama` is a floor that curves into a back wall, so no horizon line shows. Y is up.

```blood
/// A slow orbit. A 65 mm lens on a 24 mm sensor height at f/2.8, focused 3.5 units from the eye.
priv fn camera(t: f32) -> bloodshot.Camera3D {
    let eye = v3(std.f32.sin(t * 0.2) * 3.6, 1.3, std.f32.cos(t * 0.2) * 3.6)
    bloodshot.Camera3D.photograph(eye, v3(0.0, 0.3, 0.0), 3.5, 0.24, 0.65, 2.8)
}
```

The arguments are eye, target, focus distance, sensor height, focal length, and f-number, the lengths in scene units
(here 1 unit is 1 m for shapes and 10 cm for the lens). A smaller f-number blurs more; 0 is a pinhole. A focus pull
is a focus distance that changes with time (`product`). For tall and square shapes, move the camera back or aim it
again from `stage.canvas.w / stage.canvas.h`.

In `Painter.draw`, open the trace with the camera at the start and end of the shutter, then place instances:

```blood
stage.scene3d.begin_shutter(camera(t), camera(t + stage.shutter_s), bloodshot.Trace3D {
    spp: 16u32, bounces: 5u32, denoise_passes: 3u32, sample_key: .Some(1u64)
    environment: v3(0.06, 0.06, 0.08), exposure: 1.0
})
```

- `spp`: path tracer samples a pixel. `--spp N` on `look` and `render` overrides it.
- `render --samples N` is a different thing: shutter samples a frame, for motion blur (1 to 16, or `auto`).
  `--draft` uses one.
- `denoise_passes`: an edge-aware filter; 3 is a good start. No learned denoiser is available on Linux.
- `sample_key`: fixes the noise pattern, so a render repeats.
- `environment`: light from everywhere. Lower it for darker folds and more contrast.

## Materials

Colors in `Material3D` are **linear**, not sRGB: a mid gray is about 0.2, and a saturated red is near
`(0.46, 0.02, 0.026)`.

```blood
stage.scene3d.instance(r.drape[frame], bloodshot.Transform3D {}, bloodshot.Material3D {
    albedo: v3(0.46, 0.022, 0.026), roughness: 0.44, metallic: 0.3
    fuzz_color: v3(1.0, 0.36, 0.3), fuzz_weight: 0.3, fuzz_roughness: 0.35
})
stage.scene3d.instance(r.ball, bloodshot.Transform3D.at(v3(0.7, 0.16, 0.3)), bloodshot.Material3D {
    albedo: v3(0.8, 0.55, 0.22), metallic: 1.0, roughness: 0.25
})
```

| Look | Fields |
| --- | --- |
| Matte paper, backdrop | `roughness: 0.75` to `0.9` |
| Glazed ceramic, lacquer | `roughness: 0.3`, `clearcoat`, `coat_roughness` |
| Brushed or polished metal | `metallic: 1.0`, `roughness: 0.25` |
| Satin | `roughness: 0.44`, `metallic: 0.3`, and a tinted `fuzz_*` sheen |
| A glowing lamp | `emission: v3(9.0, 3.6, 0.9)` |

## Lights

```blood
// area_light takes total flux: the same flux on a bigger card is the same brightness, softer.
stage.scene3d.area_light(r.card, v3(-2.2, 2.3, 0.9), aim, v3(0.0, 1.0, 0.0), 1.1, 1.1, v3(68.0, 58.0, 50.0))
stage.scene3d.area_light(r.card, v3(1.7, 1.2, -1.5), aim, v3(0.0, 1.0, 0.0), 0.35, 1.8, v3(30.0, 36.0, 62.0))
stage.set_cinema_grade(bloodshot.gpu.CinemaGrade { log_contrast: 1.04, vignette: 0.2 })
```

The arguments are the panel mesh, the center, the point it faces, up, width, height, and flux. Start with a large warm
key to one side and above, a narrow cool strip behind for the rim, and a dim fill only if shadows go black. A strip
that travels across a glossy object is a cheap, good-looking move (`sim`). The card is invisible to the camera but
shows in reflections.

## Simulation

Simulate once in `build_scene` and keep one mesh a frame. The painter only picks a mesh by time, so frames can render
in any order and `look` at any time is exact. Never step a world inside `draw`.

```blood
let world = bloodshot.XpbdWorld.new(bloodshot.XpbdConfig { substeps: 16u32, solver_iters: 2u32, damping: 0.9 })
let _ = world.push_collider(bloodshot.XpbdCollider { shape: .Plane { normal: v3(0.0, 1.0, 0.0), offset: 0.0 } })
let _ = world.push_collider(bloodshot.XpbdCollider { shape: .Sphere { radius: 0.22 }, position: v3(0.0, 0.22, 0.0) })
let sheet = world.add_cloth_grid(bloodshot.ClothGridSpec {
    center: v3(0.0, 0.55, 0.0), width: 1.0, depth: 1.0, cols: 28u32, rows: 28u32
    rotation: bloodshot.RigidQuat.from_axis_angle(v3(0.0, 1.0, 0.0), 0.6)
}, bloodshot.ClothMaterial { thickness: 0.018, bend_compliance: 5200.0, ..bloodshot.ClothMaterial.velvet() })
let dt = 1.0 / FPS.to_f32()
let meshes: Vec<bloodshot.MeshId> = []
for _ in 0..45 {
    // Shutter-close positions, half a frame on, give the folds motion blur.
    let open = world.to_mesh(sheet)
    let close = world.to_mesh(sheet)
    close.positions = world.to_shutter_positions(sheet, dt * 0.5)
    let closed = surface(mut close)
    meshes.push(g.shutter_mesh(surface(mut open), closed.positions, [])?)
    let _ = world.step(dt)
}
```

Never render the raw grid. Smooth it a little, subdivide, and let subdivision recompute the normals:

```blood
/// The rendered surface of a simulated grid: smoothed, then subdivided with normals recomputed.
priv fn surface(mut coarse: bloodshot.Mesh3D) -> bloodshot.Mesh3D {
    bloodshot.taubin_smooth(mut coarse, 12u32, 0.6, -0.62)
    bloodshot.mesh_subdiv_loop(coarse, 1u32)
}
```

For cloth that looks like cloth:

- **Folds wider than the grid.** `bend_compliance` is inverse stiffness: velvet's preset is 28500 and silk's 250000,
  which crease into single cells and look jagged. About 5000 gives round folds.
- **A collision margin.** `thickness` near half a cell (cell = width / cols) keeps layers from passing through.
- **Fewer cells, then subdivide.** A 40-cell sheet subdivided once beats a 64-cell raw one, and builds faster.
- Capsules and spheres make soft hidden shapes; a box leaves corners. `push_collider` takes a `rotation`.
- `sim` also rolls a hem round the boundary, which gives the edge some thickness.
- Run the world a little before frame 0 so the film does not open on a flat square.

The engine also has `AvbdWorld`, `SolidWorld`, `HairWorld`, and others (`simulation.md` in upstream's references);
the templates and this guide cover only XPBD cloth.

## What it costs

Measured on 4 CPU cores with no GPU, sometimes beside other builds, so treat them as rough. A film with a simulation
also re-runs it each time it starts.

| Film and size | Samples (`--spp`) | A frame |
| --- | --- | --- |
| `product`, 480x270 (`--size 960x540 --draft`) | 8 | 2.6 s |
| `product`, 1920x1080 | 64 | about 3.5 min |
| `sim`, 480x270 (`--size 960x540 --draft`) | 12 | 1.6 to 2 s (210 frames: 10 min with build and check) |
| `sim`, 1920x1080 or 1080x1920 | 24 | about 45 s |

`check` of `sim`, its simulation included, takes about 45 s after an edit.

Work small: `look --draft --spp 8` to compose, one full-size `look` to judge material and noise, then
`render --draft`. A full 1920x1080 render of a 6 s path-traced film at 30 fps takes hours: run it in the background.
`render --from` and `--to` render part of a film.

## Pitfalls

- **A checker on cloth.** `anisotropy` on a simulated or subdivided grid follows each triangle's tangent. Leave it 0.
- **Washed or neon colors.** `Material3D` colors are linear.
- **Fields that do nothing here.** `Material3D.weather`, `weave`, `specular_aa`, and matte groups, and the lens
  shift in `Trace3D`, are not carried by every Linux backend; `check` warns when one is skipped.
- **Text that steps as it moves.** Call `stage.glide_last(v)` after `draw_text`, or `check` reports `text_pixel_snap`.
- **Soft edges in a still.** That is depth of field or motion blur, not noise. Raise the f-number to sharpen.
- **Odd sizes.** Judge final edges at 1920x1080; a small draft can show a band at the bottom edge.
- **Blood.** A closure that captures cannot be stored in `let`: write a `priv fn`. An argument to a `mut` parameter
  is written `mut x` at the call. `V3` has `add`, `sub`, `mul`, and `cross`, but no `normalize`.
