/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The hero's moving light: a hand-written WebGL fragment shader that drifts soft pools of the
 * brand's colors over near-black, on a canvas laid over the hero's CSS gradient.
 *
 * The CSS gradient (`.hero-sky` in `landing.css`) is the picture before any script runs and where
 * WebGL is missing, and it stays the picture after: the canvas draws only light on black and is
 * screened over the gradient, so the shader adds moving light to the same colors rather than
 * replacing them, and a slow or software renderer never darkens the hero. It fades in only after
 * its first frame, so the two never flash. The light is blurry
 * by nature, so it is drawn small and scaled up by the browser: at most a quarter of the CSS pixels
 * on a wide screen and a ninth on a phone, never at the device's pixel ratio, at no more than 30
 * frames a second, and not at all while the hero is off screen or the tab is hidden. The context
 * asks for low power and no antialiasing, depth, or alpha it does not use.
 *
 * The shader warps a few octaves of value noise twice over (domain warping) and maps the result to
 * an aurora of lime, teal, violet, rose, and amber, pooled around the orbit as the CSS gradient
 * is, and kept faint under the text so that every line over it keeps 4.5:1. A pointer over the hero nudges the field a little (`--px`, `--py` are set by the hero).
 * @module
 */
import { useEffect, useRef } from 'react';

/** The vertex shader: one triangle that covers the canvas. */
const VERTEX = `
attribute vec2 position;
void main() {
  gl_Position = vec4(position, 0.0, 1.0);
}
`;

/**
 * The fragment shader: domain-warped noise mapped to an aurora of the brand's colors, pooled
 * around `focus` (the orbit's center, in the canvas's pixels) and faint everywhere else.
 */
const FRAGMENT = `
precision mediump float;
uniform vec2 resolution;
uniform float time;
uniform vec2 pointer;
uniform vec2 focus;
uniform float reach;

float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}

float fbm(vec2 p) {
  float value = 0.0;
  float amplitude = 0.5;
  for (int octave = 0; octave < 4; octave++) {
    value += amplitude * noise(p);
    p = p * 2.02 + vec2(17.0, 9.0);
    amplitude *= 0.5;
  }
  return value;
}

void main() {
  float unit = min(resolution.x, resolution.y);
  vec2 p = (gl_FragCoord.xy - 0.5 * resolution.xy) / unit;
  p += pointer * 0.06;
  float t = time * 0.045;
  vec2 q = vec2(fbm(p * 1.4 + t), fbm(p * 1.4 - t + 5.2));
  vec2 r = vec2(fbm(p * 1.2 + 2.0 * q + vec2(1.7, 9.2) + t * 1.3), fbm(p * 1.2 + 2.0 * q + vec2(8.3, 2.8) - t));
  float f = fbm(p * 1.1 + 2.4 * r);

  vec3 lime = vec3(0.839, 0.980, 0.447);
  vec3 teal = vec3(0.176, 0.831, 0.749);
  vec3 violet = vec3(0.588, 0.471, 0.980);
  vec3 rose = vec3(0.957, 0.447, 0.714);
  vec3 amber = vec3(0.984, 0.690, 0.251);

  vec3 color = mix(teal, violet, smoothstep(0.25, 0.75, q.x));
  color = mix(color, rose, smoothstep(0.5, 0.9, r.y) * 0.8);
  color = mix(color, lime, smoothstep(0.55, 0.9, q.y) * 0.75);
  color = mix(color, amber, smoothstep(0.62, 0.92, r.x) * 0.5);

  float d = length((gl_FragCoord.xy - focus) / unit) / reach;
  float pool = exp(-d * d * 2.2);
  float light = smoothstep(0.3, 0.85, f) * (0.42 * pool + 0.03);
  gl_FragColor = vec4(color * light, 1.0);
}
`;

/** The longest wait between two frames, in milliseconds: 30 frames a second. */
const FRAME_MS = 1000 / 30;

/**
 * Compiles a shader.
 *
 * @param gl The context.
 * @param type The shader's stage.
 * @param source Its source.
 * @returns The shader, or `null` when the driver refuses it.
 */
function compile(gl: WebGLRenderingContext, type: number, source: string): WebGLShader | null {
  const shader = gl.createShader(type);
  if (shader === null) {
    return null;
  }
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (gl.getShaderParameter(shader, gl.COMPILE_STATUS) !== true) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

/** Where the program reads what changes between frames. */
interface Uniforms {
  /** The canvas's size in its own pixels. */
  resolution: WebGLUniformLocation | null;
  /** The seconds since the light started moving. */
  time: WebGLUniformLocation | null;
  /** The pointer's offset from the hero's center, each axis from -1 to 1. */
  pointer: WebGLUniformLocation | null;
  /** The center of the light's pool, in the canvas's pixels from its lower left. */
  focus: WebGLUniformLocation | null;
  /** The pool's radius, as a share of the canvas's shorter side. */
  reach: WebGLUniformLocation | null;
}

/**
 * Links the program and draws one triangle over the canvas with it.
 *
 * @param gl The context.
 * @returns The program's uniforms, or `null` when the shaders do not compile or link.
 */
function setUp(gl: WebGLRenderingContext): Uniforms | null {
  const vertex = compile(gl, gl.VERTEX_SHADER, VERTEX);
  const fragment = compile(gl, gl.FRAGMENT_SHADER, FRAGMENT);
  const program = gl.createProgram();
  if (vertex === null || fragment === null) {
    return null;
  }
  gl.attachShader(program, vertex);
  gl.attachShader(program, fragment);
  gl.linkProgram(program);
  if (gl.getProgramParameter(program, gl.LINK_STATUS) !== true) {
    return null;
  }
  gl.useProgram(program);
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, 'position');
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
  return {
    resolution: gl.getUniformLocation(program, 'resolution'),
    time: gl.getUniformLocation(program, 'time'),
    pointer: gl.getUniformLocation(program, 'pointer'),
    focus: gl.getUniformLocation(program, 'focus'),
    reach: gl.getUniformLocation(program, 'reach'),
  };
}

