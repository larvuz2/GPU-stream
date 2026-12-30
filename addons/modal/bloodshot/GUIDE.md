# Writing a film

A film is a Blood 0.0.23 program that draws one frame for any instant and synthesizes its own sound. Start from a
template, change it, look at it, then render. Blood is new, so do not guess at syntax or function names: copy from a
template, or search with `moody-bloodshot catalog WORDS`.

## The loop

Run these from the project folder.

```sh
moody-bloodshot templates                 # type, explainer, chart, cutout, and others
moody-bloodshot new launch --from chart   # makes bloodshot/launch/main.blood, namespace bloodshot.launch
moody-bloodshot check launch              # compile and verify
moody-bloodshot look launch --at 0,1.5,3,5 --shape tall   # stills and bloodshot/launch/out/look/sheet.png
moody-bloodshot render launch --draft     # half size, 30 fps
moody-bloodshot render launch             # 1920x1080 at 60 fps; prints a time estimate first
```

Open the sheet and judge it: hierarchy, spacing, contrast, overlap, a first frame that is not empty, and a last frame
that reads as finished. `look` in all three shapes (`--shape wide|tall|square`) before the final render.

| Template | Style | Take from it |
| --- | --- | --- |
| `type` | Kinetic typography on a beat | Display type, hard cuts, a beat grid, a masked rise |
| `explainer` | One drop through three stations | Contacts that cause changes, row and column layouts |
| `chart` | Bars, a counting number, one annotation | A data table, measured text, `FilmParams`-free constants |
| `cutout` | Layered paper, parallax, dusk | Gradient polygons, soft shadows, glows, film grain |

## Anatomy

Read a template's `main.blood` from the top. The first `///` line is the film's one-line description.

1. `namespace bloodshot.<name>`, `-` written `_`. It must match the folder.
2. Constants: text, colors, data, timings. Change these first.
3. A rig struct (`pub struct Picture { ... }`) holding what is measured or shaped once.
4. `impl bloodshot.Painter for Picture { fn draw(r: Picture, sample: bloodshot.Sample, mut stage: bloodshot.Stage,
   mut v: ui.View<bloodshot.PreviewMsg>) }`: draws the frame at `sample.t_ns`. It keeps no state between frames; every
   position is a function of the time.
5. `soundtrack(path)`: writes a WAV from the same time constants the picture reads.
6. `build_scene`: registers fonts, measures text, lays out beats, returns `bloodshot.Scene<Picture>`.
7. `run(args)` and `pub fn main() -> u8 { provide { bloodshot.FilmHost } { run(std.os.args()) } }`. Keep as they are.

`Scene` fields that matter: `duration_ns`; `spec` (`bloodshot.CanvasSpec.hd1080p60()`); `fonts` (every custom slot,
16 to 255, that is drawn); `audio`; `cuts` (times of hard cuts, so motion blur does not smear across them); `holds`
(`bloodshot.Span { start_ns, end_ns }`, stillness you intend, such as an end card); `whips` (fast moves you intend).

## Syntax that trips

| Error | Cause and fix |
| --- | --- |
| `type_mismatch: expected 'f64', found 'f32': convert it with '.to_f64()'` | No implicit numeric conversion. `BeatGrid.new` takes `f64`: declare `const BPM: f64 = 120.0`. |
| `type_mismatch: expected 'u64', found 'u32'` | Same. `beat_ns` and counts take `u64`; write `.to_u64()`, or `2u32` for a `u32` literal. |
| `service_wiring: this call needs 'bloodshot.TextHost'` | Text is measured only where the host is held. Call `bloodshot.exact_advance` in `build_scene`, store the width in the rig. |
| `argument_arity_mismatch` on `Ease.snap().at(u)` | Write `bloodshot.ease_at(bloodshot.Ease.snap(), u)`. |
| `unknown_field` with `extra_struct_field` | A field is set in `build_scene` but not declared in the struct, or the reverse. |

Also: helpers are `priv fn`; loops are `for i in 0..n`; `if` is an expression; math is `std.f32.sin`, `.min`, `.max`,
`.sqrt`, `std.f32.PI`, and `std.num.min<u64>(a, b)`; strings interpolate as `"tick$i"` and `"${a.b}"`; a fixed array
is `[str; 3]`; a `Vec` passed into the rig uses `move`. Every `draw_text` and `draw_panel` needs a key that is unique
within the frame.

## Drawing

