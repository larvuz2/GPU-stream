/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The cinematic side of the parts, to be looked at: night, fog, a camera path, shots, metaballs, a look of the
 * scene's own, and a wipe held part way.
 * @module
 */

import * as THREE from 'three';
import { path, shots } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { iridescent } from './parts/materials.ts';
import { fog, ground, night } from './parts/stage.ts';

declare global {
    interface Window {
        __route?: number;
    }
}

export default scene3d((s) => {
    night(s, { fog: 0 });
    fog(s, '#131d38', 0.03);
    ground(s, { color: '#1a1f2e', roughness: 0.5, radius: 14 });
    const block = s.world.block(60000 * 6);
    const goo = new THREE.BufferGeometry();
    const interleaved = new THREE.InterleavedBuffer(block.view, 6);
    goo.setAttribute('position', new THREE.InterleavedBufferAttribute(interleaved, 3, 0));
    goo.setAttribute('normal', new THREE.InterleavedBufferAttribute(interleaved, 3, 3));
    const blob = new THREE.Mesh(goo, iridescent('#c9c0ff', 0.1));
    blob.position.y = 1.2;
    blob.castShadow = true;
    blob.frustumCulled = false;
    s.scene.add(blob);
    s.onSync(({ time }) => {
        const balls: number[] = [];
        for (let i = 0; i < 6; i += 1) {
            const a = time * 0.6 + i * 1.05;
            balls.push(Math.sin(a * 1.3) * 0.7, Math.cos(a * 0.9) * 0.45, Math.sin(a * 0.7) * 0.5, 0.36);
        }
        const count = s.world.blobs(balls, 1.6, 40, block);
        interleaved.array = block.view;
        interleaved.needsUpdate = true;
        goo.setDrawRange(0, count);
    });
    const stops = [{ at: [0, 2, 6], look: [0, 1.1, 0] }, { at: [4, 1.5, 2], look: [0, 1.1, 0] }] as const;
    const route = path(s, stops.map((stop) => ({ at: [...stop.at], look: [...stop.look] })), { drift: 0.03 });
    shots(s, [{ from: { at: [-3, 1.6, 5], look: [0, 1, 0] }, to: { at: [3, 2.4, 5], look: [0, 1.2, 0] }, seconds: 12, fov: 38 }]);
    s.effects.bloom = { strength: 0.6 };
    s.effects.motionBlur = 0.5;
    s.effects.custom = { glsl: 'return mix(color, color * vec3(0.8, 0.95, 1.25), smoothstep(0.2, 0.8, uv.x)) + uTint * 0.0;', uniforms: { uTint: { value: new THREE.Color(1, 1, 1) } } };
    s.onFrame(({ time }) => {
        s.effects.wipe = true;
        s.effects.fade = time > 1 ? 0.25 : 0;
        window.__route = route.progress();
    });
});
