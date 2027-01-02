/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A pour of glossy capsules that collide, pile, and give way to the pointer, in a bright studio. Blood solves the
 * contacts; three.js lights and shadows them.
 * @module
 */

import * as THREE from 'three';
import { drawBodies } from './parts/adapter.ts';
import { orbit } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { metal, plastic } from './parts/materials.ts';
import { ground, studio } from './parts/stage.ts';

const RADIUS = 3;

export default scene3d((s) => {
    studio(s, { top: '#e9e4dc', bottom: '#cdc4b8', key: '#fff2e2', keyFrom: [3, 8, 5], rim: '#cfe0ff', environment: 0.75, keyIntensity: 2.1, shadowArea: 4 });
    ground(s, { color: '#cfc6b9', roughness: 0.8, radius: 30 });
    orbit(s, { target: [0, 0.35, 0], fit: 3.2, elevation: 32, turn: 0.07, lift: 0.04, parallax: 0 });

    const candy = s.world.bodies({
        count: s.count(1300, 550), kind: 'capsule', radius: [0.085, 0.115], long: 0.85, pen: RADIUS, drop: 5,
        bounce: 0.18, friction: 0.55, pointer: { push: 30, reach: 0.75 }, substeps: 3,
    });
    const capsules = drawBodies(THREE, candy, new THREE.CapsuleGeometry(1, 1.7, 5, 14), plastic('#ffffff', 0.24), [
        '#e4572e', '#f3a712', '#f7ede2', '#2a9d8f', '#264653', '#f28ea0',
    ]);
    s.scene.add(capsules.mesh);

    // The rim of the tray.
    const rim = new THREE.Mesh(new THREE.TorusGeometry(RADIUS + 0.06, 0.06, 20, 160), metal('#d8b98a', 0.2));
    rim.rotation.x = Math.PI / 2;
    rim.position.y = 0.06;
    rim.castShadow = true;
    rim.receiveShadow = true;
    s.scene.add(rim);

    s.effects.ao = { radius: 0.25, strength: 1.2 };
    s.effects.dof = { focus: 7, range: 1.6, blur: 8 };
    s.effects.toneMapping = 'neutral';
    s.effects.grade = { contrast: 1.04, vignette: 0.22 };
    let next = 16;
    let seed = s.seed;
    s.onFrame(({ time, sound }) => {
        // Pours again now and then, and on a heavy beat once the pile has settled.
        if (time > next || (time > next - 8 && sound.beat * sound.presence > 0.9 && sound.bass > 0.7)) {
            next = time + 16;
            seed += 1;
            candy.drop(seed);
        }
        if (s.effects.dof !== null) s.effects.dof.focus = s.camera.position.length();
    });
    s.onSync(() => { capsules.sync(); });
});
