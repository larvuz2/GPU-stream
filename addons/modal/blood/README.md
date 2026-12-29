# Blood scenes

3D scenes, shaders, and audio-reactive visuals written in [Blood](https://github.com/anomalyco/blood), compiled to
WebAssembly, and published as one HTML page that runs in Safari and Chrome on a computer or a phone. Moody's agent
uses it where the person asks for Blood by name, and nowhere else (`moody/skills/blood`).

## Who owns what

| Part | Where | Owns |
|---|---|---|
| The scene | `scenes/NAME/scene/*.blood` in the project | What is in the picture: the one part written for each piece |
| The kit | `kit/moody/*.blood` | Meshes, camera, materials, light, shadows, the passes, particles, and what a sound is doing |
| The wire | `kit/moody/gl.blood` and `host/wire.ts` | The list of WebGL2 commands a frame is. One table, tested to be the same on both sides |
| The host | the rest of `host/` | The canvas, the clock, input, sound, the device's quality, a lost context, and what a page shows where it cannot draw |
| The commands | `moody-blood` and `cli/` | `new`, `check`, `build`, `look` |

The kit decides every pass and holds every shader. The host knows no scene, light, or material: it runs commands. So a
scene can change a pass or add one without touching the host.

WebGL2 is the one graphics interface: every supported Safari and Chrome has it, so a scene has one set of shaders
and one look. WebGPU would need a second set, on fewer phones.

## Kinds of scene

`scene.json` may name a `kind`, `blood` where absent. A kind is who draws; everything around the drawing is the same
host, and only `blood.ts` and `wire.ts` know the wire.

| Module | Owns |
|---|---|
| `host/shell.ts` | The clock, the canvas's size, the frame's inputs, a lost context, failures, and `window.__moody`. `start(driver)` takes a `Driver`, which makes a `Drawing`: its context, `draw(frame)`, and `restore()` |
| `host/quality.ts` | The tier and render scale, from the device and from measured frames |
| `host/sound.ts`, `host/signal.ts`, `host/controls.ts` | The sound's sources, the built-in loop and test signals, and the buttons |
| `host/input.ts` | Pointer, pinch, and wheel |
| `host/wasm.ts`, `host/inflate.ts` | The module in the page: decompressed, instantiated, and viewed |
| `host/say.ts` | The sentences shown where a scene cannot be drawn |
| `host/blood.ts`, `host/wire.ts`, `host/main.ts` | The `blood` kind: the module's exports, the commands, and the page's entry |

A kind plugs into the table in `cli/kinds.ts`: `prepare` completes a folder `new` copied from a template, and `build`
returns the page's script and module. `cli/page.ts` puts them in `host/page.html`, which every kind shares. The
`blood` kind's script is the host's modules with their types stripped, joined without a bundler
(`cli/bundle.ts`); a kind with dependencies bundles the same ES modules with its own. `templates/` is listed by
folder, so a new template needs no code. `look` asks nothing of a page but `window.__moody`, and `check` runs the
compiler on any scene with a `workspace.blood`.

The `three` kind (`cli/three.ts`, `three/`, `sim/`) is Three.js drawing what a Blood module simulates, bundled with the
machine's own three and esbuild. Its scene also holds `scene.ts`, its copy of `three/parts/`, `sim/`, and `assets/`, and
`build --site` writes `site/`, a static folder with no size limit, beside the one page. `three/GUIDE.md` is its
reference, and has what was measured of Blood against TypeScript.

## A scene

```text
scenes/NAME/
  workspace.blood     members kit/moody and scene, with the compiler's version pinned
  kit/                a copy of the kit, so a scene still builds after the kit moves on
  scene/              package.blood and scene.blood
  scene.json          {kind?, title, background, sound?: {media?: name}, seed?, poster_at?: seconds}
  dist/index.html     what build writes
```

`scene.blood` declares a state and three functions the kit calls: one that makes the scene, one that moves it by a
time step, and one that draws it.

## The module's exports

```text
moody_open(seed: u32) -> u64                                     a handle, 0 where it failed
moody_frame(handle: u64, input: [f32], sound: [f32], mut out: [u32]) -> u32
                                                                 words written, or, over out's length, the words needed:
                                                                 the host grows out and calls moody_redraw
moody_redraw(handle: u64, mut out: [u32]) -> u32                 the same frame again, with no time passing
moody_restore(handle: u64) -> u32                                the context was lost: upload everything again next frame
moody_close(handle: u64) -> u32
```

The exports take each slice as a pointer and a length, and `moody_root` in the scene keeps them all alive. The scene
package's manifest declares `ffi: Ffi { symbols: ["moody_*"] }`.

`input` is, by index: 0 seconds since the start, 1 the step in seconds (at most 0.1), 2 and 3 the drawing buffer's
width and height in pixels, 4 the device's pixel ratio, 5 the quality tier (0 low, 1 medium, 2 high, 3 ultra), 6 the
render scale, 7 and 8 the pointer (-1 to 1, y up), 9 whether it is down, 10 and 11 the drag since the last frame in
CSS pixels, 12 the wheel or pinch since the last frame as the natural
logarithm of the zoom asked for (positive is closer), 13 whether the pointer is coarse, 14 whether the person asked
for reduced motion, 15 whether sound plays, 16 the sound's sample rate, 17 seconds into the sound, 18 to 23 zero.

A test signal, set through `window.__moody.setSound`, is heard at 48 kHz with seconds into the sound equal to the
scene's clock.

`sound` is the last 2048 mono samples (-1 to 1), or empty where nothing plays. The kit finds the bands, the level, and the
beats itself, so they are tested with `blood test` and are the same in every browser.

## The commands of a frame

A frame is little-endian 32-bit words, read in place from the module's memory. Each command is a header word,
`op | (words after the header << 8)`, then its words; floats are their bits. Text and bytes are a length in bytes, then
the bytes padded to a word. Every kind of object has its own small numbers, chosen by the scene from 1; 0 is none, and
target 0 is the canvas, which has no depth buffer and no multisampling.

The host sets no state a command does not name, skips a command that sets what is already set, and reports a shader that
does not compile with the pass's name and the line. The table and the encoder (`moody.Gl`) are in `gl.blood`; it covers
programs, uniform blocks and uniforms by slot, buffers (vertex, index, uniform), vertex arrays with per-instance
attributes, 2D, cube, 3D, and array textures and their mips, floating-point render targets with several attachments,
depth textures with comparison, multisampled renderbuffers, resolves, invalidation, depth, cull, blend, scissor,
polygon offset, and color mask state, viewport and clears, indexed and instanced draws, and deletion. Floating-point
formats are uploaded as `f32` values.

## The page

One file of at most 1 MiB; `build` prints its size and fails over it. The module is in it as base64 of its raw
DEFLATE stream and is decompressed by the page's own code, so nothing depends on `DecompressionStream`. The host is
written as erasable TypeScript and stripped at build. The module uses WebAssembly SIMD, so the oldest Safari that runs
a scene is 16.4; an older one reads the sentence that says so.

The sound is the scene's `sound.media` (in the page as `moody-media://NAME`, which Moody replaces with an address),
a file the person picks or drops, the built-in loop where the scene brings neither, or the microphone where the page
stands on its own. A scene without `sound` in `scene.json` has no sound controls. Nothing sounds before a press.

`window.__moody` is what a check drives: `ready`, `tier`, `scale`, `fps`, `frames`, `gpu`, `problems`,
`step(seconds, stride)` (freezes the clock and moves the scene that much further; a `three` scene draws only the last
of those frames), `run()`, `setTier(n, scale)`, and `setSound(samples or "beat", "quiet", "sweep", or null)`. Setting
`window.__moodyFreeze` before the page's script starts it frozen.

## Quality

A device starts at a tier the host guesses from its pointer, its screen, its cores, and its graphics card's name, then the host
measures: it lowers the render scale first, then the tier, and raises them again only after a long steady stretch, so the
picture never pumps. A phone starts no higher than medium and renders at no more than twice its CSS size. The kit
reads the tier for what costs time: shadow size, samples, passes, and instances. A scene looks like itself at every tier.

A page that is hidden or off screen draws nothing.

## Installing

The folder is self-contained (`moody-blood`, `cli/`, `host/`, `kit/`, `templates/`) and runs from wherever it is
copied, `/opt/moody-blood` in the image. It needs Node 22.13 or later, the Blood compiler (`MOODY_BLOOD`, `PATH`,
`~/.blood/bin`, or `/opt/blood`), Clang and `wasm-ld`, and for `look` Playwright (Node's, or the one the Python
package carries) with a Chrome (`CHROME`). The compiler's caches follow `BLOOD_CACHE_DIR`, `BLOOD_DB`, and
`BLOOD_PKG_CACHE`; nothing uses the network.
