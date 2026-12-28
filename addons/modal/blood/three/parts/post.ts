/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The picture after the scene is drawn: ambient occlusion, motion blur, depth of field, bloom, then exposure, film
 * grade, tone mapping, and transitions. One chain of its own rather than three's composer, so that a pass reads the
 * scene's depth and no pass redraws the scene (which would lose the instance transforms of Blood's systems).
 *
 * A scene sets fields of `effects`; what is off costs nothing. On a phone the final pass always runs and bloom adds
 * five small passes; ambient occlusion, motion blur, and depth of field are dropped below tier 2.
 * @module
 */

import * as THREE from 'three';
import { FullScreenQuad } from 'three/examples/jsm/postprocessing/Pass.js';

/** The effects a scene switches on. */
export interface Effects {
    toneMapping: 'aces' | 'agx' | 'neutral';
    exposure: number;
    bloom: { strength?: number; threshold?: number } | null;
    /** Contact darkening; `radius` in the scene's units. */
    ao: { radius?: number; strength?: number } | null;
    /** Focus at `focus` units from the camera, sharp within `range`; `blur` in thousandths of the height. */
    dof: { focus: number; range?: number; blur?: number } | null;
    /** The camera's motion smeared, 0 to 1. */
    motionBlur: number;
    grade: { contrast?: number; saturation?: number; lift?: THREE.ColorRepresentation; vignette?: number; grain?: number };
    /** 0 the scene, 1 `fadeColor`: cuts and transitions. */
    fade: number;
    fadeColor: THREE.Color;
    /** The transition is a soft wipe from the left rather than a fade. */
    wipe: boolean;
    /**
     * A look of the scene's own, in linear light: the body of `vec3 look(vec3 color, vec2 uv)`, which may read
     * `tColor`, `uTime`, and the named uniforms.
     */
    custom: { glsl: string; uniforms?: Record<string, THREE.IUniform> } | null;
}

const VERTEX = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

