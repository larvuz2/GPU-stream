/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where a scene stands: studio, sky with a sun, or night, with fog, a ground, a contact shadow, and reflections.
 * Every environment is drawn by shaders and made into reflections by three's PMREM, so no picture is downloaded.
 *
 * On a phone: an environment costs its making once; the key light's shadow is one more pass of every caster;
 * a contact shadow is one small pass and two blurs; reflections draw the whole scene twice, at half size (a third on a
 * phone), and are dropped at tier 0.
 * @module
 */

import * as THREE from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import type { Stage3D } from './core.ts';

/** Colors of a backdrop from below to above, and the light in the room. */
export interface StudioOptions {
    top?: THREE.ColorRepresentation;
    bottom?: THREE.ColorRepresentation;
    key?: THREE.ColorRepresentation;
    keyIntensity?: number;
    /** Where the key light comes from. */
    keyFrom?: [number, number, number];
    fill?: THREE.ColorRepresentation;
    rim?: THREE.ColorRepresentation;
    /** How strongly the environment lights the materials. */
    environment?: number;
    /** The half size of the area the key light's shadow covers. */
    shadowArea?: number;
    /** No backdrop: keep `scene.background`. */
    backdrop?: boolean;
}

/** The lights a stage put up, to move or recolor. */
export interface Lights {
    key: THREE.DirectionalLight;
    rim: THREE.DirectionalLight;
    fill: THREE.HemisphereLight;
}

const BACKDROP = `
uniform vec3 uTop; uniform vec3 uBottom; uniform vec4 uSun; uniform vec3 uSunColor; uniform float uStars; varying vec3 vDirection;
float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
void main() {
    vec3 d = normalize(vDirection);
    vec3 color = mix(uBottom, uTop, smoothstep(-0.15, 0.65, d.y));
    float sun = max(dot(d, uSun.xyz), 0.0);
    color += uSunColor * (pow(sun, 8.0) * 0.25 + pow(sun, 90.0) * 0.6 + smoothstep(uSun.w, uSun.w + 0.0006, sun) * 12.0);
    if (uStars > 0.0) {
        vec3 cell = floor(d * 180.0);
        float h = hash(cell);
        color += vec3(smoothstep(0.996, 1.0, h) * smoothstep(0.45, 0.0, length(fract(d * 180.0) - 0.5)) * uStars * 3.0)
            * smoothstep(0.0, 0.2, d.y);
    }
    gl_FragColor = vec4(color, 1.0);
}`;

/** A sphere around everything, painted by the backdrop shader. */
function backdrop(
    top: THREE.ColorRepresentation, bottom: THREE.ColorRepresentation, radius: number,
    sun: THREE.Vector4 = new THREE.Vector4(0, 1, 0, 2), sunColor: THREE.ColorRepresentation = 0, stars = 0,
): THREE.Mesh {
    const material = new THREE.ShaderMaterial({
        vertexShader: 'varying vec3 vDirection; void main() { vDirection = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
        fragmentShader: BACKDROP,
        uniforms: {
            uTop: { value: new THREE.Color(top) }, uBottom: { value: new THREE.Color(bottom) }, uSun: { value: sun },
            uSunColor: { value: new THREE.Color(sunColor) }, uStars: { value: stars },
        },
        side: THREE.BackSide, depthWrite: false,
    });
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 16), material);
    mesh.frustumCulled = false;
    mesh.renderOrder = 10;
    return mesh;
}

/** Makes reflections of a scene, now and again when the context comes back. */
function environment(s: Stage3D, make: () => THREE.Scene, strength: number): void {
    let made: THREE.WebGLRenderTarget | null = null;
    const bake = (): void => {
        made?.dispose();
        const generator = new THREE.PMREMGenerator(s.renderer);
        made = generator.fromScene(make(), 0.03);
        s.scene.environment = made.texture;
        s.scene.environmentIntensity = strength;
        generator.dispose();
    };
    bake();
    s.onRestore(bake);
}

/** A glowing panel of a studio, looking at the middle. */
function panel(color: THREE.ColorRepresentation, power: number, width: number, height: number, at: THREE.Vector3): THREE.Mesh {
    const material = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height), material);
    mesh.position.copy(at);
    mesh.lookAt(0, 0, 0);
    return mesh;
}

