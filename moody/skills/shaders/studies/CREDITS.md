<!-- Trimmed from https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/credit.md to the studies kept in this folder by adapt.py. Links to a study kept here
     point at its adapted file; other relative links point at upstream at that commit. -->

# Credits

The animated editions in `sculpt/animated`, `materials/animated`, `volumes/animated` and `interfaces/animated` share the study IDs and attribution records of the corresponding `lib` files. The WebP previews are renders of the procedural shaders. Earlier reference images and benchmark results describe the revisions in which they were recorded.

The entries identify what each external contributor supplied: shader code, a published method, computed data, a photograph, a specimen or a drawing. A named natural subject identifies what was depicted. The linked commit records the repository contribution. [Project history](https://github.com/gokayfem/glsl-studies/commits/main/) · [Third-party notices](THIRD_PARTY_NOTICES.md)

The [MIT License](LICENSE) covers the project’s shader source, documentation, and project-rendered images, including gallery previews and review sheets. When redistributing a shader, include the project license and any [third-party notices](THIRD_PARTY_NOTICES.md) that apply to its code. Linked photographs, papers, and other external works retain their own terms.

[Sculpt](#sculpt-studies) · [Materials](#material-studies) · [Fur](#fur-studies) · [Fibres](#fibre-studies) · [Leaves](#leaf-studies) · [Terrain](#terrain-studies) · [Volumes](#volume-studies) · [Interfaces](#interface-studies) · [Mechanical parts](#mechanical-parts) · [Construction](#construction-joinery-and-masonry) · [Textiles](#textiles) · [Wear](#wear-deposits-and-ageing) · [Liquids](#liquid-behavior-and-water-surfaces) · [Snow and ice](#snow-and-ice-formations) · [Plants](#plant-structures) · [Animal surfaces](#animal-surface-structures) · [Minerals and crystals](#minerals-and-crystals) · [Paper, pigment, and print](#paper-pigment-and-print) · [Optical components](#optical-components) · [Local deformation](#local-deformation) · [Skin](#biological-skin-and-soft-tissue) · [Ceramics](#fired-ceramics-glazes-and-glass) · [Food](#food-and-culinary-microstructures) · [Granular](#granular-media-powders-and-soils) · [Thermal](#combustion-plasma-and-thermal-phenomena) · [Metals](#metallurgy-and-industrial-finishes) · [Foams](#foams-emulsions-and-porous-solids) · [Electronics](#electronics-microfabrication-and-displays) · [Fungi and marine](#fungi-mosses-marine-life-and-biofilms) · [Urban](#urban-paving-and-architectural-finishes) · [Consistent-palette VFX](#consistent-palette-game-vfx) · [Stylized VFX](#stylized-multi-color-game-vfx) · [Realistic VFX](#realistic-physically-based-vfx) · [Animated VFX](#choreographed-animated-game-vfx) · [Supporting GLSL files](#supporting-glsl-files)

## Code adapted from published snippets

| Function | File | Source |
|---|---|---|
| `hash11`, `hash12`, `hash13`, `hash22`, `hash32`, `hash33` | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) | David Hoskins, "Hash without Sine", [Shadertoy 4djSRW](https://www.shadertoy.com/view/4djSRW): same constants and structure |
| `voronoi2`, `voronoi3` (exact border distance) | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) | Inigo Quilez, ["Voronoi edges"](https://iquilezles.org/articles/voronoilines/) |
| `citrusVoronoi` | [`materials/lib/05_citrus.glsl`](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/05_citrus.glsl) | Inigo Quilez, [Voronoi edges](https://iquilezles.org/articles/voronoilines/) |
| `smin`, `smax` | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) | Inigo Quilez, ["Smooth minimum"](https://iquilezles.org/articles/smin/), quadratic form |
| `ropeCoil_smin`, `polish_smin`, `mudCrack_smin`, `mudCrack_smax`, `trimFacet_smax` | [`materials/lib/17_coiling.glsl`](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/17_coiling.glsl), [`sculpt/lib/02_polish.glsl`](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/02_polish.glsl), [`04_mudcrack.glsl`](sculpt/04_mudcrack.glsl), [`14_trimfacet.glsl`](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/14_trimfacet.glsl) | Inigo Quilez, [Smooth minimum](https://iquilezles.org/articles/smin/) |
| `sdBox`, `sdCylinder` | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) | Inigo Quilez, ["Distance functions"](https://iquilezles.org/articles/distfunctions/) |
| `waxRunoffRoundCone` (exact round cone) | [`materials/lib/14_wax.glsl`](materials/14_wax.glsl) | Inigo Quilez, [round cone](https://iquilezles.org/articles/distfunctions/) |
| Ellipsoid distance bound | [kelp](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/12_kelp.glsl) and [fur studies](#fur-studies) 01–03 and 05–10 | Inigo Quilez, [ellipsoid bound](https://iquilezles.org/articles/ellipsoids/) and [MIT notice](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid) |

Per-file entries identify additional uses of Quilez’s quadratic blends, Hoskins’s hash family, Krzysztof Narkowicz’s five-coefficient filmic curve and Stephen Hill’s matrix-based display transform. [Sources and notices](THIRD_PARTY_NOTICES.md)

[The material and sculpt refresh](https://github.com/gokayfem/glsl-studies/commit/df8a1c6a63e86f4f7a6b215e9f787c6503d19104) and [the optimisation pass](https://github.com/gokayfem/glsl-studies/commit/b0dd0b474acf0d2da860b21696abb55196cf2259) followed the first publication. The optimisation pass changed how `voronoi2` and `voronoi3` search their cells (inner shell first, pruned outer shell). The construction they compute is still the one credited above. The [notices](THIRD_PARTY_NOTICES.md) document the upstream license for each family of adapted helpers.

### Distance formulas

Inigo Quilez documents the signed distance to a box and its use in rounded boxes, capped solids and extrusion. Entries below credit the matching inside/outside distance construction as a mathematical method. The corresponding code notices apply to the implementations identified in the notices file. [2D primitives](https://iquilezles.org/articles/distfunctions2d/) · [3D primitives and extrusion](https://iquilezles.org/articles/distfunctions/) · [Code notices](THIRD_PARTY_NOTICES.md)

## Methods shared by several studies

| Method | Credit | File |
|---|---|---|
| Value noise with analytic gradients (`noised`) | The project interpolates lattice rows and differentiates each axis. Earlier versions followed Inigo Quilez’s [value noise derivatives](https://iquilezles.org/articles/morenoise/). | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl), [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl), and [`terrain/lib/34_snow_ridge_patch_boundary.glsl`](terrain/34_snow_ridge_patch_boundary.glsl) |
| Tapered disc sweep (`taperedDiscDistance`) | The project minimizes distance to a moving disc with linearly varying radius. Earlier versions used Inigo Quilez’s [uneven capsule](https://iquilezles.org/articles/distfunctions2d/). | [shared helper](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl), [citrus](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/05_citrus.glsl), [kelp](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/12_kelp.glsl), [rosette](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/16_rosette.glsl) |
| CIE 1931 colour matching | Chris Wyman, Peter-Pike Sloan, and Peter Shirley published the [Gaussian fit in Equation 4 and Table 1](https://jcgt.org/published/0002/02/01/paper.pdf#page=4). Thin film integrates the fit across 16 wavelength bands to compute its own linear RGB weights. Opal evaluates the lobes directly with widths rounded to 0.1 nm. | [thin film](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/06_thinfilm.glsl), [opal](materials/10_opal.glsl) |
| `bias`, `gain` | Christophe Schlick, "Fast Alternatives to Perlin's Bias and Gain Functions", Graphics Gems IV, 1994 | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) |
| Value noise and fractal sum (`vnoise`, `fbm`) | Interpolated lattice values and octave summation. Ken Perlin’s gradient noise is historical background | [material common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl) and [sculpt common layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl) |
| Cellular patterns | Georgy Voronoi, 1908; Steven Worley, "A Cellular Texture Basis Function", 1996 | several |
| Fibres as camera-facing ribbons over a supporting surface, never thinner than a pixel, lit at the curve's own points | Yuri Artiukh (akella), [Cocoon](https://akella.github.io/codevember-2026/20/), codevember 2026 day 20 ([notes](https://akella.github.io/codevember-2026/20/notes.html), [source](https://github.com/akella/codevember-2026/tree/main/20-cocoon)). Technique and look reference; cited in the files; no code, data or trained weights taken | [material fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_fibre.glsl) and [sculpt fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_fibre.glsl), and the fibre parts of 01 feather, 02 brocade, 10 weave, 20 wrinkle |
| Single-fibre scattering lobes R, TT, TRT | Marschner, Jensen, Cammarano, Worley, Hanrahan, "Light Scattering from Human Hair Fibers", 2003 | [material fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_fibre.glsl) and [sculpt fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_fibre.glsl) |
| Pigment absorption from a target colour | Chiang, Bitterli, Tappan, Burley, "A Practical and Controllable Hair and Fur Model for Production Path Tracing", 2016 | [material fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_fibre.glsl) and [sculpt fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_fibre.glsl) |
| Curve interpolation | Edwin Catmull and Raphael Rom, 1974 | [material fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_fibre.glsl) and [sculpt fibre layer](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_fibre.glsl), `materials/lib/08_ferrofluid.glsl` |
| Tetrahedral SDF gradient (`calcNormal`) | Inigo Quilez, ["Normals for an SDF"](https://iquilezles.org/articles/normalsSDF/) | Standalone studies listed per file below |
| Interleaved Gradient Noise (IGN) | Jorge Jimenez, ["Next Generation Post Processing in Call of Duty: Advanced Warfare"](http://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare), SIGGRAPH 2014 | 11 standalone studies across the expansion collections ([notices](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)) |
| GGX microfacet specular (Trowbridge–Reitz / Smith) | T. S. Trowbridge and K. P. Reitz, 1975; Bruce Walter, Stephen R. Marschner, Hongsong Li and Kenneth E. Torrance, "Microfacet Models for Refraction through Rough Surfaces", EGSR 2007 | Standalone PBR studies across `deformation/`, `skin/`, `ceramics/`, `food/`, `granular/`, `thermal/`, `metals/`, `foams/`, `electronics/`, `fungi_marine/`, `urban/`, and `vfx_*` |
| Oren–Nayar rough diffuse reflectance | Michael Oren and Shree K. Nayar, "Generalization of Lambert's Reflectance Model", SIGGRAPH 1994 | Matte mineral, soil, concrete, ceramic, and ballistic-debris studies (listed per file below) |
| Schlick Fresnel approximation | Christophe Schlick, "An Inexpensive BRDF Model for Physically-based Rendering", Computer Graphics Forum, 1994 | Used across dielectric, metallic, liquid, and VFX studies |
| Planck blackbody radiation chromaticity | Max Planck, 1901 (piecewise/analytic blackbody temperature ramp) | `thermal/` and `vfx_*` combustion, plasma, and incandescent studies |
| Volumetric single-scattering and Beer–Lambert transmittance | Matt Pharr, Wenzel Jakob and Greg Humphreys, *Physically Based Rendering*; L. G. Henyey and J. L. Greenstein, 1941 | `volumes/`, `thermal/`, and `vfx_*` volumetric smoke, flame, plasma, and water-spray studies |
| VFX visual look-development moodboards (non-bundled) | ByteDance Seedream v4.5 (`fal-ai/bytedance/seedream/v4.5/text-to-image` via `fal.ai`), used strictly as external visual moodboards during authoring; no generated images, textures, or weights are distributed in this repository | `vfx_palette/`, `vfx_stylized/`, `vfx_realistic/`, `vfx_animated/` |

## Material studies

The shared layers supply the hash, distance functions and fibre routines. Each entry identifies the helpers used in that shader. [Common-layer credits](#code-adapted-from-published-snippets) · [Fibre methods](#methods-shared-by-several-studies)

#### Shader `materials-lib-08-ferrofluid`

- **Study** [08 ferrofluid](materials/08_ferrofluid.glsl)
- **Method or model it implements** The normal-field instability of Cowley and Rosensweig, 1967, as a pattern law, not a simulation; Catmull–Rom tables
- **Look reference** A ferrofluid dish
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `materials-lib-10-opal`

- **Study** [10 opal](materials/10_opal.glsl)
- **Method or model it implements** Bragg's law, first order; Snell and Fresnel; Wyman et al. colour fit; Voronoi domains
- **Look reference** Precious opal
- **Local helper or formula** [Wyman, Sloan and Shirley, CIE fit](https://jcgt.org/published/0002/02/01/)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `materials-lib-14-wax`

- **Study** [14 wax](materials/14_wax.glsl)
- **Method or model it implements** [Function credits](#code-adapted-from-published-snippets)
- **Look reference** A dipped candle
- **Local helper or formula** [Inigo Quilez, round cone](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `materials-lib-18-dew`

- **Study** [18 dew](materials/18_dew.glsl)
- **Method or model it implements** Young's contact angle; Young–Laplace drop profile, approximated; Fresnel
- **Look reference** Droplets on a lotus leaf
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

## Sculpt studies

The tool names identify the surface treatment or operation being studied. Shared shader routines are credited in the [common-layer table](#code-adapted-from-published-snippets).

#### Shader `sculpt-lib-04-mudcrack`

- **Study** [04 mudcrack](sculpt/04_mudcrack.glsl)
- **Method or model it implements** Voronoi generations; [Function credits](#code-adapted-from-published-snippets)
- **Look reference** Drying mud
- **Local helper or formula** [Inigo Quilez, smooth minimum](https://iquilezles.org/articles/smin/)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `sculpt-lib-05-hammered`

- **Study** [05 hammered](sculpt/05_hammered.glsl)
- **Method or model it implements** Overlapping impressions of individual tool faces
- **Look reference** Planished sheet metal
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `sculpt-lib-09-strata`

- **Study** [09 strata](sculpt/09_strata.glsl)
- **Method or model it implements** Variable bedding, laminae, cross-sets and joints
- **Look reference** Sedimentary bedding
- **Local helper or formula** [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `sculpt-lib-18-peellayer`

- **Study** [18 peellayer](sculpt/18_peellayer.glsl)
- **Method or model it implements** Two coats of paint lifting over a corroded substrate
- **Look reference** Paint failing over rust
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

## Fur studies

All 10 standalone files under `fur/lib/` use David Hoskins' "Hash without Sine" ([Shadertoy 4djSRW](https://www.shadertoy.com/view/4djSRW)) for procedural hashing, Kajiya–Kay (1989) cylindrical diffuse/volumetric density concepts, Marschner et al. (2003) single-fibre R/TT/TRT lobes, and Chiang et al. (2016) pigment absorption mapping. Full citations and DOI links are in [fur/FUR_REPORT.md](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/fur/FUR_REPORT.md).

#### Shader `fur-lib-01-zebra-flank`

- **Study** [01 zebra flank](fur/01_zebra_flank.glsl)
- **Method or model it implements** Continuous ray-stepped volumetric shell; follicle-root back-tracing; Marschner/Chiang lobes
- **Look reference** Plains zebra (*Equus quagga*) mid-flank (Cobb & Cobb 2019; Caro 2016)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, ellipsoid bound](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid)
- **First commit** [175290f](https://github.com/gokayfem/glsl-studies/commit/175290f810a56b92f70728904d7ef10d8d805cbc)

#### Shader `fur-lib-03-merino-sheep-fleece`

- **Study** [03 merino sheep fleece](fur/03_merino_sheep_fleece.glsl)
- **Method or model it implements** 3D Voronoi polygonal staple columns; helical crimp micro-relief
- **Look reference** Merino sheep (*Ovis aries*) mid-side fleece (Goldsworthy & Lang 1954; Chapman & Jackson 1972)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, ellipsoid bound](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid)
- **First commit** [175290f](https://github.com/gokayfem/glsl-studies/commit/175290f810a56b92f70728904d7ef10d8d805cbc)

#### Shader `fur-lib-09-polar-bear-coat`

- **Study** [09 polar bear coat](fur/09_polar_bear_coat.glsl)
- **Method or model it implements** Layered volumetric coat + Yan et al. (2015) medullated scattering approximation
- **Look reference** Polar bear (*Ursus maritimus*) coat (Koon 1998; Cui et al. 2018)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, ellipsoid bound](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid)
- **First commit** [175290f](https://github.com/gokayfem/glsl-studies/commit/175290f810a56b92f70728904d7ef10d8d805cbc)

## Fibre studies

All 11 standalone files under `fibres/lib/` use David Hoskins' "Hash without Sine" ([Shadertoy 4djSRW](https://www.shadertoy.com/view/4djSRW)) for hashing. They implement Marschner et al. (2003) R/TT/TRT single-fibre lobes (with Chiang et al. 2016 roughness conventions) or Kajiya–Kay (1989) anisotropic highlights, plus ACES filmic tone mapping (Narkowicz fit). Two techniques come from Yuri Artiukh's [Cocoon](https://akella.github.io/codevember-2026/20/) ([notes](https://akella.github.io/codevember-2026/20/notes.html)): fibres never drawn thinner than a pixel, with opacity scaled instead, and outside and inside light kept separate until composited. Cocoon is a technique and look reference only; no code, data or trained weights were taken. Approximations, QA and limitations are in [fibres/README.md](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/fibres/README.md).

#### Shader `fibres-lib-01-milkweed-seed`

- **Study** [01 milkweed seed](fibres/01_milkweed_seed.glsl)
- **Method or model it implements** Tapered Bézier filaments in phyllotaxis; R/TT/TRT with boosted TT for the hollow lumen
- **Look or physical reference** Milkweed (*Asclepias syriaca*) coma; Yan et al. 2015 (medullated fibre scattering); Cummins et al. 2018 (pappus flight)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [e421a96](https://github.com/gokayfem/glsl-studies/commit/e421a96597169f3ac1ab040c243eb2f1ae48dbec)

#### Shader `fibres-lib-02-spider-web-dew`

- **Study** [02 spider web dew](fibres/02_spider_web_dew.glsl)
- **Method or model it implements** Catenary capture spiral; ray–ellipsoid droplets with Snell/Fresnel and an analytic caustic lobe
- **Look or physical reference** Orb-weaver web; Zheng et al. 2010; Vollrath & Porter 2006; Hecht, *Optics*
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve)
- **First commit** [e421a96](https://github.com/gokayfem/glsl-studies/commit/e421a96597169f3ac1ab040c243eb2f1ae48dbec)

#### Shader `fibres-lib-09-hemp-rope-end`

- **Study** [09 hemp rope end](fibres/09_hemp_rope_end.glsl)
- **Method or model it implements** 3-level strand/yarn/fibre helices with C2 twist relaxation
- **Look or physical reference** Costello, *Theory of Wire Rope* 1997; Hearle, Grosberg & Backer 1969; Sadeghi et al. 2013 · [Project wind deformation](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/common/WIND.md)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve)
- **First commit** [e421a96](https://github.com/gokayfem/glsl-studies/commit/e421a96597169f3ac1ab040c243eb2f1ae48dbec)

## Leaf studies

The eleven previews are renders of the linked shaders, not photographs. The shaders use David Hoskins’ [Hash without Sine](https://www.shadertoy.com/view/4djSRW) for procedural variation and Krzysztof Narkowicz’s [ACES filmic fit](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/) for display. Shared lighting methods include GGX highlights, Schlick’s Fresnel approximation and Beer–Lambert attenuation through an estimated blade thickness.

#### Shader `leaves-lib-01-ginkgo`

- **Study** [Ginkgo](leaves/01_ginkgo.glsl)
- **Botanical reference** *Ginkgo biloba*
- **Structure represented** Split fan with repeatedly forked veins · [Tadrist et al. and Vogel on wind response](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/leaves/GINKGO_WIND.md) · [Dew profile reused from material 18](materials/18_dew.glsl)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [0fd1e1b](https://github.com/gokayfem/glsl-studies/commit/0fd1e1b0770d2450cbcfc5bc81260cbafc53e5c1)

#### Shader `leaves-lib-02-japanese-maple`

- **Study** [Japanese maple](leaves/02_japanese_maple.glsl)
- **Botanical reference** *Acer palmatum*
- **Structure represented** Seven serrated lobes radiating from a basal hub
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [0fd1e1b](https://github.com/gokayfem/glsl-studies/commit/0fd1e1b0770d2450cbcfc5bc81260cbafc53e5c1)

#### Shader `leaves-lib-04-monstera`

- **Study** [Monstera](leaves/04_monstera.glsl)
- **Botanical reference** *Monstera deliciosa*
- **Structure represented** Enclosed windows and open marginal splits
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [0fd1e1b](https://github.com/gokayfem/glsl-studies/commit/0fd1e1b0770d2450cbcfc5bc81260cbafc53e5c1)

## Terrain studies

The terrain collection uses David Hoskins’s hash and Stephen Hill’s matrix-based display transform. The following records identify the field account, photograph, or procedural method used to study the landform. [Shader notices](THIRD_PARTY_NOTICES.md)

### Field references for Series I and II

#### Shader `terrain-lib-01-glacial-trough`

- **Study** [01 glacial trough](terrain/01_glacial_trough.glsl)
- **Landform or feature** Separate profiles for the main trough and hanging tributary
- **Field reference** [NPS glacial-valley account](https://www.nps.gov/articles/ushapedvalleysfjordshangingvalleys.htm) · National Park Service, [Yosemite geology overview](https://www.nps.gov/yose/learn/nature/geology.htm)
- **First commit** [c9f7d4b](https://github.com/gokayfem/glsl-studies/commit/c9f7d4b8098aedd04a0a6af517bbeb09a260bb10)

#### Shader `terrain-lib-02-dune-sea`

- **Study** [02 dune sea](terrain/02_dune_sea.glsl)
- **Landform or feature** Asymmetric dune cross-section
- **Field reference** [NPS geological glossary](https://www.nps.gov/subjects/geology/gri-glossary-of-geologic-terms.htm)
- **First commit** [c9f7d4b](https://github.com/gokayfem/glsl-studies/commit/c9f7d4b8098aedd04a0a6af517bbeb09a260bb10)

#### Shader `terrain-lib-03-bedded-canyon`

- **Study** [Layered sandstone canyon](terrain/03_bedded_canyon.glsl)
- **Landform or feature** Differential erosion of jointed sandstone beds
- **Field reference** No specific field reference recorded
- **First commit** [c9f7d4b](https://github.com/gokayfem/glsl-studies/commit/c9f7d4b8098aedd04a0a6af517bbeb09a260bb10)

#### Shader `terrain-lib-05-basalt-headland`

- **Study** [Volcanic basalt coast](terrain/05_basalt_headland.glsl)
- **Landform or feature** Marine undercutting of a columnar headland and sea stack
- **Field reference** No specific field reference recorded
- **First commit** [c9f7d4b](https://github.com/gokayfem/glsl-studies/commit/c9f7d4b8098aedd04a0a6af517bbeb09a260bb10)

#### Shader `terrain-lib-13-scoria-breach`

- **Study** [13 scoria breach](terrain/13_scoria_breach.glsl)
- **Landform or feature** Cinder-cone slope and breached rim
- **Field reference** [NPS cinder-cone description](https://www.nps.gov/articles/000/cinder-cones.htm)
- **First commit** [2e8597d](https://github.com/gokayfem/glsl-studies/commit/2e8597db65722f3534c1c633eb4e711478a46d29)

#### Shader `terrain-lib-14-reef-pass`

- **Study** [14 reef pass](terrain/14_reef_pass.glsl)
- **Landform or feature** Atoll ring, lagoon and shelf
- **Field reference** NOAA, [reef types](https://oceanservice.noaa.gov/education/tutorial_corals/coral04_reefs.html)
- **First commit** [2e8597d](https://github.com/gokayfem/glsl-studies/commit/2e8597db65722f3534c1c633eb4e711478a46d29)

#### Shader `terrain-lib-17-sinter-steps`

- **Study** [Geothermal sinter terraces](terrain/17_sinter_steps.glsl)
- **Landform or feature** Hydrothermal deposition on terraced ground
- **Field reference** National Park Service, [Yellowstone hydrothermal features](https://www.nps.gov/yell/learn/nature/hydrothermal-features.htm)
- **First commit** [2e8597d](https://github.com/gokayfem/glsl-studies/commit/2e8597db65722f3534c1c633eb4e711478a46d29)

### Photographic references for Series III

#### Shader `terrain-lib-34-snow-ridge-patch-boundary`

- **Study** [Snow ridge crossing a patch boundary](terrain/34_snow_ridge_patch_boundary.glsl)
- **Method or model it implements** Quintic $C^2$ value-noise analytic gradients (`noised` / `heightD`) blended with overhanging cornice SDF; 2:1 balanced quadtree patch and edge-stitching diagnostic overlay (`uOpen`)
- **Look reference** High-alpine wind-sculpted corniced snow ridge and sastrugi divide crossing a 2:1 LOD patch boundary (inspired by Kenny Pirman's 2:1 quadtree terrain seams and SimonDev's cross-patch normal continuity problem)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Stephen Hill, ACES fitted transform](THIRD_PARTY_NOTICES.md#stephen-hill--aces-fitted-transform) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Inigo Quilez, value noise derivatives](https://iquilezles.org/articles/morenoise/)

### Series IV — Temporal and LOD reference studies

#### Shader `terrain-lib-32-backlit-tree-stand`

- **Study** [32 backlit tree stand](terrain/32_backlit_tree_stand.glsl)
- **Landform or feature** Sparse stand of three wind-sculpted upland trees on a heather-and-moorgrass slope with visible sky gaps, low golden backlight, and reference silhouette/normal/part diagnostics
- **Method and reference** Inlined spring-gust deformation from [wind deformation](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/common/WIND.md); benchmark silhouette and shared-lighting problem framing informed by SamG-Coder ([`SmartImposter-WebGPU`](https://github.com/SamG-Coder/SmartImposter-WebGPU) and [`LawnGrass`](https://github.com/SamG-Coder/LawnGrass)), all geometry and shading written independently in GLSL ES 3.00
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Stephen Hill, ACES fitted transform](THIRD_PARTY_NOTICES.md#stephen-hill--aces-fitted-transform)

## Volume and interface studies

### Volume studies

The first two series use the volume rendering equation described by Matt Pharr, Wenzel Jakob and Greg Humphreys. The third uses the optical model, software or observation credited in its entry. [Series I transport](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/volumes/README.md#transport-in-studies-0110) · [Series II transport](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/volumes/README.md#studies-1120) · [Experiment sources](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/volumes/README.md#models-source-data-and-checks)

#### Shader `volumes-lib-01-backlit-cumulus`

- **Study** [Backlit cumulus](volumes/01_backlit_cumulus.glsl)
- **Physical model or feature** Optical depth through a backlit cumulus
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer) · [Henyey and Greenstein, phase function (PBRT)](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `volumes-lib-03-moving-oculus`

- **Study** [Moving oculus](volumes/03_moving_oculus.glsl)
- **Physical model or feature** A moving circular aperture in fog
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer) · [Henyey and Greenstein, phase function (PBRT)](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `volumes-lib-04-valley-inversion`

- **Study** [Valley inversion](volumes/04_valley_inversion.glsl)
- **Physical model or feature** Height-dependent extinction in a valley inversion
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer) · [Henyey and Greenstein, phase function (PBRT)](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `volumes-lib-08-dust-devil`

- **Study** [Dust devil](volumes/08_dust_devil.glsl)
- **Physical model or feature** An asymmetrically lit annular dust column
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer) · [Henyey and Greenstein, phase function (PBRT)](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `volumes-lib-09-underwater-shimmer`

- **Study** [Underwater shimmer](volumes/09_underwater_shimmer.glsl)
- **Physical model or feature** Water shafts under a prescribed surface irradiance pattern
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer) · [Henyey and Greenstein, phase function (PBRT)](https://pbr-book.org/4ed/Volume_Scattering/Phase_Functions)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `volumes-lib-13-auroral-curtain`

- **Study** [Auroral curtain](volumes/13_auroral_curtain.glsl)
- **Physical model or feature** Emission from a folded auroral curtain
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer)
- **First commit** [fea3a34](https://github.com/gokayfem/glsl-studies/commit/fea3a343be5523ada7aaf093e3d1f7b4159a8298)

#### Shader `volumes-lib-14-soot-flame`

- **Study** [Soot flame](volumes/14_soot_flame.glsl)
- **Physical model or feature** Thermal-colour emission and absorption in a prescribed soot plume
- **Method, data or observation** [Pharr, Jakob and Humphreys, volume transport](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer)
- **First commit** [fea3a34](https://github.com/gokayfem/glsl-studies/commit/fea3a343be5523ada7aaf093e3d1f7b4159a8298)

#### Shader `volumes-lib-30-plate-crystal-sundogs`

- **Study** [Plate crystal sundogs](volumes/30_plate_crystal_sundogs.glsl)
- **Physical model or feature** Refraction through preferentially oriented ice plates
- **Method, data or observation** [National Weather Service, ice optics](https://www.weather.gov/arx/why_halos_sundogs_pillars)
- **First commit** [59edae8](https://github.com/gokayfem/glsl-studies/commit/59edae8fe5afd2966f449296cb4ee51f249495cc)

#### Shader `volumes-lib-34-fogbow-to-rainbow`

- **Study** [Fogbow to rainbow](volumes/34_fogbow_to_rainbow.glsl)
- **Physical model or feature** Scattering from small and large droplet populations
- **Method, data or observation** [Scott Prahl, miepython 3.0.2 (phase-table generator)](https://miepython.readthedocs.io/en/latest/03a_normalization.html)
- **First commit** [59edae8](https://github.com/gokayfem/glsl-studies/commit/59edae8fe5afd2966f449296cb4ee51f249495cc)

#### Shader `volumes-lib-40-night-limb-airglow`

- **Study** [Night limb airglow](volumes/40_night_limb_airglow.glsl)
- **Physical model or feature** Line-of-sight emission from two airglow layers
- **Method, data or observation** [European Southern Observatory, zodiacal light and airglow](https://www.hq.eso.org/public/images/potw1614a/)
- **First commit** [59edae8](https://github.com/gokayfem/glsl-studies/commit/59edae8fe5afd2966f449296cb4ee51f249495cc)

### Interface studies

All ten scenes use a shared Snell–Fresnel dielectric renderer. Their table caustics estimate irradiance from the density of transmitted light packets, following Henrik Wann Jensen’s photon-mapping principle. [Dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [Jensen, photon mapping](https://graphics.stanford.edu/~henrik/papers/ewr7/ewr7.html) · [Implementation notes](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/interfaces/README.md)

#### Shader `interfaces-lib-02-oil-over-water`

- **Study** [Oil over water](interfaces/02_oil_over_water.glsl)
- **Optical feature** Selective absorption in an oil layer above water
- **Methods and physical reference** [Pharr, Jakob and Humphreys, dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [John W. M. Bush, wall meniscus](https://ocw.mit.edu/courses/18-357-interfacial-phenomena-fall-2010/04759cfc15c79928ca9f72a18b3864dd_MIT18_357F10_lec_all.pdf) · [IAPWS, water index](https://iapws.org/technical-guidance/release/Rindex)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `interfaces-lib-03-entrained-bubbles`

- **Study** [Entrained bubbles](interfaces/03_entrained_bubbles.glsl)
- **Optical feature** Reversed index transitions at submerged air bubbles
- **Methods and physical reference** [Pharr, Jakob and Humphreys, dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [John W. M. Bush, wall meniscus](https://ocw.mit.edu/courses/18-357-interfacial-phenomena-fall-2010/04759cfc15c79928ca9f72a18b3864dd_MIT18_357F10_lec_all.pdf) · [IAPWS, water index](https://iapws.org/technical-guidance/release/Rindex)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `interfaces-lib-09-pendant-drop`

- **Study** [Pendant drop](interfaces/09_pendant_drop.glsl)
- **Optical feature** A water neck and drop acting as a refracting surface
- **Methods and physical reference** [Pharr, Jakob and Humphreys, dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) · [IAPWS, water index](https://iapws.org/technical-guidance/release/Rindex)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `interfaces-lib-10-dispersive-prism`

- **Study** [Dispersive prism](interfaces/10_dispersive_prism.glsl)
- **Optical feature** Three representative refractive indices splitting a transmitted beam
- **Methods and physical reference** [Pharr, Jakob and Humphreys, dielectric transport](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

## Study reference index

These studies follow the first 150 subjects in the project’s GLSL study union list. Gökay Aydoğan directed the collection with OpenAI Codex implementation assistance. The references identify the people, institutions and works that informed a visible feature. Each entry credits the helpers used in that shader. [First 50 studies](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b) · [Next 50 studies](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b) · [Revision of studies 1–100](https://github.com/gokayfem/glsl-studies/commit/24be72aad01280892bada92e13dae79c1c6fd744)

### Mechanical parts

#### Shader `mechanical-lib-02-involute-gear-pair`

- **Study** [Involute gear pair](mechanical/02_involute_gear_pair.glsl)
- **Feature and reference** Shared pitch and the tooth contact along the line of action. [KHK gear fundamentals](https://khkgears.net/wp-content/uploads/2015/10/gearabc_a1.pdf)
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `mechanical-lib-07-caged-ball-bearing`

- **Study** [Caged ball bearing](mechanical/07_caged_ball_bearing.glsl)
- **Feature and reference** Raceway cross-section and riveted cage halves. [NSK deep-groove bearings](https://www.nsk.com/content/dam/nsk/am/en_us/documents/bearings-americas/Deep-Groove-Ball-Bearings.pdf) · [SKF riveted cages](https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/0901d196802809de_pdf_preview_medium.pdf)
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `mechanical-lib-08-universal-joint`

- **Study** [Universal joint](mechanical/08_universal_joint.glsl)
- **Feature and reference** Outside snap rings, bearing cups and perpendicular trunnions. [Spicer U-joint identification drawings](https://spicerparts.com/resources/measuring-u-joints)
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `mechanical-lib-11-interleaved-hinge-knuckles`

- **Study** [Interleaved hinge knuckles](mechanical/11_interleaved_hinge_knuckles.glsl)
- **Feature and reference** Hinge pin passing through alternating knuckles, with countersunk leaf fasteners. [SIMONSWERK hinge fittings](https://www.simonswerk.com/en/service/technical-information/fitting-features)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

### Construction, joinery and masonry

#### Shader `construction-lib-01-dovetail-joint`

- **Study** [Dovetail joint](construction/01_dovetail_joint.glsl)
- **Feature and reference** Through tails, end pins and the slope of the dovetail. [Tim Rousseau, Center for Furniture Craftsmanship](https://www.rockler.com/learn/how-to-hand-cut-through-dovetails-video-by-cfc)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `construction-lib-08-flemish-brick-bond`

- **Study** [Brick bond with recessed mortar, including Flemish bond](construction/08_flemish_brick_bond.glsl)
- **Feature and reference** Full-depth headers alternating with stretchers across offset courses. [Brick Industry Association, Technical Note 30](https://www.gobrick.com/media/file/30-bonds-and-patterns-in-brickwork.pdf)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `construction-lib-11-lead-strips-joining-stained-glass`

- **Study** [Lead strips joining stained glass](construction/11_lead_strips_joining_stained_glass.glsl)
- **Feature and reference** Lead came, soldered intersections and painted details in the glass. [Victoria and Albert Museum](https://www.vam.ac.uk/articles/stained-glass-an-introduction)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `construction-lib-13-clay-roof-tiles`

- **Study** [Clay roof tiles](construction/13_clay_roof_tiles.glsl)
- **Feature and reference** Separate pan and cover tiles at the exposed eave. [Ludowici installation manual](https://ludowici.com/wp-content/uploads/LRT-435-Ludowici-Barrel-Tile-Installation-Manual.pdf)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

### Textiles

#### Shader `textiles-lib-02-cable-knit-crossings`

- **Study** [Cable-knit crossings](textiles/02_cable_knit_crossings.glsl)
- **Feature and reference** Two-over-two cable crossing above a reverse-stockinette ground. [Knit Picks](https://blog.knitpicks.com/podcast-283-cable-couture/)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `textiles-lib-12-velvet`

- **Study** [Velvet](textiles/12_velvet.glsl)
- **Feature and reference** Pile direction and the reversed sheen of a pressure mark. [Kvadrat’s velours handling notes](https://www.kvadrat.dk/en/products/upholstery/8076-byram)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `textiles-lib-14-chainmail`

- **Study** [Chainmail](textiles/14_chainmail.glsl)
- **Feature and reference** Four-in-one mail with alternating solid and riveted rows. [Metropolitan Museum’s Mamluk or Ottoman mail shirt](https://resources.metmuseum.org/resources/metpublications/pdf/Islamic_Arms_and_Armor_in_The_Metropolitan_Museum_of_Art.pdf)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `textiles-lib-15-sequins`

- **Study** [Sequins](textiles/15_sequins.glsl)
- **Feature and reference** Central holes, cup shape and sewing order of overlapping sequins. [Royal School of Needlework](https://rsnstitchbank.org/ajax/modal_stitchbasic/spangles-held-on-with-purls-goldwork)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

### Wear, deposits and ageing

#### Shader `wear-lib-04-pitting-corrosion`

- **Study** [Pitting corrosion](wear/04_pitting_corrosion.glsl)
- **Feature and reference** Pit mouths, recessed floors and localized cavities. [AMPP’s description of localized cavities](https://www.ampp.org/technical-research/impact/corrosion-basics/group-1/eight-forms-of-corrosion)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `wear-lib-05-copper-verdigris-runoff`

- **Study** [Copper verdigris runoff](wear/05_copper_verdigris_runoff.glsl)
- **Feature and reference** Runoff trails below a weathered copper outlet. [Copper Development Association](https://archive.copper.org/applications/architecture/water_runoff_overview.php)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `wear-lib-09-rain-cleaned-tracks-through-dust`

- **Study** [Rain-cleaned tracks through dust](wear/09_rain_cleaned_tracks_through_dust.glsl)
- **Feature and reference** Cleared paths along a rolling drop’s track through dust. [Ghassan Abdelmagid et al., rolling-drop dust removal](https://pmc.ncbi.nlm.nih.gov/articles/PMC9060284/)
- **First commit** [1fbd084](https://github.com/gokayfem/glsl-studies/commit/1fbd084161a8014f08fa13da32fdef03c774af6b)

#### Shader `wear-lib-14-melting`

- **Study** [Melting](wear/14_melting.glsl)
- **Feature and reference** Air bubbles visible inside melting ice. [Meagan Wengrove and colleagues, experiments reported by Steve Lundeberg at Oregon State](https://news.oregonstate.edu/news/bursting-air-bubbles-may-play-key-role-how-glacier-ice-melts-oregon-state-research-suggests)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

### Liquid behavior and water surfaces

#### Shader `liquids-lib-01-impact-splash-crown`

- **Study** [Impact splash crown](liquids/01_impact_splash_crown.glsl)
- **Feature and reference** Raised rim and ligaments during the opening of an impact crown. [C. R. Constante-Amores et al., *Anatomy of a Crown Splash*, APS poster](https://assets.gfm.aps.org/64ff2e12199e4c1bbe72580c/poster/original/GFM_2023.pdf) · [Author credits and poster record](https://gfm.aps.org/meetings/dfd-2023/64ff2e12199e4c1bbe72580c)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `liquids-lib-08-shoreline-swash-and-retreat`

- **Study** [Shoreline swash and retreat](liquids/08_shoreline_swash_and_retreat.glsl)
- **Feature and reference** Cross-shore motion of the runup front and the retreating waterline. [USGS Sand Key CoastCam](https://www.usgs.gov/data/usgs-coastcam-sand-key-florida-timestack-imagery-and-coordinate-data)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `liquids-lib-13-shore-break`

- **Study** [Shore break](liquids/13_shore_break.glsl)
- **Feature and reference** Overturning lip, air cavity and splash placement near impact. [Martin Erinin, Chang Liu, Xinan Liu, Wouter Mostert, Luc Deike and James Duncan, APS breaker profiles](https://gfm.aps.org/meetings/dfd-2023/6511c170199e4c13335f635a) · [M. A. Erinin et al., plunging-breaker sequence](https://www.cambridge.org/core/journals/journal-of-fluid-mechanics/article/plunging-breakers-part-2-droplet-generation/81DF5A0E35A738127B5F4FB7413F126C)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `liquids-lib-14-rain-rings-on-a-pond`

- **Study** [Rain rings on a pond](liquids/14_rain_rings_on_a_pond.glsl)
- **Feature and reference** Short impact disturbance and the outward propagation of rain rings. [Liu et al., figures 5–6](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2015JC010975)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

### Snow and ice formations

#### Shader `ice-lib-01-ribbed-icicle-growth`

- **Study** [Ribbed icicle growth](ice/01_ribbed_icicle_growth.glsl)
- **Feature and reference** Transverse ripples on natural and laboratory icicles. [Chen and Morris, figure 1](https://www.physics.utoronto.ca/nonlinear/preprints/CM13.pdf) · [University of Toronto Icicle Atlas](https://www.physics.utoronto.ca/Icicle_Atlas/)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `ice-lib-07-snowmelt-sun-cups`

- **Study** [Snowmelt sun cups](ice/07_snowmelt_sun_cups.glsl)
- **Feature and reference** Shallow ablation hollows and the location of surface dirt. [Betterton, figure 2 and discussion of surface dirt](https://arxiv.org/abs/physics/0007099)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)
- **Local refinement** Per-fragment reuse of basin centres and curvatures across height and normal queries.

#### Shader `ice-lib-11-meltwater-channels-incised-into-ice`

- **Study** [Meltwater channels incised into ice](ice/11_meltwater_channels_incised_into_ice.glsl)
- **Feature and reference** Bank shape and incision of a Greenland meltwater channel. [Gleason et al.’s Greenland field measurements](https://pubs.usgs.gov/publication/70170667)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

### Plant structures

#### Shader `plants-lib-03-pine-cone-opening-with-scale-angle`

- **Study** [Pine cone opening with scale angle](plants/03_pine_cone_opening_with_scale_angle.glsl)
- **Feature and reference** Spiral scale insertion and moisture-dependent rotation. [Eger et al., especially Figure 1](https://advanced.onlinelibrary.wiley.com/doi/10.1002/advs.202200458)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `plants-lib-11-sunflower-seed-head-packing`

- **Study** [Sunflower seed-head packing](plants/11_sunflower_seed_head_packing.glsl)
- **Feature and reference** Disc florets and ray florets on a common receptacle. [Stephen G. Saupe, floral morphology exercises](https://faculty.csbsju.edu/SSAUPE/biol308/Lecture/flower_lab.htm)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `plants-lib-12-birch-bark`

- **Study** [Birch bark](plants/12_birch_bark.glsl)
- **Feature and reference** Horizontal peeling and elongated lenticels on birch bark. [Kathy Wolfe and Alison Hitchcock, WSU Extension bark guide](https://s3.wp.wsu.edu/uploads/sites/2073/2020/09/Learn-to-Identify-Trees-by-Their-Bark.pdf)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `plants-lib-14-rose-petals`

- **Study** [Rose petals](plants/14_rose_petals.glsl)
- **Feature and reference** Localized petal-edge cusps and the velvet-like reflection at grazing angles. [Y. Zhang, O. Y. Cohen, M. Moshe and E. Sharon, *Geometrically frustrated rose petals*](https://pubmed.ncbi.nlm.nih.gov/40310914/) · [Y. Zhang, T. Sun, L. Xie, T. Hayashi, S. Kawabata and Y. Li, petal-surface reflectance](https://pubmed.ncbi.nlm.nih.gov/25912473/)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

### Animal surface structures

#### Shader `animal-lib-01-human-iris-fibres-responding-to-pupil-dilation`

- **Study** [Human iris fibres responding to pupil dilation](animal/01_human_iris_fibres_responding_to_pupil_dilation.glsl)
- **Feature and reference** Iris zones, collarette, crypts and peripheral contraction furrows. [Wallace L. M. Alward and Reid A. Longmuir, AAO *Color Atlas of Gonioscopy*](https://www.aao.org/Assets/9f280c06-1725-428e-a633-8417000b112d/636451561934030000/gonioscopy-2008-01p001-114-final-pdf)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **Repository history** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `animal-lib-02-compound-eye-facets`

- **Study** [Compound-eye facets](animal/02_compound_eye_facets.glsl)
- **Feature and reference** Hexagonal corneal lenses and bristles between facets. [M. Kryuchkov et al., atomic force microscopy of fruit fly eyes](https://pmc.ncbi.nlm.nih.gov/articles/PMC3141020/) · [Kai J. Jürgens, Maik Drechsler and Achim Paululat, fruit fly anatomical atlas](https://academic.oup.com/genetics/article/228/2/iyae129/7750380)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **Repository history** [c3a6f6c](https://github.com/gokayfem/glsl-studies/commit/c3a6f6c708fc2b2c2a74247e426fe0e7d000842b)

#### Shader `animal-lib-09-beetle-wing-cases-opening-along-a-seam`

- **Study** [Beetle wing cases opening along a seam](animal/09_beetle_wing_cases_opening_along_a_seam.glsl)
- **Feature and reference** Separating spotted elytra expose a segmented abdomen and translucent, veined hindwings. Seven-spot ladybird anatomy, paired hardened forewings and membranous hindwings. [Kazuya Saito, Shuhei Nomura, Shuhei Yamamoto, Ryuma Niiyama and Yoji Okabe; specimen photograph by Kazuya Saito, Investigation of hindwing folding in ladybird beetles by artificial elytron transplantation and microcomputed tomography](https://www.u-tokyo.ac.jp/focus/en/press/p_20170908.html)
- **Local helper or formula** visibility() uses the published clearance-to-travel ratio in its finite shadow march. [Iñigo Quilez, Free penumbra shadows for raymarching distance fields — softshadow()](https://vodacek.zvb.cz/archiv/102.html)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/animal/lib/09_beetle_wing_cases_opening_along_a_seam.glsl)

### Minerals and crystals

#### Shader `minerals-lib-04-intergrown-pyrite-cubes`

- **Study** [Intergrown pyrite cubes](minerals/04_intergrown_pyrite_cubes.glsl)
- **Feature and reference** Striations change direction across intergrown brass-colored cube faces. The collection description informed the brassy color, cubic habit and parallel striations. [University of New Brunswick, Earth Sciences Collections, Pyrite, UNB-2017-0163](https://unbgeology.lib.unb.ca/specimens/unb-2017-0163) · Repository image used for the side-by-side visual benchmark in quality.md. [gokayfem/glsl-studies, sculpt/12_facetnoise](https://github.com/gokayfem/glsl-studies/blob/main/previews/sculpt/12_facetnoise.jpg)
- **Local helper or formula** randCell adapts the two xorshift/multiply mixing rounds with a 2D seed, modified constants and truncated output (Public domain). [Austin Appleby, MurmurHash3, fmix32](https://github.com/aappleby/smhasher/blob/master/src/MurmurHash3.cpp)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/minerals/lib/04_intergrown_pyrite_cubes.glsl)

#### Shader `minerals-lib-11-oriented-inclusions-producing-a-star-sapphire`

- **Study** [Oriented inclusions producing a star sapphire](minerals/11_oriented_inclusions_producing_a_star_sapphire.glsl)
- **Feature and reference** An oblique crown and low girdle enclose blue color zones. The moving six-ray silk star and the smaller surface reflection cross the dome separately. The oval blue cabochon and the three needle directions at 60 and 120 degrees informed the star and silk. [Pragati Verma (article and cabochon photograph), Meenakshi Chauhan (inclusion photomicrograph), Unusual Combination of Inclusions in Synthetic Star Sapphire](https://www.gia.edu/gems-gemology/summer-2015-gemnews-unusual-combination-inclusions-synthetic-star-sapphire) · Visual and technical benchmark for separating polished-dome reflection from refracted internal optics. [gokayfem/glsl-studies contributors, materials/10_opal](https://github.com/gokayfem/glsl-studies/blob/main/previews/materials/10_opal.jpg)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/minerals/lib/11_oriented_inclusions_producing_a_star_sapphire.glsl)

### Paper, pigment, and print

#### Shader `print-lib-04-letterpress-impression-with-ink-squeeze`

- **Study** [Letterpress impression with ink squeeze](print/04_letterpress_impression_with_ink_squeeze.glsl)
- **Feature and reference** An original ampersand has broad pressure flats, tapering strokes and pooled burgundy ink. Grazing light reveals the indented stock and pigment gaps. Surface microscopy of ink distribution and measured relief informed separate ink and paper-impression profiles. [Iris Bautista-Morenilla, Júlia María Olivera López, Cristina Ruiz-Recasens, Oriol Moret Viñals, Lluís Casas Duocastella and Gema Campo-Francés, Non-invasive methods for characterising letterpress prints: Surface microscopy and profilometry](https://doi.org/10.1016/j.culher.2026.01.013) · Visual and technical benchmark for cellulose relief under raking light. [gokayfem/glsl-studies contributors, fibres/04_torn_paper_edge](https://github.com/gokayfem/glsl-studies/blob/main/previews/fibres/04_torn_paper_edge.jpg)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/print/lib/04_letterpress_impression_with_ink_squeeze.glsl)

#### Shader `print-lib-07-watercolor-pigment-gathering-at-a-drying-edge`

- **Study** [Watercolor pigment gathering at a drying edge](print/07_watercolor_pigment_gathering_at_a_drying_edge.glsl)
- **Feature and reference** A blue wash leaves sediment in paper valleys and a dense sloping tide line beside an earlier dilute edge. The bead of pigment at a wet wash edge informed the concentrated outer line. [Carmen Gardner, DANIEL SMITH Artists’ Materials, Four basic watercolor washes](https://danielsmith.com/tutorials/extra-fine-watercolors/four-basic-watercolor-washes/) · The authors distinguish edge darkening from pigment granulation in paper depressions. These two effects informed the separate perimeter and paper-relief terms. [Cassidy J. Curtis, Sean E. Anderson, Joshua E. Seims, Kurt W. Fleischer, and David H. Salesin, Computer-Generated Watercolor](https://grail.cs.washington.edu/projects/watercolor/) · The granular wash example and the explanation of particles lodging in the paper valleys informed the patchy sediment term. [Jodi Steele (artist), DANIEL SMITH Artists’ Materials, Enso, illustrated in What causes granulation in watercolors?](https://danielsmith.com/product-updates/primatek-watercolor/what-causes-granulation-in-watercolors/) · Repository render used as the visual benchmark for material response and presentation. [gokayfem/glsl-studies, fibres/04_torn_paper_edge](https://github.com/gokayfem/glsl-studies/blob/main/previews/fibres/04_torn_paper_edge.jpg)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/print/lib/07_watercolor_pigment_gathering_at_a_drying_edge.glsl)

#### Shader `print-lib-09-graphite-catching-on-paper-tooth`

- **Study** [Graphite catching on paper tooth](print/09_graphite_catching_on_paper_tooth.glsl)
- **Feature and reference** Pressure-dependent hatch passes accumulate on the raised fibres of a pencil-shaded pear. The explanation of cartridge paper tooth informed the relief-dependent pencil coverage. [Jackson’s Art, A Guide to Paper](https://www.jacksonsart.com/de-de/a-guide-to-paper) · The museum’s illustrated collection of drawing implements informed the wood-sheathed graphite point. [The Metropolitan Museum of Art, Graphite, Materials and Techniques](https://www.metmuseum.org/perspectives/materials-and-techniques-drawing-graphite) · Repository render used as the visual benchmark for material response and presentation. [gokayfem/glsl-studies, fibres/04_torn_paper_edge](https://github.com/gokayfem/glsl-studies/blob/main/previews/fibres/04_torn_paper_edge.jpg)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/print/lib/09_graphite_catching_on_paper_tooth.glsl)

#### Shader `print-lib-10-dry-brush-bristle-skips`

- **Study** [Dry-brush bristle skips](print/10_dry_brush_bristle_skips.glsl)
- **Feature and reference** A loaded flat brush leaves broken indigo trails across an ochre underlayer. The dry-brush instructions informed the concentrated color and scratchy broken marks. [Winsor &amp; Newton, Creating granulation with watercolour](https://www.winsornewton.com/en-ca/blogs/guides/granulation-techniques-watercolour) · The description of a dry brush skimming the sheet informed the exposed paper and undercolor between separated hairs. [The Metropolitan Museum of Art, Watercolor, Materials and Techniques](https://www.metmuseum.org/perspectives/materials-and-techniques-drawing-watercolor) · Repository render used as the visual benchmark for material response and presentation. [gokayfem/glsl-studies, fibres/04_torn_paper_edge](https://github.com/gokayfem/glsl-studies/blob/main/previews/fibres/04_torn_paper_edge.jpg)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/print/lib/10_dry_brush_bristle_skips.glsl)

### Optical components

#### Shader `optics-lib-03-ruled-diffraction-grating`

- **Study** [Ruled diffraction grating](optics/03_ruled_diffraction_grating.glsl)
- **Feature and reference** A clamped ruled plate reflects the notched source slit in white and spectrally separated orders. The grating equation and plan-view groove spacing informed the angular spectrum and ruled aperture. [Christopher Palmer, Richardson Gratings / MKS Instruments, Diffraction Grating Handbook, eighth edition](https://www.newport.com/medias/sys_master/npresources/h30/h1b/9954522529822/MKS%20Diffraction%20Grating%20Handbook/MKS-Diffraction-Grating-Handbook.pdf) · The component record informed the reflective ruled face and its supporting substrate. The shader uses a visible source. [Thorlabs, Near-IR Ruled Reflective Diffraction Gratings](https://www.thorlabs.com/catalogpages/Obsolete/2022/GR50-0608.pdf) · Repository render used as the visual benchmark for material response and presentation. [gokayfem/glsl-studies, interfaces/10_dispersive_prism](https://github.com/gokayfem/glsl-studies/blob/main/previews/interfaces/10_dispersive_prism.jpg)
- **Local helper or formula** [Inigo Quilez, distance formulation](#distance-formulas)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/optics/lib/03_ruled_diffraction_grating.glsl)

#### Shader `optics-lib-06-stress-fringes-between-crossed-polarizers`

- **Study** [Stress fringes between crossed polarizers](optics/06_stress_fringes_between_crossed_polarizers.glsl)
- **Feature and reference** A suspended analyzer reveals the loaded polymer disk between metal noses. The overlap extinguishes the field and leaves colored bands at the contacts. Stress-induced birefringence viewed between crossed polarizers. [Harvard Natural Sciences Lecture Demonstrations, Photoelasticity](https://sciencedemonstrations.fas.harvard.edu/presentations/photoelasticity) · Repository rendering benchmark for material, lighting and camera-scale review. [gokayfem/glsl-studies, Dispersive Prism](https://github.com/gokayfem/glsl-studies/blob/main/previews/interfaces/10_dispersive_prism.jpg)
- **Local helper or formula** [Inigo Quilez, distance formulation](#distance-formulas)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/optics/lib/06_stress_fringes_between_crossed_polarizers.glsl)

### Local deformation

#### Shader `deformation-lib-03-soft-contact-flattening`

- **Study** [Soft contact flattening](deformation/03_soft_contact_flattening.glsl)
- **Feature and reference** A steel ram presses an amber elastomer against a marked platen. The upper shoulder flattens, the body spreads and the contact radius increases. Changing rubber sphere contact radius under loading against glass. [Yoshihiro Morishita, Hiroshi Morita, Daisaku Kaneko, and Masao Doi, Contact Dynamics in the Adhesion Process between Spherical Polydimethylsiloxane Rubber and Glass Substrate](https://doi.org/10.1021/la8024155) · Repository rendering benchmark for material, lighting and camera-scale review. [gokayfem/glsl-studies, Jelly](https://github.com/gokayfem/glsl-studies/blob/main/previews/materials/04_jelly.jpg)
- **Local helper or formula** [Inigo Quilez, distance formulation](#distance-formulas)
- **Repository history** [File history](https://github.com/gokayfem/glsl-studies/commits/main/deformation/lib/03_soft_contact_flattening.glsl)

#### Shader `deformation-lib-05-crumpled-foil-developable-ridges`

- **Study** [Crumpled foil developable ridges](deformation/05_crumpled_foil_developable_ridges.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Physical mechanical/material deformation reference (crumpled foil developable ridges)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [cc20639](https://github.com/gokayfem/glsl-studies/commit/cc20639a2d746ec674c4a4c6596e9458198cb9a7)

#### Shader `deformation-lib-10-miura-ori-origami-tessellation`

- **Study** [Miura ori origami tessellation](deformation/10_miura_ori_origami_tessellation.glsl)
- **Method or model it implements** Oren–Nayar rough diffuse reflectance (1994); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Physical mechanical/material deformation reference (miura ori origami tessellation)
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [cc20639](https://github.com/gokayfem/glsl-studies/commit/cc20639a2d746ec674c4a4c6596e9458198cb9a7)

### Biological skin and soft tissue

#### Shader `skin-lib-02-knuckle-flexion-creases`

- **Study** [Knuckle flexion creases](skin/02_knuckle_flexion_creases.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Anatomical and dermatological surface microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [5710261](https://github.com/gokayfem/glsl-studies/commit/57102610a8e47c3c46b08b916371e1ba7771713f)

#### Shader `skin-lib-03-fingernail-plate-and-cuticle`

- **Study** [Fingernail plate and cuticle](skin/03_fingernail_plate_and_cuticle.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Anatomical and dermatological surface microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [5710261](https://github.com/gokayfem/glsl-studies/commit/57102610a8e47c3c46b08b916371e1ba7771713f)

#### Shader `skin-lib-08-wet-sweat-beads-on-skin`

- **Study** [Wet sweat beads on skin](skin/08_wet_sweat_beads_on_skin.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Anatomical and dermatological surface microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [5710261](https://github.com/gokayfem/glsl-studies/commit/57102610a8e47c3c46b08b916371e1ba7771713f)

#### Shader `skin-lib-10-lip-vermilion-border-and-fissures`

- **Study** [Lip vermilion border and fissures](skin/10_lip_vermilion_border_and_fissures.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Anatomical and dermatological surface microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [5710261](https://github.com/gokayfem/glsl-studies/commit/57102610a8e47c3c46b08b916371e1ba7771713f)

### Fired ceramics, glazes, and glass

#### Shader `ceramics-lib-01-crazed-celadon-crackle-glaze`

- **Study** [Crazed celadon crackle glaze](ceramics/01_crazed_celadon_crackle_glaze.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Studio ceramic glaze, kiln-fired stoneware, and blown-glass specimen reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [4750467](https://github.com/gokayfem/glsl-studies/commit/4750467ec43d4d26103e5f3b0270273ef4f0bb6e)

#### Shader `ceramics-lib-07-laminated-safety-glass-spiderweb`

- **Study** [Laminated safety glass spiderweb](ceramics/07_laminated_safety_glass_spiderweb.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Studio ceramic glaze, kiln-fired stoneware, and blown-glass specimen reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve)
- **First commit** [4750467](https://github.com/gokayfem/glsl-studies/commit/4750467ec43d4d26103e5f3b0270273ef4f0bb6e)

#### Shader `ceramics-lib-10-ash-glaze-drip-over-raw-clay`

- **Study** [Ash glaze drip over raw clay](ceramics/10_ash_glaze_drip_over_raw_clay.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Studio ceramic glaze, kiln-fired stoneware, and blown-glass specimen reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [4750467](https://github.com/gokayfem/glsl-studies/commit/4750467ec43d4d26103e5f3b0270273ef4f0bb6e)

### Food and culinary microstructures

#### Shader `food-lib-01-sourdough-open-crumb-alveoli`

- **Study** [Sourdough open crumb alveoli](food/01_sourdough_open_crumb_alveoli.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Culinary macro-photography and food-science microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [34ee446](https://github.com/gokayfem/glsl-studies/commit/34ee446c271f87e4969b24f3c0919396a7c5cbc8)

#### Shader `food-lib-03-marbled-beef-muscle-and-fat`

- **Study** [Marbled beef muscle and fat](food/03_marbled_beef_muscle_and_fat.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Culinary macro-photography and food-science microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [34ee446](https://github.com/gokayfem/glsl-studies/commit/34ee446c271f87e4969b24f3c0919396a7c5cbc8)

#### Shader `food-lib-06-espresso-crema-and-latte-art`

- **Study** [Espresso crema and latte art](food/06_espresso_crema_and_latte_art.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Culinary macro-photography and food-science microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [34ee446](https://github.com/gokayfem/glsl-studies/commit/34ee446c271f87e4969b24f3c0919396a7c5cbc8)

### Granular media, powders, and soils

#### Shader `granular-lib-01-dry-sand-avalanche-and-repose`

- **Study** [Dry sand avalanche and repose](granular/01_dry_sand_avalanche_and_repose.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Oren–Nayar rough diffuse reflectance (1994); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Sedimentology, soil science, and granular-pack macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [1c02d7a](https://github.com/gokayfem/glsl-studies/commit/1c02d7aa025c7ab1bb35491244e9820b58c94a08)

#### Shader `granular-lib-03-sorted-shingle-and-pebble-bed`

- **Study** [Sorted shingle and pebble bed](granular/03_sorted_shingle_and_pebble_bed.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Sedimentology, soil science, and granular-pack macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [1c02d7a](https://github.com/gokayfem/glsl-studies/commit/1c02d7aa025c7ab1bb35491244e9820b58c94a08)

#### Shader `granular-lib-06-glowing-ash-and-charcoal-bed`

- **Study** [Glowing ash and charcoal bed](granular/06_glowing_ash_and_charcoal_bed.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Oren–Nayar rough diffuse reflectance (1994); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** Sedimentology, soil science, and granular-pack macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [1c02d7a](https://github.com/gokayfem/glsl-studies/commit/1c02d7aa025c7ab1bb35491244e9820b58c94a08)

### Combustion, plasma, and thermal phenomena

#### Shader `thermal-lib-01-pahoehoe-lava-crust-folding`

- **Study** [Pahoehoe lava crust folding](thermal/01_pahoehoe_lava_crust_folding.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** High-speed combustion, plasma discharge, and blackbody pyrometry reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [095539c](https://github.com/gokayfem/glsl-studies/commit/095539cf5621a512f129e63ddaedc38be54c6d80)

#### Shader `thermal-lib-04-laminar-to-turbulent-candle-flame`

- **Study** [Laminar to turbulent candle flame](thermal/04_laminar_to_turbulent_candle_flame.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** High-speed combustion, plasma discharge, and blackbody pyrometry reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [095539c](https://github.com/gokayfem/glsl-studies/commit/095539cf5621a512f129e63ddaedc38be54c6d80)

#### Shader `thermal-lib-05-jacobs-ladder-plasma-arc`

- **Study** [Jacobs ladder plasma arc](thermal/05_jacobs_ladder_plasma_arc.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** High-speed combustion, plasma discharge, and blackbody pyrometry reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [095539c](https://github.com/gokayfem/glsl-studies/commit/095539cf5621a512f129e63ddaedc38be54c6d80)

#### Shader `thermal-lib-06-cooling-blackbody-ember-cracks`

- **Study** [Cooling blackbody ember cracks](thermal/06_cooling_blackbody_ember_cracks.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Planck blackbody radiation color approximation
- **Look reference** High-speed combustion, plasma discharge, and blackbody pyrometry reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [095539c](https://github.com/gokayfem/glsl-studies/commit/095539cf5621a512f129e63ddaedc38be54c6d80)

### Metallurgy and industrial finishes

#### Shader `metals-lib-01-radial-turned-brushed-aluminum`

- **Study** [Radial turned brushed aluminum](metals/01_radial_turned_brushed_aluminum.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Metallurgical surface finish, anodizing, and industrial patina reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [4778681](https://github.com/gokayfem/glsl-studies/commit/477868100fc425da311773e5b1520486f420973f)

#### Shader `metals-lib-03-metallic-flake-clearcoat-car-paint`

- **Study** [Metallic flake clearcoat car paint](metals/03_metallic_flake_clearcoat_car_paint.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Metallurgical surface finish, anodizing, and industrial patina reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [4778681](https://github.com/gokayfem/glsl-studies/commit/477868100fc425da311773e5b1520486f420973f)

#### Shader `metals-lib-08-electroplated-chrome-blistering`

- **Study** [Electroplated chrome blistering](metals/08_electroplated_chrome_blistering.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Metallurgical surface finish, anodizing, and industrial patina reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [4778681](https://github.com/gokayfem/glsl-studies/commit/477868100fc425da311773e5b1520486f420973f)

### Foams, emulsions, and porous solids

#### Shader `foams-lib-01-soap-suds-plateau-borders`

- **Study** [Soap suds plateau borders](foams/01_soap_suds_plateau_borders.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Cellular foam, trabecular solid, and emulsion microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [6707823](https://github.com/gokayfem/glsl-studies/commit/67078235925e24587d290e462bff5e474a95a03f)

#### Shader `foams-lib-02-breaking-sea-foam-lace-web`

- **Study** [Breaking sea foam lace web](foams/02_breaking_sea_foam_lace_web.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Cellular foam, trabecular solid, and emulsion microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [6707823](https://github.com/gokayfem/glsl-studies/commit/67078235925e24587d290e462bff5e474a95a03f)

#### Shader `foams-lib-10-cappuccino-microfoam-drainage`

- **Study** [Cappuccino microfoam drainage](foams/10_cappuccino_microfoam_drainage.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Cellular foam, trabecular solid, and emulsion microstructure reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [6707823](https://github.com/gokayfem/glsl-studies/commit/67078235925e24587d290e462bff5e474a95a03f)

### Electronics, microfabrication, and displays

#### Shader `electronics-lib-02-crt-aperture-grille-phosphor-stripes`

- **Study** [Crt aperture grille phosphor stripes](electronics/02_crt_aperture_grille_phosphor_stripes.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Semiconductor wafer, PCB, and display subpixel macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [14ad58d](https://github.com/gokayfem/glsl-studies/commit/14ad58d3f6b17afb032a954a7170a9e018e6a625)

#### Shader `electronics-lib-03-pcb-solder-mask-and-copper-traces`

- **Study** [Pcb solder mask and copper traces](electronics/03_pcb_solder_mask_and_copper_traces.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Semiconductor wafer, PCB, and display subpixel macro reference
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [14ad58d](https://github.com/gokayfem/glsl-studies/commit/14ad58d3f6b17afb032a954a7170a9e018e6a625)

#### Shader `electronics-lib-06-nixie-tube-stacked-cathode-glow`

- **Study** [Nixie tube stacked cathode glow](electronics/06_nixie_tube_stacked_cathode_glow.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Semiconductor wafer, PCB, and display subpixel macro reference
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [14ad58d](https://github.com/gokayfem/glsl-studies/commit/14ad58d3f6b17afb032a954a7170a9e018e6a625)

#### Shader `electronics-lib-09-vfd-vacuum-fluorescent-segments`

- **Study** [Vfd vacuum fluorescent segments](electronics/09_vfd_vacuum_fluorescent_segments.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Semiconductor wafer, PCB, and display subpixel macro reference
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [14ad58d](https://github.com/gokayfem/glsl-studies/commit/14ad58d3f6b17afb032a954a7170a9e018e6a625)

### Fungi, mosses, marine life, and biofilms

#### Shader `fungi_marine-lib-02-turkey-tail-bracket-fungi`

- **Study** [Turkey tail bracket fungi](fungi_marine/02_turkey_tail_bracket_fungi.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994)
- **Look reference** Mycological, bryophyte, and marine invertebrate macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [c24eae6](https://github.com/gokayfem/glsl-studies/commit/c24eae67963ddb3d2a8e3b7c3b15a53784fefdfa)

#### Shader `fungi_marine-lib-06-translucent-moon-jellyfish-bell`

- **Study** [Translucent moon jellyfish bell](fungi_marine/06_translucent_moon_jellyfish_bell.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Mycological, bryophyte, and marine invertebrate macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [c24eae6](https://github.com/gokayfem/glsl-studies/commit/c24eae67963ddb3d2a8e3b7c3b15a53784fefdfa)

#### Shader `fungi_marine-lib-07-sea-anemone-tentacle-crown`

- **Study** [Sea anemone tentacle crown](fungi_marine/07_sea_anemone_tentacle_crown.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Mycological, bryophyte, and marine invertebrate macro reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [c24eae6](https://github.com/gokayfem/glsl-studies/commit/c24eae67963ddb3d2a8e3b7c3b15a53784fefdfa)

### Urban paving and architectural finishes

#### Shader `urban-lib-04-wet-asphalt-puddle-and-oil-slick`

- **Study** [Wet asphalt puddle and oil slick](urban/04_wet_asphalt_puddle_and_oil_slick.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Architectural masonry, paving, and weathered concrete surface reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [bb42233](https://github.com/gokayfem/glsl-studies/commit/bb42233096272df2cd922197c8488f508dde9090)

#### Shader `urban-lib-05-flaking-lime-plaster-over-lath`

- **Study** [Flaking lime plaster over lath](urban/05_flaking_lime_plaster_over_lath.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007)
- **Look reference** Architectural masonry, paving, and weathered concrete surface reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [bb42233](https://github.com/gokayfem/glsl-studies/commit/bb42233096272df2cd922197c8488f508dde9090)

#### Shader `urban-lib-08-cast-iron-manhole-tread-pattern`

- **Study** [Cast iron manhole tread pattern](urban/08_cast_iron_manhole_tread_pattern.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994)
- **Look reference** Architectural masonry, paving, and weathered concrete surface reference
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [bb42233](https://github.com/gokayfem/glsl-studies/commit/bb42233096272df2cd922197c8488f508dde9090)

### Consistent-palette game VFX

All 10 standalone shaders in this collection are 100% procedural GLSL ES 3.00 with zero external textures, meshes, or model weights. Non-bundled visual moodboard stills generated via ByteDance Seedream v4.5 (`fal.ai`) were used strictly as look-development references during authoring and are not distributed in this repository.

#### Shader `vfx_palette-lib-02-arcane-shield-hex-barrier`

- **Study** [Arcane shield hex barrier](vfx_palette/02_arcane_shield_hex_barrier.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) arcane indigo/cobalt/cyan/gold visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [913ad1c](https://github.com/gokayfem/glsl-studies/commit/913ad1cca33ddd114e77fb6083ac20e2c9250603)

#### Shader `vfx_palette-lib-04-arcane-ground-slam-sigil`

- **Study** [Arcane ground slam sigil](vfx_palette/04_arcane_ground_slam_sigil.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) arcane indigo/cobalt/cyan/gold visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [913ad1c](https://github.com/gokayfem/glsl-studies/commit/913ad1cca33ddd114e77fb6083ac20e2c9250603)

#### Shader `vfx_palette-lib-08-arcane-meteor-impact-dome`

- **Study** [Arcane meteor impact dome](vfx_palette/08_arcane_meteor_impact_dome.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) arcane indigo/cobalt/cyan/gold visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [913ad1c](https://github.com/gokayfem/glsl-studies/commit/913ad1cca33ddd114e77fb6083ac20e2c9250603)

#### Shader `vfx_palette-lib-10-arcane-portal-rift-vortex`

- **Study** [Arcane portal rift vortex](vfx_palette/10_arcane_portal_rift_vortex.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) arcane indigo/cobalt/cyan/gold visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [913ad1c](https://github.com/gokayfem/glsl-studies/commit/913ad1cca33ddd114e77fb6083ac20e2c9250603)

### Stylized multi-color game VFX

All 10 standalone shaders in this collection are 100% procedural GLSL ES 3.00 with zero external textures, meshes, or model weights. Non-bundled visual moodboard stills generated via ByteDance Seedream v4.5 (`fal.ai`) were used strictly as look-development references during authoring and are not distributed in this repository.

#### Shader `vfx_stylized-lib-01-crimson-oni-blade-cleave`

- **Study** [Crimson oni blade cleave](vfx_stylized/01_crimson_oni_blade_cleave.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) cel-shaded ink-outlined multi-color visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [f5bfb61](https://github.com/gokayfem/glsl-studies/commit/f5bfb61914e9eb20db411891d9414ac0b6b24b83)

#### Shader `vfx_stylized-lib-02-emerald-venom-acid-splash`

- **Study** [Emerald venom acid splash](vfx_stylized/02_emerald_venom_acid_splash.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) cel-shaded ink-outlined multi-color visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [f5bfb61](https://github.com/gokayfem/glsl-studies/commit/f5bfb61914e9eb20db411891d9414ac0b6b24b83)

#### Shader `vfx_stylized-lib-05-frost-teal-ice-nova-spikes`

- **Study** [Frost teal ice nova spikes](vfx_stylized/05_frost_teal_ice_nova_spikes.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) cel-shaded ink-outlined multi-color visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine)
- **First commit** [f5bfb61](https://github.com/gokayfem/glsl-studies/commit/f5bfb61914e9eb20db411891d9414ac0b6b24b83)

#### Shader `vfx_stylized-lib-09-jade-wind-tornado-ribbons`

- **Study** [Jade wind tornado ribbons](vfx_stylized/09_jade_wind_tornado_ribbons.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) cel-shaded ink-outlined multi-color visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [f5bfb61](https://github.com/gokayfem/glsl-studies/commit/f5bfb61914e9eb20db411891d9414ac0b6b24b83)

### Realistic physically-based VFX

The first 10 standalone shaders in this collection are 100% procedural GLSL ES 3.00 with zero external textures, meshes, or model weights; non-bundled visual moodboard stills generated via ByteDance Seedream v4.5 (`fal.ai`) were used strictly as look-development references for studies 01–10 and are not distributed in this repository. Study 11 (`11_bent_duct_smoke.glsl`) is 100% standalone procedural GLSL ES 3.00 authored directly from analytical fluid/optics principles.

#### Shader `vfx_realistic-lib-01-fuel-air-fireball-explosion`

- **Study** [Fuel air fireball explosion](vfx_realistic/01_fuel_air_fireball_explosion.glsl)
- **Method or model it implements** GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) photorealistic film/AAA VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [afde0bc](https://github.com/gokayfem/glsl-studies/commit/afde0bc34706372920956266f4f5a221d6676ed6)

#### Shader `vfx_realistic-lib-04-napalm-ground-fire-wall`

- **Study** [Napalm ground fire wall](vfx_realistic/04_napalm_ground_fire_wall.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Henyey–Greenstein scattering phase function (1941); Planck blackbody radiation color approximation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) photorealistic film/AAA VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [afde0bc](https://github.com/gokayfem/glsl-studies/commit/afde0bc34706372920956266f4f5a221d6676ed6)

#### Shader `vfx_realistic-lib-05-smoke-grenade-volumetric-plume`

- **Study** [Smoke grenade volumetric plume](vfx_realistic/05_smoke_grenade_volumetric_plume.glsl)
- **Method or model it implements** Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Henyey–Greenstein scattering phase function (1941)
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) photorealistic film/AAA VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [afde0bc](https://github.com/gokayfem/glsl-studies/commit/afde0bc34706372920956266f4f5a221d6676ed6)

#### Shader `vfx_realistic-lib-08-underwater-depth-charge-plume`

- **Study** [Underwater depth charge plume](vfx_realistic/08_underwater_depth_charge_plume.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Henyey–Greenstein scattering phase function (1941)
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) photorealistic film/AAA VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends)
- **First commit** [afde0bc](https://github.com/gokayfem/glsl-studies/commit/afde0bc34706372920956266f4f5a221d6676ed6)

### Choreographed animated game VFX

All 10 standalone shaders in this collection are 100% procedural GLSL ES 3.00 with zero external textures, meshes, or model weights. Non-bundled visual moodboard stills generated via ByteDance Seedream v4.5 (`fal.ai`) were used strictly as look-development references during authoring and are not distributed in this repository.

#### Shader `vfx_animated-lib-01-charge-and-release-energy-nova`

- **Study** [Charge and release energy nova](vfx_animated/01_charge_and_release_energy_nova.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) choreographed animated VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [f3d2025](https://github.com/gokayfem/glsl-studies/commit/f3d202565bdafe1d2f55f0a7d5ccaaec5251a05a)

#### Shader `vfx_animated-lib-03-propagating-flame-wave-corridor`

- **Study** [Propagating flame wave corridor](vfx_animated/03_propagating_flame_wave_corridor.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) choreographed animated VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Jorge Jimenez, Interleaved Gradient Noise](THIRD_PARTY_NOTICES.md#jorge-jimenez--interleaved-gradient-noise)
- **First commit** [f3d2025](https://github.com/gokayfem/glsl-studies/commit/f3d202565bdafe1d2f55f0a7d5ccaaec5251a05a)

#### Shader `vfx_animated-lib-06-rising-phoenix-wing-flare`

- **Study** [Rising phoenix wing flare](vfx_animated/06_rising_phoenix_wing_flare.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation; Planck blackbody radiation color approximation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) choreographed animated VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [f3d2025](https://github.com/gokayfem/glsl-studies/commit/f3d202565bdafe1d2f55f0a7d5ccaaec5251a05a)

#### Shader `vfx_animated-lib-08-spiraling-water-dragon-vortex`

- **Study** [Spiraling water dragon vortex](vfx_animated/08_spiraling_water_dragon_vortex.glsl)
- **Method or model it implements** Schlick Fresnel reflectance (1994); Beer–Lambert volumetric absorption/attenuation
- **Look reference** Non-bundled ByteDance Seedream v4.5 (`fal.ai`) choreographed animated VFX visual moodboard reference (zero generated assets included in repository)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, distance formulation](#distance-formulas) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [f3d2025](https://github.com/gokayfem/glsl-studies/commit/f3d202565bdafe1d2f55f0a7d5ccaaec5251a05a)

## Supporting GLSL files

Shared functions, renderer stages, examples and numerical checks have their own source records.

#### Shader `common-wind`

- **GLSL source** [common/wind.glsl](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/common/wind.glsl)
- **Contribution and references** Shared damped-spring wind response and instance deformation. Leaf flutter observations by Tadrist, Julio, Saudreau and de Langre, and leaf reconfiguration measurements by Steven Vogel. [Wind model](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/common/WIND.md) · [Research notes](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/leaves/GINKGO_WIND.md)
- **First commit** [525e9b9](https://github.com/gokayfem/glsl-studies/commit/525e9b91d3439555e534dc7b478fb55ed7b3306e)

#### Shader `interfaces-lib-00-common`

- **GLSL source** [interfaces/lib/00_common.glsl](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/interfaces/lib/00_common.glsl)
- **Contribution and references** Vessel and medium queries. The wall-meniscus profile uses the linearized model described by John W. M. Bush. [Interfacial phenomena and implementation notes](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/interfaces/README.md#optical-assumptions) · [Inigo Quilez, distance formulation](#distance-formulas)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

#### Shader `materials-lib-00-common`

- **GLSL source** [materials/lib/00_common.glsl](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/materials/lib/00_common.glsl)
- **Contribution and references** Hash by David Hoskins. Voronoi border distance, smooth minimum and distance primitives after Inigo Quilez. The project computes noise gradients by differentiating lattice interpolation. Bias and gain after Christophe Schlick. [Function credits](#code-adapted-from-published-snippets) · [Methods](#methods-shared-by-several-studies)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `sculpt-lib-00-common`

- **GLSL source** [sculpt/lib/00_common.glsl](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/sculpt/lib/00_common.glsl)
- **Contribution and references** Hash by David Hoskins. Voronoi border distance, smooth minimum and distance primitives after Inigo Quilez. The project computes noise gradients by differentiating lattice interpolation. Bias and gain after Christophe Schlick. [Function credits](#code-adapted-from-published-snippets) · [Methods](#methods-shared-by-several-studies)
- **First commit** [9371b5e](https://github.com/gokayfem/glsl-studies/commit/9371b5ef93e4b686ae6bb4f07c16c1de0ab9d7b8)

#### Shader `volumes-lib-00-common`

- **GLSL source** [volumes/lib/00_common.glsl](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/volumes/lib/00_common.glsl)
- **Contribution and references** Shared Beer–Lambert transmittance, Henyey–Greenstein phase, density noise and light helpers. [Volume transport and references](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/volumes/README.md#transport-in-studies-0110)
- **First commit** [fca1578](https://github.com/gokayfem/glsl-studies/commit/fca157879abeb3cb34c917a8ed733c96f5f321ac)

### Animal studies 14–18

#### Shader `animal-lib-16-chiton-overlapping-plates`

- **Study** [Chiton overlapping plates](animal/16_chiton_overlapping_plates.glsl)
- **Feature and reference** Polyplacophoran lined chiton (*Tonicella lineata*–inspired) arching over a dark wet coastal basalt cobble with coralline specks, displaying eight tightly imbricated calcareous shell valves (radially ribbed semicircular head valve, six tripartite intermediate valves with pointed posterior beaks, raised beaded triangular lateral areas, commarginal chevron growth terraces, longitudinal pleural micro-grooves, microscopic aesthete sensory pits, tapered anterior tuck margins, and pale sliding articulamentum laminae, plus mucronate tail valve) encircled 360° by a dark olive-espresso banded muscular perinotum girdle shingled with imbricated oval calcareous scales. Seamless 3.0s crawling flexion wave (`uTime`) and increased dorsal arch curl (`uOpen`).
  - Enrico Schwabe, *"Illustrated summary of chiton terminology (Mollusca, Polyplacophora)"*, *Spixiana* 33(2): 171–194, 2010 (standardized valve division into jugal, pleural, and raised triangular lateral areas, tegmentum/articulamentum layers, sutural laminae, and perinotum girdle armature).
  - J. M. Baxter and A. M. Jones, *"Valve structure and growth in the chiton Lepidochitona cinereus (Polyplacophora: Ischnochitonidae)"*, *Journal of the Marine Biological Association of the United Kingdom* 61(1): 65–78, 1981, [doi:10.1017/S0025315400045914](https://doi.org/10.1017/S0025315400045914) (multi-layered valve overlap, commarginal growth lines, aesthete pores, and articulamentum shelf structure).
- **Method or model it implements** Conformal spine-curve rigid valve articulation with pitch-tilted anterior bevel tuck ensuring seamless shingle overlap across all 8 plates; center-first 3-plate evaluation; jittered imbricated oval shingle-scale girdle displacement; domain-warped chevron zigzag tegmentum banding; GGX microfacet specular (`D_GGX`, `G_SchlickGGX`) with natural satin shell clearcoat; Schlick Fresnel (`F_Schlick`); 2-tap rotated supersampling.
- **Local helper or formula** `hash13` ([David Hoskins, Hash without Sine](https://www.shadertoy.com/view/4djSRW), MIT); `smin`, `smax`, `sdEllipsoid`, `calcNormalHero`, and `calcSoftShadow` ([Inigo Quilez](https://iquilezles.org/articles/distfunctions/), MIT); `acesToneMap` ([Krzysztof Narkowicz](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/), CC0).
- **First commit** [bb8bbb6](https://github.com/gokayfem/glsl-studies/commit/bb8bbb6c83dd9cf08be033947417f8bfc67f9937)

#### Shader `animal-lib-17-barnacle-operculum-and-cirri`

- **Study** [Barnacle operculum and cirri](animal/17_barnacle_operculum_and_cirri.glsl)
- **Feature and reference** Monumental six-plate calcareous acorn barnacle (*Megabalanus* / *Balanus* mural architecture with fluted rose-violet striped paries and recessed finely-striated triangular radii wedges) anchored on dark intertidal coastal basalt, spotlighting its four-plate articulated operculum (terraced anterior scuta and sharply beaked posterior terga divided by an S-curved tergoscutal suture and lined with thin finely-ruffled wine-burgundy tergoscutal mantle flaps) hinging open at the crater rim to cast a paired fan of ten curved, segmented chestnut-amber biramous cirri fringed with delicate forward-swept translucent golden setae. Seamless 3.0s rhythmic cirral capture stroke (`uTime`) and wider opercular opening (`uOpen`).
  - Lena M. Hindenberg, Stanislav N. Gorb and Sebastian Büsse, *"Functional morphology of cirri in the barnacle Amphibalanus improvisus (Crustacea: Balanidae)"*, *Journal of Morphology* 283(11): 1439–1450, 2022, [doi:10.1002/jmor.21517](https://doi.org/10.1002/jmor.21517) (podomere segmentation, paired setal comb geometry, and cirral curling kinematics).
  - Kristian Maar, Uri Shavit, Anders Andersen and Thomas Kiørboe, *"The fluid dynamics of barnacle feeding"*, *Journal of Experimental Biology* 227(2): jeb246541, 2024, [doi:10.1242/jeb.246541](https://doi.org/10.1242/jeb.246541) (rhythmic cirral casting stroke and low-deformation capture basket mechanics).
- **Method or model it implements** 6-plate polar parietal wall SDF with height-tapered triangular radii wedges; hinged bilateral 4-plate operculum (`rot2` pivot around crater orifice hinge) with distinct scutal/tergal concentric growth laminae and S-curved tergoscutal suture; smooth trigonometric circular-spiral multi-segment cirral spline (`cirrusCurve`) with mahogany podomere ring modulation and continuous concave-frame forward-swept setae fringe; shading-space gradient micro-bump on the basalt ledge; GGX microfacet specular (`D_GGX`, `G_SchlickGGX`); Schlick Fresnel (`F_Schlick`); backlit chitinous translucency; 2-tap rotated supersampling.
- **Local helper or formula** `hash13` ([David Hoskins, Hash without Sine](https://www.shadertoy.com/view/4djSRW), MIT); `smin`, `smax`, `sdEllipsoid`, `sdCapsuleT`, `calcNormalHero`, and `calcSoftShadow` ([Inigo Quilez](https://iquilezles.org/articles/distfunctions/), MIT); `acesToneMap` ([Krzysztof Narkowicz](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/), CC0).
- **First commit** [bb8bbb6](https://github.com/gokayfem/glsl-studies/commit/bb8bbb6c83dd9cf08be033947417f8bfc67f9937)

### Ceramics studies 11–15

#### Shader `ceramics-lib-12-crystalline-zinc-silicate-glaze-fans`

- **Study** [Crystalline zinc silicate glaze fans](ceramics/12_crystalline_zinc_silicate_glaze_fans.glsl)
- **Method or model it implements** Periodic cylindrical Voronoi/Worley crystal-impingement growth fields (Voronoi 1908; Worley 1996); radiating willemite ($\text{Zn}_2\text{SiO}_4$) acicular spherulite & twin-fan sheaves with concentric kiln thermal-hold rings and refracted subsurface crystal parallax; anisotropic GGX microfacet specular aligned to radial crystal needle tangents (Trowbridge–Reitz 1975; Walter et al. 2007; Burley 2012) plus isotropic vitreous clearcoat; Schlick Fresnel reflectance (1994); Beer–Lambert volumetric optical absorption in fluid cobalt-teal glaze
- **Look reference** Studio high-fire zinc-silicate macro-crystalline porcelain bud vase and kiln catch saucer specimen reference (pure procedural, no bundled external reference assets)
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) (`hash12`, `hash22`) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) (`acesToneMap`) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) (`smin`, `smax`) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) (`calcNormal`)
- **First commit** [7ea481c](https://github.com/gokayfem/glsl-studies/commit/7ea481ca6b779624f6bc56d1e3cd63e1f9f3af34)

### Food studies 11–15

#### Shader `food-lib-13-blood-orange-juice-vesicles`

- **Study** [Blood orange juice vesicles](food/13_blood_orange_juice_vesicles.glsl)
- **Method or model it implements** Hesperidium 10-carpel radial cross-section SDF with chevron-sheared anisotropic 2D Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996) modeling turgid spindle-shaped juice vesicles, papery radial septa, fibrous ivory albedo pith, and 3D Voronoi oil-gland flavedo dimples; variegated anthocyanin ruby-to-tangerine pigment distribution; GGX microfacet specular + wet meniscus clearcoat (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); Beer–Lambert-inspired stained-glass subsurface translucency
- **Look reference** Culinary macro-photography of Moro/Tarocco *Citrus × sinensis* (blood orange) equatorial cross-section and backlit crescent slices
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) (`hash12`, `hash13`, `hash22`, `hash33`) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) (`acesFilm`) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) (`smin`, `smax`) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) (`calcNormal`)
- **First commit** [c4ae4cb](https://github.com/gokayfem/glsl-studies/commit/c4ae4cb3552db9ecf39ed3ba8654240374a00f0d)

#### Shader `food-lib-15-red-cabbage-folded-section`

- **Study** [Red cabbage folded section](food/15_red_cabbage_folded_section.glsl)
- **Method or model it implements** Seamless integer-turn phyllotactic spiral lamination field warped by two-stage nested fractal Brownian motion buckling (`fbm3`) around a tapered meristematic core stalk, carving true 3D inter-leaf air crevices and modeling triple-banded aubergine/magenta/ivory leaf cross-sections with thickened basal white petioles and cupped waxy blue-bloom outer dome leaves; GGX microfacet specular + crisp cut-sap clearcoat (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994); epicuticular slate-blue wax sheen and anthocyanin magenta subsurface scatter
- **Look reference** Culinary & botanical macro-photography of halved *Brassica oleracea* var. *capitata* f. *rubra* (red cabbage) cross-sections
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) (`hash13`) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) (`acesFilm`) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) (`smin`, `smax`) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) (`calcNormal`)
- **First commit** [c4ae4cb](https://github.com/gokayfem/glsl-studies/commit/c4ae4cb3552db9ecf39ed3ba8654240374a00f0d)

### Granular studies 11–15

#### Shader `granular-lib-14-magnetic-iron-filing-chains`

- **Study** [Magnetic iron filing chains](granular/14_magnetic_iron_filing_chains.glsl)
- **Method or model it implements** Analytical 3D two-pole magnetic dipole field $\mathbf{B}(\mathbf{p}) = \mathbf{B}_+(\mathbf{p}) - \mathbf{B}_-(\mathbf{p})$ and planar dipole streamfunction $\psi$ driving three structural regimes: multi-shell open 3D dipole arch chains spanning the inter-pole gap, spherical-grid bristling radial pole crowns aligned with $\hat{\mathbf{B}}(\mathbf{p})$, and outer capsule-clustered surface filings aligned tangent to $\mathbf{B}_{xz}$ (de Gennes & Pincus, *"Pair Correlations in a Ferromagnetic Colloid"*, *Physik der kondensierten Materie* 11, 1970; classical dipolar ferromagnetic granular chaining); 3D Voronoi/Worley crystalline angular iron-shaving micro-facets with `fwidth`-filtered metallic glints (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994)
- **Look reference** Laboratory bar/twin-pole magnet iron-filing field-line and dipolar chain self-assembly demonstrations
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, box and capped-cylinder distance functions](THIRD_PARTY_NOTICES.md#inigo-quilez--box-and-capped-cylinder-distance-functions) · [Inigo Quilez, distance formulation (capsule)](https://iquilezles.org/articles/distfunctions/) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/)
- **First commit** [9194277](https://github.com/gokayfem/glsl-studies/commit/91942772c7b0c529eeb292864aa5a64f4c9e71f7)

### Ice studies 12–16

#### Shader `ice-lib-13-frozen-methane-bubble-stacks`

- **Study** [Frozen methane bubble stacks](ice/13_frozen_methane_bubble_stacks.glsl)
- **Feature and reference** Vertical columns of buoyancy-flattened oblate methane (`CH4`) ebullition discs trapped sequentially during downward freezing of crystal-clear black lake ice, with smaller older discs near the top, wider flattened discs with radial freeze-front crystal striations deeper down, internal thermal contraction cleavage cracks, and active benthic bubbles rising beneath the freeze front. Katey M. Walter Anthony et al., *"Estimating methane emissions from northern lakes using ice-bubble surveys"*, *Limnology and Oceanography: Methods*, 8, 592–609 (2010), [DOI: 10.4319/lom.2010.8.0592](https://doi.org/10.4319/lom.2010.8.0592); Samuel Greene et al., *"Modeling the evolution of methane bubble storage in seasonal lake ice"*, *Biogeosciences*, 11, 6791–6806 (2014), [DOI: 10.5194/bg-11-6791-2014](https://doi.org/10.5194/bg-11-6791-2014); Martin Wik et al., *"Bubbles trapped in Arctic lake ice: Potential implications for methane emissions"*, *JGR: Biogeosciences*, 116, G03044 (2011), [DOI: 10.1029/2011JG001761](https://doi.org/10.1029/2011JG001761)
- **Method or model it implements** Snell refraction (`IOR = 1.31`) at the wind-scoured black-ice top surface with exact unpolarized dielectric Fresnel (`fresnelDielectric`) and crisp ice-to-gas total internal reflection (TIR) equator meniscus halos, 16 stratified oblate ellipsoid vent columns featuring radial freeze-front ceiling striations and inter-tier stack shadowing, adaptive-stepped razor-sharp internal thermal cleavage fractures with conchoidal glints, Beer–Lambert glacial ice absorption along both camera and refracted sunlight paths, crisp wind-sculpted sastrugi frost wisps, GGX specular (Trowbridge–Reitz 1975; Walter et al. 2007), and seamless 3.0 s rising unfrozen benthic bubbles docking at the ice bottom.
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) (`hash11`, `hash21`, `hash22`, `hash31`) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) (`smin`) · [Inigo Quilez, ellipsoid distance bound](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid) (`sdEllipsoid`) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) (`calcBubbleNormal`) · [Krzysztof Narkowicz, ACES filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) (`acesFilm`)
- **First commit** [b6f1f90](https://github.com/gokayfem/glsl-studies/commit/b6f1f903ee56921809722e10ac4dcc758084f186)

### Metals studies 11–15

#### Shader `metals-lib-14-forged-layered-damascus-billet`

- **Study** [Forged layered damascus billet](metals/14_forged_layered_damascus_billet.glsl)
- **Method or model it implements** Volumetric 3D forge-welded lamination field (alternating high-carbon 1095 and nickel-bearing 15N20 steel distorted by ladder-die waves, Worley/Voronoi staggered raindrop punch displacements, and domain-warped plastic forging flow); differential ferric-chloride acid-etch micro-step topography with projected 3D gradient shoulder normals and micro-pitted matte obsidian-charcoal 1095 valleys; smooth-max overlapping spherical ball-peen hammered brut-de-forge magnetite-scale heel; Voronoi/Worley cellular fields (Voronoi 1908; Worley 1996); GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007); Schlick Fresnel reflectance (1994)
- **Look reference** Pattern-welded raindrop/ladder Damascus bladesmith billets with ground primary bevel, spine fuller, and forged magnetite heel
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) (`hash12`, `hash22`, `hash13`) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) (`acesToneMap`) · [Inigo Quilez, distance formulation](#distance-formulas) (`sdRoundBox`) · [Inigo Quilez, quadratic distance blend](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) (`smin`, `smax`) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) (`calcNormalHero`)
- **First commit** [0c3bedc](https://github.com/gokayfem/glsl-studies/commit/0c3bedc4198bef1eabf1ffa8116f2b20da2af5bc)

### Minerals studies 15–19

#### Shader `minerals-lib-15-botryoidal-malachite-shell-cutaway`

- **Study** [Botryoidal malachite shell cutaway](minerals/15_botryoidal_malachite_shell_cutaway.glsl)
- **Feature and reference** A coalesced 20-lobe mammillary malachite shell ($\text{Cu}_2\text{CO}_3(\text{OH})_2$) with secondary micro-botryoidal dome blisters growing over a brecciated dark limonite-goethite core threaded by chrysocolla and emerald malachite feeder veinlets, opened by a beveled museum wedge cutaway. Weighted-Voronoi growth-front accretion produces sharp Liesegang concentric bands and polygonal impingement cusps, while multi-scale radiating acicular crystal sprays drive anisotropic silky chatoyancy across the polished cut faces and a deep velvet grazing sheen across the uncut domes. [Mindat.org, Malachite (`min-2550`)](https://www.mindat.org/min-2550.html)
- **Method or model it implements** Weighted-Voronoi spherical growth-front competition (`evalMalachiteGrowth`); Kajiya and Kay, "Rendering Fur with Three Dimensional Textures", SIGGRAPH 1989 (anisotropic radial acicular chatoyancy); Trowbridge–Reitz / Walter–Smith GGX microfacet specular (`ggxSpec`); Oren–Nayar rough diffuse (`orenNayar`); Schlick Fresnel clearcoat ($n \approx 1.80$, $F_0 = 0.082$).
- **Local helper or formula** `hash12`, `hash13` ([David Hoskins, "Hash without Sine", Shadertoy 4djSRW](https://www.shadertoy.com/view/4djSRW)); `smin`, `smax` ([Inigo Quilez, "Smooth minimum"](https://iquilezles.org/articles/smin/)); `calcNormal` unit-sign tetrahedral SDF gradient ([Inigo Quilez, "Normals for an SDF"](https://iquilezles.org/articles/normalsSDF/)); `acesToneMap` ([Krzysztof Narkowicz, "ACES Filmic Tone Mapping Curve"](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/)).
- **First commit** [e786400](https://github.com/gokayfem/glsl-studies/commit/e7864006d7dc2a471cd39312417ed0fe840aa948)

#### Shader `minerals-lib-18-tourmaline-watermelon-zoning`

- **Study** [Tourmaline watermelon zoning](minerals/18_tourmaline_watermelon_zoning.glsl)
- **Feature and reference** A trigonal elbaite tourmaline museum display pairing a grounded, tilted polished basal watermelon slice with a vertically striated upright companion prism rooted in bladed albite/cleavelandite matrix flecked with sparkling lilac lepidolite mica. Strictly convex rounded-triangular `{10-10}` / `{11-20}` crystallographic zoning progresses from a deep manganese-rich rubellite crimson core through a clear achroite collar and thin golden-olive elbaite transition into an iron-rich verdelite bottle-emerald outer rind, with sharp trigonal phantom planes, gleaming 3D healed fracture cleavage veils (trichites), and a distance-defocused transmitted crimson-and-emerald caustic inside the slice's shadow. [Mindat.org, Elbaite (`min-1364`)](https://www.mindat.org/min-1364.html) · [Gemological Institute of America (GIA), Tourmaline](https://www.gia.edu/tourmaline)
- **Method or model it implements** Strictly convex trigonal-hexagonal prism SDF with vertical $c$-axis striations (`sdTourmalineCrossSection`); Snell's law refraction ($n = 1.63$, $F_0 = 0.057$) with rear-face exit refraction and total internal reflection; volumetric Beer–Lambert spectral transmission with crystallographic $c$-axis pleochroism (`evalWatermelonZone`, `shadeTourmalineGem`); shadow-constrained distance-defocused caustic projection; GGX microfacet specular (`ggxSpec`) and Oren–Nayar matrix diffuse (`orenNayar`).
- **Local helper or formula** `hash12`, `hash13` ([David Hoskins, "Hash without Sine", Shadertoy 4djSRW](https://www.shadertoy.com/view/4djSRW)); `smin`, `smax` ([Inigo Quilez, "Smooth minimum"](https://iquilezles.org/articles/smin/)); `calcNormal` unit-sign tetrahedral SDF gradient ([Inigo Quilez, "Normals for an SDF"](https://iquilezles.org/articles/normalsSDF/)); `acesToneMap` ([Krzysztof Narkowicz, "ACES Filmic Tone Mapping Curve"](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/)).
- **First commit** [e786400](https://github.com/gokayfem/glsl-studies/commit/e7864006d7dc2a471cd39312417ed0fe840aa948)

### Optics studies 12–16

#### Shader `optics-lib-12-axicon-annular-focus`

- **Study**: [Axicon annular focus](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/optics/lib/12_axicon_annular_focus.glsl) (`previews/optics/12_axicon_annular_focus.jpg`)
- **Feature and method**: A collimated 515 nm teal-cyan beam from a finned anodized collimator snout enters a plano-conical crown/fused-silica axicon (`n = 1.52`, cone angle `α ≈ 25.9°`, exact Snell deflection `β ≈ 15.7°`) held in a diamond-knurled black-anodized optical cell with a spanner-slotted brass retaining lip on a graduated dovetail bench rail. Ray-marched glass refraction with AR-tinted Fresnel reflections, smooth internal Rayleigh scattering, and up to two internal reflections pairs with a solid-clamped 64-step volumetric beam march modeling the converging conical skirt, the razor-narrow axial $J_0^2$ Bessel line-focus needle, and the dark-cored expanding hollow annular shell projecting a crisp ring with diffraction side-lobes onto a sliding ceramic reticle card fitted with a stainless vernier scale pointer. Smooth 3.0-second axial carriage travel (`uTime`) expands and contracts the projected ring against the calibrated reticle; `uOpen` opens a top-front inspection cutaway in the retaining mount.
- **Verified sources**:
  - J. H. McLeod, *The Axicon: A New Type of Optical Element*, Journal of the Optical Society of America 44(8), 592–597 (1954): [Optica Publishing Group / DOI](https://doi.org/10.1364/JOSA.44.000592)
  - R. Paschotta, RP Photonics Encyclopedia, *Axicons*: [rp-photonics.com/axicons.html](https://www.rp-photonics.com/axicons.html)
  - Wikipedia, *Axicon*: [en.wikipedia.org/wiki/Axicon](https://en.wikipedia.org/wiki/Axicon)
- **Local helpers / adapted snippets**:
  - Inigo Quilez — box and capped-cylinder SDF primitives (`sdBox`, `sdCylinderX`, `sdCylinderY`) and 4-tap unit-sign tetrahedral gradient (`calcNormal`, `calcGlassNormal`).
  - Krzysztof Narkowicz — five-coefficient ACES filmic tonemapping fit (`acesFilm`).
- **First commit** [f893d68](https://github.com/gokayfem/glsl-studies/commit/f893d68e3314595126103251fec3a9a33c604491)

#### Shader `optics-lib-13-newton-rings-air-wedge`

- **Study**: [Newton rings air wedge](optics/13_newton_rings_air_wedge.glsl) (`previews/optics/13_newton_rings_air_wedge.jpg`)
- **Feature and method**: A beveled plano-convex crown glass lens (`n = 1.517`) is clamped over a dark-backed obsidian optical flat inside an open-sided black-anodized and brushed-brass three-screw micrometer compression frame with engraved radial degree ticks, exposing the stacked glass edge and perimeter air-wedge seam. Refracted rays traverse the glass plate into the radially quadratic air wedge $t(r) = t_0 + k r^2$ and evaluate 15-wavelength dark-field spectral thin-film interference (`410–670 nm`) incorporating the $\pi$ phase shift at the air-to-glass lower boundary, yielding the iconic dark central contact spot, radially compressing ($r_m \propto \sqrt{m}$) Newton's-scale white-light fringes, subtle N-BK7 rim caustic tint, and a dual-surface oblique overhead softbox reflection sweeping across the polished planar top face. Smooth 3.0-second micrometer preload modulation (`uTime`) shifts the air gap and rotates the three knurled brass thumbscrews so the rings breathe dynamically; `uOpen` lifts the gap and blends toward high-contrast monochromatic Sodium-D (`589.3 nm`) fringes.
- **Verified sources**:
  - Boston University Physics (Andrew Duffy), *PY106: Interference* (thin-film phase shifts and Newton's rings geometry): [physics.bu.edu/~duffy/PY106/Interference.html](https://physics.bu.edu/~duffy/PY106/Interference.html)
  - Wikipedia, *Newton's rings*: [en.wikipedia.org/wiki/Newton%27s_rings](https://en.wikipedia.org/wiki/Newton%27s_rings)
  - Wikipedia, *Thin-film interference*: [en.wikipedia.org/wiki/Thin-film_interference](https://en.wikipedia.org/wiki/Thin-film_interference)
- **Local helpers / adapted snippets**:
  - Inigo Quilez — box and capped-cylinder SDF primitives (`sdBox`, `sdCylinderY`) and 4-tap unit-sign tetrahedral gradient (`calcNormal`).
  - Krzysztof Narkowicz — five-coefficient ACES filmic tonemapping fit (`acesFilm`).
- **First commit** [f893d68](https://github.com/gokayfem/glsl-studies/commit/f893d68e3314595126103251fec3a9a33c604491)

#### Shader `optics-lib-14-fiber-optic-bundle-image-relay`

- **Study**: [Fiber optic bundle image relay](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/optics/lib/14_fiber_optic_bundle_image_relay.glsl) (`previews/optics/14_fiber_optic_bundle_image_relay.jpg`)
- **Feature and method**: A curved, 1.28× magnifying coherent fused glass-fiber image conduit sweeps upward at 55° from a backlit laboratory resolution target stage on the optical bench to an elevated, 45°-beveled polished output endface, supported mid-span by a black-anodized clamp collar cantilevered from an external bench post. Every point on the polished output face snaps to its enclosing hexagonal fiber lattice cell (`hexFiberLattice`) and samples the input bench target at the identical normalized cross-section coordinate (`R_IN -> R_OUT`), reproducing zero-parallax coherent TIR image transfer with discrete circular high-index cores (including radial mode/ring profiles), low-index cladding rings, jet-black EMA (Extra-Mural Absorber) interstitial webbing, NA angular rolloff, occasional dead fibers, an oblique optically-flat glass softbox reflection, and silky high-gloss longitudinal micro-fiber striations with faint outer-rim guided light along the curved glass body. A rotating calibration arrow, 3-bar resolution target, and outer registration arcs (`uTime`, 3.0s loop) move in lockstep on both the exposed bench stage and the relayed output face; `uOpen` splits open the upper clamp collar cap.
- **Verified sources**:
  - N. S. Kapany, *Fiber Optics. V. Light Leakage due to Frustrated Total Reflection*, Journal of the Optical Society of America 49(8), 770–778 (1959): [Optica Publishing Group / DOI](https://doi.org/10.1364/JOSA.49.000770)
  - R. Paschotta, RP Photonics Encyclopedia, *Optical Fibers*: [rp-photonics.com/fibers.html](https://www.rp-photonics.com/fibers.html)
  - Wikipedia, *Optical fiber bundle*: [en.wikipedia.org/wiki/Optical_fiber_bundle](https://en.wikipedia.org/wiki/Optical_fiber_bundle)
- **Local helpers / adapted snippets**:
  - Inigo Quilez — box and capped-cylinder SDF primitives (`sdBox`, `sdCylinderY`) and 4-tap unit-sign tetrahedral gradient (`calcNormal`).
  - Krzysztof Narkowicz — five-coefficient ACES filmic tonemapping fit (`acesFilm`).
- **First commit** [f893d68](https://github.com/gokayfem/glsl-studies/commit/f893d68e3314595126103251fec3a9a33c604491)

#### Shader `optics-lib-15-quadrant-split-image-focusing-screen`

- **Study**: [Quadrant split image focusing screen](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/optics/lib/15_quadrant_split_image_focusing_screen.glsl) (`previews/optics/15_quadrant_split_image_focusing_screen.jpg`)
- **Feature and method**: An SLR precision multi-zone glass focusing screen rests in an elevated black-anodized viewfinder carriage with spring-leaf brushed-brass retaining clips, slotted brass screws, a lifting tab, and a rotating knurled brass focus micrometer drum casting grounded shadows onto a backlit calibration target card below. Three distinct concentric optical zones are modeled in 3D relief and refracted optics: (1) a central four-quadrant opposing split-image rangefinder prism (`r < 0.275`) whose four tilted glass wedges carry subtle opposing facet glazes and shear vertical dark/vermilion bars horizontally and horizontal dark/cobalt bars vertically in proportion to optical defocus; (2) a surrounding annular microprism collar (`0.275 < r < 0.415`) of four-sided pyramid micro-facets that shatter defocused edges into shimmering diamond facets; and (3) an outer frosted ground-glass field with concentric Fresnel condenser grooves catching directional bow-tie specular sheen, engraved SLR crop brackets, and analytic defocus MTF softening. A seamless 3.0-second focus sweep (`uTime`) rotates the brass micrometer drum and brings the four sheared quadrants cleanly into alignment; `uOpen` opens a front-right bezel cutaway exposing the glass slab thickness.
- **Verified sources**:
  - Wikipedia, *Focusing screen* (split-image rangefinder prisms, microprism collar, Fresnel field lens, and matte ground glass): [en.wikipedia.org/wiki/Focusing_screen](https://en.wikipedia.org/wiki/Focusing_screen)
- **Local helpers / adapted snippets**:
  - Inigo Quilez — box and capped-cylinder SDF primitives (`sdBox`, `sdCylinderX`, `sdCylinderY`) and 4-tap unit-sign tetrahedral gradient (`calcNormal`).
  - Krzysztof Narkowicz — five-coefficient ACES filmic tonemapping fit (`acesFilm`).
- **First commit** [f893d68](https://github.com/gokayfem/glsl-studies/commit/f893d68e3314595126103251fec3a9a33c604491)

#### Shader `optics-lib-16-cat-eye-bead-retroreflector`

- **Study**: [Cat eye bead retroreflector](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/optics/lib/16_cat_eye_bead_retroreflector.glsl) (`previews/optics/16_cat_eye_bead_retroreflector.jpg`)
- **Feature and method**: A precision optical goniometer with a graduated brass rotary vernier base and exposed right-side knurled brass tilt-angle lock knob holds an obliquely tilted test plaque (`~41°` normal elevation) featuring a plain flat aluminum mirror control strip on the left beside a hexagonal-packed bed of high-refractive-index barium-titanate glass microspheres (`n_G = 1.93`, RGB-dispersed across `n_R = 1.875`, `n_B = 1.995`) partially embedded in gleaming concave vapor-deposited silver mirror sockets, crossed by a diagonal amber-gold clearcoat stripe. Rays entering the active swatch run an exact 3×3 hexagonal-neighborhood analytical ray-sphere intersection and trace full three-bounce sphere optics (air→glass Snell entry refraction, interior chord traversal, rear concave aluminum mirror reflection, second chord traversal, and glass→air exit refraction), resolving a suspended internal cat's-eye focal pupil, chromatically dispersed spherical-aberration ring, dark crystal glass outer shell, and offset front-dome studio specular glint on every sphere. A scanning coaxial probe beam (`uTime`, 3.0s loop) sweeps across the tilted plaque: the flat reference mirror strip remains dark by reflecting light off-axis, while illuminated glass beads ignite from within; `uOpen` retracts the protective clearcoat overlay across the amber band.
- **Verified sources**:
  - R. Paschotta, RP Photonics Encyclopedia, *Retroreflectors* (cat's-eye and high-index spherical bead retroreflection): [rp-photonics.com/retroreflectors.html](https://www.rp-photonics.com/retroreflectors.html)
  - Wikipedia, *Retroreflector* (cat's-eye optical sphere retroreflectors and $n \approx 2$ focal condition): [en.wikipedia.org/wiki/Retroreflector](https://en.wikipedia.org/wiki/Retroreflector)
- **Local helpers / adapted snippets**:
  - Inigo Quilez — box and capped-cylinder SDF primitives (`sdBox`, `sdCylinderX`, `sdCylinderY`) and 4-tap unit-sign tetrahedral gradient (`calcNormal`).
  - Krzysztof Narkowicz — five-coefficient ACES filmic tonemapping fit (`acesFilm`).
- **First commit** [f893d68](https://github.com/gokayfem/glsl-studies/commit/f893d68e3314595126103251fec3a9a33c604491)

### Plants studies 18–22

#### Shader `plants-lib-19-venus-flytrap-interlocking-cilia`

- **Study** [Venus flytrap interlocking cilia](plants/19_venus_flytrap_interlocking_cilia.glsl)
- **Method or model it implements** Snap-buckling bilobed trap leaf on a winged petiole and tapered midrib keel: hinged kidney/D-shaped lobes with Gaussian curvature inversion from convex-cocked (`uOpen = 1.0`) to concave cage closure; half-pitch (`+0.5`) angular phase-offset marginal cilia (15 teeth per lobe, 3-sector neighborhood search) built from 3-segment flared conical root buttresses blended into a scalloped nectar rim and interdigitating without self-intersection; six tapered mechanosensory trigger hairs on a carmine-claret digestive lamina with radiating venation and gland stippling; GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007), Schlick Fresnel reflectance (1994), and Beer–Lambert subsurface translucency.
- **Look reference** *Dionaea muscipula* trap closure mechanics (elastic shell snap-buckling described by Forterre et al., *Nature*, 2005), flared interlocking marginal guard cilia, rolled allurement nectar zone, and triplet inner trigger trichomes in damp sphagnum-peat bog moss.
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blends](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, capsule distance primitives](https://iquilezles.org/articles/distfunctions/) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Inigo Quilez, clearance-to-travel soft shadow](https://iquilezles.org/articles/rmshadows/)
- **First commit** [acf87a8](https://github.com/gokayfem/glsl-studies/commit/acf87a81dfd441e37d6dd50f7fb4c30efaf42f99)

#### Shader `plants-lib-22-spiral-aloe-rosette`

- **Study** [Spiral aloe rosette](plants/22_spiral_aloe_rosette.glsl)
- **Method or model it implements** Pentastichous (5-ranked) logarithmic spiral phyllotaxis: 5 swirling parastichy arms × 15 ranks (75 leaves) evaluated with O(1) per-arm rank estimation; deltoid-lanceolate succulent blades with channeled adaxial face, V-keeled abaxial spine, organically scalloped margins with 2-cell continuous varied antrorse cartilaginous denticles, distal dorsal keel spines, and glossy dark-mahogany acuminate apical spines; epicuticular glaucous wax Fresnel bloom, GGX microfacet specular (Trowbridge–Reitz 1975; Walter et al. 2007), Schlick Fresnel (1994), and Beer–Lambert succulent margin subsurface translucency; angular 3-halfplane basalt scree substrate.
- **Look reference** *Aloe polyphylla* (Lesotho / Drakensberg spiral aloe) five-ranked spiral phyllotaxis, glaucous blue-green waxy epidermis, irregularly scalloped marginal denticles and dorsal keel spines, and dark alpine basalt scree habitat.
- **Local helper or formula** [David Hoskins, hash](THIRD_PARTY_NOTICES.md#david-hoskins--hash-without-sine) · [Krzysztof Narkowicz, filmic curve](THIRD_PARTY_NOTICES.md#krzysztof-narkowicz--aces-filmic-tone-mapping-curve) · [Inigo Quilez, quadratic distance blends](THIRD_PARTY_NOTICES.md#quadratic-distance-blends) · [Inigo Quilez, round cone distance primitive](THIRD_PARTY_NOTICES.md#round-cone-and-ellipsoid) · [Inigo Quilez, 2D triangle distance primitive](https://iquilezles.org/articles/distfunctions2d/) · [Inigo Quilez, tetrahedral SDF normal](https://iquilezles.org/articles/normalsSDF/) · [Inigo Quilez, clearance-to-travel soft shadow](https://iquilezles.org/articles/rmshadows/)
- **First commit** [acf87a8](https://github.com/gokayfem/glsl-studies/commit/acf87a81dfd441e37d6dd50f7fb4c30efaf42f99)

### Terrain studies 38–67

#### Shader `terrain-lib-54-sandstone-fin-windows`

- **Study** [Sandstone fin windows](terrain/54_sandstone_fin_windows.glsl)
- **Rendering method and controls** [Rock structure](https://github.com/gokayfem/glsl-studies/blob/1dd7db63d48a661fd8d94471dfb5574ec6803c52/terrain/README.md#rock-structure)
- **Attribution** Hash without Sine adapted from David Hoskins (MIT, https://www.shadertoy.com/view/4djSRW); polynomial smin/smax and tetrahedral SDF normals adapted from Inigo Quilez (MIT, https://iquilezles.org/); ACES fitted RRT/ODT transform by Stephen Hill, Baking Lab (MIT, https://github.com/TheRealMJP/BakingLab); parallel sandstone fin maze SDF, inclined resistant bedding relief, through-going arch window CSG with open daylight valley vista, inward SDF wall-thickness probe, and dual-sided diagnostics are original derivations.
- **First commit** [6c732af](https://github.com/gokayfem/glsl-studies/commit/6c732af12bbc486c8eed7cdd456f43202ebb10ef)

## Further reading

These publications provide additional context for the named studies.

| Study | Subject reference |
| --- | --- |
| Involute gear pair | Brian Dengel, KHK USA. Tooth contact along the line of action and the relationship between pitch and pressure angle. [Gear Mesh and Tooth Modifications](https://khkgears.us/media/bn2liunc/gear-solutions_khk_gear-mesh-and-tooth-modifications.pdf) |
| Flemish brick bond | Brick Industry Association. Figure 1 shows how headers and stretchers alternate within a course. [Technical Notes 30, Bonds and Patterns in Brickwork](https://www.gobrick.com/media/file/30-bonds-and-patterns-in-brickwork.pdf) |
| Pitting corrosion and fretting marks | Association for Materials Protection and Performance. Its illustrated guide compares localized cavities with wear at contacting surfaces. [Forms of Corrosion](https://www.ampp.org/technical-research/what-is-corrosion/forms-of-corrosion) |
| Kelvin ship wake | Marc Rabaud and Frédéric Moisy compare observed wake angles with the classical Kelvin wedge. [Ship Wakes: Kelvin or Mach Angle?](https://journals.aps.org/prl/abstract/10.1103/PhysRevLett.110.214503) |
| Windward rime and clear glaze | The World Meteorological Organization distinguishes rime, clear ice and glaze by the properties of the deposit. [International Cloud Atlas, Icing](https://cloudatlas.wmo.int/en/icing.html) |
| Pine cone opening | Étienne Reyssat and L. Mahadevan measure how a cone scale bends as it dries and wets. [Hygromorphs](https://pmc.ncbi.nlm.nih.gov/articles/PMC2838359/) |
| Compound-eye facets | Microscopy shows the packing of individual corneal lenses across the fruit fly eye. [Analysis of the corneal surface of Drosophila](https://pmc.ncbi.nlm.nih.gov/articles/PMC3141020/) |

## Studies 895–1000

These original animations use procedural geometry and shading. The subject and technique references below informed the studies. No external media are bundled in the shaders. See [third-party notices](THIRD_PARTY_NOTICES.md) for shared functions.

### Microscopic Life

- [897 · Gliding diatoms](microscopic/03_gliding_diatoms.glsl) — Slide patterned glass shells past each other, shifting focus between depths. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [899 · Red cells through a narrow bend](microscopic/05_red_cells_through_a_narrow_bend.glsl) — Fold a flexible disc through a constriction and let it recover downstream. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

- [900 · One cell becomes two](microscopic/06_one_cell_becomes_two.glsl) — Stretch a bright membrane, pinch it at the waist and separate the two bodies. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

- [905 · Tardigrade crossing moss](microscopic/11_tardigrade_crossing_moss.glsl) — Coordinate eight short legs as they grip and release a curved strand. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields. See [Nirody et al. on walking in Hypsibius exemplaris](https://pmc.ncbi.nlm.nih.gov/articles/PMC8536314/), [leg musculature in H. exemplaris](https://pmc.ncbi.nlm.nih.gov/articles/PMC6837179/), [Hypsibius claw asymmetry](https://www.tandfonline.com/doi/pdf/10.1080/03014223.1978.10428316#page=26).

### Collective Intelligence

- [906 · Fireflies finding a rhythm](collective/01_fireflies_finding_a_rhythm.glsl) — Start with scattered flashes and let nearby groups synchronize. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields. See [field observations](https://pmc.ncbi.nlm.nih.gov/articles/PMC8262802/), [swarm data](https://datadryad.org/dataset/doi%3A10.5061/dryad.2547d7wvn), [lantern anatomy](https://pmc.ncbi.nlm.nih.gov/articles/PMC3973271/), [Firefly Atlas key](https://www.fireflyatlas.org/wp-content/uploads/2024/05/Guide-to-Fireflies-of-the-Southwest_V1_2024.pdf).

- [910 · Bees choosing a landing spot](collective/05_bees_choosing_a_landing_spot.glsl) — Make each arrival occupy a place on a flower and redirect the next visitor. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields. See [COLOSS worker anatomy](https://www.apiservices.biz/documents/articles-en/standard_methods_for_apis_mellifera_anatomy_and_dissection.pdf), [North Dakota worker bee plate](https://www.ndda.nd.gov/sites/www/files/documents/files/AnatomyofaWorkerHoneyBee.pdf), [Evangelista and colleagues](https://pubmed.ncbi.nlm.nih.gov/20038660/).

- [914 · Penguin huddle in wind](collective/09_penguin_huddle_in_wind.glsl) — Let exposed birds shuffle inward as the wind shifts around the group. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields. See [Australian Antarctic Program](https://www.antarctica.gov.au/news/stations/mawson/2026/4-september/), [Antarctic Logistics & Expeditions crèche caption](https://antarctic-logistics.com/emperor-chick-creche/).

- [916 · Starling murmuration](collective/11_starling_murmuration.glsl) — Pass a turning wave through a flock so the silhouette folds and briefly darkens. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3. See [Cornell Lab of Ornithology](https://www.allaboutbirds.org/guide/european_starling/id), [Damping of waves of agitation in starling flocks](https://doi.org/10.1007/s00265-019-2734-4).

### Living Growth

- [917 · Bean seed breaking ground](growth/01_bean_seed_breaking_ground.glsl) — Split the coat, extend the root and lift the folded leaves through soil. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields.

- [921 · Poppy bud opening](growth/05_poppy_bud_opening.glsl) — Peel wrinkled petals out of a tight casing in staggered layers. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit.

- [925 · Ivy across a brick arch](growth/09_ivy_across_a_brick_arch.glsl) — Grow climbing stems through mortar channels and around projecting corners. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit.

- [927 · Pond lilies claiming open water](growth/11_pond_lilies_claiming_open_water.glsl) — Let new pads grow into gaps and stop at neighboring rims. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

### Animal Motion

- [931 · Dragonfly hovering](locomotion/04_dragonfly_hovering.glsl) — Change the phase between front and rear wings as the body banks. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3. See [British Dragonfly Society emperor profile](https://british-dragonflies.org.uk/species/emperor-dragonfly/), [Usherwood and Lehmann on hovering flight](https://pubmed.ncbi.nlm.nih.gov/17930724/).

- [934 · Trout holding in a current](locomotion/07_trout_holding_in_a_current.glsl) — Increase tail amplitude as the current rises and use fin corrections to hold position. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit. See [Michigan DNR trout identification](https://www.michigan.gov/dnr/-/media/Project/Websites/dnr/Documents/Education/Misc/ID-GL-Trout-Salmon.pdf), [Journal of Experimental Biology, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10984278/).

- [935 · Hummingbird braking at a flower](locomotion/08_hummingbird_braking_at_a_flower.glsl) — Tilt the wing stroke and fan the tail as the bird comes to a hover. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields. See [Cornell Lab identification guide](https://www.allaboutbirds.org/guide/Broad-billed_Hummingbird/id), [Active wing-pitching mechanism in hummingbird escape maneuvers](https://pubmed.ncbi.nlm.nih.gov/37567187/).

- [936 · Octopus arm reaching for a shell](locomotion/09_octopus_arm_reaching_for_a_shell.glsl) — Curl the tip around a shell while the rest of the arm shortens. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit. See [Octopus Suckers Identification Code](https://www.tandfonline.com/doi/full/10.1080/10236244.2013.856586), [Lessons for Robotics From the Control Architecture of the Octopus](https://pmc.ncbi.nlm.nih.gov/articles/PMC9339708/).

### Fluid Dynamics

- [939 · Ink stirred with a stylus](fluids/01_ink_stirred_with_a_stylus.glsl) — Drag through a dye cloud and watch the wake keep turning after release. Related helpers include Krzysztof Narkowicz’s ACES fit.

- [942 · Dense dye falling through water](fluids/04_dense_dye_falling_through_water.glsl) — Follow a heavy plume as the head rolls back into lobes. Related helpers include Krzysztof Narkowicz’s ACES fit.

- [945 · Viscous fingers in a narrow gap](fluids/07_viscous_fingers_in_a_narrow_gap.glsl) — Inject one color into another and split the advancing front into fingers. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields.

- [946 · Pouring honey onto a plate](fluids/08_pouring_honey_onto_a_plate.glsl) — Buckle a falling thread into a pile of coils that retain earlier loops. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

### Everyday Phenomena

- [950 · Tea leaves settling in a cup](everyday/01_tea_leaves_settling_in_a_cup.glsl) — Stop stirring and track specks gathering near the bottom center. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [951 · Toothpaste folding onto a brush](everyday/02_toothpaste_folding_onto_a_brush.glsl) — Lay a striped ribbon over bristles and lift the nozzle to form a point. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

- [958 · Soap bubble leaving a wand](everyday/09_soap_bubble_leaving_a_wand.glsl) — Stretch a film through a ring, pinch the neck and let the bubble wobble away. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit.

- [959 · An ice cube cracking in warm water](everyday/10_an_ice_cube_cracking_in_warm_water.glsl) — Branch a fracture through the cube and trap bright reflections along it. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields.

### Astronomical Phenomena

- [960 · Solar granulation](astronomy/01_solar_granulation.glsl) — Follow bright cells as they swell, divide and fade into dark lanes. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [963 · Comet rounding the Sun](astronomy/04_comet_rounding_the_sun.glsl) — Separate a curved dust tail from a straighter ion tail as the nucleus turns. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [968 · Supernova light echo](astronomy/09_supernova_light_echo.glsl) — Let a flash reveal successive slices through an uneven dust cloud. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [969 · Two galaxies passing](astronomy/10_two_galaxies_passing.glsl) — Pull long tidal tails from two star disks as their centers swing past each other. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

### Sound and Resonance

- [972 · Chladni plate](resonance/03_chladni_plate.glsl) — Sweep the frequency and let grains settle along quiet lines. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit.

- [973 · Two tuning forks beating](resonance/04_two_tuning_forks_beating.glsl) — Detune one fork slightly to reveal a slow pulse in the combined motion. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

- [975 · A singing wineglass](resonance/06_a_singing_wineglass.glsl) — Track a rotating oval deformation using reflections in the rim. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [979 · A drop on a vibrating bath](resonance/10_a_drop_on_a_vibrating_bath.glsl) — Time repeated bounces against the waves left by earlier impacts. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

### Time and Memory

- [981 · Warm handprint on a cold table](memory/02_warm_handprint_on_a_cold_table.glsl) — Lift a palm and watch the residual heat spread and fade. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [982 · Footsteps in deep carpet](memory/03_footsteps_in_deep_carpet.glsl) — Brush the pile in different directions and reveal earlier steps under grazing light. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

- [986 · Tree rings around an old wound](memory/07_tree_rings_around_an_old_wound.glsl) — Add annual growth layers that gradually close around a scar. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.

- [987 · A phosphor trace fading](memory/08_a_phosphor_trace_fading.glsl) — Draw a moving spot and compare the decay of its different colors. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3, Inigo Quilez’s distance fields.

### Coupled Phenomena

- [993 · A moth passing a candle](coupled/04_a_moth_passing_a_candle.glsl) — Deflect the flame with a wingbeat and let the changing light sweep across the table. Related helpers include David Hoskins’s Hash without Sine, Krzysztof Narkowicz’s ACES fit, Inigo Quilez’s distance fields. See [UW Extension on Hyles lineata](https://hort.extension.wisc.edu/articles/white-lined-sphinx-moth-hyles-lineata/), [Utah Outdoors](https://www.bryant.utahoutdoors.com/wildlife/insects/lepidoptera/white-lined-sphinx/index.shtml).

- [994 · A water strider turning](coupled/05_a_water_strider_turning.glsl) — Press dimples into the surface, push off and leave intersecting wavelets. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3. See [UBC Entomology, Gerridae](https://www.zoology.ubc.ca/entomology/main/Hemiptera/Gerridae/), [Hu, Chan and Bush, The hydrodynamics of water strider locomotion](https://math.mit.edu/sites/bush/wp-content/uploads/2012/11/nature03.pdf).

- [995 · A burrowing crab at the tideline](coupled/06_a_burrowing_crab_at_the_tideline.glsl) — Push a mound of damp sand outward and let the next wave reshape it. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3. See [University of the West Indies guide to Ocypode quadrata](https://sta.uwi.edu/fst/lifesciences/sites/default/files/lifesciences/documents/ogatt/Ocypode_quadrata%20-%20Atlantic%20Ghost%20Crab.pdf), [Texas A&M Galveston species account](https://txmarspecies.tamug.edu/invertdetails.cfm?scinameID=Ocypode+quadrata).

- [999 · A sudden shower on a city street](coupled/10_a_sudden_shower_on_a_city_street.glsl) — Let roof runoff fill a gutter until water spills across the pavement and breaks reflected lights. Related helpers include Krzysztof Narkowicz’s ACES fit, Austin Appleby’s MurmurHash3.
