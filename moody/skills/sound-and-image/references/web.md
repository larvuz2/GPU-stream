<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# A web page that moves with a sound

The kit is one script, `SoundMap`, and `moody-sound inline` puts it into your page with the song's control track, so that
the page asks the network for nothing but its library and its sound. It works the same beside every library below, because
each does one thing: **the kit writes your bindings, then calls your drawing.**

## The whole chain

```text
workspace(command="moody-sound map song.mp3 --sheet song.png", description="Measuring the song")
workspace(command="moody-sound map song.mp3 --cues '18 drop'", description="Naming the turn it found at 18 seconds")
workspace(command="moody-sound inline page.html --control song.control.json --audio score --out page.out.html", description="Putting the track in the page")
workspace(command="cutroom look page.out.html --media score=song.mp3 --click '#play' --out look.png && cutroom listen --page page.out.html --media score=song.mp3 --click '#play' --seconds 20 --cues '18 drop'", description="Opening the page and playing it")
preview("workspace", path="look.png", look=true, step=true)
```

Their one file is enough. The first `map` prints a `low` and a `high` for every channel of this song: take yours from there
and not from the examples. It also prints the sections, each with its level. They are a proposal (about one in four is over a second
from a real change), so name the one turn the picture should build to after you found it on the sheet. A WAV
is made an MP3 first (`ffmpeg -v error -y -i song.wav -b:a 160k song.mp3`) and kept in the library. Where there are
stems, add `--stems` and bind to `drums.kick` in place of `kick`.

Then publish `page.out.html` with the `artifact` tool as its `path`, with
`media: [{"name": "score", "tag": "the-song", "kind": "audio"}]`. `--audio score` has made the page ask for
`moody-media://score`, which is that entry. `inline` prints the page's size: 1,000 kB is the most, a track of 34 seconds
takes 157, or 359 with its stems, and the kit 49. Over it: `--rate 30` halves the track, `--no-spectrum` leaves out the bands (not for a
landscape or bars), and `--channels level,bass` keeps those alone. Run `inline` again after every change of the page.

In the page, `await SoundMap.open()` **with nothing in its brackets** finds the track and the sound that were put in.
Open the scene before the press, so that the press only calls `play()`. Sound starts on a press and never before one: a button with an id, which `look`, `listen`, and the film below press or hide.

## Bindings

```js
const sm = (window.sm = await SoundMap.open());
sm.bind('#word', 'style.scale', { from: 'drums.kick', release: 0.25, to: [1, 1.18] });            // CSS
sm.bind('body', 'style.--warm', { from: 'bass', low: 0.3, high: 0.8, release: 0.4, to: [0, 1] });  // a custom property
sm.bind('#sun', 'attr.r', { from: 'drums.kick', release: 0.25, to: [20, 30] });                    // an SVG attribute
sm.bind(mesh, 'material.emissiveIntensity', { from: 'bass', low: 0.3, high: 0.8, to: [0, 2] });    // any object's field
sm.bind((value) => tween.progress(value), '', { from: 'drums.kick', release: 0.25 });              // or a function
sm.bind('#word', 'style.--soft', { from: 'until:drop', over: 4, to: [0, 14] });                    // a build to a cue
sm.bind('#veil', 'style.opacity', { from: 'hit:drop', release: 0.3, to: [0, 0.8] }, { flash: true }); // whole-picture light
sm.onFrame(draw);                                                                                  // after all of them
play.onclick = () => sm.play();
```

- `from`: a channel (`level`, `sub`, `bass`, `low`, `mid`, `high`, `air`, `bright`, `width`, `flux`), a hit (`onset`,
  `kick`, `snare`, `hat`), a stem's (`drums.kick`, `voice.level`), the clock (`beat` or `bar` with `every`, `lfo`,
  `time`), or a cue: `until:drop` climbs to it over `over` seconds and lets go there, `since:drop` climbs after it and
  stays, `hit:drop` jumps and dies away, `cue:drop` is 0 before and 1 after.
- `low` and `high` are the ones `map` printed. Hits need neither.
- **A drum out of a full mix.** `kick` hears the bass too: 29 kicks where the song had 20. Count them against the beats, and
  where there are too many, read a gate off the sheet: in that song the false ones were weaker, and `kick` with `low` 0.66
  left the drum alone; elsewhere it is `bass`, `low` just over what it holds between two hits. `snare` is right more often.
  The drums' own stem is the sure way.
