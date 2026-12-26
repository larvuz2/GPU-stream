<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A picture judged by numbers

How to tell, before the person sees it, that a picture is too dark, burnt, flat, cut off, tilted, all
one color, or noisy; how to compare lights of different kinds; the settings that matter for each kind
of shot; materials that read as real; what a render costs and which savings keep the look; and colors
that have to stay true. Every line was run on Blender 5.2.4 with no window, on a 4-core machine with no
GPU; times are ratios measured back to back in one process. Nothing was run in the Blender on the
Screen or on a GPU. Finishing (glare, grain, a vignette, depth of field, fog, toon shading, outlines)
is in finishing.md; camera moves and loops are in animation.md.

## Check a glimpse before you show it

`selkies-modal-blender-tool render FILE` makes the glimpse (`renders/<file>-glimpse.png`, or
`<file>-<camera>-glimpse.png` with `--camera`). Before `preview`, run this on the saved file and
that picture. It prints one line per check and one line of JSON:

```python
# scripts/check.py: judge a glimpse by numbers before it is shown. Reads the saved file and the picture rendered
# from it, prints one line per check (ok or FIX, the number, the fix) and one line of JSON last. Writes nothing.
import argparse, json, math, os, sys, tempfile
import bpy
import numpy as np
from mathutils import Vector

ap = argparse.ArgumentParser()
ap.add_argument("picture")
ap.add_argument("--kind", default="product", choices=["product", "closeup", "exterior", "interior", "stylized"])
ap.add_argument("--subject", nargs="*", default=[], help="name prefixes of what the picture is about")
ap.add_argument("--camera")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
scene, kind = bpy.context.scene, args.kind
cam = scene.camera = scene.objects[args.camera] if args.camera else scene.camera
found, fixes = {}, []


def verdict(name, bad, value, fix):
    found[name] = value
    fixes.extend([name] if bad else [])
    print(f"{'FIX' if bad else 'ok '} {name:<10} {value}" + (f"  -> {fix}" if bad else ""))


def pixels(path):
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"                    # the 0 to 1 values as stored
    flat = np.empty(len(image.pixels), np.float32)
    image.pixels.foreach_get(flat)
    shaped = flat.reshape(image.size[1], image.size[0], image.channels)[::-1]   # row 0 at the top
    bpy.data.images.remove(image)
    return shaped


rgb = pixels(os.path.abspath(args.picture))[..., :3]
Y = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
dark = 0.35 if kind in ("product", "closeup") else 0.2               # a studio picture sits near 0.6 to 0.75
verdict("exposure", Y.mean() < dark, round(float(Y.mean()), 3),
        f"raise view_settings.exposure about {2.5 * math.log2(1.7 * dark / max(float(Y.mean()), 0.01)):.1f} stops")
verdict("highlights", (rgb.max(-1) > 0.98).mean() > 0.02, round(float((rgb.max(-1) > 0.98).mean()), 3),
        "lower the exposure a stop, or the light that burns")
middle = (Y > 0.1) & (Y < 0.9)
tint = rgb[middle].mean(0) if middle.any() else np.ones(3)
cast = float((tint.max() - tint.min()) / max(tint.max(), 1e-6))
verdict("color", cast > 0.25 and kind != "stylized", round(cast, 3), "one hue everywhere: neutral ground and world, white lights")
grain = float(np.median(np.abs(Y[1:-1, 1:-1] - (Y[:-2, 1:-1] + Y[2:, 1:-1] + Y[1:-1, :-2] + Y[1:-1, 2:]) / 4)))
verdict("noise", grain > 0.01, round(grain, 4), "more samples, or the denoiser on")

subject = [o for o in scene.objects if o.type in {"MESH", "CURVE", "FONT", "META", "SURFACE"} and not o.hide_render
           and any(o.name.startswith(p) for p in args.subject)]
if subject:                                     # a silhouette from Workbench: the subject white on transparent
    r, shading, view = scene.render, scene.display.shading, scene.view_settings
    r.engine, shading.light, shading.color_type = "BLENDER_WORKBENCH", "FLAT", "OBJECT"
    shading.show_shadows = shading.show_cavity = shading.show_object_outline = shading.use_dof = False
    scene.display.render_aa, r.film_transparent = "OFF", True
    view.view_transform, view.look, view.exposure, view.gamma = "Standard", "None", 0.0, 1.0
    for o in scene.objects:
        o.color = (1, 1, 1, 1) if o in subject else (0, 0, 0, 1)
    r.resolution_percentage = max(1, round(100 * 160 / r.resolution_x))
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.filepath = os.path.join(tempfile.gettempdir(), f"check-mask-{os.getpid()}.png")
    bpy.ops.render.render(write_still=True)
    m = pixels(r.filepath)
    os.remove(r.filepath)
    mask = (m[..., 3] > 0.5) & (m[..., 0] > 0.5)
    h, w = mask.shape
    small = Y[np.arange(h) * Y.shape[0] // h][:, np.arange(w) * Y.shape[1] // w]
    rows, cols = np.where(mask)
    extent = max((rows.max() - rows.min() + 1) / h, (cols.max() - cols.min() + 1) / w) if mask.any() else 0.0
    low, high = {"product": (0.45, 0.85), "closeup": (0.5, 1.01), "exterior": (0.3, 0.9)}.get(kind, (0.01, 1.01))
    verdict("size", not low <= extent <= high, round(float(extent), 2), f"the subject should span {low:.0%} to {high:.0%}: move the camera")
    edges = [s for s, t in (("left", mask[:, 0]), ("right", mask[:, -1]), ("top", mask[0]), ("bottom", mask[-1])) if t.any()]
    verdict("edges", bool(edges) and kind in ("product", "exterior"), edges, "the frame cuts the subject: step back or shift")
    if mask.any():
        inside, outside = small[mask], small[~mask] if (~mask).any() else np.zeros(1)
        gap = abs(float(inside.mean() - outside.mean()))
        verdict("separation", gap < 0.08, round(gap, 3), "subject and ground read alike: darken the ground, or a rim light")
        spread = float(np.subtract(*np.percentile(inside, [95, 5])))
        verdict("contrast", spread < 0.2, round(spread, 3), "the subject is flat: a weaker fill, the key more to the side")

turn = cam.matrix_world.to_quaternion()
forward, up = turn @ Vector((0, 0, -1)), turn @ Vector((0, 1, 0))
pitch = math.degrees(math.asin(max(-1.0, min(1.0, forward.z))))
roll = math.degrees(math.asin(max(-1.0, min(1.0, up.dot(forward.cross(Vector((0, 0, 1))).normalized()))))) if abs(forward.z) < 0.99 else 0.0
tilted = abs(roll) > 1 or (kind in ("exterior", "interior") and abs(pitch) > 1.5)
verdict("level", tilted and kind != "stylized", [round(pitch, 1), round(roll, 1)], "roll 0 always; pitch 0 for buildings, framed with shift_y")

if subject:
    graph = bpy.context.evaluated_depsgraph_get()
    corners = [o.matrix_world @ Vector(c) for o in subject for c in o.evaluated_get(graph).bound_box]
    center = sum(corners, Vector()) / len(corners)
    to_camera = (cam.matrix_world.translation - center).normalized()
    lit = []                                                     # (irradiance at the subject in W/m2, direction to the light)
    for o in scene.objects:
        if o.type != "LIGHT" or o.hide_render:
            continue
        d, aim = o.data, o.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        v = o.matrix_world.translation - center
        dist = max(v.length, 1e-4)
        facing = max(0.0, aim.dot(-v / dist))
        if d.type == "SUN":
            lit.append((d.energy, -aim))
        elif d.type == "AREA":
            lit.append((d.energy * facing / (math.pi * dist ** 2), v / dist))
        elif d.type == "POINT" or math.acos(min(1.0, facing)) < d.spot_size / 2:
            lit.append((d.energy / (4 * math.pi * dist ** 2), v / dist))
    world = scene.world.node_tree if scene.world else None
    bg = next((n for n in world.nodes if n.bl_idname == "ShaderNodeBackground"), None) if world else None
    sky = bg is not None and bg.inputs["Color"].is_linked                # a sky or a panorama is not counted
    ambient = 0.0 if bg is None or sky else math.pi * bg.inputs["Strength"].default_value * float(
        np.dot(bg.inputs["Color"].default_value[:3], (0.2126, 0.7152, 0.0722)))
    front = sorted((ev for ev in lit if ev[1].dot(to_camera) > math.cos(math.radians(110))), key=lambda ev: ev[0])
    if front and not sky:
        key, rest = front[-1], front[:-1]
        stops = math.log2(key[0] / max(sum(e for e, _ in rest) + ambient, 1e-6))
        verdict("fill", not 0.8 <= stops <= 3.0, round(stops, 2) if stops < 20 else "none",
                "the key 1 to 2 stops over fill and world: a fill of a quarter to a half of the key")
        angle = round(math.degrees(math.acos(max(-1.0, min(1.0, key[1].dot(to_camera))))))
        verdict("key", angle < 25 and kind in ("product", "closeup"), angle, "the key 35 to 60 degrees off the lens")
    wrong = []
    for mat in {s.material for o in subject for s in o.material_slots if s.material and s.material.node_tree}:
        for i in (n.inputs for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"):
            metal, color = i["Metallic"].default_value, max(i["Base Color"].default_value[:3])
            if not i["Metallic"].is_linked and 0.05 < metal < 0.95:
                wrong.append(f"{mat.name}: metallic {metal:.2f}")
            if not i["Roughness"].is_linked:
                wrong.append(f"{mat.name}: one roughness")
            if metal < 0.5 and i["Transmission Weight"].default_value < 0.5 and not i["Base Color"].is_linked and not 0.02 <= color <= 0.9:
                wrong.append(f"{mat.name}: albedo {color:.2f}")
    verdict("materials", bool(wrong), wrong, "metallic 0 or 1, roughness from a texture, albedo 0.02 to 0.9")
print(json.dumps({"picture": args.picture, "kind": kind, "fix": fixes, "values": found}))
```