const DEPTH = `
uniform sampler2D tDepth; uniform vec2 uNearFar; uniform vec2 uTan;
float viewZ(vec2 uv) {
    float d = texture2D(tDepth, uv).x;
    return uNearFar.x * uNearFar.y / ((uNearFar.y - uNearFar.x) * d - uNearFar.y);
}
vec3 viewAt(vec2 uv) {
    float z = viewZ(uv);
    return vec3((uv * 2.0 - 1.0) * uTan * -z, z);
}
float noise(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;

const OCCLUDE = `${DEPTH}
uniform sampler2D tColor; uniform vec2 uAo; uniform float uMotion; uniform mat4 uToLast; uniform vec2 uTexel;
varying vec2 vUv;
void main() {
    vec3 color = texture2D(tColor, vUv).rgb;
    vec3 p = viewAt(vUv);
    if (uMotion > 0.0) {
        vec4 last = uToLast * vec4(p, 1.0);
        vec2 move = (vUv - (last.xy / last.w * 0.5 + 0.5)) * uMotion;
        move *= min(1.0, 0.03 / max(length(move), 1e-5));
        vec3 sum = color;
        for (int i = 1; i < 8; i++) sum += texture2D(tColor, vUv - move * (float(i) + noise(gl_FragCoord.xy) - 0.5) / 7.0).rgb;
        color = sum / 8.0;
    }
    if (uAo.y > 0.0 && -p.z < uNearFar.y * 0.9) {
        vec3 px = viewAt(vUv + vec2(uTexel.x, 0.0)) - p;
        vec3 py = viewAt(vUv + vec2(0.0, uTexel.y)) - p;
        vec3 mx = p - viewAt(vUv - vec2(uTexel.x, 0.0));
        vec3 my = p - viewAt(vUv - vec2(0.0, uTexel.y));
        vec3 n = normalize(cross(abs(px.z) < abs(mx.z) ? px : mx, abs(py.z) < abs(my.z) ? py : my));
        float turn = noise(gl_FragCoord.xy) * 6.2831853;
        float shade = 0.0;
        for (int i = 0; i < 12; i++) {
            float a = turn + float(i) * 2.39996;
            float r = sqrt((float(i) + 0.5) / 12.0) * uAo.x;
            vec2 at = vUv + vec2(cos(a), sin(a)) * r / (uTan * -p.z * 2.0);
            vec3 d = viewAt(at) - p;
            float l = length(d);
            shade += max(0.0, dot(n, d) / (l + 1e-4) - 0.08) * max(0.0, 1.0 - l / (uAo.x * 1.6));
        }
        color *= clamp(1.0 - shade / 12.0 * uAo.y * 2.4, 0.0, 1.0);
    }
    gl_FragColor = vec4(color, 1.0);
}`;

const FOCUS = `${DEPTH}
uniform sampler2D tColor; uniform vec3 uFocus; uniform vec2 uTexel;
varying vec2 vUv;
float blurAt(float z) { return clamp((abs(-z - uFocus.x) - uFocus.y) / (-z + 1e-3), 0.0, 1.0) * uFocus.z; }
void main() {
    float z = viewZ(vUv);
    float mine = blurAt(z);
    vec3 sum = texture2D(tColor, vUv).rgb;
    float weight = 1.0;
    float turn = noise(gl_FragCoord.xy) * 6.2831853;
    for (int i = 0; i < 28; i++) {
        float r = sqrt((float(i) + 0.5) / 28.0) * uFocus.z;
        float a = turn + float(i) * 2.39996;
        vec2 at = vUv + vec2(cos(a), sin(a)) * r * uTexel;
        float zAt = viewZ(at);
        // A neighbor behind a sharper pixel does not bleed over it.
        float reach = zAt < z - 0.05 ? min(blurAt(zAt), mine) : blurAt(zAt);
        float w = smoothstep(r - 1.0, r + 1.0, reach);
        sum += texture2D(tColor, at).rgb * w;
        weight += w;
    }
    gl_FragColor = vec4(sum / weight, 1.0);
}`;

const DOWN = `
uniform sampler2D tColor; uniform vec2 uTexel; uniform float uThreshold; varying vec2 vUv;
vec3 at(float x, float y) { return texture2D(tColor, vUv + uTexel * vec2(x, y)).rgb; }
void main() {
    vec3 c = (at(-1.0, -1.0) + at(1.0, -1.0) + at(-1.0, 1.0) + at(1.0, 1.0)) * 0.125 + at(0.0, 0.0) * 0.5;
    if (uThreshold > 0.0) {
        c = min(c, vec3(24.0));
        float l = max(c.r, max(c.g, c.b));
        float soft = clamp(l - uThreshold + 0.5, 0.0, 1.0);
        c *= max(l - uThreshold, soft * soft * 0.5) / max(l, 1e-4);
    }
    gl_FragColor = vec4(c, 1.0);
}`;

const UP = `
uniform sampler2D tColor; uniform vec2 uTexel; varying vec2 vUv;
vec3 at(float x, float y) { return texture2D(tColor, vUv + uTexel * vec2(x, y)).rgb; }
void main() {
    vec3 c = at(0.0, 0.0) * 4.0 + (at(-1.0, 0.0) + at(1.0, 0.0) + at(0.0, -1.0) + at(0.0, 1.0)) * 2.0
        + at(-1.0, -1.0) + at(1.0, -1.0) + at(-1.0, 1.0) + at(1.0, 1.0);
    gl_FragColor = vec4(c / 16.0, 1.0);
}`;

/** The last pass, with the scene's own `look` where it has one. */
function finish(custom: string, declared: string): string {
    return `
