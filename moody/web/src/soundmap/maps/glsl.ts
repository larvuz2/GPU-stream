/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Shader snippets for the mappings a whole picture is made with: each one a GLSL function to paste
 * into a fragment shader, in WebGL 1 or 2.
 *
 * ```js
 * const { shader, glsl } = SoundMap;
 * const fragment = shader(['feedback', 'hash'], `
 *   uniform sampler2D uNow, uBefore; uniform float uKeep; in vec2 vUv; out vec4 color;
 *   void main() { color = feedback(texture(uNow, vUv), texture(uBefore, vUv), uKeep); }`);
 * ```
 *
 * A snippet takes textures and numbers and declares no uniform. Coordinates are from 0 to 1, colors
 * are linear light unless it says otherwise, and distances are in the unit its comment names. In
 * WebGL 1 write `texture2D` in your own code; {@link shader} makes the snippets read there too.
 *
 * What a snippet needs besides the picture, such as the frame before or a stack of older ones, the
 * page keeps in textures of its own. A trail is part of the film: it is drawn in order from its
 * first frame.
 * @module
 */

/** A GLSL function, and what has to stand before it. */
export interface Snippet {
  /** The mappings it is, by their numbers. */
  readonly ids: readonly number[];
  /** What it does and what its arguments are. */
  readonly about: string;
  /** Other snippets it calls. */
  readonly needs?: readonly string[];
  readonly code: string;
}