- To run it: `sm.play()`, `sm.pause()`, `sm.seek(second)`, `sm.playing`, and `sm.seconds`, the length, for a button that
  pauses and a bar to drag. `sm.calm` is whether whole-picture flashes are held to three a second.
- Knobs for the person, or for the Score Room around the page: `sm.expose({ size: { min: 0.5, max: 2, value: 1, label: 'Size' } },
  { size: { from: 'bass', to: [0.7, 1.8] } })`, the knobs and then what moves each. In `onFrame`, `sm.values.size` is the number now.
- To read without binding: `sm.time`, `sm.beat`, `sm.get('bass')`, `SoundMap.bands(sm, 32)` (each has `index` and
  `level`), and `sm.spectrum(second, array)`, the 32 bands at **any** second, which is how a picture looks ahead.
- `sm.dice()` in place of `Math.random()`, and `sm.time` in place of `performance.now()`: the same picture at each run.
- A ready look: put `--looks` on `inline`, then
  `sm.look(SoundMap.LOOKS.find(({ name }) => name === 'kick-punch'), { scale: ['#picture', 'style.scale'] })`.
  `moody-sound maps --looks` lists them with what each suits.

## One worked page: a landscape made of their song

Each row of the land is a moment of the song, so the hills that come toward you are what you are about to hear. It asks
for their one file and the cue `drop`, and was drawn, played, and filmed as it stands. On a phone the same road is narrower and still in the middle.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Hills</title>
<style>html, body { margin: 0; height: 100%; background: linear-gradient(#0b1026 20%, #40305a 50%, #c96f4a 62%); overflow: hidden } canvas { display: block }
#play { position: fixed; left: 50%; bottom: 8%; translate: -50%; font: 600 16px system-ui; padding: 14px 28px; border: 0; border-radius: 99px; background: #fff; color: #05060d }</style>
<script type="importmap">{"imports": {"three": "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js"}}</script>
</head>
<body>
<button id="play">Play</button>
<script type="module">
import * as THREE from 'three';
const sm = (window.sm = await SoundMap.open());
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
document.body.prepend(renderer.domElement);
const world = new THREE.Scene();
world.fog = new THREE.Fog(0x8a4f50, 14, 48);
const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
const ground = new THREE.PlaneGeometry(60, 50, 119, 99).rotateX(-Math.PI / 2);
const hills = new THREE.Mesh(ground, new THREE.MeshStandardMaterial({ color: 0x6f7fb0, flatShading: true }));
const sun = new THREE.DirectionalLight(0xffb070, 3);
sun.position.set(-6, 7, -14);
world.add(hills, sun, new THREE.HemisphereLight(0x8fa6ff, 0x201030, 1.2));

// The land is the last eight seconds of the sound: each row back is a moment further on.
const places = ground.attributes.position;
const put = { lift: 1, near: 0 };
sm.bind(put, 'lift', { from: 'level', low: 0.35, high: 0.8, attack: 0.3, release: 1, to: [0.5, 1.4] });
sm.bind(sun, 'intensity', { from: 'kick', release: 0.35, to: [2, 7] });
sm.bind(put, 'near', { from: 'until:drop', over: 4, to: [0, 1] });
const bands = new Float32Array(32);
const draw = () => {
  for (let row = 0; row < 100; row += 1) {
    sm.spectrum(sm.time + (99 - row) * 0.08, bands); // the track knows the whole song, so a picture can look ahead
    for (let column = 0; column < 120; column += 1) {
      const index = row * 120 + column;
      const at = Math.max(0, Math.abs(places.getX(index)) - 1.5); // flat down the middle, the lows beside it, the highs far out
      const band = Math.min(30, at);
      const level = bands[Math.floor(band)] * (1 - (band % 1)) + bands[Math.floor(band) + 1] * (band % 1);
      places.setY(index, Math.min(1, at / 3) * level ** 2 * 11 * put.lift);
    }
  }
  places.needsUpdate = true;
  camera.position.set(0, 3.2 - put.near * 1.4, 24);
  camera.lookAt(0, 2.5, 0);
  renderer.render(world, camera);
};
const resize = () => { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); draw(); };
addEventListener('resize', resize);
resize();
sm.onFrame(draw);
play.onclick = async () => { await sm.play(); play.hidden = true; };
</script>
</body>
</html>
```

To make it theirs: change the two colors of the sky and the fog with them, the height (`11`), how far ahead it sees
(`0.08` seconds a row), and give the camera one turn at the cue. Three more pages of this size are in
[experiments.md](experiments.md): a road, a vessel turned from a wave, and a field of dust.

## Each library: whose clock runs

A library left on its own clock swims against the sound, and no frame of a film comes out twice the same. Stop its clock,
and draw inside `sm.onFrame`. What follows was run on the release named, and each value read back was the mapping's own.

| Library | Stop its clock | Draw | Mind |
|---|---|---|---|
| Three.js 0.188 | no `setAnimationLoop` | `sm.onFrame(() => renderer.render(scene, camera))` | render again in the resize listener; `frustumCulled = false` on an `InstancedMesh`; a number put in `color.r` is linear light |
| GSAP 3.15 | every tween and timeline `paused: true` | `SoundMap.followTimeline(sm, timeline, 0)` runs one with the song; a hit is `sm.bind((v) => tween.progress(v), '', {from: 'kick'})` | such a tween has `ease: 'none'`, or two curves lie on each other |
| Lottie 5.13 | `autoplay: false, loop: false` | `SoundMap.followLottie(sm, animation)` runs it with the song; with a mapping as third argument, a hit runs it through | loaded by `path`: wait for `DOMLoaded` |
| p5 1.11 and 2.4 | `p.noLoop()` in `setup` | `sm.onFrame(() => sm.wait(Promise.resolve(p.redraw())))` | `p.pixelDensity(1)`; `p.randomSeed(sm.dice(1) * 1e9)` in `draw` |
| PixiJS 8.24 | `app.init({ autoStart: false, sharedTicker: false })` | `sm.onFrame(() => app.render())` | `await app.init(...)` first; `angle` is degrees |
| Babylon.js 9.40 | no `runRenderLoop` | `sm.onFrame(() => scene.render())` | bind `scaling`, not `scale`; `await scene.whenReadyAsync()`; `engine.resize()` yourself |
| D3 7.9 | no `transition()` | `sm.onFrame(() => bars.data(SoundMap.bands(sm, 32)).attr('height', (d) => 200 * d.level))` | `bind` takes `selection.node()` |
| A `<video>` | the kit holds it to the song | `SoundMap.followVideo(sm, video)` | `muted` and `playsinline` on the tag |

In Three.js, many bars at once: `SoundMap.bars(sm, instancedMesh, new THREE.Object3D(), (dummy, level, index) => {
dummy.position.x = index * 0.3; dummy.scale.y = 0.05 + level * 3; })`. Glow on a pass: `sm.bind(bloomPass, 'strength',
{from: 'bass', low: 0.3, high: 0.8, to: [0.2, 1]})`.

**Canvas and SVG.** Bind into a plain object, then draw from it:

```js
const put = { size: 0.2, turn: 0 };
sm.bind(put, 'size', { from: 'drums.kick', release: 0.25, to: [0.2, 0.3] });
sm.bind(put, 'turn', { from: 'beat', every: 16, to: [0, Math.PI * 2] });
sm.onFrame(() => {
  const points = SoundMap.bands(sm, 32).map(({ index, level }) => `${index * 6.45 - 100} ${44 - 40 * level}`);
  line.setAttribute('d', `M${points.join('L')}`); // a <path id="line"> in a viewBox of -100 -56 200 112
});
```

**GLSL, with nothing but WebGL2.** `SoundMap.numbers(sm)` is every number by the name a uniform has: `uTime`, `uBeat`,
`uBar`, `uLevel`, `uBass`, `uKick`, and so on. The spectrum is a texture laid out as Shadertoy's sound input:

```js
const sound = SoundMap.audioTexture(gl, sm); // y 0.25 is the spectrum, 0.75 the wave
const mine = { uPunch: 1 };
sm.bind(mine, 'uPunch', { from: 'drums.kick', release: 0.25, to: [1, 1.35] });
sm.onFrame(() => {
  gl.useProgram(program);
  sound.bind(0);
  SoundMap.setUniforms(gl, program, { ...SoundMap.numbers(sm), ...mine }); // a uniform the shader has not is passed over
  gl.drawArrays(gl.TRIANGLES, 0, 3);
});
```

In the shader, add light as light and convert once, last:

```glsl
vec3 toCode(vec3 v) { return mix(12.92 * v, 1.055 * pow(v, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, v)); }
// light = background + glow * uBass;   color = vec4(toCode(light / (1.0 + light)), 1.0);
```

## The same page as a film

Put the page's sound in by its file's name, since a film has no media list, and save this beside it as `film.py`:

```text
workspace(command="moody-sound inline page.html --control song.control.json --audio song.mp3 --out film.html && /opt/studio/venv/bin/python film.py film.html song.mp3 film.mp4 20 24 1280x720 && moody-sound check film.mp4 song.mp3", description="Drawing the page into a film")
```

```python
"""film.py PAGE.html SOUND OUT.mp4 SECONDS [FPS] [WIDTHxHEIGHT]: a page that moves with a sound, drawn frame by frame."""
import functools, http.server, os, subprocess, sys, threading
from playwright.sync_api import sync_playwright

page, sound, out, seconds, fps, size = (*sys.argv[1:], "30", "1920x1080")[:6]
width, height = map(int, size.split("x"))
http.server.SimpleHTTPRequestHandler.log_message = lambda *_: None
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory="."))
threading.Thread(target=server.serve_forever, daemon=True).start()
film = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", fps, "-i", "-", "-i", sound, "-map", "0:v", "-map", "1:a",
        "-t", seconds, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", out]
