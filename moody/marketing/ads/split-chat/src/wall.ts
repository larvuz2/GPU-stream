/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The wall: a theater of video screens, each with its own audience of light, as a function of time.
 *
 * The screens stand in a curved hall over a dark floor that carries their reflections and their
 * pools of light. Under each screen its viewers sit in rows, a point each; they stream in from the
 * dark, and the hero's peel off exactly as its retention curve says, fly to the point of the curve
 * where they left, and fall from it. The camera is a list of keys, and a screen's size and light
 * follow its moves, so a winner grows and the weak shrink. Nothing is kept between frames: every
 * place is computed from the time and a number's own hash, so frames can be drawn in any order.
 *
 * WebGL draws the hall, the screens, the points, and their bloom; a screen's blur away from the
 * camera's focus is its texture's own mipmaps. What has to stay sharp and lies in screen space, the
 * curve and the filmstrip, is drawn by 2D canvas on the layer above.
 * @module
 */
import { FRAME, type Playhead, type Retention, type Vec3, type WallSpec, type WallTile } from '../config.ts';
import { clamp, easeOut, hash, noise, progress, reach } from './math.ts';
import type { Media } from './media.ts';

/** The focal length in CSS pixels: a vertical view of 50 degrees. */
const FOCAL = FRAME.height / 2 / Math.tan((25 * Math.PI) / 180);
/** Where the camera looks to on screen: high, over the panel. */
const CENTER: readonly [number, number] = [FRAME.width / 2, FRAME.height * 0.36];
/** The floor's height. */
const FLOOR = -0.45;
/** A screen's height for a width of one. */
const TALL = 16 / 9;
/** The chart: the curve's box on screen, and the video's seconds across it. */
/** The video's seconds across the chart, which the filmstrip and its times share; it stays by the hero's own width. */
const CHART = { left: 96, width: 240, top: 196, height: 116, seconds: 9 } as const;
/** The filmstrip's top and height. */
const STRIP = { top: 328, height: 40 } as const;
/** How many viewers the story's screen keeps on the wall; the rest of its audience shows only while it is read. */
const STEADY = 640;

/** A color as three shares. */
type Color = readonly [number, number, number];

const WARM: Color = [1, 0.9, 0.74];
const LAVENDER: Color = [0.74, 0.72, 1];
const LOST: Color = [1, 0.34, 0.22];
const GOLD: Color = [1, 0.79, 0.3];
const CANDLE: Color = [1, 0.91, 0.72];
const EMBER: Color = [1, 0.46, 0.18];
const LIME: Color = [0.84, 0.98, 0.45];

const ATTRIBUTES = `#version 300 es
precision highp float;
`;

/** A screen: a rounded picture with a thin edge of light and a glow around it, or its reflection. */
const TILE_VERTEX = `${ATTRIBUTES}
layout(location = 0) in vec4 clip;
layout(location = 1) in vec2 uv;
out vec2 at;
void main() {
  at = uv;
  gl_Position = clip;
}`;
const TILE_FRAGMENT = `${ATTRIBUTES}
uniform sampler2D picture;
uniform float blur;
uniform float light;
uniform float fog;
uniform float mirror;
uniform float flash;
uniform float gain;
uniform vec3 edge;
in vec2 at;
out vec4 color;
void main() {
  vec2 p = (at - 0.5) * vec2(1.0, ${String(TALL)});
  vec2 q = abs(p) - vec2(0.5, ${String(TALL / 2)}) + 0.055;
  float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.055;
  float soft = max(fwidth(d), 0.001) * (1.0 + blur * 2.0);
  float inside = 1.0 - smoothstep(-soft, soft, d);
  vec3 c = min(texture(picture, vec2(at.x, 1.0 - at.y), blur).rgb * gain, vec3(1.0));
  float rim = exp(-abs(d + 0.006) * 170.0);
  c += edge * rim * 0.95 + edge * 0.18 * exp(d * 26.0) * step(d, 0.0) + flash;
  c = mix(c * light, vec3(0.028, 0.026, 0.06), fog);
  float glow = exp(-max(d, 0.0) * 19.0) * (1.0 - inside) * (0.34 + flash) * light * (1.0 - fog);
  float alpha = inside;
  vec3 lit = c * inside + edge * glow;
  if (mirror > 0.5) {
    float fade = 0.34 * pow(1.0 - at.y, 2.2);
    lit *= fade;
    alpha *= fade * 0.6;
  }
  color = vec4(lit, alpha);
}`;

/** A point of light: a bright core in a soft halo, or a soft disc where it is out of focus. */
const POINT_VERTEX = `${ATTRIBUTES}
layout(location = 0) in vec3 spot;
layout(location = 1) in vec4 tone;
uniform float ratio;
out vec4 shade;
out float wide;
void main() {
  shade = tone;
  wide = spot.z;
  gl_Position = vec4(spot.x / ${String(FRAME.width / 2)}.0 - 1.0, 1.0 - spot.y / ${String(FRAME.height / 2)}.0, 0.0, 1.0);
  gl_PointSize = abs(spot.z) * ratio;
}`;
const POINT_FRAGMENT = `${ATTRIBUTES}
in vec4 shade;
in float wide;
out vec4 color;
void main() {
  float d = length(gl_PointCoord - 0.5) * 2.0;
  float a = wide < 0.0 ? smoothstep(1.0, 0.55, d) * 0.55 : exp(-d * d * 11.0) + 0.16 * max(0.0, 1.0 - d);
  color = vec4(shade.rgb * a * shade.a, 0.0);
}`;

/** A triangle over the frame, for the passes that shade every pixel. */
const FULL_VERTEX = `${ATTRIBUTES}
out vec2 at;
void main() {
  at = vec2(gl_VertexID == 1 ? 2.0 : 0.0, gl_VertexID == 2 ? 2.0 : 0.0);
  gl_Position = vec4(at * 2.0 - 1.0, 0.0, 1.0);
}`;

/** The hall: a night sky, a horizon's haze, and the floor with each screen's pool of light on it. */
const HALL_FRAGMENT = `${ATTRIBUTES}
uniform vec3 eye;
uniform vec3 right;
uniform vec3 up;
uniform vec3 ahead;
uniform float night;
uniform float warm;
uniform float wave;
uniform vec3 source;
uniform vec4 pools[32];
uniform vec3 tints[32];
in vec2 at;
out vec4 color;
void main() {
  vec2 screen = vec2(at.x * ${String(FRAME.width)}.0, (1.0 - at.y) * ${String(FRAME.height)}.0);
  vec3 ray = normalize(ahead * ${FOCAL.toFixed(3)} + right * (screen.x - ${CENTER[0].toFixed(3)}) + up * (${CENTER[1].toFixed(3)} - screen.y));
  vec3 c = mix(vec3(0.052, 0.040, 0.112), vec3(0.008, 0.008, 0.022), clamp(ray.y * 2.6 + 0.1, 0.0, 1.0));
  c += vec3(0.10, 0.055, 0.17) * exp(-abs(ray.y + 0.03) * 13.0);
  float beam = pow(max(0.0, sin(atan(ray.x, -ray.z) * 9.0 + 1.3)), 14.0) * smoothstep(-0.05, 0.3, ray.y) * exp(-ray.y * 2.2);
  c += vec3(0.05, 0.045, 0.12) * beam;
  if (ray.y < -0.002) {
    float t = (${FLOOR.toFixed(3)} - eye.y) / ray.y;
    vec3 p = eye + ray * t;
    vec3 floorColor = vec3(0.012, 0.011, 0.026);
    float ring = length(p.xz - vec2(0.0, 6.0));
    floorColor += vec3(0.05, 0.045, 0.11) * smoothstep(0.035, 0.0, abs(fract(ring / 0.9) - 0.5) * 0.9) * exp(-t * 0.09);
    for (int i = 0; i < 32; i++) {
      if (pools[i].w <= 0.0) continue;
      vec2 d = p.xz - pools[i].xz;
      floorColor += tints[i] * pools[i].w * 0.2 / (1.0 + dot(d, d) * 2.6 + pools[i].y * pools[i].y * 1.3);
    }
    float front = length(p.xz - source.xz) - wave;
    floorColor += vec3(0.84, 0.98, 0.45) * exp(-front * front * 3.0) * 1.1 * step(0.001, wave) * exp(-wave * 0.14);
    c = mix(floorColor, c, smoothstep(9.0, 38.0, t));
  }
  c += warm * (vec3(0.17, 0.085, 0.03) * exp(-abs(ray.y + 0.08) * 3.5) + vec3(0.035, 0.02, 0.012));
  color = vec4(c * night, 1.0);
}`;

