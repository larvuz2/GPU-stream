/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Physically based materials with the numbers a look needs, and the way into their shaders.
 *
 * On a phone: metal, plastic, and clay cost least; paint and fabric add a second lobe; iridescent adds a thin-film
 * calculation; glass with real transmission draws the scene behind it a second time, so a phone gets a tinted,
 * see-through stand-in.
 * @module
 */

import * as THREE from 'three';
import { splice } from './adapter.ts';
import type { Stage3D } from './core.ts';

type Color = THREE.ColorRepresentation;

/** Clear or tinted glass. */
export function glass(s: Stage3D, color: Color = '#ffffff', roughness = 0.05): THREE.MeshPhysicalMaterial {
    return s.phone
        ? new THREE.MeshPhysicalMaterial({ color, roughness, transparent: true, opacity: 0.32, clearcoat: 1, envMapIntensity: 1.8, depthWrite: false })
        : new THREE.MeshPhysicalMaterial({ color, roughness, transmission: 1, thickness: 0.6, ior: 1.5, attenuationColor: color, attenuationDistance: 1.4 });
}

export function metal(color: Color = '#e8e2d8', roughness = 0.22): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({ color, roughness, metalness: 1 });
}

export function plastic(color: Color, roughness = 0.35): THREE.MeshPhysicalMaterial {
    return new THREE.MeshPhysicalMaterial({ color, roughness, metalness: 0, clearcoat: 0.4, clearcoatRoughness: 0.2 });
}

/** A car's paint: a metallic base under a hard clear coat. */
export function carPaint(color: Color, flake = 0.55): THREE.MeshPhysicalMaterial {
    return new THREE.MeshPhysicalMaterial({ color, metalness: flake, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.04 });
}

/** Cloth with a soft sheen at grazing angles. */
export function fabric(color: Color, sheen: Color = '#ffffff'): THREE.MeshPhysicalMaterial {
    return new THREE.MeshPhysicalMaterial({ color, roughness: 0.95, sheen: 1, sheenColor: sheen, sheenRoughness: 0.45, side: THREE.DoubleSide });
}

/** Warm and soft, as skin, wax, or fruit: a red sheen stands in for light under the surface. */
export function skin(color: Color = '#c98a6b'): THREE.MeshPhysicalMaterial {
    return new THREE.MeshPhysicalMaterial({ color, roughness: 0.5, sheen: 0.6, sheenColor: '#ff5a3c', sheenRoughness: 0.6, specularIntensity: 0.4 });
}

/** Soap film and oil. */
export function iridescent(color: Color = '#d9d9e0', roughness = 0.12): THREE.MeshPhysicalMaterial {
    return new THREE.MeshPhysicalMaterial({ color, roughness, metalness: 1, iridescence: 1, iridescenceIOR: 1.6, iridescenceThicknessRange: [120, 560] });
}

export function clay(color: Color): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({ color, roughness: 0.85 });
}

/** Light of its own, which bloom picks up where `strength` is above 1. */
export function glow(color: Color, strength = 3): THREE.MeshStandardMaterial {
    return new THREE.MeshStandardMaterial({ color: '#000000', emissive: color, emissiveIntensity: strength });
}

/** Code spliced into a standard material. `vWorld` is the point in the world and `uTime` the seconds. */
export interface Patch {
    uniforms?: Record<string, THREE.IUniform>;
    /** Functions and uniforms' declarations, for both shaders. */
    head?: string;
    /** May move `transformed` (object space). */
    vertex?: string;
    /** May change `diffuseColor`. */
    color?: string;
    /** May add to `totalEmissiveRadiance`. */
    glow?: string;
}

/** Changes what a three material does while keeping its lights, shadows, and fog. */
export function patch<T extends THREE.Material>(s: Stage3D, material: T, p: Patch): T {
    const uTime = { value: 0 };
    s.onFrame(({ time }) => { uTime.value = time; });
    const head = `uniform float uTime; varying vec3 vWorld;\n${p.head ?? ''}`;
    const world = `${p.vertex ?? ''}
{ vec4 w = vec4(transformed, 1.0);
#ifdef USE_INSTANCING
w = instanceMatrix * w;
#endif
vWorld = (modelMatrix * w).xyz; }`;
    splice(material, `patch:${p.head ?? ''}${p.vertex ?? ''}${p.color ?? ''}${p.glow ?? ''}`, { uTime, ...p.uniforms },
        { head, normal: '', position: world }, { head, color: p.color ?? '', glow: p.glow ?? '' });
    return material;
}