```bash
cd "$SELKIES_MODAL_WORKSPACE/${SELKIES_MODAL_PROJECT:-projects/default}" && blender -b product.blend --python scripts/check.py -- renders/product-glimpse.png --kind product --subject Bottle 2>&1 | grep -E "^(ok |FIX)|^\{"
```

On the test product it printed `ok  exposure 0.765`, `ok  size 0.77`, `ok  fill 1.99`, `ok  key 50`, and
so on down to `{"picture": …, "kind": "product", "fix": [], "values": {…}}`, in about 0.8 s with
Blender's start. `--kind` is `product`, `closeup`, `exterior`, `interior`, or `stylized`; `--subject`
takes the start of the subject's object names (without it, only the picture and the camera are
checked); give the same `--camera` the glimpse was made with.

Each check was tested on a planted fault, which it caught, and on a good picture, which it passed
(a bottle on a cove under three area lights, and a building under a sky, at 320 by 180, 8 samples,
denoised):

| Check | FIX when | Caught | Passed |
|---|---|---|---|
| `exposure` | mean luminance under 0.35 (product, close-up), 0.2 (others) | 3 stops under: 0.313 | 0.765 |
| `highlights` | over 2% of pixels with a channel above 0.98 | 2.5 stops over: 0.292 | 0 |
| `color` | the mid-tones' average saturation over 0.25 | orange light on orange: 0.424 | 0.048; sky 0.16 |
| `noise` | median difference of a pixel from its four neighbors over 0.01 | 2 samples, raw: 0.068 | 0.0012 |
| `size` | the subject's longer extent outside 45 to 85% (product) | 2.8 times farther: 0.28 | 0.77 |
| `edges` | the subject touches the frame (product, exterior) | 2.4 times nearer: top, bottom | none |
| `separation` | subject and rest differ under 0.08 in mean | bottle colored as the cove: 0.074 | 0.211 |
| `contrast` | the subject's 5th to 95th percentile under 0.2 | fill as strong as the key: 0.165 | 0.333 |
| `level` | roll over 1°, pitch over 1.5° (buildings) | roll 4°; building pitched 10° | product 8° down |
| `fill` | the key under 0.8 or over 3 stops above the rest | fill as strong as the key: -0.34 | 1.99 |
| `key` | the key within 25° of the lens (product, close-up) | key beside the camera: 9 | 50 |
| `materials` | metallic between 0 and 1, one roughness, albedo outside 0.02 to 0.9 | metallic 0.5 | none |

