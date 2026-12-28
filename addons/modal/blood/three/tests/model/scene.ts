/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A scene that loads `assets/card.glb` (a textured, animated quad the test makes) and reports what it got.
 * @module
 */

import * as THREE from 'three';
import { scene3d } from './parts/core.ts';
import { model } from './parts/model.ts';
import { studio } from './parts/stage.ts';

declare global {
    interface Window {
        __model?: { clips: string[]; width: number; x: number };
    }
}

export default scene3d(async (s) => {
    studio(s);
    s.camera.position.set(0, 0.5, 3);
    const card = await model(s, 'card.glb', 1);
    s.scene.add(card.object);
    s.onSync(() => {
        let width = 0;
        let x = 0;
        card.object.traverse((child) => {
            if (child instanceof THREE.Mesh && child.material instanceof THREE.MeshStandardMaterial) {
                const image: unknown = child.material.map?.image;
                width = image instanceof HTMLImageElement ? image.naturalWidth : 0;
                x = child.position.x;
            }
        });
        window.__model = { clips: card.clips, width, x };
    });
});