/** A key light whose shadow is soft and sized to the device. */
function sunLight(s: Stage3D, color: THREE.ColorRepresentation, intensity: number, from: THREE.Vector3, area: number): THREE.DirectionalLight {
    const light = new THREE.DirectionalLight(color, intensity);
    light.position.copy(from).setLength(area * 3);
    light.castShadow = true;
    const camera = light.shadow.camera;
    camera.left = camera.bottom = -area;
    camera.right = camera.top = area;
    camera.near = area;
    camera.far = area * 6;
    light.shadow.bias = -0.0002;
    light.shadow.normalBias = area * 0.004;
    s.onTier((tier) => {
        const size = tier >= 2 ? 2048 : 1024;
        light.shadow.radius = tier >= 2 ? 4 : 2;
        if (light.shadow.mapSize.x !== size) {
            light.shadow.mapSize.set(size, size);
            light.shadow.map?.dispose();
            light.shadow.map = null;
        }
    });
    s.scene.add(light);
    return light;
}

/** A photographer's studio: a seamless backdrop, soft boxes in the reflections, and key, fill, and rim light. */
export function studio(s: Stage3D, o: StudioOptions = {}): Lights {
    const top = o.top ?? '#1b1e26';
    const bottom = o.bottom ?? '#07080a';
    if (o.backdrop !== false) s.scene.add(backdrop(top, bottom, 90));
    environment(s, () => {
        const room = new THREE.Scene();
        room.add(backdrop('#2a2d36', '#0c0b0b', 30));
        room.add(panel(o.key ?? '#fff1e0', 6, 7, 5, new THREE.Vector3(6, 7, 5)));
        room.add(panel(o.fill ?? '#cfe0ff', 1.6, 4, 9, new THREE.Vector3(-9, 2, 2)));
        room.add(panel(o.rim ?? '#ffffff', 5, 10, 1.2, new THREE.Vector3(-2, 4, -9)));
        room.add(panel('#ffffff', 2.5, 8, 8, new THREE.Vector3(0, 11, -1)));
        room.add(panel('#ffd9b0', 0.8, 2, 7, new THREE.Vector3(9, 1, -4)));
        // Two narrow strips, which read as softboxes along anything glossy.
        room.add(panel(o.rim ?? '#ffffff', 9, 0.5, 10, new THREE.Vector3(8, 3, -2)));
        room.add(panel(o.fill ?? '#ffffff', 7, 0.5, 10, new THREE.Vector3(-6, 3, 7)));
        return room;
    }, o.environment ?? 0.9);
    const key = sunLight(s, o.key ?? '#fff1e0', o.keyIntensity ?? 2.4, new THREE.Vector3(...(o.keyFrom ?? [4, 7, 4])), o.shadowArea ?? 6);
    const rim = new THREE.DirectionalLight(o.rim ?? '#9fc0ff', 1.6);
    rim.position.set(-5, 3, -6);
    const fill = new THREE.HemisphereLight(o.fill ?? '#bcd0ff', '#141010', 0.25);
    s.scene.add(rim, fill);
    return { key, rim, fill };
}

/** An outdoor sky with its sun: `elevation` and `azimuth` in degrees; low suns are warm. */
export function sky(s: Stage3D, o: { elevation?: number; azimuth?: number; fog?: number; shadowArea?: number } = {}): Lights {
    const elevation = THREE.MathUtils.degToRad(o.elevation ?? 22);
    const azimuth = THREE.MathUtils.degToRad(o.azimuth ?? 35);
    const direction = new THREE.Vector3(Math.cos(elevation) * Math.sin(azimuth), Math.sin(elevation), -Math.cos(elevation) * Math.cos(azimuth));
    const warm = THREE.MathUtils.smoothstep(Math.sin(elevation), 0.05, 0.6);
    const sun = new THREE.Color('#ff8a3c').lerp(new THREE.Color('#fff4e6'), warm);
    const horizon = new THREE.Color('#e9a077').lerp(new THREE.Color('#bcd4ee'), warm);
    const zenith = new THREE.Color('#2a3d6b').lerp(new THREE.Color('#3f72c4'), warm);
    const disc = new THREE.Vector4(direction.x, direction.y, direction.z, 0.9993);
    s.scene.add(backdrop(zenith, horizon, 90, disc, sun.clone().multiplyScalar(0.8)));
    environment(s, () => {
        const room = new THREE.Scene();
        room.add(backdrop(zenith, horizon, 30, disc, sun));
        const earth = new THREE.Mesh(new THREE.CircleGeometry(29, 24), new THREE.MeshBasicMaterial({ color: '#2b241d' }));
        earth.rotation.x = -Math.PI / 2;
        earth.position.y = -1.5;
        room.add(earth);
        return room;
    }, 0.7);
    if (o.fog !== 0) s.scene.fog = new THREE.FogExp2(horizon, o.fog ?? 0.018);
    const key = sunLight(s, sun, 3.2, direction, o.shadowArea ?? 14);
    const rim = new THREE.DirectionalLight(zenith, 0.6);
    rim.position.set(-direction.x, 0.5, -direction.z);
    const fill = new THREE.HemisphereLight(zenith, '#3a2e22', 0.5);
    s.scene.add(rim, fill);
    return { key, rim, fill };
}