- **The exposure fix lands.** The 3-stops-under picture asked for 2.3 stops; rendered with them its
  mean came to 0.679.
- **A fine texture is not noise**: a backdrop with a 2 mm grain read 0.0018. A glimpse is denoised, so
  `noise` matters for a full render at few samples.
- **A saturated color at its limit counts as burnt**: the all-orange picture had a red channel at 1 on
  98.6% of its pixels.
- **`fill` and `key` skip a world that is a sky or a panorama**: its light is not computed. A building
  lit by a Sun light of 4 W/m² under a sky with its disc off came out flat (`contrast` 0.114,
  `separation` 0.041); under the sky's own sun disc (look.md) the same view read 0.44 and 0.242.
- `interior` was tried on `level` only, and `stylized` not at all.

**How it sits beside the toolbox.** A still's report carries `brightness` (the mean of each
pixel's brightest channel, the share at 250 of 255 or more, the share near black), and `health`
reads the file for what spoils any render: nothing lit, two suns, a Preetham or Hosek-Wilkie sky, the
gray world a new file starts with, glowing materials sampled as lights, volumes, missing pictures.
Run `health` once per file and the check on every glimpse: it adds what needs the picture and the
subject (framing, level, contrast, separation, a color cast, noise, the light ratio, the subject's
materials). Fix every FIX, or show the picture and say which one you left and why.