/** The snippets by name; each name is the GLSL function's. */
export const glsl = {
  decimate: {
    ids: [1],
    about: 'Coordinates on a coarser grid: every `cells`-th of the picture is one value. Nothing is filtered, so fine stripes fold into wide ones.',
    code: `vec2 decimate(vec2 uv, vec2 cells) { return (floor(uv * cells) + 0.5) / cells; }`,
  },
  holdTime: {
    ids: [3, 59],
    about: 'The moment a film at `fps` frames a second shows at `t` seconds.',
    code: `float holdTime(float t, float fps) { return floor(t * fps + 1e-4) / fps; }`,
  },
  posterize: {
    ids: [5],
    about: 'Each channel rounded to one of `2 ^ bits` values, from 0 to 1.',
    code: `vec3 posterize(vec3 color, float bits) { float steps = exp2(bits) - 1.0; return floor(color * steps + 0.5) / steps; }`,
  },
  hash: {
    ids: [6, 12],
    about: 'Noise from 0 to 1 that is the same for the same place.',
    code: `float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }`,
  },
  dither: {
    ids: [6],
    about: 'Posterized with triangular noise first. `pixel` is `gl_FragCoord.xy`; add a number that changes with the frame for grain that moves.',
    needs: ['posterize', 'hash'],
    code: `vec3 dither(vec3 color, float bits, vec2 pixel) {
  float added = hash(pixel) - hash(pixel + 19.19);
  return clamp(posterize(color + added / (exp2(bits) - 1.0), bits), 0.0, 1.0);
}`,
  },
  bands: {
    ids: [7],
    about: 'A sinusoid across the picture, from -1 to 1. `p` is in pixels, `frequency` in cycles a pixel, and the angle and the phase in radians.',
    code: `float bands(vec2 p, float frequency, float angle, float phase) {
  return cos(6.2831853 * frequency * dot(p, vec2(cos(angle), sin(angle))) + phase);
}`,
  },
  warpBands: {
    ids: [10],
    about: 'Bands whose phase another wave moves by `depth` radians.',
    code: `float warpBands(float p, float carrier, float modulator, float depth) {
  return cos(6.2831853 * carrier * p + depth * sin(6.2831853 * modulator * p));
}`,
  },
  ringGray: {
    ids: [11],
    about: 'Two gray patterns multiplied around their middle, which leaves the sum and the difference of their frequencies.',
    code: `float ringGray(float one, float other) { return 0.5 + 0.5 * (2.0 * one - 1.0) * (2.0 * other - 1.0); }`,
  },
  blur: {
    ids: [14, 15],
    about: 'One pass of a Gaussian blur, 13 reads. `step` is one pixel along the pass, `vec2(1.0 / width, 0.0)` and then `vec2(0.0, 1.0 / height)`; `sigma` is in pixels, and good to about 4.',
    code: `vec4 blur(sampler2D image, vec2 uv, vec2 step, float sigma) {
  vec4 sum = vec4(0.0); float weights = 0.0; float reach = max(1.0, sigma / 2.0);
  for (int i = -6; i <= 6; i++) {
    float x = float(i) * reach;
    float w = exp(-x * x / (2.0 * sigma * sigma + 1e-6));
    sum += w * texture(image, uv + x * step); weights += w;
  }
  return sum / weights;
}`,
  },
  edges: {
    ids: [16],
    about: 'What changes from one pixel to the next along `step`, signed: show it as `0.5 + 0.5 * edges(...)`, or its `abs`.',
    code: `vec3 edges(sampler2D image, vec2 uv, vec2 step) { return texture(image, uv).rgb - texture(image, uv - step).rgb; }`,
  },
  unsharp: {
    ids: [17],
    about: 'The detail a blur took out, added back `amount` times more. `soft` is the blurred picture at the same place.',
    code: `vec3 unsharp(vec3 color, vec3 soft, float amount) { return color + amount * (color - soft); }`,
  },
  pyramid: {
    ids: [18],
    about: 'One scale of the picture, from its mipmaps: what level `level` holds that the next, coarser one does not. The texture needs mipmaps and a linear filter. Scale each by its own sound and add them to the coarsest. WebGL 2.',
    code: `vec3 pyramid(sampler2D image, vec2 uv, float level) { return textureLod(image, uv, level).rgb - textureLod(image, uv, level + 1.0).rgb; }`,
  },
  duplicate: {
    ids: [21, 54],
    about: 'The picture averaged with a copy `offset` away: a pattern of twice that period is gone, and one of just that period stays. Sway the offset for a flanger.',
    code: `vec4 duplicate(sampler2D image, vec2 uv, vec2 offset) { return 0.5 * texture(image, uv) + 0.5 * texture(image, fract(uv - offset)); }`,
  },
  exposure: {
    ids: [25],
    about: 'Linear light, `stops` brighter. Of decibels give `db / 6.0206`.',
    code: `vec3 exposure(vec3 color, float stops) { return color * exp2(stops); }`,
  },
  lookup: {
    ids: [29],
    about: 'A tone curve kept in a texture one pixel high with a linear filter, `size` pixels wide: each channel by itself, its ends held.',
    code: `vec3 lookup(sampler2D table, vec3 color, float size) {
  vec3 x = (clamp(color, 0.0, 1.0) * (size - 1.0) + 0.5) / size;
  return vec3(texture(table, vec2(x.r, 0.5)).r, texture(table, vec2(x.g, 0.5)).g, texture(table, vec2(x.b, 0.5)).b);
}`,
  },
  softClip: {
    ids: [30],
    about: 'What is above `knee` bent toward 1, which it never reaches.',
    code: `vec3 softClip(vec3 color, float knee) { vec3 over = max(color - knee, 0.0); return min(color, knee) + (1.0 - knee) * (1.0 - exp(-over / (1.0 - knee))); }`,
  },
  dissolve: {
    ids: [33],
    about: 'From one picture to another, `u` from 0 to 1, with `power` from 0, which keeps two like pictures as bright, to 1, which keeps two unlike ones, such as glows on black, as strong.',
    code: `vec4 dissolve(vec4 from, vec4 to, float u, float power) {
  vec2 even = vec2(1.0 - u, u); vec2 strong = vec2(cos(1.5707963 * u), sin(1.5707963 * u));
  vec2 gain = mix(even, strong, power);
  return gain.x * from + gain.y * to;
}`,
  },
  saturate3: {
    ids: [36],
    about: 'The distance from gray scaled by `width`, as a stereo sound is widened: 0 is gray, and 1 as it is.',
    code: `vec3 saturate3(vec3 color, float width) { return mix(vec3(dot(color, vec3(0.213, 0.715, 0.072))), color, width); }`,
  },
  shoulder: {
    ids: [37],
    about: 'Light above `knee` flattened by a compressor: `ratio` stops in for one out.',
    code: `vec3 shoulder(vec3 light, float knee, float ratio) { vec3 over = max(light / knee, 1.0); return min(light, knee) * pow(over, vec3(1.0 / ratio)); }`,
  },
  lumaKey: {
    ids: [38],
    about: 'A mask that opens where the picture is brighter than `threshold`, over a range of `soft`.',
    code: `float lumaKey(vec3 color, float threshold, float soft) { return smoothstep(threshold, threshold + max(soft, 1e-5), dot(color, vec3(0.213, 0.715, 0.072))); }`,
  },
  shutter: {
    ids: [47],
    about: 'The picture averaged over a move of `travel` while the shutter is open, 16 reads.',
    code: `vec4 shutter(sampler2D image, vec2 uv, vec2 travel) {
  vec4 sum = vec4(0.0);
  for (int i = 0; i < 16; i++) { sum += texture(image, uv - travel * (float(i) + 0.5) / 16.0); }
  return sum / 16.0;
}`,
  },
  feedback: {
    ids: [50, 51],
    about: 'A trail: what came out the frame before, times `keep`, added to the picture. `keep` is `exp2(-1.0 / (fps * halfLife))`. The sum may pass 1, so keep it in a float texture and bend it with `softClip` to show.',
    code: `vec4 feedback(vec4 now, vec4 before, float keep) { return now + keep * before; }`,
  },
  trail: {
    ids: [50, 51],
    about: 'The same that never gets brighter than its source: the brighter of the picture and the faded trail.',
    code: `vec4 trail(vec4 now, vec4 before, float keep) { return max(now, keep * before); }`,
  },
  zoomBack: {
    ids: [50],
    about: 'Where to read the frame before for a trail that grows by `zoom` and turns by `turn` radians a frame around `center`. `aspect` is the width over the height.',
    code: `vec2 zoomBack(vec2 uv, vec2 center, float zoom, float turn, float aspect) {
  vec2 p = (uv - center) * vec2(aspect, 1.0); float c = cos(turn); float s = sin(turn);
  return center + vec2(c * p.x + s * p.y, -s * p.x + c * p.y) / vec2(aspect, 1.0) / zoom;
}`,
  },
  slitScan: {
    ids: [52],
    about: 'Each pixel from its own moment: `delay` frames ago, of `count` kept in the layers of an array texture, the newest in layer `newest`. WebGL 2.',
    code: `vec4 slitScan(sampler2DArray frames, vec2 uv, float delay, float newest, float count) {
  float ago = clamp(delay, 0.0, count - 2.0); float older = mod(newest - floor(ago) - 1.0 + count, count); float newer = mod(newest - floor(ago) + count, count);
  return mix(texture(frames, vec3(uv, newer)), texture(frames, vec3(uv, older)), fract(ago));
}`,
  },
  chromaDelay: {
    ids: [53],
    about: 'Each color channel from a place, or from a picture, of its own: red `offset` to one side and blue to the other.',
    code: `vec3 chromaDelay(sampler2D image, vec2 uv, vec2 offset) { return vec3(texture(image, uv - offset).r, texture(image, uv).g, texture(image, uv + offset).b); }`,
  },
  shake: {
    ids: [57],
    about: 'A jolt of the whole picture, `size` of its width, that is the same at the same time.',
    needs: ['hash'],
    code: `vec2 shake(float t, float size) { float n = floor(t * 24.0); return size * (vec2(hash(vec2(n, 1.0)), hash(vec2(n, 2.0))) * 2.0 - 1.0); }`,
  },
  punch: {
    ids: [57, 58],
    about: 'The picture drawn larger by `amount` around its middle, which a kick does to a camera.',
    code: `vec2 punch(vec2 uv, float amount) { return 0.5 + (uv - 0.5) / (1.0 + amount); }`,
  },
  glow: {
    ids: [69],
    about: 'A return: the picture with `amount` of a blurred copy of its bright parts, which holds none of the picture itself.',
    code: `vec3 glow(vec3 color, vec3 softBright, float amount) { return color + amount * softBright; }`,
  },
  nullTest: {
    ids: [76],
    about: 'How far two versions are apart, `boost` times enlarged so that it is seen.',
    code: `vec3 nullTest(vec3 one, vec3 other, float boost) { return abs(one - other) * boost; }`,
  },
  toScreen: {
    ids: [32, 77],
    about: 'Linear light as the code values of a screen. Last of all, once.',
    code: `vec3 toScreen(vec3 light) { vec3 c = clamp(light, 0.0, 1.0); return mix(12.92 * c, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }`,
  },
  toLight: {
    ids: [32, 77],
    about: 'The code values of a picture as linear light. First of all.',
    code: `vec3 toLight(vec3 code) { return mix(code / 12.92, pow((code + 0.055) / 1.055, vec3(2.4)), step(0.04045, code)); }`,
  },
} as const satisfies Readonly<Record<string, Snippet>>;

