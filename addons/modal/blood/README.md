# Blood scenes

3D scenes, shaders, and audio-reactive visuals written in [Blood](https://github.com/anomalyco/blood), compiled to
WebAssembly, and published as one HTML page that runs in Safari and Chrome on a computer or a phone. Moody's agent
uses it where the person asks for Blood by name, and nowhere else (`moody/skills/blood`).

## Who owns what

| Part | Where | Owns |
|---|---|---|
| The scene | `scenes/NAME/scene/*.blood` in the project | What is in the picture: the one part written for each piece |
| The kit | `kit/moody/*.blood` | Meshes, camera, materials, light, shadows, the passes, particles, and what a sound is doing |
| The wire | `kit/moody/gl.blood` and `host/host.js` | The list of WebGL2 commands a frame is. One table, tested to be the same on both sides |
| The host | `host/host.js`, `host/page.html` | The canvas, the clock, input, sound, the device's quality, a lost context, and what a page shows without WebGL2 |
| The commands | `moody-blood` | `new`, `check`, `build`, `look` |

The kit decides every pass and holds every shader. The host knows no scene, light, or material: it runs commands. So a
scene can change a pass or add one without touching JavaScript.

WebGL2 is the one graphics interface: every supported Safari and Chrome has it, so a scene has one set of shaders
and one look. WebGPU would need a second set, on fewer phones.

## A scene

```text
scenes/NAME/
  workspace.blood     members kit and scene, with the compiler's version pinned
  kit/                a copy of the kit, so a scene still builds after the kit moves on
  scene/              package.blood and scene.blood
  scene.json          {title, background, sound: {media?: name}, poster_at: seconds}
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

`input` is, by index: 0 seconds since the start, 1 the step in seconds (at most 0.1), 2 and 3 the drawing buffer's
width and height in pixels, 4 the device's pixel ratio, 5 the quality tier (0 low, 1 medium, 2 high, 3 ultra), 6 the
render scale, 7 and 8 the pointer (-1 to 1, y up), 9 whether it is down, 10 and 11 the drag since the last frame in
CSS pixels, 12 the wheel or pinch since the last frame, 13 whether the pointer is coarse, 14 whether the person asked
for reduced motion, 15 whether sound plays, 16 the sound's sample rate, 17 seconds into the sound, 18 to 23 zero.

`sound` is the last 2048 mono samples (-1 to 1), or empty where nothing plays. The kit finds the bands, the level, and the
beats itself, so they are tested with `blood test` and are the same in every browser.

## The commands of a frame

A frame is little-endian 32-bit words, read in place from the module's memory. Each command is a header word,
`op | (words after the header << 8)`, then its words; floats are their bits. Text and bytes are a length in bytes, then
the bytes padded to a word. Ids are the kit's own small numbers.

The host sets no state a command does not name, skips a command that sets what is already set, and reports a shader that does not
compile with the pass's name and the line. The table is in `gl.blood`; it covers programs, buffers (vertex, index,
uniform), vertex arrays with per-instance attributes, 2D, cube, and 3D textures and their mips, floating-point render targets
with several attachments, depth textures, and multisampling, resolves, depth, cull, blend, and color mask state, viewport and
clear, uniforms, and indexed and instanced draws.

## Quality

A device starts at a tier the host guesses from its pointer, its screen, its cores, and its graphics card's name, then the host
measures: it lowers the render scale first, then the tier, and raises them again only after a long steady stretch, so the
picture never pumps. A phone starts no higher than medium and renders at no more than twice its CSS size. The kit
reads the tier for what costs time: shadow size, samples, passes, and instances. A scene looks like itself at every tier.

A page that is hidden or off screen draws nothing.