/** A moonlit night with stars. */
export function night(s: Stage3D, o: { moon?: THREE.ColorRepresentation; fog?: number; shadowArea?: number } = {}): Lights {
    const moon = o.moon ?? '#9db8ff';
    const direction = new THREE.Vector3(-0.45, 0.5, -0.74).normalize();
    const disc = new THREE.Vector4(direction.x, direction.y, direction.z, 0.9996);
    s.scene.add(backdrop('#050a1c', '#1d2c56', 90, disc, new THREE.Color(moon).multiplyScalar(0.35), 1));
    environment(s, () => {
        const room = new THREE.Scene();
        room.add(backdrop('#1a2652', '#40548c', 30, disc, moon));
        room.add(panel(moon, 4, 6, 6, new THREE.Vector3(-6, 8, -6)));
        room.add(panel('#ffb066', 3, 3, 1.5, new THREE.Vector3(8, 0, 4)));
        return room;
    }, 1.2);
    if (o.fog !== 0) s.scene.fog = new THREE.FogExp2('#131d38', o.fog ?? 0.025);
    const key = sunLight(s, moon, 2.8, direction, o.shadowArea ?? 12);
    const rim = new THREE.DirectionalLight('#ff9a55', 0.8);
    rim.position.set(6, 2, 3);
    const fill = new THREE.HemisphereLight('#6478b8', '#1a1410', 1);
    s.scene.add(rim, fill);
    return { key, rim, fill };
}

/** Fog of one color, thicker with distance. */
export function fog(s: Stage3D, color: THREE.ColorRepresentation, density = 0.03): void {
    s.scene.fog = new THREE.FogExp2(color, density);
}

/** How a floor looks. */
export interface GroundOptions {
    y?: number;
    radius?: number;
    color?: THREE.ColorRepresentation;
    roughness?: number;
    metalness?: number;
    /** How much of the scene it mirrors, 0 to 1. */
    reflect?: number;
    /** How soft the mirrored picture is, as a part of its width. */
    blur?: number;
}