/**
 * Reads a number the hero keeps in a custom property, such as the pointer's offset.
 *
 * @param element The element whose style holds it.
 * @param name The property.
 * @returns Its value, or 0 when it is unset.
 */
function readNumber(element: HTMLElement, name: string): number {
  const value = Number.parseFloat(element.style.getPropertyValue(name));
  return Number.isFinite(value) ? value : 0;
}

/**
 * Finds where the light pools: the orbit's center, in the canvas's own pixels from its lower left,
 * and how far the pool reaches, as a share of the canvas's shorter side.
 *
 * @param canvas The canvas, already sized.
 * @param orbit The orbit, or `null` when it is missing, which pools the light to the right.
 * @returns The center's two coordinates and the reach.
 */
function focusOf(canvas: HTMLCanvasElement, orbit: Element | null): [number, number, number] {
  const box = canvas.getBoundingClientRect();
  const scale = box.width === 0 ? 0 : canvas.width / box.width;
  if (orbit === null || scale === 0) {
    return [canvas.width * 0.75, canvas.height * 0.5, 0.6];
  }
  const target = orbit.getBoundingClientRect();
  const x = (target.left + target.width / 2 - box.left) * scale;
  const y = (box.bottom - (target.top + target.height / 2)) * scale;
  const shorter = Math.min(canvas.width, canvas.height);
  return [x, y, shorter === 0 ? 0.6 : (target.width * scale * 0.62) / shorter];
}

/**
 * Renders the canvas and runs the shader on it while it is on screen.
 *
 * @returns The canvas, decoration hidden from assistive technology.
 */
export function HeroShader() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (canvas === null) {
      return undefined;
    }
    const gl = canvas.getContext('webgl', {
      alpha: false,
      antialias: false,
      depth: false,
      stencil: false,
      powerPreference: 'low-power',
      preserveDrawingBuffer: false,
    });
    if (gl === null) {
      return undefined;
    }
    const uniforms = setUp(gl);
    if (uniforms === null) {
      return undefined;
    }
    const host = canvas.parentElement ?? canvas;
    const still = window.matchMedia('(prefers-reduced-motion: reduce)');
    const narrow = window.matchMedia('(max-width: 767px)');
    const start = performance.now() - 40_000;
    let frame = 0;
    let last = 0;
    let visible = false;

    const resize = (): void => {
      const scale = narrow.matches ? 1 / 3 : 1 / 2;
      const width = Math.max(1, Math.round(canvas.clientWidth * scale));
      const height = Math.max(1, Math.round(canvas.clientHeight * scale));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
        gl.viewport(0, 0, width, height);
      }
    };

    const draw = (now: number): void => {
      resize();
      gl.uniform2f(uniforms.resolution, canvas.width, canvas.height);
      gl.uniform1f(uniforms.time, (now - start) / 1000);
      gl.uniform2f(uniforms.pointer, readNumber(host, '--px'), -readNumber(host, '--py'));
      const [x, y, reach] = focusOf(canvas, host.querySelector('.orbit'));
      gl.uniform2f(uniforms.focus, x, y);
      gl.uniform1f(uniforms.reach, reach);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      canvas.dataset.ready = 'true';
    };

    const tick = (now: number): void => {
      frame = 0;
      if (!visible || document.hidden || still.matches || gl.isContextLost()) {
        return;
      }
      if (now - last >= FRAME_MS) {
        last = now;
        draw(now);
      }
      frame = requestAnimationFrame(tick);
    };

    const wake = (): void => {
      if (gl.isContextLost()) {
        return;
      }
      if (still.matches) {
        draw(performance.now());
        return;
      }
      if (frame === 0 && visible && !document.hidden) {
        frame = requestAnimationFrame(tick);
      }
    };

    // A context the driver takes back leaves an opaque blank canvas, so the gradient under it shows instead.
    const lost = (event: Event): void => {
      event.preventDefault();
      cancelAnimationFrame(frame);
      frame = 0;
      visible = false;
      delete canvas.dataset.ready;
    };
    canvas.addEventListener('webglcontextlost', lost);

    const observer = new IntersectionObserver((entries) => {
      visible = entries.some((entry) => entry.isIntersecting);
      wake();
    });
    observer.observe(canvas);
    document.addEventListener('visibilitychange', wake);
    still.addEventListener('change', wake);
    draw(performance.now());

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      document.removeEventListener('visibilitychange', wake);
      still.removeEventListener('change', wake);
      canvas.removeEventListener('webglcontextlost', lost);
      delete canvas.dataset.ready;
    };
  }, []);

  return <canvas ref={canvasRef} className="hero-shader" aria-hidden="true" />;
}