## Light by numbers

**Balance lights by the light that reaches the subject (irradiance, W/m²), never by watts.** The
same 100 W gives four times the light from an area light as from a point light at the same distance.
Each formula was checked on a white Lambert plane read in linear light:

| Light | Irradiance E at the subject | Formula | Rendered |
|---|---|---|---|
| point, 1000 W at 2 m | P / (4π d²) | 19.89 | 19.88 |
| spot, the same, inside its 60° cone | P / (4π d²) | 19.89 | 19.88 |
| area 0.1 m, 100 W at 2 m | P / (π d²) | 7.96 | 7.94 |
| the same area turned 45° away | P cos θ / (π d²) | 5.63 | 5.62 |
| area 1 m, 100 W at 1 m (as wide as its distance) | P / (π d²) | 31.8 | 23.9 |
| sun, strength 3, overhead | S | 3.0 | 3.0 |
| sun, strength 3, 30° up, on level ground | S sin(elevation) | 1.5 | 1.5 |
| world, color 0.2, strength 1, on an upward face | π s × luminance | 0.628 | 0.628 |

To give a light an irradiance: area `energy = E * math.pi * d**2`, point or spot
`energy = E * 4 * math.pi * d**2`, sun `energy = E`. A light as wide as its distance gives three
quarters of the formula.

**Fill in stops.** A 200 mm gray ball, an area key 0.5 m wide at 1 m (60° round, 30° up), a 1 m fill
on the other side at a fraction of the key's irradiance, a gray floor, AgX:

| Fill, of the key | Lit over shadow side | Display, lit / shadow | Reads as |
|---|---|---|---|
| none (floor bounce only) | 3.2 stops | 0.67 / 0.24 | the shadow side a hole |
| 1/8 | 2.3 stops | 0.67 / 0.34 | dramatic |
| 1/4 | 1.8 stops | 0.67 / 0.42 | a modeled product |
| 1/2 | 1.2 stops | 0.67 / 0.52 | gentle, a catalog |
| equal | 0.4 stops | 0.68 / 0.63 | flat |

Start a product at a quarter and go to a half for a softer picture. AgX squeezes the 3.2 stops into a
display ratio under 3 to 1, so a ratio that looks mild in numbers already reads as contrast.

**Softness is the light's size seen from the subject**, `2 * atan(size / (2 * distance))`, never
its power. An area light at 1 m beside a 200 mm ball, the shadow's edge (10 to 90%) on the floor:

