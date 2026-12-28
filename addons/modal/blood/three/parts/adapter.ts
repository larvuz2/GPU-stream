/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws a Blood system with the caller's three.js: the module's buffer is the instance (or vertex) buffer, so a
 * frame uploads it and runs no JavaScript per particle. Three is passed in rather than imported, so a game keeps its
 * one copy and a bundle keeps only what it names.
 *
 * The material stays a three material with its lights, shadows, fog, and environment: the instance transform is
 * spliced into its vertex shader and into a depth material's for the shadow pass.
 * @module
 */

import type * as THREE from 'three';
import type { System } from './bridge.ts';

/** The classes of three this file uses: pass `THREE` itself, or these by name. */
export type Three = Pick<typeof THREE,
    'BufferAttribute' | 'BufferGeometry' | 'Color' | 'DynamicDrawUsage' | 'InstancedBufferAttribute' | 'InstancedBufferGeometry'
    | 'InstancedInterleavedBuffer' | 'InterleavedBuffer' | 'InterleavedBufferAttribute' | 'Mesh' | 'MeshDepthMaterial'
    | 'RGBADepthPacking'>;

/** A drawn system: its object for the scene, and what each frame must run after the world steps. */
export interface Drawn {
    mesh: THREE.Mesh;
    /** Uploads what the last step wrote; `share` (0 to 1) draws that part of the instances. */
    sync: (share?: number) => void;
}

/** How particles look. */
export interface Look {
    /** Two or three colors mixed along `by`. */
    colors: readonly THREE.ColorRepresentation[];
    /** What picks the color: how fast it moves, or its age (a fixed random number where it lives for ever). */
    by?: 'speed' | 'age' | 'around';
    /** The speed at which the last color is reached. */
    fast?: number;
    /** How far the shape is drawn out along its motion, per unit of speed, and at most. */
    stretch?: number;
    longest?: number;
    /** Light of its own, for the last color only, which bloom picks up. */
    glow?: number;
    /**
     * A light across the form as a whole, which gives a mass of small things a lit and a dark side: the ring the form
     * is wound about (0 for a ball), the direction to the light, and how dark the far side is, 0 to 1.
     */
    form?: { ring: number; light: readonly [number, number, number]; depth: number };
}

const ROTATE = 'vec3 moodyTurn(vec4 q, vec3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }\n';

interface Vertex {
    head: string;
    normal: string;
    position: string;
}

interface Fragment {
    head: string;
    color?: string;
    glow?: string;
}

