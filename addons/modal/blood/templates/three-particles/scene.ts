/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A braid of light: tens of thousands of lit grains running along seven strands wound around a ring, stirred by a
 * curl field, pushed by the pointer, and driven by the sound. Blood moves them; three.js lights them.
 * @module
 */

import * as THREE from 'three';
import { drawParticles } from './parts/adapter.ts';
import { orbit } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { glow } from './parts/materials.ts';
import { ground, studio } from './parts/stage.ts';

const RING = 1.6;

export default scene3d((s) => {
    const lights = studio(s, { top: '#181433', bottom: '#030309', key: '#ffe2c2', keyFrom: [-5, 6, 3], rim: '#5a6cff', shadowArea: 2.6, environment: 0.5, keyIntensity: 3 });
    lights.rim.intensity = 1.6;
    ground(s, { y: -1.25, color: '#06060b', roughness: 0.8, metalness: 0.1, radius: 8 });
    orbit(s, { fit: 2.18, elevation: 40, azimuth: 0.3, turn: 0.06, lift: 0.02 });

    const river = s.world.particles({
        count: s.count(90000, 24000), shape: 'braid', size: [RING, 0.46, 0.042], radius: [0.0035, 0.034], drag: 4.5, hold: 24,
        spin: 0.2, swirl: { strength: 0.8, scale: 0.7, drift: 0.2 }, pointer: { push: 26, reach: 0.8 }, sound: 1,
    });
    const grains = drawParticles(THREE, river, new THREE.OctahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ roughness: 0.38, metalness: 0.4 }), {
        colors: ['#2c1c9c', '#e23a86', '#ffc468'], by: 'around', stretch: 0.9, longest: 4, glow: 0.7,
        form: { ring: RING, light: [-0.5, 0.75, 0.4], depth: 0.88 },
    });
    s.scene.add(grains.mesh);

    // A small bright core inside the ring, which also lights the strands' inner faces.
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.07, 3), glow('#ff8a2e', 3));
    const lamp = new THREE.PointLight('#ff8a40', 4, 0, 2);
    s.scene.add(core, lamp);

    s.effects.bloom = { strength: 0.7, threshold: 0.95 };
    s.effects.dof = { focus: 6, range: 0.6, blur: 14 };
    s.effects.grade = { contrast: 1.1, saturation: 1.08, vignette: 0.42 };
    s.onFrame(({ sound }) => {
        const beat = sound.beat * sound.presence;
        core.scale.setScalar(1 + beat * 0.8);
        lamp.intensity = 4 + beat * 18;
        if (s.effects.dof !== null) s.effects.dof.focus = s.camera.position.length();
    });
    s.onSync(() => { grains.sync(); });
});