| Light size | Angle | Shadow edge |
|---|---|---|
| 0.05 m | 3° | 10 mm: hard, a bare bulb |
| 0.25 m | 14° | 55 mm |
| 0.5 m | 28° | 85 mm: soft, a softbox |
| 1 m | 53° | 75 mm: the edge stops growing, the shadow fades instead |

A sun's `angle` (radians) does the same for sunlight: on the same ball at 40° up, 0.5° gave an edge
of 5 mm (one pixel here), 2° 10 mm, 5° 30 mm, 10° 50 mm. The sun itself is 0.545° wide
(`math.radians(0.545)`); a wider angle softens it as haze would.

## Settings by kind of shot

Set and read back on 5.2.4 (all held). The values are where to start; look.md has eye heights, lens
shift, sun and sky by place and hour, panoramas, portals, and room light.

```text
product    cam.data.lens 85; dof.use_dof True, dof.focus_object an empty at the middle, dof.aperture_fstop 8
           key an area light, shape "SQUARE", size about 0.7 x its distance (35 to 40°), 45° round, 35° up;
           fill 1/4 to 1/2 of it on the other side; rim behind; world strength 0.02 or less
           view_transform "AgX", look "AgX - Medium High Contrast"; check.py --kind product
exterior   lens 24 to 35; dof.use_dof False; rotation (90°, 0, heading), shift_y to frame;
           Sky Texture MULTIPLE_SCATTERING with sun_disc True and no Sun light; look "AgX - Base Contrast"
interior   lens 16 to 24; dof.use_dof False; shift_y; portals (light.data.cycles.is_portal True);
           sun angle math.radians(0.5); exposure up about 3 stops from the exterior's (look.md)
closeup    lens 100; dof.use_dof True, focus_object, aperture_fstop 2.8, aperture_blades 6 (finishing.md)
stylized   cam.data.type "ORTHO", ortho_scale; view_transform "Standard", look "None";
           render.film_transparent True for a cut-out
```

## Materials that read as real

- **Albedo 0.02 to 0.9** for anything that is not metal or glass: nothing is pure white or black.
- **Metallic is 0 or 1.** A half-metal is neither; mix two materials with a mask for worn paint.
- **Roughness is never one number on the subject**: a Noise texture (in object coordinates) through a
  Map Range of about ±0.06 around the material's value. look.md's table has the values.
- **Bevel every edge the camera sees**: a Bevel modifier (`width` about 2% of the part,
  `segments` 3, `limit_method = "ANGLE"`) and smooth shading. On a 100 mm box, a 2 mm bevel took the
  brightest pixel of its edge from 0.64 to 0.83: the edge catches a line of light.
- **Glass**: a window pane at roughness 0 with `visible_shadow = False` (look.md). For a bottle or a
  glass in a product shot use 0.03 to 0.1; at glimpse size the two read the same (brightest pixel
  0.891 against 0.894), so judge glass on a full render.