const MIRROR = {
    name: 'moody-mirror',
    uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uLook: { value: null } },
    vertexShader: `uniform mat4 textureMatrix; varying vec4 vUv; varying vec2 vLocal;
void main() { vUv = textureMatrix * vec4(position, 1.0); vLocal = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `uniform sampler2D tDiffuse; uniform vec3 uLook; varying vec4 vUv; varying vec2 vLocal;
void main() {
    vec2 at = vUv.xy / vUv.w;
    float turn = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
    vec4 sum = vec4(0.0);
    for (int i = 0; i < 40; i++) {
        float a = turn + float(i) * 2.39996;
        sum += texture2D(tDiffuse, at + vec2(cos(a), sin(a)) * sqrt((float(i) + 0.5) / 40.0) * uLook.x);
    }
    gl_FragColor = vec4(min(sum.rgb / 40.0, vec3(2.5)), uLook.y * (1.0 - smoothstep(0.25, 1.0, length(vLocal) / uLook.z)));
}`,
};

/** A soft mirror laid over a floor: the scene drawn again from below, blurred, and faded out toward the edge. */
function mirror(s: Stage3D, y: number, radius: number, reflect: number, blur: number): void {
    const made = new Reflector(new THREE.CircleGeometry(radius, 48), { textureWidth: 512, textureHeight: 512, multisample: 0, shader: MIRROR });
    const material = made.material;
    if (material instanceof THREE.ShaderMaterial) {
        material.transparent = true;
        material.depthWrite = false;
        material.uniforms['uLook'] = { value: new THREE.Vector3(blur, reflect, radius) };
    }
    made.rotation.x = -Math.PI / 2;
    made.position.y = y + 0.002;
    made.renderOrder = 12;
    s.scene.add(made);
    const part = s.phone ? 3 : 2;
    s.onResize((w, h) => { made.getRenderTarget().setSize(Math.round(w / part), Math.round(h / part)); });
    s.onTier((tier) => { made.visible = tier >= 1; });
}

/** A round floor that fades out at its edge, receives shadows, and may mirror. */
export function ground(s: Stage3D, o: GroundOptions = {}): THREE.Mesh {
    const radius = o.radius ?? 14;
    const y = o.y ?? 0;
    const geometry = new THREE.CircleGeometry(radius, 64);
    const size = 128;
    const fade = new Uint8Array(size * size * 4);
    for (let i = 0; i < size * size; i += 1) {
        const d = Math.hypot((i % size) / (size - 1) - 0.5, Math.floor(i / size) / (size - 1) - 0.5) * 2;
        const a = 255 * (1 - THREE.MathUtils.smoothstep(d, 0.35, 0.98));
        fade.set([a, a, a, 255], i * 4);
    }
    const alpha = new THREE.DataTexture(fade, size, size);
    alpha.magFilter = alpha.minFilter = THREE.LinearFilter;
    alpha.needsUpdate = true;
    const material = new THREE.MeshStandardMaterial({
        color: o.color ?? '#14151a', roughness: o.roughness ?? 0.6, metalness: o.metalness ?? 0, alphaMap: alpha, transparent: true,
    });
    const floor = new THREE.Mesh(geometry, material);
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = y;
    floor.receiveShadow = true;
    floor.renderOrder = 11;
    s.scene.add(floor);
    const reflect = o.reflect ?? 0;
    if (reflect > 0) mirror(s, y, radius * 0.7, reflect, o.blur ?? 0.02);
    return floor;
}

const BLUR = `uniform sampler2D tMap; uniform vec2 uStep; varying vec2 vUv;
void main() {
    float a = texture2D(tMap, vUv).a * 0.2270;
    a += (texture2D(tMap, vUv + uStep * 1.385).a + texture2D(tMap, vUv - uStep * 1.385).a) * 0.3162;
    a += (texture2D(tMap, vUv + uStep * 3.231).a + texture2D(tMap, vUv - uStep * 3.231).a) * 0.0703;
    gl_FragColor = vec4(0.0, 0.0, 0.0, a);
}`;

/**
 * The soft dark patch under things that stand or hover: the subject's height seen from below, blurred. `subject` must
 * not be instanced (a Blood system casts its own shadow).
 */
export function contactShadow(s: Stage3D, subject: THREE.Object3D, o: { y?: number; size?: number; height?: number; opacity?: number; blur?: number } = {}): void {
    const size = o.size ?? 5;
    const y = o.y ?? 0;
    const targets = [new THREE.WebGLRenderTarget(256, 256), new THREE.WebGLRenderTarget(256, 256)] as const;
    const camera = new THREE.OrthographicCamera(-size / 2, size / 2, size / 2, -size / 2, 0, o.height ?? size * 0.4);
    camera.position.y = y;
    camera.up.set(0, 0, 1);
    camera.lookAt(0, y + 1, 0);
    camera.layers.set(1);
    const depth = new THREE.MeshDepthMaterial();
    depth.onBeforeCompile = (shader) => {
        shader.fragmentShader = shader.fragmentShader.replace('gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );',
            'gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 - fragCoordZ );');
    };
    depth.side = THREE.DoubleSide;
    const blur = new THREE.ShaderMaterial({
        vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: BLUR, uniforms: { tMap: { value: null }, uStep: { value: new THREE.Vector2() } }, depthTest: false,
    });
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), blur);
    screen.frustumCulled = false;
    const flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const plane = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({
        map: targets[0].texture, transparent: true, opacity: o.opacity ?? 0.75, depthWrite: false,
    }));
    plane.rotation.x = Math.PI / 2;
    plane.scale.y = -1;
    plane.material.side = THREE.DoubleSide;
    plane.position.y = y + 0.003;
    plane.renderOrder = 12;
    s.scene.add(plane);
    s.onSync(() => {
        const r = s.renderer;
        subject.traverse((child) => { child.layers.enable(1); });
        const { background, fog: mist, overrideMaterial } = s.scene;
        s.scene.background = null;
        s.scene.fog = null;
        s.scene.overrideMaterial = depth;
        const color = r.getClearAlpha();
        r.setClearAlpha(0);
        r.setRenderTarget(targets[0]);
        r.render(s.scene, camera);
        s.scene.overrideMaterial = overrideMaterial;
        s.scene.background = background;
        s.scene.fog = mist;
        const spread = (o.blur ?? 2.5) / 256;
        for (const [from, to, dx, dy] of [[0, 1, 1, 0], [1, 0, 0, 1], [0, 1, 0.4, 0], [1, 0, 0, 0.4]] as const) {
            blur.uniforms['tMap'] = { value: targets[from].texture };
            const step: unknown = blur.uniforms['uStep']?.value;
            if (step instanceof THREE.Vector2) step.set(dx * spread, dy * spread);
            blur.uniformsNeedUpdate = true;
            r.setRenderTarget(targets[to]);
            r.render(screen, flat);
        }
        r.setClearAlpha(color);
        r.setRenderTarget(null);
    });
}