Coordinates are points, not pixels: `stage.canvas.w` and `.h`. Panels draw under triangles, and triangles under text,
whatever the call order.

- Ground: `v.style(ui.Style { bg: .Some(color) })` on a `v.stack("root", ui.Box { style, w: ui.Sizing.Fill, h: ui.Sizing.Fill })`.
- Rounded rectangle, antialiased: `bloodshot.draw_panel(mut v, key, ui.Rect.new(x, y, w, h), bloodshot.PanelSpec { radius, fill })`.
- Small text: `bloodshot.draw_text(mut v, mut stage, key, s, bloodshot.TextSpec { x, y, size_pt, face, ink })`.
  `x, y` is the top left of the line box, which is 16/13 of the size tall.
- Display text: shape once with `bloodshot.DisplayLine.shape(s, bloodshot.DisplayFace { slot, size_pt, tracking_em })`,
  then `line.draw(mut stage, bloodshot.DisplaySpot { x, y, align, scale, ink, seat_sole: true })`; `y` is the
  baseline. `line.width_pt` and `line.cap_pt` fit it to the frame.
- Entrances: `bloodshot.MaskedRise { since_s, response_s, gap_s, travel_em }.draw(mut stage, v, line, spot)`.
- Rolling one string to another: `bloodshot.draw_slot_roll`. Its fade can fail the contrast check on small text.
- Shapes: `stage.fill_quad_gradient([p0, p1, p2, p3], [c0, c1, c2, c3])`, `stage.tri`, `stage.fill_polygon` (convex).
  `ui.engine.tri_inst` gives a corner its own alpha, for glows and soft shadows (`cutout`).
- Colors: `ui.Color.srgb(r, g, b, a)`, `bloodshot.with_alpha(c, a)`, `bloodshot.mix_color(a, b, u)`.

Two limits of the Linux rasterizer:

- **Triangles are not antialiased**, so polygons and display type stair-step. Copy `smooth(mut stage, from)` from a
  template and call it right after a shape, with `from = stage.tris.len()` taken before it.
- **A frame holds 4096 triangles**; the rest vanish and the verifier reports `dropped`. `smooth` adds two per edge.
  Use fewer segments, smaller counts, or panels.

Fonts: Anton is in the engine's `assets/fonts` (SIL OFL 1.1). The image has Noto, DejaVu, and Liberation under
`/usr/share/fonts/truetype/`. Register with `bloodshot.register_font_file(path, slot)` and list the same pair in
`Scene.fonts`. Put a font or picture of your own in `bloodshot/NAME/assets/`; check that its license allows use in a
video.

## Time and motion

- `bloodshot.ms(n)` makes nanoseconds, `bloodshot.secs(ns)` seconds; `bloodshot.BeatGrid.new(BPM).beat_ns(i)`.
- `bloodshot.ramp(t, start_ns, dur_ns)` runs 0 to 1. Shape it with `bloodshot.smoother`, or use
  `bloodshot.snap_window(t, start_ns, dur_ns)` for a fast settle and `bloodshot.type_spring(seconds, response, damping)`
  for a spring. `bloodshot.flash(t, at, decay)` is a one-shot pulse.
- Ease out into a place, ease in out of one, and never move linearly except a clock or a drift.
- Name each time once as a constant and use it in the picture and the sound.

Transitions: a hard cut on a beat is a branch on the time, listed in `cuts` (`type`). A slide is an offset that decays
to zero. A change of state is a color or shape that moves with `mix_color` (`explainer`). Keep a shape that grows from
nothing as triangles: a panel appearing at zero width reads to the verifier as a pop-in.

Camera: the templates move things, not a camera; `cutout` fakes parallax by sliding each layer by its own share of
one `pan`. For a real 2D camera, build a `bloodshot.CameraRig` on the timeline before compiling it and put it in
`Scene.camera` (`camera.md`). Texture: `stage.set_cinema_grade(bloodshot.gpu.CinemaGrade { grain: 0.032, vignette:
0.20 }.with_grain_frame(sample.frame / 3, 0))` gives paper-like grain that changes 20 times a second (`cutout`;
`grade.md`).

## Sound

`let track = audio.sfx.Track.new(duration_ns, 48000u32)`, add events at times, then
`bloodshot.write_wav_i16(path, track.master_clean(-17.0, -2.0))?` (loudness in LUFS, peak ceiling in dBFS) and return
`[bloodshot.AudioClip.single(path)]`.

