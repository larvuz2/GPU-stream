/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The starter: a studio, an orbiting camera, one hero object of physically based materials, a halo of lit particles
 * that Blood swirls and the sound drives, and bloom. Change the object, the colors, and the parts.
 * @module
 */

import * as THREE from 'three';
import { drawParticles } from './parts/adapter.ts';
import { orbit } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { glow, iridescent, metal } from './parts/materials.ts';
import { contactShadow, ground, studio } from './parts/stage.ts';

export default scene3d((s) => {
    const lights = studio(s, { top: '#221c3a', bottom: '#07060d', key: '#ffd9b4', fill: '#45c8ff', rim: '#ff5fa2', shadowArea: 4 });
    lights.rim.intensity = 0.8;
    ground(s, { y: -1.3, color: '#0d0b16', roughness: 0.68, metalness: 0.1, radius: 13, reflect: 0.7, blur: 0.014 });
    // Pools of colored light on the floor: warm under the core, rose behind, cyan to the side.
    const pools: [THREE.ColorRepresentation, number, number, number][] = [['#ff8a3c', 0, -0.8, 0.3], ['#ff3f8e', -2.8, -0.7, -1.6], ['#2fc4ff', 2.8, -0.7, -0.8]];
    for (const [color, x, y, z] of pools) {
        const lamp = new THREE.PointLight(color, s.phone ? 1.2 : 2.2, 6, 2);
        lamp.position.set(x, y, z);
        s.scene.add(lamp);
    }
    orbit(s, { target: [0, -0.22, 0], fit: 2.45, elevation: 15, turn: 0.12, lift: 0.04 });

    const hero = new THREE.Group();
    const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(0.62, 0.21, 220, 36, 2, 3), iridescent('#cfd3e6', 0.16));
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.2, 3), glow('#ff9a4a', 5));
    const band = new THREE.Mesh(new THREE.TorusGeometry(1.18, 0.012, 12, 160), metal('#f2d6a2', 0.18));
    band.rotation.x = Math.PI * 0.42;
    knot.castShadow = true;
    knot.receiveShadow = true;
    hero.add(knot, core, band);
    s.scene.add(hero);
    contactShadow(s, hero, { y: -1.3, size: 4.5, height: 2.6 });

    const halo = s.world.particles({
        count: s.count(9000, 3500), shape: 'ring', size: [1.65, 0.3], radius: [0.006, 0.024], drag: 1.6, hold: 5,
        spin: 0.9, swirl: { strength: 0.7, scale: 0.55, drift: 0.25 }, pointer: { push: 9, reach: 0.7 }, sound: 1,
    });
    const dust = drawParticles(THREE, halo, new THREE.IcosahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ roughness: 0.3, metalness: 0.6 }), {
        colors: ['#3b4a85', '#8aa2f0', '#ffc27a'], fast: 1.9, stretch: 0.8, longest: 4, glow: 1.6,
    });
    s.scene.add(dust.mesh);

    s.effects.bloom = { strength: 0.75, threshold: 1 };
    s.effects.ao = { radius: 0.3 };
    s.onFrame(({ time, sound }) => {
        const beat = sound.beat * sound.presence;
        knot.rotation.set(time * 0.11, time * 0.17, 0);
        band.rotation.z = time * 0.09;
        hero.position.y = Math.sin(time * 0.7) * 0.05;
        core.scale.setScalar(1 + beat * 0.5);
    });
    s.onSync(() => { dust.sync(); });
});