/** The passes of the bloom: what is bright, blurred along one direction, and added back. */
const BLUR_FRAGMENT = `${ATTRIBUTES}
uniform sampler2D source;
uniform vec2 step;
uniform float floorLevel;
in vec2 at;
out vec4 color;
void main() {
  vec3 sum = vec3(0.0);
  for (int i = -4; i <= 4; i++) {
    vec3 c = max(texture(source, at + step * float(i)).rgb - floorLevel, 0.0);
    sum += c * exp(-float(i * i) / 8.0);
  }
  color = vec4(sum / 5.0, 1.0);
}`;
const FINAL_FRAGMENT = `${ATTRIBUTES}
uniform sampler2D source;
uniform sampler2D bloom;
uniform float warm;
in vec2 at;
out vec4 color;
void main() {
  vec3 c = texture(source, at).rgb + texture(bloom, at).rgb * 0.75;
  vec2 q = at - 0.5;
  c *= 1.0 - dot(q, q) * 0.45;
  c *= 1.0 + 0.5 * warm;
  c += warm * vec3(0.045, 0.026, 0.008) * (1.0 - at.y * 0.5);
  c = mix(c, 1.0 - exp(-c * 1.6), smoothstep(0.75, 1.3, max(c.r, max(c.g, c.b))));
  color = vec4(c, 1.0);
}`;

/** A compiled program and where its uniforms are. */
interface Program {
  program: WebGLProgram;
  at: (name: string) => WebGLUniformLocation | null;
}

/** A picture to draw into. */
interface Target {
  frame: WebGLFramebuffer;
  texture: WebGLTexture;
  width: number;
  height: number;
}

/** The camera at a time: where it is and its three axes. */
interface Camera {
  eye: Vec3;
  right: Vec3;
  up: Vec3;
  ahead: Vec3;
  /** How far what it looks at is, which is what is sharp. */
  focus: number;
}

/** A screen at a time. */
interface Screen {
  index: number;
  tile: WallTile;
  /** Its foot's middle. */
  foot: Vec3;
  width: number;
  yaw: number;
  light: number;
  /** A white flash as it lands. */
  flash: number;
  /** Its distance ahead of the camera, which orders the drawing. */
  depth: number;
  clip: string;
  time: number;
}

const add = (a: Vec3, b: Vec3, k = 1): Vec3 => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const mix = (a: Vec3, b: Vec3, p: number): Vec3 => [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, a[2] + (b[2] - a[2]) * p];
const dot = (a: Vec3, b: Vec3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: Vec3, b: Vec3): Vec3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a: Vec3): Vec3 => add([0, 0, 0], a, 1 / (Math.hypot(...a) || 1));

/** The camera at `t`: each key moves it from where the ones before left it, and it breathes a little. */
function cameraAt(spec: WallSpec, t: number): Camera {
  let eye = spec.camera[0]?.eye ?? [0, 3, 10];
  let look = spec.camera[0]?.look ?? [0, 3, 0];
  for (const key of spec.camera.slice(1)) {
    const share = progress(t, key.at, key.over);
    const p = key.even === true ? share : reach(share);
    eye = mix(eye, key.eye, p);
    look = mix(look, key.look, p);
  }
  eye = add(eye, [(noise(t * 0.45, 3) - 0.5) * 0.09, (noise(t * 0.5, 8) - 0.5) * 0.07, 0]);
  const ahead = unit(add(look, eye, -1));
  const right = unit(cross(ahead, [0, 1, 0]));
  return { eye, ahead, right, up: cross(right, ahead), focus: Math.hypot(...add(look, eye, -1)) };
}

/** A world point in the camera's space: right, up, and ahead. */
function viewOf(camera: Camera, p: Vec3): Vec3 {
  const d = add(p, camera.eye, -1);
  return [dot(d, camera.right), dot(d, camera.up), dot(d, camera.ahead)];
}

/** Where a world point is on screen, and its depth; behind the camera the depth is not positive. */
function project(camera: Camera, p: Vec3): { x: number; y: number; depth: number } {
  const [x, y, z] = viewOf(camera, p);
  const k = FOCAL / Math.max(0.05, z);
  return { x: CENTER[0] + x * k, y: CENTER[1] - y * k, depth: z };
}

/** A curve's share at a second of the video. */
function shareAt(curve: Retention, second: number): number {
  let [at, share] = curve[0] ?? [0, 100];
  for (const [next, value] of curve) {
    if (second <= next) {
      return next === at ? value : share + ((value - share) * (second - at)) / (next - at);
    }
    [at, share] = [next, value];
  }
  return share;
}

/** The second of the video at which the curve falls below a share, or `null` where it never does. */
function leavingAt(curve: Retention, share: number): number | null {
  let [at, value] = curve[0] ?? [0, 100];
  for (const [next, after] of curve) {
    if (after < share) {
      return value === after ? next : at + ((next - at) * (value - share)) / (value - after);
    }
    [at, value] = [next, after];
  }
  return null;
}

/** The video's second at `t`. */
function secondAt(playhead: Playhead, t: number): number {
  let [at, second] = playhead[0] ?? [0, 0];
  if (t <= at) {
    return second;
  }
  for (const [next, value] of playhead) {
    if (t <= next) {
      return second + ((value - second) * (t - at)) / (next - at || 1);
    }
    [at, second] = [next, value];
  }
  return second;
}

/** When the video reaches a second. */
function timeOf(playhead: Playhead, second: number): number {
  let [at, value] = playhead[0] ?? [0, 0];
  for (const [next, after] of playhead) {
    if (second <= after) {
      return after === value ? next : at + ((next - at) * (second - value)) / (after - value);
    }
    [at, value] = [next, after];
  }
  return Infinity;
}

/** A point of the chart: a second of the video and a share, on screen. */
function chartPoint(second: number, share: number): [number, number] {
  return [CHART.left + (second / CHART.seconds) * CHART.width, CHART.top + (1 - share / 100) * CHART.height];
}

