/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The walkable side of the parts, to be looked at: a sky, a terrain, scattered stones, walking, a flag, and the
 * material presets standing in a row.
 * @module
 */

import * as THREE from 'three';
import { drawCloth } from './parts/adapter.ts';
import { walk } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { carPaint, clay, fabric, glass, metal, skin } from './parts/materials.ts';
import { sky } from './parts/stage.ts';

declare global {
    interface Window {
        __walk?: { x: number; z: number };
    }
}

export default scene3d((s) => {
    sky(s, { elevation: 14, azimuth: 50 });
    const land = { size: 60, height: 5, scale: 0.07, flat: 9, seed: 3 };
    const side = 160;
    const points = s.world.terrain(land, side);
    const buffer = new THREE.InterleavedBuffer(points, 6);
    const ground = new THREE.BufferGeometry();
    ground.setAttribute('position', new THREE.InterleavedBufferAttribute(buffer, 3, 0));
    ground.setAttribute('normal', new THREE.InterleavedBufferAttribute(buffer, 3, 3));
    const index: number[] = [];
    for (let z = 0; z < side - 1; z += 1) {
        for (let x = 0; x < side - 1; x += 1) {
            const a = z * side + x;
            index.push(a, a + side, a + 1, a + 1, a + side, a + side + 1);
        }
    }
    ground.setIndex(index);
    const earth = new THREE.Mesh(ground, clay('#7d8a55'));
    earth.receiveShadow = true;
    s.scene.add(earth);

    const stones = s.world.scatter(40, 40, 3.2, 120, 5);
    const rock = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(0.4, 0), clay('#8c8378'), stones.length / 4);
    const place = new THREE.Object3D();
    for (let i = 0; i < stones.length / 4; i += 1) {
        const x = stones[i * 4] ?? 0;
        const z = stones[i * 4 + 1] ?? 0;
        place.position.set(x, s.world.height(land, x, z) + 0.1, z);
        place.rotation.y = stones[i * 4 + 2] ?? 0;
        place.scale.setScalar(Math.hypot(x, z) < 7 ? 0 : 0.5 + (stones[i * 4 + 3] ?? 0));
        place.updateMatrix();
        rock.setMatrixAt(i, place.matrix);
    }
    rock.castShadow = true;
    s.scene.add(rock);

    [glass(s, '#bfe4ff'), metal('#d8a34a'), carPaint('#b3121c'), fabric('#2f5c9e'), skin()].forEach((material, i) => {
        const ball = new THREE.Mesh(new THREE.SphereGeometry(0.45, 48, 32), material);
        ball.position.set((i - 2) * 1.15, 0.45, -5);
        ball.castShadow = true;
        s.scene.add(ball);
    });
    s.world.colliders([{ sphere: [0, 0.45, -5], radius: 0.45 }]);
    const flag = s.world.cloth({ across: 36, down: 24, width: 2.4, height: 1.6, at: [2.6, 2.8, -6.5], pinned: 'left', wind: 6 });
    const cloth = drawCloth(THREE, flag, 36, 24, fabric('#e8e0d0'));
    s.scene.add(cloth.mesh);
    s.onSync(() => { cloth.sync(); });
    const walker = walk(s, { terrain: land, start: [0, 1] });
    s.onFrame(() => { window.__walk = { x: walker.position.x, z: walker.position.z }; });
});