| Event | Arguments after the time |
| --- | --- |
| `sub_lock` (kick) | `f_start, f_end, dur_ms, gain` |
| `ticker_tick` | `pitch_ratio, gain` |
| `chime` | `freq, dur_ms, harm2, pan, gain` |
| `wipe_zip` | `dur_ms, pan, gain` |
| `stamp_thunk`, `tab_switch` | `pan, gain` |
| `modal_pop` | `gain` |
| `glide_tone` | `dur_ms, f0, f1, pan0, pan1, gain` |
| `sweep` | `dur_ms, f0, f1, q, pan0, pan1, gain` |
| `brush` | `dur_ms, f_hz, pan, gain` |

Sync: every thing that lands, touches, or appears gets an event at the same constant. Start a swipe about 140 ms
before its cut so it peaks on it. `render --sound FILE` replaces the film's sound.

## Parameters

Constants in the file are the simple way to make a film editable. A value that `--set name=value` changes without an
edit is declared with `params.text`, `params.float`, `params.color`, or `params.time_ms` in `run`, before
`params.finish()`, and passed into `build_scene` (`skills/bloodshot/examples/celadon.blood`). `--set` fails for a name
the film does not declare.

## Three shapes

`wide` is 960x540 points, `tall` 540x960, `square` 540x540. Lay out from the canvas, never from fixed numbers:

```blood
let w = stage.canvas.w
let h = stage.canvas.h
let unit = std.f32.min(w, h) / 540.0   // sizes scale with this
let m = 36.0 * unit                    // safe margin
let tall = h > w * 1.3
let row = w >= h * 0.9                 // side by side, else stacked
```

Size type to fit a width (`std.f32.min(preferred, column / measured_at_100 * 100.0)`), stack what sat side by side,
and keep text inside the margin. Square is the one that collides: check it.

## What the verifier refuses

A refusal names the frame, the rule, and the box. Look at that frame with `look --at f340`.

| Finding | Answer |
| --- | --- |
| `contrast_low` | Darker or lighter ink. It measures every frame, so a half-faded small line fails: move it in at full alpha, or swap on a beat. |
| `clip_violation` | Something is drawn off the canvas. If intended, wrap it in `stage.bleed_begin(v)` and `stage.bleed_end(v)`; else shorten the slide. |
| `dropped_shapes` | Over 4096 triangles. |
| `motion[pop-in]`, `motion[pop-out]` | An element appears or vanishes whole. Fade or grow it, or draw it as triangles. |
| `frozen_spans` | Nothing moves. Keep something alive, or list the span in `holds`. |
| overlap, overflow | Text on text or past its box: move it, shrink it, or wrap the lines yourself. |

`blur_strobe` is answered for you: `check` and `render` retry with automatic shutter samples.

## `--samples` and `--spp`

`render` takes two kinds of samples, which are apart:

- `--samples N` (1 to 16, or `auto`) is **shutter** samples, the moments inside a frame that make motion blur. It does
  nothing about noise. `check` and `render` turn to `auto` by themselves where a film has too few.
- `--spp N` is **path tracer** samples per pixel of a 3D film (`BLOODSHOT_SPP`): more is less noise and more time.
  `look` takes it too. It does nothing in a 2D film, or for motion blur.

## Render time

Measured on 4 CPU cores with no GPU while other builds ran beside them (load 10 to 13), so an idle machine is
faster. All 2D, 1920x1080 at 60 fps with automatic motion blur:

| What | Time |
| --- | --- |
| `type`, 6 s of film | 3 min |
| `explainer`, 7.5 s | 3 to 4.5 min |
| `chart`, 7 s | 2 to 4.5 min |
| `cutout`, 8 s (gradients, glows, grain) | 12 min |
| Draft of any of them (half size, 30 fps) | under 10 s |
| First build of a film / again after an edit | 1 to 2.5 min / a few seconds |
| Verify | under 1 s |

So work with `look` and `--draft`, render in full once, and run a long render in the background.

## Reference

Upstream's notes are under `/opt/bloodshot/engine/skills/bloodshot/references`. Open the one you need:
`first-film.md` (a film end to end), `direction.md` (shots, easing, holds), `graphics.md` (flat design),
`type-effects.md`, `sound.md`, `camera.md`, `grade.md`, `qa.md` (the verifier), `rendering.md`. They describe upstream's
own commands; here use `moody-bloodshot`.

## 3D and simulation

See `GUIDE-3D.md`.