The Principled BSDF's inputs on 5.2.4: `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Thin
Wall` (on or off), `Normal`, `Weight`, `Diffuse Roughness`, `Subsurface Weight`, `Subsurface Radius`,
`Subsurface Scale`, `Subsurface IOR`, `Subsurface Anisotropy`, `Specular IOR Level`, `Specular Tint`,
`Anisotropic`, `Anisotropic Rotation`, `Tangent`, `Transmission Weight`, `Coat Weight`, `Coat
Roughness`, `Coat IOR`, `Coat Tint`, `Coat Normal`, `Sheen Weight`, `Sheen Roughness`, `Sheen Tint`,
`Emission Color`, `Emission Strength`, `Thin Film Thickness`, `Thin Film IOR`; no Dispersion. Names
older scripts use, and what they do here:

```text
inputs["Specular"]              KeyError: "Specular IOR Level" (default 0.5)
inputs["Transmission"]          KeyError: "Transmission Weight"
inputs["Subsurface"]            KeyError: "Subsurface Weight"; "Subsurface Color" raises KeyError too
inputs["Clearcoat"]             KeyError: "Coat Weight"; "Clearcoat Roughness" is "Coat Roughness" (default 0.03)
inputs["Sheen"]                 KeyError: "Sheen Weight"
inputs["Emission"]              KeyError: "Emission Color", with "Emission Strength"
inputs["Specular Tint"]         exists, but a color now (default white): a number raises TypeError
inputs["Sheen Tint"]            exists, a color
```

## What a render costs, and what keeps the look

**Time is a fixed part plus samples times pixels.** On the test product with adaptive sampling and
the denoiser off, the time per sample grew 4.07 times for 4 times the pixels, and the fixed part in
the process was 0.05 to 0.08 s; Blender's start comes once per process on top. The toolbox does not
scale a glimpse by this rule, since a picture of 640 pixels keeps neither a GPU nor many cores busy:
each glimpse ends with a frame at the full render's size cut short after a second, and
`final_render_minutes` comes from the samples that frame took. It already keeps persistent data and
denoises glimpses, so neither needs a recipe.

These keep the picture and cut the time, measured against the same scene (a closed room with a glass
ball, a subdivided ball, procedural materials with bump, twelve glowing beads; 320 by 180, 8 samples):

| Lever | Time | Mean light |
|---|---|---|
| expensive shading on camera rays only (below) | 0.31 times | -3% |
| `visible_shadow = False` on the glass ball | 0.80 times | +3%: its shadow is gone |
| a region again: `use_border` without crop | 0.076 times for 9% of the frame | identical inside, with the denoiser off |
| `material.cycles.emission_sampling = "NONE"` on glowing beads | 0.87 times (light scene) | the same |

- **Camera rays only.** In a material whose shading is heavy, put a Mix Shader in front of the
  output: `Light Path` `Is Camera Ray` into `Fac`, a Diffuse BSDF of the material's average color in
  the first slot, the full BSDF in the second. Bounces see the plain color.
- **A region again.** `render.use_border = True`, `use_crop_to_border = False`, `border_min_x` and
  the others from 0 to 1 (from the bottom left), the same `cycles.seed`: the picture keeps its size,
  is identical to the full render inside the box, and transparent outside, ready to lay over it. With the
  denoiser on it is close, not identical (a mean of 1 of 255, single pixels to 39): lay it with a soft edge.
  For a whole clip, rendering.md, "A still camera, and little that moves".
- **Glowing for looks.** `emission_sampling = "NONE"` on a material that glows but is not meant to
  light (beads, a sign, a screen): with 15,360 glowing triangles on the light product scene it saved
  13% for the same mean; in the heavy room it saved nothing. `health` names such materials.
- **Light and shadow linking** change what one light does without touching the rest:
  `light.light_linking.receiver_collection = coll` lights only the objects in `coll` (a collection
  not linked to the scene; the floor and the other cube went to 0); `blocker_collection = coll` with
  each `coll.collection_objects[i].light_linking.link_state = "EXCLUDE"` removes those objects'
  shadows from that light (an awning's shadow on the hero went, 0.185 to 0.538).

**Never change these to make a render faster: each changes the picture, not its noise.**

| Setting | Time | Mean light |
|---|---|---|
| `diffuse_bounces` and `glossy_bounces` 1 (default 4) | 0.68 times | -15% |
| `use_fast_gi` True | 0.34 times | -35% |
| `sample_clamp_indirect` 1 (default 10) | 0.90 times | -5% |
| `caustics_reflective` and `caustics_refractive` off | 0.86 times | -4% |
| `render.use_simplify` with `simplify_subdivision_render` 0 | 0.85 times | the same light, a coarser shape |

`max_bounces` 4 (default 12, the per-kind bounces staying at 4) saved nothing here.

## Color that holds

**What each view does**, measured the way `looks` works: one OpenEXR of flat glowing patches, saved
again under each view (`image.save_render(path, scene=scene)`). An orange `#FF6A13` at strength 1,
4, and 16, as written to the PNG:

