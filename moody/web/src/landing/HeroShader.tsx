/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A veil of drifting mist and motes over the landscape. Each layer moves at its own speed
 * and responds to the pointer at its own depth. The canvas adds light only, so the same
 * landscape is visible before hydration, with reduced motion, and without WebGL.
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

/** The fog sits low in the valley, with two layers of airborne particles above it. */
const FRAGMENT = `
precision mediump float;
uniform vec2 resolution;
uniform float time;
uniform vec2 pointer;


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

float motes(vec2 p, float t) {
  vec2 cell = floor(p);
  float seed = hash(cell);
  vec2 center = vec2(0.5) + 0.35 * sin(vec2(4.0, 7.0) * seed + t);
  float radius = length(fract(p) - center);
  float light = 1.0 - smoothstep(0.0, 0.045, radius);
  return light * step(0.72, seed) * (0.6 + 0.4 * sin(35.0 * seed + t));
}

void main() {
  vec2 uv = gl_FragCoord.xy / resolution;
  vec2 p = gl_FragCoord.xy / resolution.y;
  float t = time * 0.25;
  vec2 drift = vec2(0.15, -0.22) * t;
  float dust = motes(p * 13.0 + drift + pointer * 0.4, t)
             + motes(p * 22.0 + drift * 0.65 + pointer * 0.16, t * 0.7);
  float fog = fbm(p * vec2(3.0, 8.0) + vec2(t * 0.25, 0.0) + pointer * 0.12);
  float valley = 1.0 - smoothstep(0.0, 0.24, abs(uv.y - 0.28));
  vec3 mist = vec3(0.15, 0.21, 0.22) * valley * smoothstep(0.42, 0.85, fog);
  gl_FragColor = vec4(mist + vec3(1.0, 0.94, 0.7) * dust, 1.0);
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
    const start = performance.now() - 40_000;
    let frame = 0;
    let last = 0;
    let visible = false;

    const resize = (): void => {
      const scale = Math.min(1, 960 / canvas.clientWidth);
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
        delete canvas.dataset.ready;
        return;
      }
      if (frame === 0 && visible && !document.hidden) {
        frame = requestAnimationFrame(tick);
      }
    };

    // A context the driver takes back leaves an opaque blank canvas, so the landscape under it shows instead.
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
