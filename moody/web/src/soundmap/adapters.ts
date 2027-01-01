/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A scene with each of the libraries a picture is made in. None of them is imported: what is asked
 * of an object is only the few methods named here. Most need no code but `bind`.
 *
 * | Made in | How |
 * |---|---|
 * | CSS | `sm.bind(element, 'style.--glow', {from: 'bass'})`, and `filter: brightness(calc(1 + var(--glow)))` |
 * | SVG | `sm.bind(circle, 'attr.r', {from: 'kick', to: [40, 60]})`; displacement: `sm.bind(map, 'attr.scale', …)` |
 * | Canvas 2D | `sm.onFrame((t) => { context.clearRect(…); context.arc(x, y, 40 + 20 * sm.get('kick'), 0, 7); … })` |
 * | WebGL | `sm.onFrame(() => { gl.useProgram(program); setUniforms(gl, program, numbers(sm)); gl.drawArrays(…); })` |
 * | A Shadertoy shader | `const sound = audioTexture(gl, sm)`, `sound.bind(0)` before each draw, and `iChannel0` at 0 |
 * | Three.js, an object | `sm.bind(mesh, 'scale', {from: 'kick', to: [1, 1.3]})`, `sm.bind(light, 'intensity', …)` |
 * | Three.js, a shader | `new ShaderMaterial({uniforms: {...liveUniforms(sm), uMine: {value: 1}}, …})` |
 * | Three.js, the post chain | `sm.bind(bloomPass, 'strength', {from: 'drums.level', to: [0.2, 1.4]})` |
 * | Three.js, many bars | `bars(sm, instancedMesh, dummy, (object, level) => object.scale.set(1, 1 + 9 * level, 1))` |
 * | Babylon.js | `sm.bind(mesh, 'scaling', {from: 'kick', to: [1, 1.3]})`, `sm.bind(material, 'emissiveColor.r', …)`, `sm.onFrame(() => scene.render())` in place of `runRenderLoop` |
 * | PixiJS | `sm.bind(sprite, 'scale', …)`, `sm.bind(blurFilter, 'strength', …)`; with `autoStart: false`, `sm.onFrame(() => app.render())` |
 * | p5.js | `noLoop()` in `setup`, then `sm.onFrame(() => sm.wait(Promise.resolve(redraw())))`, and `sm.get('bass')` in `draw` |
 * | GSAP | `followTimeline(sm, timeline)` holds it to the sound; `sm.bind((u) => tween.progress(u), '', {from: 'kick'})`, the tween `paused` |
 * | Lottie | `followLottie(sm, animation)`, or by a mapping: `followLottie(sm, animation, {from: 'bar', every: 4})` |
 * | D3 | `sm.onFrame(() => bar.data(bands(sm, 24)).attr('height', (d) => 200 * d.level))`, and no `transition()` |
 * | HTML video | `followVideo(sm, video)`, sought frame by frame in a render |
 *
 * A render loop of the library's own (`renderer.setAnimationLoop`, a ticker) and the scene's may run
 * side by side: the numbers are then a frame old at most. To have one, call `sm.update()` first
 * thing in the library's, and never `requestAnimationFrame` again.
 *
 * To be rendered, a picture has to be drawn inside `onFrame` and nowhere else, from `sm.time` and not
 * from a clock of its own, with its chances from `sm.dice()` and not `Math.random()`.
 * @module
 */
import { CHANNEL_NAMES, EVENT_NAMES } from './control';
import { bandEdges } from './meter';
import type { Mapping } from './mapper';
import type { Scene } from './scene';

/**
 * Everything a shader usually asks, as plain numbers: `uTime`, `uBeat`, and `uBar`; each channel,
 * `uLevel`, `uSub`, `uBass`, `uLow`, `uMid`, `uHigh`, `uAir`, `uBright`, `uNoise`, `uWidth`, `uFlux`,
 * and `uPeak`, the largest since the last frame; and how far the last hit still rings, `uOnset`,
 * `uKick`, `uSnare`, and `uHat`.
 *
 * @param scene The scene.
 * @param stem A stem to read in place of the mix.
 * @returns The numbers by name.
 */
export function numbers(scene: Scene, stem = ''): Record<string, number> {
  const prefix = stem === '' ? '' : `${stem}.`;
  const named = (name: string): string => `u${name.charAt(0).toUpperCase()}${name.slice(1)}`;
  return {
    uTime: scene.time,
    uBeat: scene.beat,
    uBar: scene.bar,
    ...Object.fromEntries([...CHANNEL_NAMES, ...EVENT_NAMES].map((name) => [named(name), name === 'peak' ? scene.peak(prefix + name) : scene.get(prefix + name)])),
  };
}

/** What is asked of a WebGL context to set uniforms. */
type Uniforms = Pick<WebGLRenderingContext, 'getUniformLocation' | 'uniform1f' | 'uniform2fv' | 'uniform3fv' | 'uniform4fv'>;

/**
 * Sets those uniforms a program has, and passes over the rest.
 *
 * @param gl The context, which uses the program now.
 * @param program The program.
 * @param values A number, or two to four of them, by name.
 */