/** The screen of a tile at `t`, or `null` while it is not there. */
function screenAt(spec: WallSpec, tile: WallTile, index: number, camera: Camera, media: Media, t: number): Screen | null {
  let foot = tile.place;
  let scale = 1;
  let light = 1;
  for (const move of tile.moves ?? []) {
    const p = reach(progress(t, move.at, move.over));
    foot = mix(foot, move.to ?? foot, p);
    scale += (move.scale - scale) * p;
    light += (move.light - light) * p;
  }
  let flash = 0;
  if (t < spec.clear) {
    if (!tile.opening) {
      return null;
    }
  } else {
    const gone = progress(t, spec.clear, 0.75);
    if (tile.slam === undefined || t < tile.slam - 0.28) {
      if (!tile.opening || gone >= 1) {
        return null;
      }
      // The opening wall flies apart and out of the light.
      foot = add(foot, [foot[0], foot[1] - 3, -2], gone * gone * 1.2);
      light *= 1 - gone;
    } else {
      const fall = progress(t, tile.slam - 0.28, 0.28);
      const off = (1 - fall) ** 2;
      foot = add(foot, [(hash(index, 3) - 0.5) * 3, (hash(index, 5) - 0.35) * 2.5, 7], off);
      scale *= 1 + off * 0.35;
      light *= easeOut(fall);
      flash = t >= tile.slam ? 0.55 * clamp(1 - (t - tile.slam) / 0.22) : 0;
    }
  }
  const burst = Math.sin(Math.PI * progress(t, spec.stream.at, 0.7));
  if (burst > 0) {
    foot = add(foot, [foot[0] * 0.16, (foot[1] - 4) * 0.12, -0.6], burst);
  }
  if (t >= spec.wave) {
    const hero = spec.tiles[spec.hero]?.place ?? [0, 0, 0];
    const passed = (t - spec.wave) * 7 - Math.hypot(tile.place[0] - hero[0], tile.place[1] - hero[1]);
    flash += index === spec.hero ? 0 : 0.5 * Math.exp(-passed * passed * 2);
  }
  const hero = index === spec.hero;
  const since = t - spec.snap;
  if (hero && since >= 0 && since < 0.4) {
    const left = 1 - since / 0.4;
    foot = add(foot, [Math.sin(since * 75) * 0.06 * left, 0, 0]);
    scale *= 1 + 0.1 * left * left;
    flash = Math.max(flash, 0.45 * clamp(1 - since / 0.12));
  }
  const width = tile.width * scale;
  // On the wall the story's video shows its brightest cut, until the camera sets out to read it.
  const list = hero && t >= spec.snap ? spec.cutClips : hero && t < spec.chart.from - 0.55 ? spec.wallClips : tile.clips;
  const clip = media.names.get(list.join(' ')) ?? '';
  const length = media.length(clip);
  // The hero's video is the one the chart reads, while it is read.
  const reading = hero && t >= spec.chart.from && t < spec.chart.until;
  const second = reading ? (t < spec.snap ? secondAt(spec.before.playhead, t) : spec.title + secondAt(spec.after.playhead, t)) : t + hash(index, 9) * 3;
  // While the first showing is read, the screen holds its title card, which is what the viewers leave over.
  const [start, stop] = tile.span ?? [0, length - 0.05];
  const time = reading ? Math.min(t < spec.snap ? clamp(second, 1.2, spec.title - 0.15) : second - spec.title, length - 0.05) : start + (second % Math.max(0.1, stop - start));
  const middle = add(foot, [0, (width * TALL) / 2, 0]);
  return { index, tile, foot, width, yaw: tile.yaw, light, flash, depth: viewOf(camera, middle)[2], clip, time: Math.max(0, time) };
}

/** A screen's corners in the world, from its foot's left, counterclockwise; `reflect` mirrors them in the floor. */
function cornersOf(screen: Screen, margin: number, reflect: boolean): { point: Vec3; uv: readonly [number, number] }[] {
  const along: Vec3 = [Math.cos(screen.yaw), 0, -Math.sin(screen.yaw)];
  const half = screen.width / 2;
  const grow = margin * screen.width;
  return (
    [
      [-1, 0],
      [1, 0],
      [-1, 1],
      [1, 1],
    ] as const
  ).map(([side, high]) => {
    const p = add(add(screen.foot, along, side * (half + grow)), [0, 1, 0], high === 0 ? -grow : screen.width * TALL + grow);
    return {
      point: reflect ? [p[0], 2 * FLOOR - p[1], p[2]] : p,
      uv: [side < 0 ? -margin : 1 + margin, high === 0 ? -margin / TALL : 1 + margin / TALL],
    };
  });
}

/** Whether any of a screen, with its glow, is in the frame. */
function inFrame(camera: Camera, screen: Screen): boolean {
  const corners = cornersOf(screen, 0, false).map(({ point }) => project(camera, point));
  if (corners.every((corner) => corner.depth <= 0)) {
    return false;
  }
  return (
    Math.max(...corners.map((c) => c.x)) > 0 &&
    Math.min(...corners.map((c) => c.x)) < FRAME.width &&
    Math.max(...corners.map((c) => c.y)) > 0 &&
    Math.min(...corners.map((c) => c.y)) < FRAME.height * 0.7
  );
}

/**
 * The clips of the opening wall's screens that are thrown away, chosen so that no video shows twice.
 *
 * The wall is walked through its opening, and each of those screens takes the first clip of the pool
 * that none of the screens ever in the frame with it plays.
 */
function spareClips(spec: WallSpec, media: Media): Map<number, readonly string[]> {
  const frames: Set<number>[] = [];
  for (let t = 0; t < spec.clear + 0.3; t += 0.1) {
    const camera = cameraAt(spec, t);
    const shown = spec.tiles.flatMap((tile, index) => {
      const screen = screenAt(spec, tile, index, camera, media, t);
      return screen !== null && screen.light > 0.05 && inFrame(camera, screen) ? [index] : [];
    });
    frames.push(new Set(shown));
  }
  const chosen = new Map<number, readonly string[]>();
  const spare = (tile: WallTile): boolean => tile.opening && tile.slam === undefined;
  const kept = new Map(spec.tiles.flatMap((tile, index) => (spare(tile) ? [] : [[index, media.names.get((index === spec.hero ? spec.wallClips : tile.clips).join(' '))] as const])));
  const used = new Map<string, number>();
  spec.tiles.forEach((tile, index) => {
    if (!spare(tile)) {
      return;
    }
    const near = new Set(frames.filter((frame) => frame.has(index)).flatMap((frame) => [...frame]));
    const taken = new Set([...near].map((other) => kept.get(other) ?? media.names.get((chosen.get(other) ?? []).join(' '))));
    const free = spec.pool.filter((list) => !taken.has(media.names.get(list.join(' '))));
    const [pick = tile.clips] = [...(free.length > 0 ? free : spec.pool)].sort((a, b) => (used.get(a.join(' ')) ?? 0) - (used.get(b.join(' ')) ?? 0));
    used.set(pick.join(' '), (used.get(pick.join(' ')) ?? 0) + 1);
    chosen.set(index, pick);
  });
  return chosen;
}

/** How far the warm light has flooded back after the cut, 0 to 1. */
function floodAt(spec: WallSpec, t: number): number {
  return reach(progress(t, spec.cut, 0.8)) * (1 - 0.6 * progress(t, spec.chart.until, 1)) * (1 - progress(t, spec.sale.dark, 0.6));
}

/** The points of a frame, gathered and then drawn. */
class Points {
  readonly data = new Float32Array(7 * 48_000);
  count = 0;