draw = """async ([n, fps]) => {
  if (window.frame && window.frame !== window.frames) await window.frame(n, fps); else if (window.seek) await window.seek(n / fps);
  else { sm.frame(n, fps); await sm.settled(); }
  await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
}"""
with sync_playwright() as play:
    chrome = play.chromium.launch(executable_path=os.environ.get("CHROME", "/opt/hyperframes/chrome/chrome"), args=["--enable-unsafe-swiftshader"])
    view = chrome.new_page(viewport={"width": width, "height": height})
    view.goto(f"http://127.0.0.1:{server.server_port}/{page}")
    view.add_style_tag(content="#play { display: none }")
    view.wait_for_function("window.sm || window.frame || window.seek")
    with subprocess.Popen(film, stdin=subprocess.PIPE) as made:
        for n in range(round(float(seconds) * float(fps))):
            view.evaluate(draw, [n, float(fps)])
            made.stdin.write(view.screenshot(type="jpeg", quality=95))
```

What runs past a minute is a job: `selkies-modal-job start film -- ...`, then `wait film`.
20 seconds of the landscape at 1280 by 720 and 24 frames took one to two minutes; a 2D page is three times as fast. A page of
yours with a `frame(n, fps)` or a `seek(second)` of its own is driven by it. What is fed by its own last frame (trails,
feedback) is right only when drawn in order from the start, as this does.

## When it goes wrong

| You see | Look for |
|---|---|
| nothing moves, and a request for a `.json` fails | `SoundMap.open({...})` with an address in it: leave the brackets empty and run `inline` again |
| nothing moves, no error | no press, or `low` above what this sound reaches: `sm.get('bass')` while it plays |
| `bind` throws | the field does not exist there: `style.scale` and not `scale` on an element |
| it runs on a laptop and stutters on a phone | `cutroom look` prints the frames a second: fewer points, `devicePixelRatio` at most 2 |
| it plays at your side and not when opened as a file | it asks for its sound beside it: write the sound in, as below |
| `listen --page` says that nothing lands on a cue | its `0:00` line: cues count from where the page's sound begins. Where yours is silent at first, `--zero press` |

**One file they open by double-click**: `moody-sound inline page.html --control song.control.json --audio song.mp3 --embed --out
open-me.html` writes the sound into the page. It played that way in Chrome; 34 seconds of MP3 made it 1,118 kB, which is over
what can be published, so publish the other one. The library still comes from the network.

Live, a page on a software-drawn Chrome showed a hit 28 to 69 ms after it: that is the screen, not the mapping, and the film
of the same page is the one to measure. `check` watches a page from its beginning: `--start` is for a video. A person's
microphone (`SoundMap.open({ live: 'mic' })`) was never tried on a real one, and a published page may not be given one.