export function setUniforms(gl: Uniforms, program: WebGLProgram, values: Readonly<Record<string, number | readonly number[]>>): void {
  for (const [name, value] of Object.entries(values)) {
    const place = gl.getUniformLocation(program, name);
    if (place === null) {
      continue;
    }
    if (typeof value === 'number') {
      gl.uniform1f(place, value);
    } else {
      const set = value.length === 2 ? 'uniform2fv' : value.length === 3 ? 'uniform3fv' : 'uniform4fv';
      gl[set](place, [...value]);
    }
  }
}

/** The width of a Shadertoy sound texture. */
const TEXTURE_WIDTH = 512;
/** The highest frequency its first row shows, in hertz. */
const TEXTURE_TOP_HZ = 12000;

/**
 * Writes what Shadertoy's sound input holds: 512 by 2, one byte each. The first row is the spectrum
 * from 0 to 12 kHz in equal steps, and the second the waveform with silence at 128.
 *
 * The spectrum is spread from the track's 32 bands, so that it is smoother than Shadertoy's, and it
 * is on the scale of the channels, -60 dB to full scale, where Shadertoy's runs from -100 to -30 dB.
 * The waveform needs the sound itself: heard live, analyzed here, or opened with `wave: true`.
 * Without it the second row rests at 128.
 *
 * @param scene The scene.
 * @param into 1024 bytes; fresh where left out.
 * @returns The bytes.
 */
export function soundPixels(scene: Scene, into = new Uint8Array(2 * TEXTURE_WIDTH)): Uint8Array {
  const spectrum = scene.spectrum();
  const { low, high } = scene.spectrumRange;
  const step = Math.log(high / low) / spectrum.length;
  for (let x = 0; x < TEXTURE_WIDTH; x += 1) {
    const hertz = ((x + 0.5) * TEXTURE_TOP_HZ) / TEXTURE_WIDTH;
    const position = Math.min(spectrum.length - 1, Math.max(0, Math.log(hertz / low) / step - 0.5));
    const band = Math.floor(position);
    const here = spectrum[band] ?? 0;
    into[x] = Math.round(255 * (here + ((spectrum[band + 1] ?? here) - here) * (position - band)));
  }
  const wave = scene.wave(new Float32Array(TEXTURE_WIDTH));
  for (let x = 0; x < TEXTURE_WIDTH; x += 1) {
    into[TEXTURE_WIDTH + x] = Math.min(255, Math.max(0, Math.round(128 + 127 * (wave[x] ?? 0))));
  }
  return into;
}

/** A sound texture on a graphics card. */
export interface SoundTexture {
  readonly texture: WebGLTexture;
  /** Brings it to the scene's moment and binds it to a texture unit. */
  bind(unit: number): void;
}

/**
 * Makes a Shadertoy sound texture ({@link soundPixels}).
 *
 * @param gl The context, WebGL 1 or 2.
 * @param scene The scene.
 * @returns The texture, whose `.x` is the value.
 */
