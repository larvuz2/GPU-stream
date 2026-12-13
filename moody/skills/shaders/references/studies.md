# Studies

184 complete shaders to start from, each a working scene of one subject: a material, a natural
phenomenon, a mechanism, a landscape, or an effect. Each is one `mainImage` in `studies/` that `shader_check`
takes as it stands. They come from the glsl-studies collection by Gökay Aydoğan (MIT), adapted to this
skill's entry point; `studies/CREDITS.md` names the sources each study drew on.

## Contents

- [Starting from a study](#starting-from-a-study)
- [Reading the tables](#reading-the-tables)
- [Fire, smoke, explosions, and magic effects](#fire-smoke-explosions-and-magic-effects)
- [Clouds, fog, sky, and light in air](#clouds-fog-sky-and-light-in-air)
- [Water, liquids, bubbles, and foam](#water-liquids-bubbles-and-foam)
- [Snow and ice](#snow-and-ice)
- [Landscapes and terrain](#landscapes-and-terrain)
- [Plants, leaves, flowers, and fungi](#plants-leaves-flowers-and-fungi)
- [Animals, fur, skin, and microscopic life](#animals-fur-skin-and-microscopic-life)
- [Metal, stone, crystal, glass, and ceramic](#metal-stone-crystal-glass-and-ceramic)
- [Fabric, fiber, paper, and drawing media](#fabric-fiber-paper-and-drawing-media)
- [Sand, soil, wear, and deformation](#sand-soil-wear-and-deformation)
- [Food and drink](#food-and-drink)
- [Machines, electronics, buildings, and everyday objects](#machines-electronics-buildings-and-everyday-objects)
- [Optics, vibration, and physics you can watch](#optics-vibration-and-physics-you-can-watch)
- [Space](#space)

## Starting from a study

1. Find the subject below, or search this page for a word from the request (smoke, glass, fur, gear).
   A study close in look but different in subject is still a good start: its lighting, camera, and
   finishing carry over.
2. Read the study's file. Its first three comment lines are the MIT notice a copy must keep: keep them at
   the top of the shader you write from it.
3. Check it as it stands, then render a still at 1.2 seconds, the study's hero frame, and look at it.
4. Change the scene, not the method: subject, shapes, colors, camera, and motion. Keep the lighting,
   tone mapping, and the safeguards (step limits, epsilons, clamps) until a render shows they need to
   change. Check and render after each change.

Every study has three controls as constants near the top, where its upstream uniforms were:
`uOpen` (0.0 or 1.0: an alternate state or cutaway, where the study has one), `uLightMode` (0 hero light,
1 neutral grayscale, 2 grazing, 3 backlit), and `uCamMode` (0 hero framing, 1 macro close-up). Some
studies have more, described on their line. A `#define name iChannel0` stands in for a texture the
study can take but does not need.

## Reading the tables

- **Model**: how the picture is made. *2D field*: color computed from the pixel's position in layers,
  often lit from a height to look solid; cheapest. *Heightfield*: a ray marched against a height
  function (terrain, sand, snow). *Raymarched SDF*: a ray stepped through signed distance functions
  (objects). *Ray-traced*: rays hit analytic shapes (spheres, boxes, glass interfaces). *Volume*:
  density integrated along each ray (clouds, smoke, fire). *Particles*: many small moving elements.
  *Strand volume*: fur or fiber marched as shells over a body.
- **CPU ms**: milliseconds one 640x360 frame took on the renderer behind `shader_render` (Mesa
  llvmpipe on the CPU), after compiling. A GPU is far faster; read it as relative weight. A study over
  2,000 ms renders stills well but makes slow clips there: render them smaller or shorter.
- **Moves**: whether the frame at 2.2 seconds differs from the one at 1.2. A study that does not move
  is a still subject; give it motion (camera, light, wind) if the request wants it.

## Fire, smoke, explosions, and magic effects

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/granular/06_glowing_ash_and_charcoal_bed.glsl` | Glowing coals and ash in a fire bed | heightfield | blackbody glow under ash | 2,391 | yes |
| `studies/thermal/01_pahoehoe_lava_crust_folding.glsl` | Lava crust folding with glowing cracks | 2D field | blackbody cracks, rope folds | 3,158 | yes |
| `studies/thermal/04_laminar_to_turbulent_candle_flame.glsl` | Candle flame flickering | raymarched SDF | flame field, wax | 154 | yes |
| `studies/thermal/05_jacobs_ladder_plasma_arc.glsl` | Jacob's ladder electric arc climbing | raymarched SDF | plasma arc, glow | 417 | yes |
| `studies/thermal/06_cooling_blackbody_ember_cracks.glsl` | Log ember cracking and glowing | raymarched SDF | blackbody checks, ash | 691 | yes |
| `studies/vfx_animated/01_charge_and_release_energy_nova.glsl` | Energy nova charging and bursting | 2D field | plasma bands, lightning | 205 | yes |
| `studies/vfx_animated/03_propagating_flame_wave_corridor.glsl` | Fire wave racing down a corridor | raymarched SDF | advected flames | 303 | yes |
| `studies/vfx_animated/06_rising_phoenix_wing_flare.glsl` | Phoenix rising with flaming wings | 2D field | flame wing fields | 278 | yes |
| `studies/vfx_animated/08_spiraling_water_dragon_vortex.glsl` | Water dragon spiraling up | raymarched SDF | water ribbon SDF, spray | 1,857 | yes |
| `studies/vfx_palette/02_arcane_shield_hex_barrier.glsl` | Magic hex shield dome | ray-traced | geodesic hex sphere, runes | 120 | yes |
| `studies/vfx_palette/04_arcane_ground_slam_sigil.glsl` | Magic ground slam with a crystal and sigil | raymarched SDF | rune SDFs, crystal | 447 | yes |
| `studies/vfx_palette/08_arcane_meteor_impact_dome.glsl` | Meteor hitting inside a shield dome | raymarched SDF | rock, sparks, dome | 437 | yes |
| `studies/vfx_palette/10_arcane_portal_rift_vortex.glsl` | Swirling portal rift | 2D field | vortex, rune ring, embers | 36 | yes |
| `studies/vfx_realistic/01_fuel_air_fireball_explosion.glsl` | Fireball explosion rising into a mushroom | volume | noise volume, blackbody | 1,255 | yes |
| `studies/vfx_realistic/04_napalm_ground_fire_wall.glsl` | Wall of fire on the ground | volume | flame volume, smoke | 3,784 | yes |
| `studies/vfx_realistic/05_smoke_grenade_volumetric_plume.glsl` | Smoke grenade billowing | volume | smoke volume, SDF props | 2,655 | yes |
| `studies/vfx_realistic/08_underwater_depth_charge_plume.glsl` | Underwater blast throwing up a water plume | 2D field | plume and spray layers | 1,126 | yes |
| `studies/vfx_stylized/01_crimson_oni_blade_cleave.glsl` | Red sword slash arc | 2D field | arc stroke, smoke | 286 | yes |
| `studies/vfx_stylized/02_emerald_venom_acid_splash.glsl` | Green acid splash | 2D field | splash shapes, mist | 338 | yes |
| `studies/vfx_stylized/05_frost_teal_ice_nova_spikes.glsl` | Ice spikes bursting from the ground | raymarched SDF | crystal spikes | 1,030 | yes |
| `studies/vfx_stylized/09_jade_wind_tornado_ribbons.glsl` | Green wind tornado of ribbons | 2D field | spiral ribbon strokes | 208 | yes |
| `studies/volumes/14_soot_flame.glsl` | Sooty flame with smoke rising | volume | emission and absorption | 3,206 | yes |

## Clouds, fog, sky, and light in air

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/volumes/01_backlit_cumulus.glsl` | Backlit cumulus cloud | volume | density march, Henyey-Greenstein | 1,803 | yes |
| `studies/volumes/03_moving_oculus.glsl` | Sunbeam through a roof opening, moving across the floor | volume | light shaft march | 1,674 | yes |
| `studies/volumes/04_valley_inversion.glsl` | Sea of clouds filling a mountain valley | volume | layered fog volume | 3,311 | yes |
| `studies/volumes/08_dust_devil.glsl` | Dust devil spinning across a desert | volume | swirling dust volume | 20,518 | yes |
| `studies/volumes/13_auroral_curtain.glsl` | Aurora curtains over mountains | volume | emission curtain | 1,569 | yes |
| `studies/volumes/30_plate_crystal_sundogs.glsl` | Sun dogs beside the sun from ice crystals | 2D field | halo optics, spectral color | 88 | no |
| `studies/volumes/34_fogbow_to_rainbow.glsl` | Rainbow and fogbow over a valley | 2D field | droplet scattering, spectral color | 340 | yes |

## Water, liquids, bubbles, and foam

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/coupled/05_a_water_strider_turning.glsl` | A water strider turning on a pond, dimpling the surface | 2D field | ripple packets, refraction | 112 | yes |
| `studies/coupled/10_a_sudden_shower_on_a_city_street.glsl` | A sudden shower on a city street: splashes, puddles, runoff | 2D field | rain impacts, wet reflections | 39 | yes |
| `studies/everyday/09_soap_bubble_leaving_a_wand.glsl` | Soap bubble stretching off a wand | 2D field | thin-film color, refraction | 29 | yes |
| `studies/fluids/01_ink_stirred_with_a_stylus.glsl` | Paper-marbling ink stirred with a stylus | 2D field | advected swirl field | 45 | yes |
| `studies/fluids/04_dense_dye_falling_through_water.glsl` | Dense dye falling through water in fingers | 2D field | plume field, curl | 187 | yes |
| `studies/fluids/07_viscous_fingers_in_a_narrow_gap.glsl` | Viscous fingering: one fluid branching into another | 2D field | branching growth field | 50 | yes |
| `studies/foams/01_soap_suds_plateau_borders.glsl` | Soap suds: bubbles meeting at thin borders | 2D field | Voronoi foam, thin-film color | 4,096 | yes |
| `studies/foams/02_breaking_sea_foam_lace_web.glsl` | Sea foam lace on breaking water, seen from above | 2D field | foam web noise | 185 | yes |
| `studies/interfaces/02_oil_over_water.glsl` | Glass tumbler with oil floating on water | ray-traced | refracting interfaces, Fresnel | 4,067 | yes |
| `studies/interfaces/03_entrained_bubbles.glsl` | Glass of water with rising entrained bubbles | ray-traced | refraction, bubble spheres | 946 | yes |
| `studies/interfaces/09_pendant_drop.glsl` | A drop hanging from a nozzle | ray-traced | refraction through a curved drop | 271 | yes |
| `studies/liquids/01_impact_splash_crown.glsl` | Milk-drop splash crown | 2D field | crown profile, refraction | 1,739 | yes |
| `studies/liquids/08_shoreline_swash_and_retreat.glsl` | Waves washing up a beach and pulling back, from above | 2D field | swash front, foam | 122 | yes |
| `studies/liquids/13_shore_break.glsl` | Breaking ocean wave curling over | raymarched SDF | wave lip SDF, spray | 855 | yes |
| `studies/liquids/14_rain_rings_on_a_pond.glsl` | Raindrops making rings on a pond | 2D field | ring ripples, refraction | 167 | yes |
| `studies/volumes/09_underwater_shimmer.glsl` | Underwater sun rays and caustics | volume | god rays, caustics | 271 | yes |

## Snow and ice

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/everyday/10_an_ice_cube_cracking_in_warm_water.glsl` | Ice cube cracking in warm water | raymarched SDF | refraction, crack planes | 53 | yes |
| `studies/ice/01_ribbed_icicle_growth.glsl` | Icicles growing with ribbed ripples | 2D field | ribbed profiles, refraction | 96 | yes |
| `studies/ice/07_snowmelt_sun_cups.glsl` | Melting snow cupped into sun cups | heightfield | snow height field, soft shadow | 805 | yes |
| `studies/ice/11_meltwater_channels_incised_into_ice.glsl` | Meltwater streams cutting blue channels into ice | heightfield | channel field, Fresnel | 691 | yes |
| `studies/ice/13_frozen_methane_bubble_stacks.glsl` | Frozen bubbles stacked in clear lake ice | ray-traced | bubble columns, refraction | 429 | yes |
| `studies/wear/14_melting.glsl` | Ice cube melting into a puddle | 2D field | refraction, bubbles | 372 | yes |

## Landscapes and terrain

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/sculpt/09_strata.glsl` | Layered stone hoodoo in a desert | raymarched SDF | strata, erosion | 1,362 | yes |
| `studies/terrain/01_glacial_trough.glsl` | Glacial alpine valley with a river and forest | heightfield | ridged fBm, valley carving | 10,794 | yes |
| `studies/terrain/02_dune_sea.glsl` | Desert dune sea with wind ripples | heightfield | dune ridges, ripples | 3,659 | yes |
| `studies/terrain/03_bedded_canyon.glsl` | Red sandstone canyon with a river | heightfield | terraced strata | 3,437 | no |
| `studies/terrain/05_basalt_headland.glsl` | Basalt sea cliffs with waves | heightfield | columnar rock, ocean | 6,335 | yes |
| `studies/terrain/13_scoria_breach.glsl` | Cinder cone volcano with a lava flow | heightfield | cone, lava glow | 4,773 | yes |
| `studies/terrain/14_reef_pass.glsl` | Tropical coral atoll from the air | heightfield | lagoon depth color | 121 | yes |
| `studies/terrain/17_sinter_steps.glsl` | Hot-spring travertine terraces with pools | heightfield | stepped pools | 10,369 | yes |
| `studies/terrain/32_backlit_tree_stand.glsl` | Backlit trees on an upland at sunset | heightfield | tree impostors, wind | 19,247 | yes |
| `studies/terrain/34_snow_ridge_patch_boundary.glsl` | Snowy mountain ridge | heightfield | snow patch masks | 8,034 | yes |
| `studies/terrain/54_sandstone_fin_windows.glsl` | Sandstone fin with a natural arch | raymarched SDF | carved fin SDF, strata | 1,272 | yes |

## Plants, leaves, flowers, and fungi

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/fungi_marine/02_turkey_tail_bracket_fungi.glsl` | Turkey-tail bracket fungi on a log | raymarched SDF | banded fans, Voronoi pores | 2,983 | yes |
| `studies/growth/01_bean_seed_breaking_ground.glsl` | A bean seed sprouting through soil | 2D field | growing 2D shapes | 36 | yes |
| `studies/growth/05_poppy_bud_opening.glsl` | A poppy bud splitting and opening | 2D field | petal fields, unfolding | 34 | yes |
| `studies/growth/09_ivy_across_a_brick_arch.glsl` | Ivy climbing across a brick arch | 2D field | growing vine paths | 39 | yes |
| `studies/growth/11_pond_lilies_claiming_open_water.glsl` | Water lilies spreading over a pond | 2D field | lily pads, water | 83 | yes |
| `studies/leaves/01_ginkgo.glsl` | Ginkgo leaf, yellowing, swaying in wind | raymarched SDF | leaf outline and veins, wind | 317 | yes |
| `studies/leaves/02_japanese_maple.glsl` | Red Japanese maple leaf | raymarched SDF | lobed leaf SDF, translucency | 55 | yes |
| `studies/leaves/04_monstera.glsl` | Monstera leaf with its splits and holes | raymarched SDF | leaf SDF, vein field | 243 | yes |
| `studies/materials/18_dew.glsl` | Dew beads on a lotus leaf | raymarched SDF | drop refraction on a leaf | 64 | yes |
| `studies/memory/07_tree_rings_around_an_old_wound.glsl` | Tree rings growing around an old wound | 2D field | deformed ring bands | 23 | yes |
| `studies/plants/03_pine_cone_opening_with_scale_angle.glsl` | Pine cone opening its scales | 2D field | spiral scale placement | 4,051 | yes |
| `studies/plants/11_sunflower_seed_head_packing.glsl` | Sunflower head: seeds packed in spirals | 2D field | golden-angle packing | 116 | yes |
| `studies/plants/12_birch_bark.glsl` | Birch trunk: white bark with peeling strips | 2D field | bark bands, lenticels | 114 | yes |
| `studies/plants/14_rose_petals.glsl` | Red rose in bloom | 2D field | spiraled petal layers | 105 | yes |
| `studies/plants/19_venus_flytrap_interlocking_cilia.glsl` | Venus flytrap with interlocking bristles | raymarched SDF | capsule SDFs, soft shadow | 8,347 | yes |
| `studies/plants/22_spiral_aloe_rosette.glsl` | Spiral aloe rosette | raymarched SDF | phyllotaxis leaves, AO | 11,933 | yes |

## Animals, fur, skin, and microscopic life

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/animal/01_human_iris_fibres_responding_to_pupil_dilation.glsl` | Close-up human eye: iris fibers and crypts stretch as the pupil dilates | 2D field | layered radial fields, fBm | 487 | yes |
| `studies/animal/02_compound_eye_facets.glsl` | Insect compound eye: hexagonal lenses with bristles between them | 2D field | hex lattice, fBm | 192 | yes |
| `studies/animal/09_beetle_wing_cases_opening_along_a_seam.glsl` | Ladybird parting its spotted wing cases to unfold its wings | 2D field | 2D shapes lit from a height, soft shadow | 314 | yes |
| `studies/animal/16_chiton_overlapping_plates.glsl` | Chiton on a rock: eight overlapping shell plates with a girdle | 2D field | layered 2D shapes with relief | 953 | yes |
| `studies/animal/17_barnacle_operculum_and_cirri.glsl` | Barnacle cone under water, its plates opening and feeding legs sweeping | raymarched SDF | smooth-union SDF, strands | 4,463 | yes |
| `studies/collective/01_fireflies_finding_a_rhythm.glsl` | Fireflies in a dark wood falling into step with each other | particles | coupled phase oscillators | 312 | yes |
| `studies/collective/05_bees_choosing_a_landing_spot.glsl` | Bees choosing where to land on a flower | particles | agents drawn in 2D | 75 | yes |
| `studies/collective/09_penguin_huddle_in_wind.glsl` | Penguin chicks huddled in blowing snow | 2D field | 2D shapes, snow particles | 54 | yes |
| `studies/collective/11_starling_murmuration.glsl` | Starling murmuration over a sunset | particles | flock density, airfoil birds | 116 | yes |
| `studies/coupled/06_a_burrowing_crab_at_the_tideline.glsl` | A crab burrowing into wet sand at the waterline | 2D field | sand relief, foam edge | 133 | yes |
| `studies/fungi_marine/06_translucent_moon_jellyfish_bell.glsl` | Moon jellyfish drifting, translucent bell | 2D field | glowing translucent layers | 887 | yes |
| `studies/fungi_marine/07_sea_anemone_tentacle_crown.glsl` | Sea anemone with a crown of swaying tentacles | raymarched SDF | tentacle SDFs, fBm | 2,674 | yes |
| `studies/fur/01_zebra_flank.glsl` | Zebra flank: striped short fur in close-up | strand volume | fur shells marched over a base SDF | 375 | yes |
| `studies/fur/03_merino_sheep_fleece.glsl` | Merino sheep fleece in crimped locks | strand volume | fur shells, Voronoi staples | 11,648 | yes |
| `studies/fur/09_polar_bear_coat.glsl` | Polar bear coat: thick white fur | strand volume | fur shells over a base SDF | 881 | yes |
| `studies/locomotion/04_dragonfly_hovering.glsl` | Dragonfly hovering over a pond | 2D field | wings in 2D, beat cycle | 37 | yes |
| `studies/locomotion/07_trout_holding_in_a_current.glsl` | Trout holding still in a stream | 2D field | fish shape, water caustics | 22 | yes |
| `studies/locomotion/08_hummingbird_braking_at_a_flower.glsl` | Hummingbird braking at a flower | 2D field | wing and plumage fields | 47 | yes |
| `studies/locomotion/09_octopus_arm_reaching_for_a_shell.glsl` | Octopus arm reaching for a shell | 2D field | suckered arm path, relief | 78 | yes |
| `studies/microscopic/03_gliding_diatoms.glsl` | Diatoms gliding under a microscope | 2D field | glass shells, dark field | 19 | yes |
| `studies/microscopic/05_red_cells_through_a_narrow_bend.glsl` | Red blood cells squeezing through a bend | 2D field | disc cells in a vessel | 56 | yes |
| `studies/microscopic/06_one_cell_becomes_two.glsl` | A cell dividing in two | 2D field | membrane pinch, organelles | 27 | yes |
| `studies/microscopic/11_tardigrade_crossing_moss.glsl` | Tardigrade walking across moss | 2D field | segmented body in 2D, relief | 175 | yes |
| `studies/skin/02_knuckle_flexion_creases.glsl` | Knuckles bending: skin creases | raymarched SDF | crease folds, pores | 1,186 | yes |
| `studies/skin/03_fingernail_plate_and_cuticle.glsl` | Fingernail and cuticle | 2D field | nail plate, subsurface | 409 | yes |
| `studies/skin/08_wet_sweat_beads_on_skin.glsl` | Sweat beads on skin | 2D field | droplet relief, wet highlight | 86 | yes |
| `studies/skin/10_lip_vermilion_border_and_fissures.glsl` | Lips: vermilion border and fine fissures | 2D field | lip anatomy, relief | 106 | yes |

## Metal, stone, crystal, glass, and ceramic

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/ceramics/01_crazed_celadon_crackle_glaze.glsl` | Celadon bowl with a crazed crackle glaze | raymarched SDF | Voronoi cracks, soft shadow | 723 | yes |
| `studies/ceramics/07_laminated_safety_glass_spiderweb.glsl` | Laminated safety glass with a spiderweb impact crack | 2D field | radial and ring crack fields, refraction | 61 | yes |
| `studies/ceramics/10_ash_glaze_drip_over_raw_clay.glsl` | Stoneware jar: green ash glaze dripping over raw clay | raymarched SDF | drip field on an SDF, AO | 1,503 | yes |
| `studies/ceramics/12_crystalline_zinc_silicate_glaze_fans.glsl` | Porcelain vase with crystalline glaze fans | raymarched SDF | crystal fan field, AO | 248 | yes |
| `studies/materials/08_ferrofluid.glsl` | Ferrofluid spikes in a dish | raymarched SDF | spike lattice, chrome reflection | 3,210 | yes |
| `studies/materials/10_opal.glsl` | Polished opal with flashes of color | raymarched SDF | Voronoi play of color | 418 | yes |
| `studies/materials/14_wax.glsl` | Candle with wax pooling and running | raymarched SDF | wax subsurface, flame | 309 | yes |
| `studies/metals/01_radial_turned_brushed_aluminum.glsl` | Machined aluminum disc with radial brushing | raymarched SDF | anisotropic highlight, soft shadow | 179 | yes |
| `studies/metals/03_metallic_flake_clearcoat_car_paint.glsl` | Car paint: metallic flakes under clearcoat | 2D field | flake sparkle, two-layer coat | 78 | yes |
| `studies/metals/08_electroplated_chrome_blistering.glsl` | Chrome bumper blistering | 2D field | mirror chrome, blister relief | 96 | yes |
| `studies/metals/14_forged_layered_damascus_billet.glsl` | Damascus steel billet with folded layers | raymarched SDF | warped strata bands | 97 | yes |
| `studies/minerals/04_intergrown_pyrite_cubes.glsl` | Intergrown pyrite cubes | ray-traced | box intersections, metal | 370 | yes |
| `studies/minerals/11_oriented_inclusions_producing_a_star_sapphire.glsl` | Star sapphire with a six-rayed star | ray-traced | asterism from oriented needles | 79 | yes |
| `studies/minerals/15_botryoidal_malachite_shell_cutaway.glsl` | Malachite cut open: green banded layers | raymarched SDF | botryoidal SDF, bands | 3,353 | yes |
| `studies/minerals/18_tourmaline_watermelon_zoning.glsl` | Watermelon tourmaline: pink core, green rim | raymarched SDF | prism SDF, zoning | 439 | yes |
| `studies/sculpt/05_hammered.glsl` | Hammered copper vase | 2D field | dimple pattern, copper | 130 | yes |

## Fabric, fiber, paper, and drawing media

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/fibres/01_milkweed_seed.glsl` | Milkweed seed with its silky fluff of fibers | strand volume | hair strand curves, translucency | 1,342 | yes |
| `studies/fibres/02_spider_web_dew.glsl` | Dew drops strung along a spider web | ray-traced | droplet spheres, catenary threads | 295 | yes |
| `studies/fibres/09_hemp_rope_end.glsl` | A frayed hemp rope end, fibers blowing apart | strand volume | twisted yarn SDF, wind | 15,266 | yes |
| `studies/print/04_letterpress_impression_with_ink_squeeze.glsl` | Letterpress ampersand pressed into paper | 2D field | ink squeeze relief | 627 | yes |
| `studies/print/07_watercolor_pigment_gathering_at_a_drying_edge.glsl` | Watercolor wash darkening at its drying edge | 2D field | pigment edge, paper grain | 111 | yes |
| `studies/print/09_graphite_catching_on_paper_tooth.glsl` | Pencil sketch of a pear on toothy paper | 2D field | graphite on paper tooth | 90 | yes |
| `studies/print/10_dry_brush_bristle_skips.glsl` | Dry-brush stroke skipping on paper | 2D field | bristle tracks | 26 | yes |
| `studies/textiles/02_cable_knit_crossings.glsl` | Cable-knit wool close-up | 2D field | crossing knit stitches | 1,402 | yes |
| `studies/textiles/12_velvet.glsl` | Folded velvet | 2D field | pile sheen | 137 | yes |
| `studies/textiles/14_chainmail.glsl` | Chainmail rings | raymarched SDF | torus lattice, metal | 471 | yes |
| `studies/textiles/15_sequins.glsl` | Sequins on satin | 2D field | disc sparkle | 57 | yes |

## Sand, soil, wear, and deformation

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/deformation/03_soft_contact_flattening.glsl` | A soft rubber puck squashing flat under a press | raymarched SDF | contact deformation, refraction | 157 | yes |
| `studies/deformation/05_crumpled_foil_developable_ridges.glsl` | Crumpled aluminum foil with sharp ridges | heightfield | crease height field, specular | 2,104 | yes |
| `studies/deformation/10_miura_ori_origami_tessellation.glsl` | Paper folding in a Miura-ori origami pattern | ray-traced | folded planes, ray-traced | 421 | yes |
| `studies/granular/01_dry_sand_avalanche_and_repose.glsl` | Dry sand pouring into a pile and sliding | heightfield | pile height, grain sparkle | 237 | yes |
| `studies/granular/03_sorted_shingle_and_pebble_bed.glsl` | Beach shingle: wet, sorted pebbles | heightfield | Voronoi stones, wet sheen | 620 | yes |
| `studies/sculpt/04_mudcrack.glsl` | Dried mud cracked into plates | raymarched SDF | Voronoi cracks | 3,024 | yes |
| `studies/sculpt/18_peellayer.glsl` | Rusty barrel with paint peeling | raymarched SDF | peel mask, rust | 486 | yes |
| `studies/wear/04_pitting_corrosion.glsl` | Pitting corrosion on steel | 2D field | pit field, rust | 2,303 | yes |
| `studies/wear/05_copper_verdigris_runoff.glsl` | Green verdigris running below a copper pipe | 2D field | runoff streaks | 86 | yes |
| `studies/wear/09_rain_cleaned_tracks_through_dust.glsl` | Rain tracks through dust on a window | 2D field | drop trails, lens blur | 116 | yes |

## Food and drink

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/everyday/01_tea_leaves_settling_in_a_cup.glsl` | Tea leaves swirling and settling in a cup | 2D field | vortex flow, particles | 41 | yes |
| `studies/fluids/08_pouring_honey_onto_a_plate.glsl` | Honey pouring and coiling onto a plate | 2D field | coil field, refraction | 131 | yes |
| `studies/foams/10_cappuccino_microfoam_drainage.glsl` | Cappuccino in a glass: milk foam draining over coffee | raymarched SDF | layered glass, bubbles | 525 | yes |
| `studies/food/01_sourdough_open_crumb_alveoli.glsl` | Sourdough loaf cut open: airy crumb | 2D field | 3D noise holes, soft shadow | 1,700 | yes |
| `studies/food/03_marbled_beef_muscle_and_fat.glsl` | Raw marbled beef steak | 2D field | fat marbling noise, relief | 324 | yes |
| `studies/food/06_espresso_crema_and_latte_art.glsl` | Latte art heart in a cup | raymarched SDF | cup SDF, foam pattern | 190 | yes |
| `studies/food/13_blood_orange_juice_vesicles.glsl` | Blood orange halves with juice vesicles | 2D field | radial segments, beads | 99 | yes |
| `studies/food/15_red_cabbage_folded_section.glsl` | Red cabbage cut in half: folded leaf layers | 2D field | warped contour bands | 1,167 | yes |

## Machines, electronics, buildings, and everyday objects

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/construction/01_dovetail_joint.glsl` | Wooden dovetail joint sliding together | raymarched SDF | boxes, wood grain, soft shadow | 229 | yes |
| `studies/construction/08_flemish_brick_bond.glsl` | Brick wall in Flemish bond with recessed mortar | raymarched SDF | brick courses, AO | 582 | yes |
| `studies/construction/11_lead_strips_joining_stained_glass.glsl` | Stained-glass window: a flower held by lead strips | 2D field | cells with lead came, glow | 72 | yes |
| `studies/construction/13_clay_roof_tiles.glsl` | Clay roof tiles overlapping in rows | 2D field | tiled relief, sun shading | 1,035 | yes |
| `studies/electronics/02_crt_aperture_grille_phosphor_stripes.glsl` | Old CRT monitor showing color bars, phosphor stripes up close | raymarched SDF | SDF bezel, stripe mask | 445 | yes |
| `studies/electronics/03_pcb_solder_mask_and_copper_traces.glsl` | Circuit board: solder mask, copper traces, and a chip | 2D field | 2D layout with relief | 105 | yes |
| `studies/electronics/06_nixie_tube_stacked_cathode_glow.glsl` | Nixie tube glowing an orange digit | raymarched SDF | glass tube, neon glow | 91 | yes |
| `studies/electronics/09_vfd_vacuum_fluorescent_segments.glsl` | Vacuum fluorescent clock display, cyan segments | raymarched SDF | segment masks, glow | 97 | no |
| `studies/everyday/02_toothpaste_folding_onto_a_brush.glsl` | Striped toothpaste folding onto a brush | 2D field | ribbon field, gloss | 52 | yes |
| `studies/mechanical/02_involute_gear_pair.glsl` | Two involute gears meshing | raymarched SDF | gear-tooth SDF, machined metal | 530 | yes |
| `studies/mechanical/07_caged_ball_bearing.glsl` | Ball bearing with its cage turning | raymarched SDF | torus races, balls | 478 | yes |
| `studies/mechanical/08_universal_joint.glsl` | Universal joint turning through an angle | raymarched SDF | yokes and cross, metal | 230 | yes |
| `studies/mechanical/11_interleaved_hinge_knuckles.glsl` | Brass butt hinge with interleaved knuckles | raymarched SDF | boxes and cylinders, wood | 116 | yes |
| `studies/urban/04_wet_asphalt_puddle_and_oil_slick.glsl` | Wet asphalt with an oil-slick rainbow | 2D field | thin-film interference | 235 | yes |
| `studies/urban/05_flaking_lime_plaster_over_lath.glsl` | Lime plaster flaking off wooden lath | 2D field | peel height, shadow | 363 | yes |
| `studies/urban/08_cast_iron_manhole_tread_pattern.glsl` | Cast-iron manhole cover | raymarched SDF | raised grip pattern, GGX | 103 | yes |

## Optics, vibration, and physics you can watch

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/coupled/04_a_moth_passing_a_candle.glsl` | A moth circling a candle flame in a dark room | 2D field | flame field, wing shapes | 39 | yes |
| `studies/granular/14_magnetic_iron_filing_chains.glsl` | Iron filings chaining between two magnets | 2D field | field lines, needle grains | 998 | yes |
| `studies/interfaces/10_dispersive_prism.glsl` | Glass prism splitting light into a spectrum | ray-traced | dispersion, spectral color | 493 | yes |
| `studies/memory/02_warm_handprint_on_a_cold_table.glsl` | Warm handprint fading on a cold table | 2D field | heat decay field | 13 | yes |
| `studies/memory/03_footsteps_in_deep_carpet.glsl` | Footprints pressing into deep carpet | 2D field | pile flattening field | 27 | yes |
| `studies/memory/08_a_phosphor_trace_fading.glsl` | Oscilloscope phosphor trace fading | 2D field | beam path, decay | 47 | yes |
| `studies/optics/03_ruled_diffraction_grating.glsl` | Diffraction grating throwing rainbow orders | ray-traced | grating equation, spectral color | 66 | yes |
| `studies/optics/06_stress_fringes_between_crossed_polarizers.glsl` | Stress colors in plastic between crossed polarizers | raymarched SDF | photoelastic fringes | 190 | yes |
| `studies/optics/13_newton_rings_air_wedge.glsl` | Newton's rings in an air gap under a lens | raymarched SDF | thin-film interference | 317 | yes |
| `studies/resonance/03_chladni_plate.glsl` | Sand gathering into Chladni patterns on a plate | 2D field | plate mode shapes | 12 | yes |
| `studies/resonance/04_two_tuning_forks_beating.glsl` | Two tuning forks beating against each other | raymarched SDF | fork SDF, vibration | 20 | yes |
| `studies/resonance/06_a_singing_wineglass.glsl` | Singing wineglass | ray-traced | glass bowl, rim vibration | 22 | yes |
| `studies/resonance/10_a_drop_on_a_vibrating_bath.glsl` | Bouncing drop walking on a vibrating bath | 2D field | Faraday wave rings | 14 | yes |

## Space

| Study | Shows | Model | Technique | CPU ms | Moves |
| --- | --- | --- | --- | ---: | --- |
| `studies/astronomy/01_solar_granulation.glsl` | Sun's surface: boiling granulation cells | 2D field | Voronoi convection cells | 62 | yes |
| `studies/astronomy/04_comet_rounding_the_sun.glsl` | Comet near the Sun with dust and ion tails | 2D field | streamed noise tails | 204 | yes |
| `studies/astronomy/09_supernova_light_echo.glsl` | Supernova light echo: a glowing shell of dust around a star | 2D field | fBm nebula, ACES | 136 | yes |
| `studies/astronomy/10_two_galaxies_passing.glsl` | Two spiral galaxies passing, with tidal tails | 2D field | spiral density fields, star field | 43 | yes |
| `studies/volumes/40_night_limb_airglow.glsl` | Earth's night side with airglow at the limb | 2D field | limb emission layers | 336 | yes |