/** Splices a vertex transform into a three material, once. */
export function splice(
    material: THREE.Material, key: string, uniforms: Record<string, THREE.IUniform>, vertex: Vertex, fragment?: Fragment,
): void {
    const before = material.onBeforeCompile.bind(material);
    material.onBeforeCompile = (shader, renderer) => {
        before(shader, renderer);
        Object.assign(shader.uniforms, uniforms);
        shader.vertexShader = `${vertex.head}\n${shader.vertexShader}`
            .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n${vertex.normal}`)
            .replace('#include <begin_vertex>', `#include <begin_vertex>\n${vertex.position}`);
        if (fragment !== undefined) {
            shader.fragmentShader = `${fragment.head}\n${shader.fragmentShader}`
                .replace('#include <color_fragment>', `#include <color_fragment>\n${fragment.color ?? ''}`)
                .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${fragment.glow ?? ''}`);
        }
    };
    const keyed = material.customProgramCacheKey.bind(material);
    material.customProgramCacheKey = () => `${keyed()}|${key}`;
}

/** The base geometry's attributes on an instanced geometry, with the system's buffer as two `vec4` an instance. */
function instanced(three: Three, base: THREE.BufferGeometry, system: System, second: string): {
    geometry: THREE.InstancedBufferGeometry; sync: (share?: number) => void;
} {
    const geometry = new three.InstancedBufferGeometry();
    geometry.index = base.index;
    for (const name of Object.keys(base.attributes)) geometry.setAttribute(name, base.getAttribute(name));
    const buffer = new three.InstancedInterleavedBuffer(system.data(), system.stride);
    buffer.setUsage(three.DynamicDrawUsage);
    geometry.setAttribute('iPlace', new three.InterleavedBufferAttribute(buffer, 4, 0));
    geometry.setAttribute(second, new three.InterleavedBufferAttribute(buffer, 4, 4));
    let seen = -1;
    const sync = (share = 1): void => {
        geometry.instanceCount = Math.floor(system.count * share);
        if (seen === system.version) return;
        seen = system.version;
        buffer.array = system.data();
        buffer.clearUpdateRanges();
        buffer.addUpdateRange(0, system.count * system.stride);
        buffer.needsUpdate = true;
    };
    sync();
    return { geometry, sync };
}

/** A mesh of a geometry and a material whose shadow follows the same transform. */
function mesh(
    three: Three, geometry: THREE.BufferGeometry, material: THREE.Material, key: string,
    uniforms: Record<string, THREE.IUniform>, vertex: Vertex, fragment: Fragment,
): THREE.Mesh {
    splice(material, key, uniforms, vertex, fragment);
    const made = new three.Mesh(geometry, material);
    const depth = new three.MeshDepthMaterial({ depthPacking: three.RGBADepthPacking });
    splice(depth, key, uniforms, vertex);
    made.customDepthMaterial = depth;
    made.frustumCulled = false;
    made.castShadow = true;
    made.receiveShadow = true;
    return made;
}

/**
 * Particles as instances of a small solid, lit like anything else, drawn out along their motion.
 * @param three Three, or the classes `Three` names.
 * @param system The particles.
 * @param base The shape of one, of radius 1.
 * @param material Its material, which this changes.
 * @param look Its colors and stretch.
 * @returns The mesh and its `sync`.
 */
export function drawParticles(
    three: Three, system: System, base: THREE.BufferGeometry, material: THREE.Material, look: Look,
): Drawn {
    const { geometry, sync } = instanced(three, base, system, 'iMove');
    const colors = look.colors.map((c) => new three.Color(c));
    const first = colors[0] ?? new three.Color(1, 1, 1);
    const uniforms = {
        moodyA: { value: first }, moodyB: { value: colors[1] ?? first }, moodyC: { value: colors[2] ?? colors[1] ?? first },
        moodyShape: {
            value: [look.fast ?? 4, look.stretch ?? 0.15, look.longest ?? 4, look.glow ?? 0, look.by === 'age' ? 1 : look.by === 'around' ? 2 : 0],
        },
        moodyForm: { value: [look.form?.ring ?? 0, look.form?.depth ?? 0, ...(look.form?.light ?? [0, 1, 0])] },
    };
    const head = `attribute vec4 iPlace; attribute vec4 iMove; uniform float moodyShape[5]; uniform float moodyForm[5];
uniform vec3 moodyA; uniform vec3 moodyB; uniform vec3 moodyC; varying vec3 vMoody; varying float vMoodyHot;
vec3 moodyAlong() { float s = length(iMove.xyz); return s > 1e-4 ? iMove.xyz / s : vec3(0.0, 1.0, 0.0); }
float moodyLong() { return 1.0 + min(length(iMove.xyz) * moodyShape[1], moodyShape[2] - 1.0); }`;
    const normal = `{ vec3 a = moodyAlong(); objectNormal = normalize(objectNormal - a * dot(objectNormal, a) * (1.0 - 1.0 / moodyLong())); }`;
    const position = `{ vec3 a = moodyAlong(); float long_ = moodyLong();
transformed *= iPlace.w / sqrt(long_);
transformed += a * dot(transformed, a) * (long_ - 1.0);
transformed += iPlace.xyz;
float t = moodyShape[4] > 1.5 ? 0.5 - 0.5 * cos(atan(iPlace.z, iPlace.x) + (iMove.w - 0.5) * 0.3)
    : moodyShape[4] > 0.5 ? iMove.w : clamp(length(iMove.xyz) / moodyShape[0] + (iMove.w - 0.5) * 0.25, 0.0, 1.0);
vMoody = t < 0.5 ? mix(moodyA, moodyB, t * 2.0) : mix(moodyB, moodyC, t * 2.0 - 1.0);
vMoodyHot = smoothstep(0.55, 1.0, t) * moodyShape[3];
vec3 core = moodyForm[0] > 0.0 ? normalize(vec3(iPlace.x, 0.0, iPlace.z)) * moodyForm[0] : vec3(0.0);
vec3 light = normalize(vec3(moodyForm[2], moodyForm[3], moodyForm[4]));
float lit = mix(1.0 - moodyForm[1], 1.0, smoothstep(-0.6, 0.8, dot(normalize(iPlace.xyz - core), light)));
vMoody *= lit;
vMoodyHot *= lit * lit; }`;
    return {
        mesh: mesh(three, geometry, material, 'moody-particles', uniforms, { head, normal, position }, {
            head: 'varying vec3 vMoody; varying float vMoodyHot;',
            color: 'diffuseColor.rgb *= vMoody;',
            glow: 'totalEmissiveRadiance += vMoody * vMoodyHot;',
        }),
        sync,
    };
}

/**
 * Bodies as instances turned as the simulation turns them.
 * @param three Three, or the classes `Three` names.
 * @param system The bodies.
 * @param base One body of radius 1 (a capsule lies along +y, its half length the system's `long`).
 * @param material Its material, which this changes.
 * @param colors Each body takes one of these, by its number.
 * @returns The mesh and its `sync`.
 */
export function drawBodies(
    three: Three, system: System, base: THREE.BufferGeometry, material: THREE.Material,
    colors: readonly THREE.ColorRepresentation[],
): Drawn {
    const { geometry, sync } = instanced(three, base, system, 'iTurn');
    const palette = colors.map((c) => new three.Color(c));
    const tints = new Float32Array(system.capacity * 3);
    for (let i = 0; i < system.capacity; i += 1) {
        const color = palette[(Math.imul(i + 1, 0x9e3779b1) >>> 16) % Math.max(1, palette.length)];
        tints.set(color === undefined ? [1, 1, 1] : [color.r, color.g, color.b], i * 3);
    }
    geometry.setAttribute('iTint', new three.InstancedBufferAttribute(tints, 3));
    const head = `attribute vec4 iPlace; attribute vec4 iTurn; attribute vec3 iTint; varying vec3 vMoody;\n${ROTATE}`;
    return {
        mesh: mesh(three, geometry, material, 'moody-bodies', {}, {
            head,
            normal: 'objectNormal = moodyTurn(iTurn, objectNormal);',
            position: 'transformed = moodyTurn(iTurn, transformed * iPlace.w) + iPlace.xyz; vMoody = iTint;',
        }, { head: 'varying vec3 vMoody;', color: 'diffuseColor.rgb *= vMoody;' }),
        sync,
    };
}

/**
 * A cloth as a sheet whose positions and normals are the module's.
 * @param three Three, or the classes `Three` names.
 * @param system The cloth.
 * @param across Its points across.
 * @param down Its points down.
 * @param material Its material; make it double sided.
 * @returns The mesh and its `sync`.
 */
export function drawCloth(three: Three, system: System, across: number, down: number, material: THREE.Material): Drawn {
    const geometry = new three.BufferGeometry();
    const buffer = new three.InterleavedBuffer(system.data(), 6);
    buffer.setUsage(three.DynamicDrawUsage);
    geometry.setAttribute('position', new three.InterleavedBufferAttribute(buffer, 3, 0));
    geometry.setAttribute('normal', new three.InterleavedBufferAttribute(buffer, 3, 3));
    const uv = new Float32Array(across * down * 2);
    const index: number[] = [];
    for (let j = 0; j < down; j += 1) {
        for (let i = 0; i < across; i += 1) {
            const at = j * across + i;
            uv.set([i / Math.max(1, across - 1), 1 - j / Math.max(1, down - 1)], at * 2);
            if (i + 1 < across && j + 1 < down) index.push(at, at + across, at + 1, at + 1, at + across, at + across + 1);
        }
    }
    geometry.setAttribute('uv', new three.BufferAttribute(uv, 2));
    geometry.setIndex(index);
    const mesh = new three.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    let seen = -1;
    return {
        mesh,
        sync: () => {
            if (seen === system.version) return;
            seen = system.version;
            buffer.array = system.data();
            buffer.needsUpdate = true;
        },
    };
}