  /** Adds a point at a place on screen, `size` pixels across; a negative size is a soft disc. */
  push(x: number, y: number, size: number, color: Color, alpha: number): void {
    if (alpha <= 0.004 || x < -30 || x > FRAME.width + 30 || y < -30 || y > FRAME.height + 30 || this.count >= 48_000) {
      return;
    }
    this.data.set([x, y, size, color[0], color[1], color[2], alpha], this.count * 7);
    this.count += 1;
  }
}

/** Where a viewer sits: rows under its screen, in an arc that bows toward the camera. */
function seatOf(screen: Screen, seat: number, t: number): Vec3 {
  const key = screen.index * 4099 + seat;
  const across = hash(key, 21) - 0.5;
  const row = Math.floor(hash(key, 23) * 6);
  const along: Vec3 = [Math.cos(screen.yaw), 0, -Math.sin(screen.yaw)];
  const forward: Vec3 = [Math.sin(screen.yaw), 0, Math.cos(screen.yaw)];
  const sway = (noise(t * 0.8 + seat, 4) - 0.5) * 0.05;
  const base = add(add(screen.foot, along, (across * 1.08 + sway) * screen.width), forward, (0.1 + row * 0.075 + (0.3 - across * across) * 1.1) * screen.width);
  return add(base, [0, 1, 0], (-0.05 - row * 0.028 + (hash(key, 29) - 0.5) * 0.02) * screen.width);
}

/**
 * A viewer of the hero's share of the audience, 0 to 100, chosen by where it sits.
 *
 * Those the curve's cliff at the title takes sit together in the middle, so that their leaving
 * opens a gap in the crowd; everyone else is dealt the shares around them, which keeps the whole
 * audience's shares what the curve says.
 */
function rankOf(curve: Retention, cliff: number, key: number): number {
  const [low, high] = [shareAt(curve, cliff + 0.05), shareAt(curve, cliff - 0.05)];
  const share = (high - low) / 100;
  const across = hash(key, 21) + (hash(key, 65) - 0.5) * 0.03;
  if (Math.abs(across - 0.5) < share / 2) {
    return low + clamp((across - 0.5) / share + 0.5) * (high - low);
  }
  const rest = hash(key, 33) * (100 - (high - low));
  return rest < low ? rest : rest + (high - low);
}

/** The wall of one ad. */
export class Wall {
  readonly #canvas: HTMLCanvasElement;
  readonly #gl: WebGL2RenderingContext;
  readonly #spec: WallSpec;
  readonly #media: Media;
  readonly #tile: Program;
  readonly #point: Program;
  readonly #hall: Program;
  readonly #blur: Program;
  readonly #final: Program;
  readonly #buffer: WebGLBuffer;
  readonly #textures = new Map<number, { texture: WebGLTexture; picture: ImageBitmap | null; tint: Color }>();
  readonly #scene: Target;
  readonly #small: readonly [Target, Target];
  readonly #probe: CanvasRenderingContext2D;

