/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A game as it might already stand: unbundled ES modules, its own three.js, its own renderer and loop. Blood joins it
 * with two imports and four lines. The test serves this file with its types stripped as `game.js`.
 * @module
 */

import * as THREE from 'three';
import { World, loadBlood } from './blood-sim.js';
import { drawBodies } from './blood-three.js';

declare global {
    interface Window {
        game?: { frames: number; count: number; moved: number; revision: string };
    }
}

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(640, 360);
renderer.shadowMap.enabled = true;
document.body.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#10131a');
const camera = new THREE.PerspectiveCamera(40, 640 / 360, 0.1, 100);
camera.position.set(0, 4.5, 8);
camera.lookAt(0, 0.6, 0);
const light = new THREE.DirectionalLight('#ffffff', 2.5);
light.position.set(3, 6, 2);
light.castShadow = true;
scene.add(light, new THREE.HemisphereLight('#bcd0ff', '#2a2018', 1));
const table = new THREE.Mesh(new THREE.BoxGeometry(6, 0.2, 6), new THREE.MeshStandardMaterial({ color: '#0f5a3c' }));
table.position.y = -0.1;
table.receiveShadow = true;
scene.add(table);

const world = new World(await loadBlood(new URL('./blood-sim.wasm', location.href).href), 7);
const balls = world.bodies({ count: 80, kind: 'ball', radius: 0.22, pen: 2.6, height: 3, bounce: 0.7 });
const drawn = drawBodies(THREE, balls, new THREE.SphereGeometry(1, 24, 16), new THREE.MeshStandardMaterial({ roughness: 0.25 }),
    ['#f5c518', '#1f5fd0', '#c8202c', '#f4f1ea', '#141414']);
scene.add(drawn.mesh);

const state = { frames: 0, count: 0, moved: 0, revision: THREE.REVISION };
window.game = state;
let first = 0;
function frame(): void {
    world.step(1 / 60);
    drawn.sync();
    renderer.render(scene, camera);
    const y = balls.data()[1] ?? 0;
    if (state.frames === 0) first = y;
    state.moved = Math.max(state.moved, Math.abs(y - first));
    state.count = balls.count;
    state.frames += 1;
    if (state.frames < 90) requestAnimationFrame(frame);
}
frame();
