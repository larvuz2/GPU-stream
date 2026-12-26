/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders a fragment shader to a clip of an ad, or times of it to pictures.
 *
 * ```
 * node shade.ts <shader.glsl> --seconds 3 --out c01.mp4 [--from s] [--scale 0.5] [--workers 4]
 * node shade.ts <shader.glsl> --still 0,1.5,2.9 --out look.jpg [--scale 0.5]
 * ```
 *
 * A shader is written the way Moody's `shaders` skill has it: `mainImage(out vec4, in vec2)` with
 * `iTime`, `iResolution`, and `iFrame`, calling the skill's library by name; the skill's own
 * `glsl_tools.py` brings in what it calls. A line `#include "file.glsl"` is replaced by that file,
 * beside the shader. It has no passes and no channels: a frame is a function of `iTime` alone, so
 * several pages draw frames in any order and a clip can be cut and joined anywhere.
 *
 * One still is written at its full size, several as a contact sheet.
 * @module
 */
import { execFile, spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { parseArgs, promisify } from 'node:util';
import { playwright } from './browser.ts';
import { FRAME } from './config.ts';

const run = promisify(execFile);
const TOOLS = path.resolve(import.meta.dirname, '../../../skills/shaders/scripts/glsl_tools.py');

/** What stands before a shader: the inputs it reads and the color it gives. */
const HEAD = `#version 300 es
precision highp float;
precision highp int;
uniform vec3 iResolution;
uniform float iTime;
uniform int iFrame;
out vec4 shaded;
`;

/** The page's script: `window.start(source, width, height)` and `window.shade(t, frame)`, which answers a PNG. */
const PAGE = `
const canvas = document.createElement('canvas');
let gl, uniforms;
const compile = (kind, text) => {
  const shader = gl.createShader(kind);
  gl.shaderSource(shader, text);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
  return shader;
};
window.start = (source, width, height) => {
  canvas.width = width;
  canvas.height = height;
  gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false });
  const program = gl.createProgram();
  gl.attachShader(program, compile(gl.VERTEX_SHADER, '#version 300 es\\nvoid main() { gl_Position = vec4(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0); }'));
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, source));
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.viewport(0, 0, width, height);
  uniforms = Object.fromEntries(['iResolution', 'iTime', 'iFrame'].map((name) => [name, gl.getUniformLocation(program, name)]));
  gl.uniform3f(uniforms.iResolution, width, height, 1);
};
window.shade = (t, frame) => {
  gl.uniform1f(uniforms.iTime, t);
  gl.uniform1i(uniforms.iFrame, frame);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  return canvas.toDataURL('image/png').split(',')[1];
};
`;

const { values: flags, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    out: { type: 'string' },
    seconds: { type: 'string', default: '3' },
    from: { type: 'string', default: '0' },
    scale: { type: 'string', default: '1' },
    workers: { type: 'string', default: '4' },
    still: { type: 'string' },
  },
});

/** The shader with its includes and the library's functions in it. */
async function sourceOf(file: string, work: string): Promise<string> {
  const text = await readFile(file, 'utf8');
  const parts = await Promise.all(
    text.split('\n').map(async (line) => {
      const name = /^\s*#include\s+"([\w.-]+)"/.exec(line)?.[1];
      return name === undefined ? line : readFile(path.join(path.dirname(file), name), 'utf8');
    }),
  );
  const joined = path.join(work, 'joined.glsl');
  const bundled = path.join(work, 'bundled.glsl');
  await writeFile(joined, parts.join('\n'));
  await run('python3', [TOOLS, 'bundle', joined, '-o', bundled, '--no-docs']);
  return `${HEAD}${await readFile(bundled, 'utf8')}\nvoid main() { mainImage(shaded, gl_FragCoord.xy); shaded.a = 1.0; }\n`;
}

/** Renders what the command line asks for. */
async function main(): Promise<void> {
  const file = positionals[0];
  if (file === undefined || flags.out === undefined) {
    throw new Error('A shader and --out <file> are required.');
  }
  const started = performance.now();
  const work = await mkdtemp(path.join(tmpdir(), 'shade-'));
  const source = await sourceOf(path.resolve(file), work);
  const scale = Number(flags.scale);
  const [width, height] = [FRAME.width, FRAME.height].map((side) => 2 * Math.round((side * FRAME.scale * scale) / 2));
  const stills = flags.still?.split(',').map(Number);
  const first = Math.round(Number(flags.from) * FRAME.fps);
  const frames = stills?.map((t) => Math.round(t * FRAME.fps)) ?? Array.from({ length: Math.round(Number(flags.seconds) * FRAME.fps) }, (_, index) => first + index);

  const browser = await playwright().chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--force-color-profile=srgb'] });
  let next = 0;
  try {
    await Promise.all(
      Array.from({ length: Math.min(Number(flags.workers), frames.length) }, async () => {
        const page = await browser.newPage({ viewport: { width: 64, height: 64 }, deviceScaleFactor: 1 });
        await page.evaluate(PAGE);
        await page.evaluate(`window.start(${JSON.stringify(source)}, ${String(width)}, ${String(height)})`);
        while (next < frames.length) {
          const index = next;
          next += 1;
          const frame = frames[index] ?? 0;
          const picture = await page.evaluate(`window.shade(${String(frame / FRAME.fps)}, ${String(frame)})`);
          await writeFile(path.join(work, `${String(index).padStart(4, '0')}.png`), Buffer.from(String(picture), 'base64'));
        }
      }),
    );
  } finally {
    await browser.close();
  }

  const out = path.resolve(flags.out);
  await mkdir(path.dirname(out), { recursive: true });
  const input = ['-v', 'error', '-y', '-framerate', String(FRAME.fps), '-i', path.join(work, '%04d.png')];
  const columns = Math.min(6, frames.length);
  const output =
    stills === undefined
      ? ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
      : ['-vf', frames.length === 1 ? 'null' : `scale=432:768:flags=lanczos,tile=${String(columns)}x${String(Math.ceil(frames.length / columns))}:padding=8:color=0x666666`, '-frames:v', '1', '-q:v', '2'];
  const encoder = spawn('ffmpeg', [...input, ...output, out], { stdio: 'inherit' });
  await once(encoder, 'exit');
  await rm(work, { recursive: true });
  if (encoder.exitCode !== 0) {
    throw new Error(`ffmpeg failed with ${String(encoder.exitCode)}.`);
  }
  console.log(`${out}: ${String(frames.length)} frames of ${String(width)}x${String(height)} in ${((performance.now() - started) / 1000).toFixed(1)} s`);
}

await main();