export function audioTexture(gl: WebGLRenderingContext | WebGL2RenderingContext, scene: Scene): SoundTexture {
  const texture = gl.createTexture();
  const pixels = new Uint8Array(2 * TEXTURE_WIDTH);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  for (const [name, value] of [
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
    [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
    [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
    [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
  ] as const) {
    gl.texParameteri(gl.TEXTURE_2D, name, value);
  }
  return {
    texture,
    bind: (unit) => {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, TEXTURE_WIDTH, 2, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, soundPixels(scene, pixels));
    },
  };
}

/**
 * Uniforms as Three.js keeps them, `{uBass: {value: 0}, …}`, brought along on every frame.
 *
 * @param scene The scene.
 * @param stem A stem to read in place of the mix.
 * @returns The uniforms of {@link numbers}, to spread into a material's.
 */
export function liveUniforms(scene: Scene, stem = ''): Record<string, { value: number }> {
  const uniforms = Object.fromEntries(Object.entries(numbers(scene, stem)).map(([name, value]) => [name, { value }]));
  scene.onFrame(() => {
    for (const [name, value] of Object.entries(numbers(scene, stem))) {
      const uniform = uniforms[name];
      if (uniform !== undefined) {
        uniform.value = value;
      }
    }
  });
  return uniforms;
}

/** One band of the spectrum, as data to draw. */
export interface Band {
  readonly index: number;
  /** Its lower and upper edge, in hertz. */
  readonly from: number;
  readonly to: number;
  /** From 0 to 1. */
  readonly level: number;
}

/**
 * The spectrum now as a list of bands, as many as the picture has bars.
 *
 * @param scene The scene.
 * @param count How many.
 * @returns The bands, low to high: each the loudest of those it covers, or read between two where
 *   there are more bars than bands.
 */
export function bands(scene: Scene, count = 32): Band[] {
  const spectrum = scene.spectrum();
  const { low, high } = scene.spectrumRange;
  const edges = bandEdges(low, high, count);
  const scale = spectrum.length / count;
  return Array.from({ length: count }, (_, index) => {
    const position = Math.max(0, (index + 0.5) * scale - 0.5);
    const here = spectrum[Math.floor(position)] ?? 0;
    const level =
      scale >= 1
        ? Math.max(...spectrum.subarray(Math.floor(index * scale), Math.ceil((index + 1) * scale)))
        : here + ((spectrum[Math.floor(position) + 1] ?? here) - here) * (position % 1);
    return { index, from: edges[index] ?? 0, to: edges[index + 1] ?? 0, level };
  });
}

/** What is asked of a Three.js `InstancedMesh`. */
export interface Instanced<Matrix> {
  readonly count: number;
  readonly instanceMatrix: { needsUpdate: boolean };
  setMatrixAt(index: number, matrix: Matrix): void;
}

/**
 * Drives every instance of a Three.js `InstancedMesh` by a band of the spectrum.
 *
 * @param scene The scene.
 * @param mesh The mesh.
 * @param dummy An `Object3D` to work each instance's place out on.
 * @param place Puts the dummy where the instance goes.
 * @returns Stops it.
 */
export function bars<Matrix, Dummy extends { readonly matrix: Matrix; updateMatrix(): void }>(
  scene: Scene,
  mesh: Instanced<Matrix>,
  dummy: Dummy,
  place: (dummy: Dummy, level: number, index: number) => void,
): () => void {
  return scene.onFrame(() => {
    for (const { index, level } of bands(scene, mesh.count)) {
      place(dummy, level, index);
      dummy.updateMatrix();
      mesh.setMatrixAt(index, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
  });
}

/**
 * Holds a GSAP timeline to the sound: it stands where the sound does, runs when it runs, and is
 * drawn right at any frame of a render.
 *
 * @param scene The scene.
 * @param timeline The timeline, or a tween.
 * @param start The second of the sound it starts at.
 * @returns Lets it go, stopped.
 */
export function followTimeline(scene: Scene, timeline: { pause(): unknown; seek(second: number, suppressEvents: boolean): unknown }, start = 0): () => void {
  timeline.pause();
  return scene.onFrame((second) => {
    timeline.seek(Math.max(0, second - start), false);
  });
}

/**
 * Holds a Lottie animation to the sound.
 *
 * @param scene The scene.
 * @param animation What `lottie.loadAnimation` answers, loaded with `autoplay: false`.
 * @param mapping What moves it from its first frame, 0, to its last, 1; the sound's own time, over and
 *   over, where left out.
 * @returns Lets it go, stopped.
 */
export function followLottie(
  scene: Scene,
  animation: { readonly totalFrames: number; readonly frameRate: number; goToAndStop(frame: number, isFrame: boolean): unknown },
  mapping?: Mapping | string,
): () => void {
  return scene.onFrame((second) => {
    const last = Math.max(0, animation.totalFrames - 1);
    animation.goToAndStop(mapping === undefined ? (second * animation.frameRate) % Math.max(1, animation.totalFrames) : last * Math.min(1, Math.max(0, scene.value(mapping))), true);
  });
}

/** How far a running video may be from where it should stand before it is sought, in seconds; nearer, its speed makes up for it. */
const VIDEO_DRIFT_SEC = 0.12;
/** How far into a frame a video is sought, in seconds: files round a frame's time to a millisecond, and its very edge may show the one before. */
const INTO_FRAME_SEC = 0.001;
/** The longest a render waits for one sought frame, in milliseconds. */
const SEEK_WAIT_MS = 5000;

/**
 * Holds a muted video to the sound.
 *
 * While the sound plays, the video plays by itself at the speed `place` moves at, a little faster or
 * slower where it is off, and is sought only where it is far off. Otherwise, and where `place` stands
 * or runs backward, it is sought to the very moment, and {@link Scene.settled} waits until its
 * picture is there.
 *
 * @param scene The scene.
 * @param video The video.
 * @param place The second of the video to show at a second of the sound.
 * @returns Lets it go, stopped.
 */
export function followVideo(scene: Scene, video: HTMLVideoElement, place: (second: number) => number = (second) => second): () => void {
  video.muted = true;
  const stop = scene.onFrame((second) => {
    const wanted = Math.min(Number.isFinite(video.duration) ? video.duration : Infinity, Math.max(0, place(second)) + INTO_FRAME_SEC);
    const late = wanted - video.currentTime;
    const speed = (place(second + 0.1) - place(second)) * 10;
    if (scene.playing && !scene.still && speed >= 0.1 && speed <= 8) {
      video.playbackRate = speed * (1 + Math.min(0.05, Math.max(-0.05, late)));
      if (video.paused) {
        void video.play().catch(() => undefined);
      }
      if (Math.abs(late) > VIDEO_DRIFT_SEC && !video.seeking) {
        video.currentTime = wanted;
      }
      return;
    }
    if (!video.paused) {
      video.pause();
    }
    if (Math.abs(late) > 1e-4) {
      const sought = new Promise<void>((resolve) => {
        video.addEventListener('seeked', () => {
          resolve();
        }, { once: true });
        setTimeout(resolve, SEEK_WAIT_MS);
      });
      scene.wait(sought);
      video.currentTime = wanted;
    }
  });
  return () => {
    stop();
    video.pause();
  };
}