uniform sampler2D tColor; uniform sampler2D tBloom; uniform float uBloom; uniform float uTime; uniform vec4 uGrade;
uniform vec3 uLift; uniform vec4 uFade; uniform float uWipe; varying vec2 vUv;
${declared}
vec3 look(vec3 color, vec2 uv) { ${custom === '' ? 'return color;' : custom} }
void main() {
    vec3 color = look(texture2D(tColor, vUv).rgb, vUv) + texture2D(tBloom, vUv).rgb * uBloom;
    float l = dot(color, vec3(0.2126, 0.7152, 0.0722));
    color = max(vec3(0.0), mix(vec3(l), color, uGrade.y));
    color = pow(color / 0.18, vec3(uGrade.x)) * 0.18;
    color += uLift * (1.0 - smoothstep(0.0, 0.5, l));
    color *= 1.0 - uGrade.z * smoothstep(0.25, 0.85, length(vUv - 0.5));
    gl_FragColor = vec4(color, 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    float n = fract(sin(dot(gl_FragCoord.xy + fract(uTime) * 61.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5;
    gl_FragColor.rgb += n * (uGrade.w + 1.0 / 255.0);
    float cover = uWipe > 0.5 ? smoothstep(0.0, 0.2, uFade.a * 1.2 - vUv.x) : uFade.a;
    gl_FragColor.rgb = mix(gl_FragColor.rgb, uFade.rgb, cover);
}`;
}

/** A full-screen shader. */
function pass(fragment: string, uniforms: Record<string, THREE.IUniform>, mapped = false): THREE.ShaderMaterial {
    return new THREE.ShaderMaterial({
        vertexShader: VERTEX, fragmentShader: fragment, uniforms, depthTest: false, depthWrite: false, toneMapped: mapped,
    });
}

/** A uniform of the vector type the caller names. */
function uniform<T>(material: THREE.ShaderMaterial, name: string, kind: new () => T): T {
    const value: unknown = material.uniforms[name]?.value;
    if (!(value instanceof kind)) throw new Error(`no uniform ${name}`);
    return value;
}

function set(material: THREE.ShaderMaterial, name: string, value: unknown): void {
    const found = material.uniforms[name];
    if (found !== undefined) found.value = value;
}

/** The GLSL type of a uniform's value. */
function typed(value: unknown): string {
    if (typeof value === 'number') return 'float';
    if (value instanceof THREE.Color || value instanceof THREE.Vector3) return 'vec3';
    if (value instanceof THREE.Vector2) return 'vec2';
    return value instanceof THREE.Texture ? 'sampler2D' : 'vec4';
}

const MAPPINGS = { aces: THREE.ACESFilmicToneMapping, agx: THREE.AgXToneMapping, neutral: THREE.NeutralToneMapping };

/** The chain. */
export class Post {
    readonly effects: Effects = {
        toneMapping: 'aces', exposure: 1, bloom: null, ao: null, dof: null, motionBlur: 0, grade: {}, fade: 0,
        fadeColor: new THREE.Color(0, 0, 0), wipe: false, custom: null,
    };
    private readonly renderer: THREE.WebGLRenderer;
    private readonly scene: THREE.Scene;
    private readonly camera: THREE.PerspectiveCamera;
    private readonly quad = new FullScreenQuad();
    private main: THREE.WebGLRenderTarget | null = null;
    private work: THREE.WebGLRenderTarget[] = [];
    private chain: THREE.WebGLRenderTarget[] = [];
    private key = '';
    private readonly last = new THREE.Matrix4();
    private lastSet = false;
    private readonly black = new THREE.DataTexture(new Uint8Array(4), 1, 1);
    private readonly depth: Record<'tDepth' | 'uNearFar' | 'uTan', THREE.IUniform> = {
        tDepth: { value: null }, uNearFar: { value: new THREE.Vector2() }, uTan: { value: new THREE.Vector2() },
    };
    private readonly occlude = pass(OCCLUDE, {
        ...this.depth, tColor: { value: null }, uAo: { value: new THREE.Vector2() }, uMotion: { value: 0 },
        uToLast: { value: new THREE.Matrix4() }, uTexel: { value: new THREE.Vector2() },
    });
    private readonly focus = pass(FOCUS, {
        ...this.depth, tColor: { value: null }, uFocus: { value: new THREE.Vector3() }, uTexel: { value: new THREE.Vector2() },
    });
    private readonly down = pass(DOWN, { tColor: { value: null }, uTexel: { value: new THREE.Vector2() }, uThreshold: { value: 0 } });
    private readonly up = pass(UP, { tColor: { value: null }, uTexel: { value: new THREE.Vector2() } });
    private customized = '';
    private out: THREE.ShaderMaterial | null = null;

    constructor(renderer: THREE.WebGLRenderer, scene: THREE.Scene, camera: THREE.PerspectiveCamera) {
        this.renderer = renderer;
        this.scene = scene;
        this.camera = camera;
        this.black.needsUpdate = true;
        this.up.blending = THREE.AdditiveBlending;
    }

    /** Drops every target after a lost context. */
    restore(): void {
        this.key = '';
        this.lastSet = false;
    }

    private make(tier: number, width: number, height: number): void {
        const key = `${tier}:${width}x${height}`;
        if (key === this.key) return;
        this.key = key;
        for (const old of [this.main, ...this.work, ...this.chain]) old?.dispose();
        this.main = new THREE.WebGLRenderTarget(width, height, {
            type: THREE.HalfFloatType, samples: tier > 0 ? 4 : 0, depthTexture: new THREE.DepthTexture(width, height),
        });
        const plain = { type: THREE.HalfFloatType, depthBuffer: false };
        this.work = [new THREE.WebGLRenderTarget(width, height, plain), new THREE.WebGLRenderTarget(width, height, plain)];
        this.chain = [];
        let w = width;
        let h = height;
        for (let level = 0; level < tier + 3 && Math.min(w, h) > 8; level += 1) {
            w = Math.max(1, w >> 1);
            h = Math.max(1, h >> 1);
            this.chain.push(new THREE.WebGLRenderTarget(w, h, plain));
        }
    }

    private draw(material: THREE.ShaderMaterial, into: THREE.WebGLRenderTarget | null): void {
        this.quad.material = material;
        this.renderer.setRenderTarget(into);
        this.quad.render(this.renderer);
    }

    private final(): THREE.ShaderMaterial {
        const custom = this.effects.custom;
        const glsl = custom?.glsl ?? '';
        if (this.out !== null && glsl === this.customized) return this.out;
        this.customized = glsl;
        const own = custom?.uniforms ?? {};
        const declared = Object.entries(own).map(([name, { value }]) => `uniform ${typed(value)} ${name};`).join('\n');
        this.out?.dispose();
        this.out = pass(finish(glsl, declared), {
            tColor: { value: null }, tBloom: { value: null }, uBloom: { value: 0 }, uTime: { value: 0 },
            uGrade: { value: new THREE.Vector4() }, uLift: { value: new THREE.Color() }, uFade: { value: new THREE.Vector4() },
            uWipe: { value: 0 }, ...own,
        }, true);
        return this.out;
    }

    /** Draws the bright parts down a chain of halves and back up, and returns the sum. */
    private bloom(color: THREE.Texture, width: number, height: number, threshold: number): THREE.Texture {
        let from = color;
        let w = width;
        let h = height;
        this.chain.forEach((level, i) => {
            set(this.down, 'tColor', from);
            uniform(this.down, 'uTexel', THREE.Vector2).set(1 / w, 1 / h);
            set(this.down, 'uThreshold', i === 0 ? threshold : 0);
            this.draw(this.down, level);
            from = level.texture;
            w = level.width;
            h = level.height;
        });
        this.renderer.autoClear = false;
        for (let i = this.chain.length - 2; i >= 0; i -= 1) {
            const small = this.chain[i + 1];
            const big = this.chain[i];
            if (small === undefined || big === undefined) continue;
            set(this.up, 'tColor', small.texture);
            uniform(this.up, 'uTexel', THREE.Vector2).set(1 / small.width, 1 / small.height);
            this.draw(this.up, big);
        }
        this.renderer.autoClear = true;
        return this.chain[0]?.texture ?? this.black;
    }

    /** Draws the scene and the passes onto the canvas. */
    render(tier: number, time: number, width: number, height: number): void {
        const { effects: e, renderer, camera } = this;
        this.make(tier, width, height);
        const main = this.main;
        const [a, b] = this.work;
        if (main === null || a === undefined || b === undefined) return;
        renderer.toneMapping = MAPPINGS[e.toneMapping];
        renderer.toneMappingExposure = e.exposure;
        renderer.setRenderTarget(main);
        renderer.render(this.scene, camera);
        let color = main.texture;
        const tan = Math.tan(camera.fov * Math.PI / 360) / camera.zoom;
        set(this.occlude, 'tDepth', main.depthTexture);
        uniform(this.occlude, 'uNearFar', THREE.Vector2).set(camera.near, camera.far);
        uniform(this.occlude, 'uTan', THREE.Vector2).set(tan * camera.aspect, tan);
        const rich = tier >= 2;
        const moving = e.motionBlur > 0 && this.lastSet;
        if (rich && (e.ao !== null || moving)) {
            set(this.occlude, 'tColor', color);
            uniform(this.occlude, 'uAo', THREE.Vector2).set(e.ao?.radius ?? 0.4, e.ao === null ? 0 : e.ao.strength ?? 1);
            set(this.occlude, 'uMotion', moving ? e.motionBlur : 0);
            uniform(this.occlude, 'uToLast', THREE.Matrix4).multiplyMatrices(this.last, camera.matrixWorld);
            uniform(this.occlude, 'uTexel', THREE.Vector2).set(1 / width, 1 / height);
            this.draw(this.occlude, a);
            color = a.texture;
        }
        this.last.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
        this.lastSet = true;
        if (rich && e.dof !== null) {
            set(this.focus, 'tColor', color);
            uniform(this.focus, 'uFocus', THREE.Vector3).set(e.dof.focus, e.dof.range ?? 0.5, (e.dof.blur ?? 12) * height / 1000);
            uniform(this.focus, 'uTexel', THREE.Vector2).set(1 / width, 1 / height);
            this.draw(this.focus, b);
            color = b.texture;
        }
        const glow = e.bloom === null || this.chain.length === 0 ? this.black
            : this.bloom(color, width, height, e.bloom.threshold ?? 1);
        const out = this.final();
        set(out, 'tColor', color);
        set(out, 'tBloom', glow);
        set(out, 'uBloom', (e.bloom?.strength ?? 0.6) / Math.max(1, this.chain.length * 0.5));
        set(out, 'uTime', time);
        const g = e.grade;
        uniform(out, 'uGrade', THREE.Vector4).set(g.contrast ?? 1.04, g.saturation ?? 1, g.vignette ?? 0.3, g.grain ?? 0.012);
        uniform(out, 'uLift', THREE.Color).set(g.lift ?? 0x000000);
        uniform(out, 'uFade', THREE.Vector4).set(e.fadeColor.r, e.fadeColor.g, e.fadeColor.b, e.fade);
        set(out, 'uWipe', e.wipe ? 1 : 0);
        this.draw(out, null);
    }
}