/** The name of a snippet. */
export type SnippetName = keyof typeof glsl;

/**
 * Whether a name is a snippet's.
 *
 * @param name The name.
 * @returns Whether it is.
 */
function isName(name: string): name is SnippetName {
  return Object.hasOwn(glsl, name);
}

/**
 * Puts a fragment shader together: the version, the snippets with all they need, and your own code.
 *
 * @param names The snippets.
 * @param body Your uniforms, `in`, `out`, and `main`.
 * @param version `2` for WebGL 2, `1` for WebGL 1, where `texture` in the snippets becomes
 *   `texture2D`, or `0` for no first lines at all, as inside Three.js, which has its own.
 * @returns The source.
 * @throws {Error} Where there is no snippet of a name.
 */
export function shader(names: readonly string[], body: string, version: 0 | 1 | 2 = 2): string {
  const used = new Set<SnippetName>();
  const add = (name: string): void => {
    if (!isName(name)) {
      throw new Error(`There is no snippet ${name}. There are ${Object.keys(glsl).join(', ')}.`);
    }
    const snippet: Snippet = glsl[name];
    for (const need of snippet.needs ?? []) {
      add(need);
    }
    used.add(name);
  };
  for (const name of names) {
    add(name);
  }
  const code = [...used].map((name) => glsl[name].code).join('\n');
  const first = ['', 'precision highp float;\n', '#version 300 es\nprecision highp float;\nprecision highp sampler2DArray;\n'][version] ?? '';
  return `${first}${version === 1 ? code.replaceAll('texture(', 'texture2D(') : code}\n${body}`;
}