| View | 1 | 4 | 16 |
|---|---|---|---|
| Standard | `#FF6A13` | `#FFC82D` | `#FFFF5B`: turns yellow |
| Filmic | `#CE7513` | `#F2B830` | `#FFE768`: yellow |
| AgX | `#D56F35` | `#F9B396` | `#FFDFCF`: keeps its hue, goes pale |
| AgX, Medium High Contrast | `#E36C27` | `#FFBCA1` | `#FFEADD` |
| Khronos PBR Neutral | `#F06723` | `#FDAA96` | `#FFDED8` |
| ACES 2.0 | `#C65619` | `#FFA172` | `#FFDECD`: of the four, the most color at 4 |

Bright saturated light keeps its hue under the AgX views, PBR Neutral, and ACES 2.0, and turns pale as
it brightens; Standard and Filmic shift it toward yellow.

**An exact color (a logo, a brand, a paint the person chose) needs the Standard view.** Set
`view_transform = "Standard"`, `look = "None"`, `exposure = 0`, `gamma = 1`, and keep the surface
under 1: a glowing card at strength 1 whose color is the hex converted to linear came out exactly the
hex. Every other view moves it (glowing cards at strength 1):

| Hex | AgX | AgX, Medium High Contrast | PBR Neutral | ACES 2.0 |
|---|---|---|---|---|
| `#E63B2E` | `#CD4934` | `#DA3A1E` | `#E22A13` | `#B7271D` |
| `#1F6FD1` | `#2979BA` | `#1778C4` | `#046BD0` | `#19549F` |
| `#F2C14E` | `#C5A66B` | `#D2AE69` | `#EAB938` | `#B5954B` |
| `#808080` | `#808080` | `#828282` | `#747474` | `#626262` |

**Which skies light with a sun.** A 1 m cube on a floor, world only, sun at 35°, the floor's sunlit
level in linear light and how much brighter it is than the cube's shadow:

| `sky_type` | sun_disc on | sun_disc off |
|---|---|---|
| `MULTIPLE_SCATTERING` | 21.8, shadow 7.9 times darker | 3.0, 1.2 times |
| `SINGLE_SCATTERING` | 19.3, 10.8 times | 2.1, 1.3 times |
| `PREETHAM` | 0.45, 1.06 times | the same: no sun |
| `HOSEK_WILKIE` | 0.066, 1.03 times | the same: no sun |

Only the two scattering skies with their disc on cast a sun shadow; Preetham and Hosek-Wilkie color
the scene and need a Sun light. **Two suns**: the disc plus a Sun light of the disc's strength on its
bearing (look.md's EEVEE script) lit the floor at 39.7 against 21.8 for the disc and 20.9 for the
light: nearly a stop over. Use one: the disc in Cycles, the light with `sun_disc = False` for EEVEE.
`health` flags both cases.

## EEVEE here

EEVEE renders with no window on this machine, drawn in software (the log shows `EGL_BAD_MATCH`
lines, which are harmless). On a scene of a steel ball, a glass ball, and a sky with its disc
(160 by 90, 16 samples): Cycles 0.3 s, EEVEE 2.0 to 7.7 s. With its defaults the steel's lower half
was black, the glass dark (0.42 against Cycles' 7.7), and the sun cast no shadow (the floor 1.24
times brighter than the shadow, against 3.84). Keep Cycles for what the person judges; to bring EEVEE
near it:

```text
scene.eevee.use_raytracing = True          off by default: no reflections or refraction of the scene
glass_material.use_raytrace_refraction = True    on the glass alone; glass went 0.42 to 1.89
sky.sun_disc = False and a Sun light       look.md's script; the shadow came back (6.24) and the glass to 5.76
```

## Working with a person: what the numbers add to SKILL.md's loop

- **Numbers first, then a picture.** Run the check, fix what it flags, then show. Say the numbers
  that moved ("exposure up 2.3 stops: the mean from 0.31 to 0.68").
- **One change between two pictures**, named in the craft's words, so the person can tell what did
  what; a side-by-side (`preview(..., compare=true)`) of before and after.
- **A FIX you keep is a decision**: say which and why ("the backdrop is burnt on purpose: a white
  catalog page").
- **When the person cannot say what is wrong**, offer the likely causes this file measures as
  options (too dark, too flat, the color off, too small in the frame), one question at a time.