  /**
   * Builds the programs and the pictures drawn into, at the frame's device resolution.
   *
   * @throws Where the browser has no WebGL 2 or a shader does not compile.
   */
  constructor(canvas: HTMLCanvasElement, spec: WallSpec, media: Media) {
    canvas.width = Math.round(FRAME.width * window.devicePixelRatio);
    canvas.height = Math.round(FRAME.height * window.devicePixelRatio);
    const gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false, alpha: false });
    const probe = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    if (gl === null || probe === null) {
      throw new Error('No WebGL 2.');
    }
    this.#canvas = canvas;
    this.#gl = gl;
    const spares = spareClips(spec, media);
    this.#spec = { ...spec, tiles: spec.tiles.map((tile, index) => ({ ...tile, clips: spares.get(index) ?? tile.clips })) };
    this.#media = media;
    this.#probe = probe;
    this.#tile = this.#compile(TILE_VERTEX, TILE_FRAGMENT);
    this.#point = this.#compile(POINT_VERTEX, POINT_FRAGMENT);
    this.#hall = this.#compile(FULL_VERTEX, HALL_FRAGMENT);
    this.#blur = this.#compile(FULL_VERTEX, BLUR_FRAGMENT);
    this.#final = this.#compile(FULL_VERTEX, FINAL_FRAGMENT);
    this.#buffer = gl.createBuffer();
    this.#scene = this.#target(canvas.width, canvas.height);
    this.#small = [this.#target(canvas.width >> 2, canvas.height >> 2), this.#target(canvas.width >> 2, canvas.height >> 2)];
  }

  #compile(vertex: string, fragment: string): Program {
    const gl = this.#gl;
    const program = gl.createProgram();
    for (const [kind, source] of [
      [gl.VERTEX_SHADER, vertex],
      [gl.FRAGMENT_SHADER, fragment],
    ] as const) {
      const shader = gl.createShader(kind);
      if (shader === null) {
        throw new Error('No shader.');
      }
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (gl.getShaderParameter(shader, gl.COMPILE_STATUS) !== true) {
        throw new Error(gl.getShaderInfoLog(shader) ?? 'A shader did not compile.');
      }
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (gl.getProgramParameter(program, gl.LINK_STATUS) !== true) {
      throw new Error(gl.getProgramInfoLog(program) ?? 'A program did not link.');
    }
    return { program, at: (name) => gl.getUniformLocation(program, name) };
  }

  #target(width: number, height: number): Target {
    const gl = this.#gl;
    const texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const frame = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    return { frame, texture, width, height };
  }

  /** A screen's texture holding its picture of this frame, and the picture's mean color. */
  #textureOf(index: number, picture: ImageBitmap): { texture: WebGLTexture; tint: Color } {
    const gl = this.#gl;
    let held = this.#textures.get(index);
    if (held === undefined) {
      held = { texture: gl.createTexture(), picture: null, tint: [0.5, 0.5, 0.5] };
      this.#textures.set(index, held);
    }
    gl.bindTexture(gl.TEXTURE_2D, held.texture);
    if (held.picture !== picture) {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, picture);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      held.picture = picture;
      this.#probe.drawImage(picture, 0, 0, 1, 1);
      const [r = 0, g = 0, b = 0] = this.#probe.getImageData(0, 0, 1, 1).data;
      // The pool a screen casts has its color, lifted so that a dark film still lights its floor.
      const peak = Math.max(r, g, b, 1);
      held.tint = [0.25 + (0.75 * r) / peak, 0.25 + (0.75 * g) / peak, 0.25 + (0.75 * b) / peak];
    }
    return held;
  }

  /** Draws one screen's quad, or its reflection. */
  #quad(camera: Camera, screen: Screen, texture: WebGLTexture, reflect: boolean, gain = 1): void {
    const gl = this.#gl;
    const margin = 0.16;
    const vertices = cornersOf(screen, margin, reflect).flatMap(({ point, uv }) => {
      const [x, y, z] = viewOf(camera, point);
      const clipX = (CENTER[0] / (FRAME.width / 2) - 1) * z + (x * FOCAL) / (FRAME.width / 2);
      const clipY = (1 - CENTER[1] / (FRAME.height / 2)) * z + (y * FOCAL) / (FRAME.height / 2);
      // Depth only has to clip what is behind the camera.
      return [clipX, clipY, z - 0.2, z, uv[0], uv[1]];
    });
    const off = Math.abs(screen.depth - camera.focus) / Math.max(1, screen.depth);
    const tile = this.#tile;
    gl.useProgram(tile.program);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.uniform1f(tile.at('blur'), clamp(off * 5.5 - 0.5, 0, 4) + (reflect ? 3.2 : 0));
    gl.uniform1f(tile.at('light'), screen.light);
    gl.uniform1f(tile.at('fog'), clamp((screen.depth - camera.focus - 1) * 0.085, 0, 0.72));
    gl.uniform1f(tile.at('mirror'), reflect ? 1 : 0);
    gl.uniform1f(tile.at('flash'), screen.flash);
    gl.uniform1f(tile.at('gain'), gain);
    const hero = screen.index === this.#spec.hero;
    gl.uniform3fv(tile.at('edge'), hero ? [0.86, 0.97, 0.55] : [0.5, 0.47, 0.9]);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.#buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(vertices), gl.STREAM_DRAW);
    gl.enableVertexAttribArray(0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 24, 0);
    gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 24, 16);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  #flush(points: Points): void {
    if (points.count === 0) {
      return;
    }
    const gl = this.#gl;
    gl.useProgram(this.#point.program);
    gl.uniform1f(this.#point.at('ratio'), window.devicePixelRatio);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.#buffer);
    gl.bufferData(gl.ARRAY_BUFFER, points.data.subarray(0, points.count * 7), gl.STREAM_DRAW);
    gl.enableVertexAttribArray(0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
    gl.blendFunc(gl.ONE, gl.ONE);
    gl.drawArrays(gl.POINTS, 0, points.count);
    points.count = 0;
  }

  /**
   * Adds a screen's audience at `t`, and what has left it or is coming.
   *
   * @param seated The audience in its seats, drawn with the screen.
   * @param flying What is off its seats, drawn over everything.
   */
  #audience(camera: Camera, screen: Screen, t: number, seated: Points, flying: Points): void {
    const spec = this.#spec;
    const hero = screen.index === spec.hero;
    const extra = hero ? Math.round(STEADY * progress(t, spec.crowd, 2.2) * 1.3) : 0;
    const count = screen.tile.viewers + extra;
    const dark = progress(t, spec.sale.dark, 0.7) * (1 - progress(t, spec.sale.until, 0.6));
    // While its video is read, the story's audience comes to stand on the floor before the camera.
    const near = hero ? reach(progress(t, spec.chart.from - 0.6, 0.7)) * (1 - reach(progress(t, spec.chart.until - 0.3, 0.8))) : 0;
    const flood = floodAt(spec, t);
    const opened = t < spec.cut ? reach(progress(t, timeOf(spec.before.playhead, spec.title) + 0.2, 0.8)) : 1 - reach(progress(t, spec.cut + 0.3, 0.8));
    for (let seat = 0; seat < count; seat += 1) {
      const key = screen.index * 4099 + seat;
      // Each viewer comes at its own time, along a bowed way out of the dark.
      const added = seat >= screen.tile.viewers;
      const reserve = hero && !added && seat >= STEADY;
      if (reserve && near <= 0) {
        continue;
      }
      const arrives = added ? spec.crowd + ((seat - screen.tile.viewers) / Math.max(1, STEADY * 1.3)) * 2.2 : spec.stream.at + hash(key, 31) * (spec.stream.until - spec.stream.at);
      let coming = reserve ? 1 : progress(t, arrives, 0.9);
      let leaves = Infinity;
      let second = 0;
      // Which share of the audience this viewer is: it leaves when the curve falls below it.
      const rank = hero && !added ? rankOf(spec.before.curve, spec.title, key) : hash(key, 33) * 100;
      let walking = false;
      if (hero && !added && t >= spec.chart.from && t < spec.chart.until) {
        const showing = t < spec.cut ? spec.before : spec.after;
        const gone = leavingAt(showing.curve, rank);
        if (gone !== null) {
          second = gone;
          leaves = timeOf(showing.playhead, gone);
        }
        // Those the first showing lost come back for the second.
        const lost = leavingAt(spec.before.curve, rank);
        if (t >= spec.cut && lost !== null && timeOf(spec.before.playhead, lost) < spec.cut) {
          coming = progress(t, spec.cut + 0.25 + hash(key, 35) * 0.75, 0.65);
          walking = true;
        }
      }
      if (hero && !added && t >= spec.chart.until && rank > (spec.after.curve.at(-1)?.[1] ?? 0)) {
        coming = progress(t, spec.chart.until + hash(key, 35) * 0.9, 0.7);
      }
      if (coming <= 0) {
        continue;
      }
      const home = project(camera, seatOf(screen, seat, t));
      const across = hash(key, 21) - 0.5;
      const depth = hash(key, 23);
      // Its place in the standing crowd: rows nearer the camera are lower, wider, and larger.
      const standX = FRAME.width / 2 + across * FRAME.width * (0.9 + 0.3 * depth) + (noise(t * 0.8 + seat, 4) - 0.5) * 7;
      const crowdY = 390 + depth * 106 + (noise(t * 0.9 + seat, 9) - 0.5) * 4;
      if (home.depth < 0.3 && near < 1) {
        continue;
      }
      // Those who stay draw apart, so the floor the others leave reads as a gap.
      const aside = Math.abs(across) > 0.2 ? Math.sign(across) * 44 * opened : 0;
      const x0 = home.x + (standX + aside - home.x) * near;
      const y0 = home.y + (crowdY - home.y) * near;
      const tone = near > 0.5 ? CANDLE : hash(key, 37) < 0.75 ? WARM : LAVENDER;
      const blur = Math.abs(home.depth - camera.focus) / Math.max(0.3, home.depth);
      let size = clamp((0.052 * screen.width * FOCAL) / Math.max(0.3, home.depth), 1.6, 9) * (0.7 + hash(key, 39) * 0.7);
      let alpha = clamp(screen.light * 1.2 - 0.15) * clamp(1.15 - (home.depth - camera.focus) * 0.06) * (0.75 + 0.25 * Math.sin(t * 3 + key));
      if (blur > 0.3 && near < 0.5) {
        size *= -(1 + blur * 1.6);
        alpha *= 0.45;
      }
      size += ((5 + 8 * depth) * (0.8 + 0.5 * hash(key, 39)) * (1 + 0.15 * flood) - size) * near;
      alpha += (0.8 + 0.2 * Math.sin(t * 3 + key) - alpha) * near;
      // What is left dims a little while the loss sinks in.
      alpha *= (1 - (hero ? 0.55 : 0.8) * dark) * (1 - 0.3 * near * progress(t, spec.drain, 0.9) * (1 - flood));
      if (t >= leaves) {
        // Those who go do so a group at a time.
        const group = Math.floor((across + 0.5) * 9);
        const away = t - leaves - hash(group + 7, 63) * 0.3 - hash(key, 63) * 0.15;
        if (away >= 0) {
          const side = across < 0 ? -1 : 1;
          if (hash(key, 67) < 0.72) {
            // They run off past the camera, to their own side.
            const p = clamp(away / (0.6 + 0.3 * hash(key, 69)));
            const x = x0 + side * p ** 1.5 * (230 + 260 * hash(key, 41));
            const y = y0 + p * p * (40 + 150 * hash(key, 43)) - Math.abs(Math.sin(p * 17 + key)) * 7 * (1 - p);
            flying.push(x, y, Math.abs(size) * (1 + 2.2 * p * p), EMBER, clamp((1 - p) * 2.6) * 0.95);
          } else {
            // The others lift off to the point of the curve where they left, and fall from it.
            const [cx, cy] = chartPoint(second, shareAt(spec.before.curve, second));
            const way = easeOut(clamp(away / 0.42));
            const fall = Math.max(0, away - 0.42);
            const x = x0 + (cx - x0) * way + (hash(key, 41) - 0.5) * (18 * way + 110 * fall);
            const y = y0 + (cy - y0) * way - Math.sin(Math.PI * way) * 26 + 30 * fall + 190 * fall * fall * (0.5 + hash(key, 43));
            flying.push(x, y, Math.abs(size) * (1 - 0.45 * way), LOST, clamp(1.2 - fall / 1.1));
          }
          continue;
        }
      }
      if (walking && coming < 1) {
        // They run back in from the sides they left by.
        const side = across < 0 ? -1 : 1;
        const p = easeOut(coming);
        const x = x0 + side * (1 - p) ** 1.4 * (260 + 160 * hash(key, 41));
        const y = y0 + (1 - p) * (1 - p) * (60 + 90 * hash(key, 43)) - Math.abs(Math.sin(p * 17 + key)) * 6 * (1 - p);
        flying.push(x, y, Math.abs(size) * (1 + 1.2 * (1 - p)), CANDLE, clamp(coming * 5) * 0.95);
        continue;
      }
      if (coming < 1) {
        // Viewers come in rivers: a few ways out of the dark, each bending its own way.
        const river = Math.floor(hash(key, 47) * 6);
        const side = river % 2 === 0 ? -1 : 1;
        const from = { x: CENTER[0] + side * (250 + hash(key, 49) * 50), y: [-40, 250, 520][Math.floor(river / 2)] ?? 0 };
        const swing = side * ((Math.floor(river / 2) - 1) * 60 - 170) + (hash(key, 53) - 0.5) * 46;
        for (let trail = 0; trail < 8; trail += 1) {
          const p = reach(clamp(coming - trail * 0.016));
          const bow = Math.sin(Math.PI * p);
          flying.push(from.x + (x0 - from.x) * p + bow * swing * 0.35, from.y + (hash(key, 51) - 0.5) * 70 * (1 - p) + (y0 - from.y) * p + bow * swing, 6.6 - trail * 0.6, river % 3 === 0 ? LIME : tone, (1 - trail * 0.12) * clamp(coming * 5));
        }
        continue;
      }
      // The sale: in the dark, one turns gold and comes to the camera, then many.
      if (hero && t >= spec.sale.first && seat === 7) {
        const flight = spec.sale.arrive - spec.sale.first;
        const p = reach(progress(t, spec.sale.first, flight));
        const x = home.x + (CENTER[0] - home.x) * p;
        // The one that turns gold.
        const y = home.y + (CENTER[1] + 20 - home.y) * p - Math.sin(Math.PI * p) * 70;
        const out = 1 - progress(t, spec.sale.until, 0.5);
        for (let trail = 14; trail >= 1; trail -= 1) {
          const q = reach(clamp(progress(t, spec.sale.first, flight) - trail * 0.02));
          flying.push(home.x + (CENTER[0] - home.x) * q, home.y + (CENTER[1] + 20 - home.y) * q - Math.sin(Math.PI * q) * 70, 5 + 7 * q * (1 - trail / 16), GOLD, 0.34 * out * (1 - trail / 15));
        }
        const pulse = 1 + 0.08 * Math.sin(t * 9);
        // Its reflection in the floor, long and dim.
        for (let step = 0; step < 9; step += 1) {
          flying.push(x, y + 62 + 40 * p + step * (7 + 9 * p), (14 + 60 * p) * (1 - step / 14), GOLD, 0.2 * out * (1 - step / 9));
        }
        flying.push(x, y, (20 + 330 * p) * pulse, GOLD, 0.45 * out);
        flying.push(x, y, (12 + 160 * p) * pulse, GOLD, 0.75 * out);
        // Its flare, a line of light across it.
        for (let ray = -56; ray <= 56; ray += 1) {
          flying.push(x + ray * 3.2 * p, y, (5 + 9 * p) * (1 - Math.abs(ray) / 60), GOLD, 0.11 * p * out * (1 - Math.abs(ray) / 60));
        }
        flying.push(x, y, (7 + 46 * p) * pulse, GOLD, out);
        flying.push(x, y, (4 + 20 * p) * pulse, [1, 0.97, 0.85], out);
        continue;
      }
      // The standing crowd is in front of the screens beside it, so it is drawn over everything.
      (near > 0.5 ? flying : seated).push(x0, y0, size, tone, alpha);
    }
    if (near > 0) {
      // The light the crowd stands in is as strong as the crowd, and one stays to leave last.
      const stays = shareAt(t < spec.cut ? spec.before.curve : spec.after.curve, secondAt((t < spec.cut ? spec.before : spec.after).playhead, t)) / 100;
      for (let patch = 0; patch < 7; patch += 1) {
        flying.push(30 + patch * 62, 446, -190, CANDLE, near * (0.03 + 0.09 * Math.max(stays, flood)) * (1 - dark) * (1 - (Math.abs(patch - 3) < 2 ? 0.85 * opened : 0)));
      }
      const away = t - spec.last;
      if (t >= spec.drain - 0.2 && t < spec.cut && away < 0.55) {
        const p = clamp(away / 0.55);
        const x = 205 + p ** 1.6 * 300;
        const y = 448 + p * p * 70;
        flying.push(x, y, 46 * (1 + p), away < 0 ? CANDLE : EMBER, 0.35 * clamp(progress(t, spec.drain - 0.2, 0.3)) * (1 - p));
        flying.push(x, y, 17 * (1 + 1.6 * p), away < 0 ? CANDLE : EMBER, clamp((1 - p) * 2.4));
      }
    }
  }

  /**
   * Draws the frame at `t`.
   *
   * @param overlay The layer above, in CSS pixels and cleared, which takes the curve and the filmstrip.
   */
  async draw(overlay: CanvasRenderingContext2D, t: number): Promise<void> {
    const spec = this.#spec;
    const gl = this.#gl;
    const camera = cameraAt(spec, t);
    const screens = spec.tiles
      .map((tile, index) => screenAt(spec, tile, index, camera, this.#media, t))
      .filter((screen) => screen !== null)
      .filter((screen) => screen.clip !== '' && screen.depth > 0.3 && screen.light > 0.01)
      .filter((screen) => {
        const corners = cornersOf(screen, 0.2, false).map(({ point }) => project(camera, point));
        return (
          corners.some((c) => c.depth <= 0) ||
          (Math.max(...corners.map((c) => c.x)) > -20 && Math.min(...corners.map((c) => c.x)) < FRAME.width + 20 && Math.max(...corners.map((c) => c.y)) > -200 && Math.min(...corners.map((c) => c.y)) < FRAME.height + 20)
        );
      })
      .sort((a, b) => b.depth - a.depth);
    // A video that shows twice is a defect of the wall's casting, which a check reads from here.
    const shown = screens.filter((screen) => screen.light > 0.05 && inFrame(camera, screen)).map((screen) => screen.clip);
    this.#canvas.dataset.twice = [...new Set(shown.filter((clip, index) => shown.indexOf(clip) !== index))].join(' ');
    const pictures = await Promise.all(screens.map((screen) => this.#media.frame(screen.clip, screen.time)));
    const held = screens.map((screen, index) => {
      const picture = pictures[index];
      if (picture === undefined) {
        throw new Error('No picture.');
      }
      return this.#textureOf(screen.index, picture);
    });
    const dark = progress(t, spec.sale.dark, 0.7) * (1 - progress(t, spec.sale.until, 0.6));
    const charting = progress(t, spec.chart.from, 0.35) * (1 - progress(t, spec.chart.until - 0.35, 0.35));

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.#scene.frame);
    gl.viewport(0, 0, this.#scene.width, this.#scene.height);
    gl.disable(gl.BLEND);
    const hall = this.#hall;
    gl.useProgram(hall.program);
    gl.uniform3fv(hall.at('eye'), camera.eye);
    gl.uniform3fv(hall.at('right'), camera.right);
    gl.uniform3fv(hall.at('up'), camera.up);
    gl.uniform3fv(hall.at('ahead'), camera.ahead);
    gl.uniform1f(hall.at('night'), 1 - 0.7 * dark);
    const flood = floodAt(spec, t);
    gl.uniform1f(hall.at('warm'), flood);
    gl.uniform1f(hall.at('wave'), t >= spec.wave && t < spec.wave + 2.5 ? (t - spec.wave) * 6 : 0);
    gl.uniform3fv(hall.at('source'), spec.tiles[spec.hero]?.place ?? [0, 0, 0]);
    const pools = new Float32Array(128);
    const tints = new Float32Array(96);
    // The nearest screens light the floor; there is room for thirty-two.
    screens.slice(-32).forEach((screen, index) => {
      const offset = screens.length - Math.min(32, screens.length);
      pools.set([screen.foot[0], Math.max(0, screen.foot[1] - FLOOR), screen.foot[2] + 0.3, screen.light * screen.width], index * 4);
      tints.set(held[offset + index]?.tint ?? [0, 0, 0], index * 3);
    });
    gl.uniform4fv(hall.at('pools'), pools);
    gl.uniform3fv(hall.at('tints'), tints);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    gl.enable(gl.BLEND);
    screens.forEach((screen, index) => {
      const texture = held[index]?.texture;
      // Only a screen near the floor shows in it.
      if (texture !== undefined && screen.foot[1] < 2.2) {
        this.#quad(camera, { ...screen, light: screen.light * (1 - (screen.index === spec.hero ? 0.25 : 0.8) * dark) }, texture, true);
      }
    });
    const seated = new Points();
    const flying = new Points();
    // Dust in the air, which gives the hall its depth.
    for (let mote = 0; mote < 420; mote += 1) {
      const place: Vec3 = [(hash(mote, 71) - 0.5) * 16, ((hash(mote, 73) * 12 + t * 0.12) % 12) - 0.3, hash(mote, 77) * 9 - 2];
      const p = project(camera, place);
      if (p.depth > 0.6) {
        const near = Math.abs(p.depth - camera.focus) / p.depth;
        flying.push(p.x, p.y, near > 0.45 ? -clamp(near * 9, 3, 26) : 2.4, mote % 3 === 0 ? LIME : LAVENDER, (near > 0.45 ? 0.09 : 0.45) * (1 - dark));
      }
    }
    // Before the wall is cleared, light already runs along it: the first frame is in motion.
    // The same light runs again behind the end card, so that the wall is never still.
    const open = Math.max(1 - progress(t, spec.clear - 0.1, 0.4), progress(t, spec.sale.until + 0.2, 0.8));
    if (open > 0) {
      for (let mote = 0; mote < 260; mote += 1) {
        const x = ((hash(mote, 81) * 16 + t * (1.2 + hash(mote, 83) * 2.2)) % 16) - 9;
        const place: Vec3 = [x, hash(mote, 85) * 7 - 0.2 + Math.sin(t * 2 + mote) * 0.12, 0.085 * x * x + 0.25 + hash(mote, 87) * 1.1];
        for (let trail = 0; trail < 9; trail += 1) {
          const p = project(camera, [place[0] - trail * 0.011, place[1], place[2]]);
          if (p.depth > 0.6) {
            flying.push(p.x, p.y, clamp(40 / p.depth, 3, 14) * (1 - trail * 0.08), mote % 3 === 0 ? LIME : WARM, open * (trail === 0 ? 1 : 0.34 * (1 - trail / 9)));
          }
        }
      }
    }
    screens.forEach((screen, index) => {
      const texture = held[index]?.texture;
      if (texture === undefined) {
        return;
      }
      const hero = screen.index === spec.hero;
      // In the dark of the sale the story's door stays lit, and the rest of the wall barely.
      const faded = hero ? 1 - 0.2 * dark : (1 - charting * 0.78 * (1 - flood)) * (1 - 0.8 * dark);
      // The title card's lettering is lifted so that it can be read, its black left black.
      const gain = hero && t >= spec.chart.from - 0.55 && t < spec.snap ? 2.3 : hero ? 1 + 0.7 * dark : 1;
      this.#quad(camera, { ...screen, light: screen.light * faded }, texture, false, gain);
      this.#audience(camera, screen, t, seated, flying);
      this.#flush(seated);
    });
    // The gold light on the floor under the story's screen, which holds the frame through the dark.
    const foot = screens.find((screen) => screen.index === spec.hero)?.foot;
    if (dark > 0 && foot !== undefined) {
      const at = project(camera, foot);
      for (let patch = -3; patch <= 3; patch += 1) {
        flying.push(at.x + patch * 62, Math.min(at.y + 16, 500), -210, GOLD, dark * (0.2 - 0.035 * Math.abs(patch)));
      }
    }
    // The sale: hundreds of gold lights rise from the floor.
    const risen = t - spec.sale.arrive - 0.1;
    const rest = 1 - progress(t, spec.sale.until - 0.2, 0.7);
    if (risen > 0 && rest > 0) {
      for (let spark = 0; spark < 700; spark += 1) {
        const p = risen - hash(spark, 91) * 0.8;
        if (p > 0) {
          const x = FRAME.width * (hash(spark, 93) * 1.2 - 0.1) + Math.sin(p * 4 + spark) * 9;
          const y = FRAME.height * 0.74 - p * (170 + 330 * hash(spark, 95)) + hash(spark, 97) * 60;
          flying.push(x, y, 4 + 13 * hash(spark, 99) ** 3, GOLD, rest * clamp(p * 3));
        }
      }
    }
    this.#flush(flying);

    gl.disable(gl.BLEND);
    const passes: [Target, Target, readonly [number, number], number][] = [
      [this.#scene, this.#small[0], [3 / this.#scene.width, 0], 0.5],
      [this.#small[0], this.#small[1], [0, 1.6 / this.#small[0].height], 0],
      [this.#small[1], this.#small[0], [1.6 / this.#small[0].width, 0], 0],
    ];
    for (const [from, to, [dx, dy], level] of passes) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, to.frame);
      gl.viewport(0, 0, to.width, to.height);
      gl.useProgram(this.#blur.program);
      gl.bindTexture(gl.TEXTURE_2D, from.texture);
      gl.uniform2f(this.#blur.at('step'), dx, dy);
      gl.uniform1f(this.#blur.at('floorLevel'), level);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, this.#canvas.width, this.#canvas.height);
    gl.useProgram(this.#final.program);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, this.#small[0].texture);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.#scene.texture);
    gl.uniform1i(this.#final.at('source'), 0);
    gl.uniform1i(this.#final.at('bloom'), 1);
    gl.uniform1f(this.#final.at('warm'), flood);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    // On the word, the light fills the frame for three frames and is gone.
    const flash = t - spec.sale.arrive;
    if (flash >= 0 && flash < 0.34) {
      overlay.fillStyle = `rgb(255 208 120 / ${String(flash < 0.1 ? 0.92 : 0.92 * (1 - (flash - 0.1) / 0.24) ** 2)})`;
      overlay.fillRect(0, 0, FRAME.width, FRAME.height);
    }
    if (charting > 0) {
      await this.#chart(overlay, t, charting);
    }
  }

  /** Draws the filmstrip along the foot and the retention curve across the film. */
  async #chart(context: CanvasRenderingContext2D, t: number, shown: number): Promise<void> {
    const spec = this.#spec;
    const cut = t - spec.cut;
    const column = CHART.width / CHART.seconds;
    const title = spec.title;
    const before = this.#media.names.get((spec.tiles[spec.hero]?.clips ?? []).join(' ')) ?? '';
    const after = this.#media.names.get(spec.cutClips.join(' ')) ?? '';
    context.save();
    context.globalAlpha = shown;
    // The strip: before the cut one frame a second; after it the title's piece falls and the rest closes up.
    const fell = t - spec.second;
    const slide = reach(progress(fell, 0.15, 0.37));
    for (let frame = 0; frame < CHART.seconds + title; frame += 1) {
      const titled = frame < title;
      if (cut < 0 && frame >= CHART.seconds) {
        break;
      }
      // The posted video is the title card and then the knock, so the strip reads it from both clips.
      const source = await this.#media.frame(titled ? before : after, titled ? Math.min(frame + 1.2, title - 0.15) : Math.min(this.#media.length(after) - 0.1, frame - title + 0.5));
      let x = CHART.left + frame * column - (cut > 0 && !titled ? slide * title * column : 0);
      let y = STRIP.top;
      let turn = 0;
      let alpha = 1;
      if (titled && fell > 0) {
        const fall = Math.max(0, fell - 0.05);
        y += fall * fall * 190;
        turn = -fall * 0.7;
        alpha = clamp(2.4 - fall * 3);
      }
      if (x > CHART.left + CHART.width - 4 || alpha <= 0) {
        continue;
      }
      context.save();
      context.globalAlpha = shown * alpha;
      // The falling piece grows as one about its middle, coming at the camera and past it.
      if (titled && fell > 0) {
        const fall = Math.max(0, fell - 0.05);
        const pivot = [CHART.left + (title * column) / 2, STRIP.top + STRIP.height / 2] as const;
        context.translate(pivot[0] - fall * 60, pivot[1] + (y - STRIP.top));
        context.rotate(turn);
        context.scale(1 + fall * fall * 16, 1 + fall * fall * 16);
        context.translate(-pivot[0], -pivot[1]);
        x = CHART.left + frame * column;
        y = STRIP.top;
      }
      context.beginPath();
      context.roundRect(x + 1, y, column - 2, STRIP.height, 4);
      context.clip();
      const height = ((column - 2) * source.height) / source.width;
      context.drawImage(source, x + 1, y - (height - STRIP.height) / 2, column - 2, height);
      // Screened over itself, so that a night scene still reads at a thumbnail's size.
      context.globalCompositeOperation = 'screen';
      context.drawImage(source, x + 1, y - (height - STRIP.height) / 2, column - 2, height);
      context.globalCompositeOperation = 'source-over';
      if (titled) {
        context.fillStyle = 'rgb(255 87 56 / 0.3)';
        context.fillRect(x, y, column, STRIP.height);
      }
      context.restore();
    }
    // Two clean cuts, lit as they are made.
    for (const [at, made] of [
      [0, spec.cut],
      [title, spec.second],
    ] as const) {
      const since = t - made;
      if (since < -0.02 || since >= 0.4) {
        continue;
      }
      context.strokeStyle = `rgb(255 255 255 / ${String(clamp(1 - since / 0.4))})`;
      context.lineWidth = 2.5;
      context.shadowColor = '#d6fa72';
      context.shadowBlur = 16;
      context.beginPath();
      context.moveTo(CHART.left + at * column, STRIP.top - 16);
      context.lineTo(CHART.left + at * column, STRIP.top + STRIP.height + 16);
      context.stroke();
      context.shadowBlur = 0;
    }
    // The playhead on the strip.
    const showing = cut < 0 ? spec.before : spec.after;
    const second = clamp(secondAt(showing.playhead, t), 0, CHART.seconds);
    const [head] = chartPoint(second, 0);
    context.fillStyle = '#fff';
    context.fillRect(head - 1, STRIP.top - 6, 2, STRIP.height + 12);
    context.font = '700 13px "Inter Variable"';
    context.textAlign = 'center';
    context.fillStyle = 'rgb(255 255 255 / 0.85)';
    context.shadowColor = '#000';
    context.shadowBlur = 5;
    for (let at = 0; at <= CHART.seconds; at += 3) {
      context.fillText(`0:0${String(at)}`, CHART.left + at * column, STRIP.top + STRIP.height + 16);
    }
    context.shadowBlur = 0;

    // The curve so far, lit; what comes after the cliff burns red.
    const draw = (curve: Retention, upTo: number, alpha: number, ghost: boolean): void => {
      for (let step = 0; step < upTo; step += 0.06) {
        const next = Math.min(upTo, step + 0.06);
        const drop = shareAt(curve, step) - shareAt(curve, next);
        const color = ghost ? '255 110 90' : drop > 1.2 ? '255 96 66' : '214 250 114';
        context.strokeStyle = `rgb(${color} / ${String(alpha)})`;
        context.lineWidth = ghost ? 2 : 4;
        context.shadowColor = `rgb(${color})`;
        context.shadowBlur = ghost ? 0 : 14;
        context.beginPath();
        context.moveTo(...chartPoint(step, shareAt(curve, step)));
        context.lineTo(...chartPoint(next, shareAt(curve, next)));
        context.stroke();
      }
      context.shadowBlur = 0;
    };
    context.lineCap = 'round';
    if (cut >= 0) {
      draw(spec.before.curve, CHART.seconds, 0.4 * clamp(1 - (cut - 2.5)), true);
    }
    draw(showing.curve, second, 1, false);
    const [x, y] = chartPoint(second, shareAt(showing.curve, second));
    context.fillStyle = '#fff';
    context.shadowColor = '#d6fa72';
    context.shadowBlur = 18;
    context.beginPath();
    context.arc(x, y, 4.5, 0, Math.PI * 2);
    context.fill();
    // One number: the share of those watching that the title card loses, beside the break.
    const broke = t - timeOf(spec.before.playhead, title + 0.03);
    if (cut < 0 && broke >= 0) {
      // Of those watching a second before the card ends, the share that is gone as it does.
      const [high, low] = [shareAt(spec.before.curve, title - 1), shareAt(spec.before.curve, title + 0.05)];
      const [bx] = chartPoint(title, high);
      const shake = clamp(1 - broke / 0.35) * 5;
      context.translate(bx + 8 + Math.sin(broke * 90) * shake, chartPoint(title, 54)[1] + Math.cos(broke * 71) * shake);
      // It grows into its place, never past it.
      const pop = 1 - 0.3 * clamp(1 - broke / 0.15) ** 2;
      context.scale(pop, pop);
      context.font = '850 56px "Inter Variable"';
      context.textAlign = 'left';
      context.shadowColor = '#000';
      context.shadowBlur = 14;
      context.fillText(`-${String(Math.round((1 - low / high) * 100))}%`, 0, 0);
    }
    context.restore();
  }
}
