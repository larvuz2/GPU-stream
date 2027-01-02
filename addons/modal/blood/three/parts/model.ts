/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A model made elsewhere: a binary glTF (`.glb`) from `assets/`, with its animation clips and crossfades between
 * them. One file holds it, textures included. Meshopt compression is decoded; Draco and KTX2 need decoders that
 * fetch and start workers, and are not wired.
 *
 * In the one page a model is base64 inside it, so only a small one fits (some 500 KB of file beside a plain scene);
 * a `--site` build fetches it and has no limit. On a phone a model costs what its triangles, materials, and bones
 * cost, plus its shadow.
 * @module
 */

import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Stage3D } from './core.ts';

/** A loaded model. */
export interface Model {
    object: THREE.Group;
    /** The names of its clips. */
    clips: string[];
    /** Crossfades to a clip, by name or number, over `fade` seconds. */
    play: (clip: string | number, fade?: number) => void;
}

/**
 * Loads `assets/<name>`.
 * @param height Scales it to this height and stands it on y = 0, centered.
 * @throws {Error} When there is no such asset or it is not a self-contained glTF.
 */
export async function model(s: Stage3D, name: string, height?: number): Promise<Model> {
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    loader.register((parser) => {
        // The default reads each texture with `fetch`, which the page's policy refuses; an image element is allowed.
        parser.textureLoader = new THREE.TextureLoader(parser.options.manager);
        return { name: 'moody-textures' };
    });
    const found = await loader.parseAsync(await s.assets.bytes(name), '');
    const object = found.scene;
    object.traverse((child) => {
        if (child instanceof THREE.Mesh) {
            child.castShadow = true;
            child.receiveShadow = true;
        }
    });
    if (height !== undefined) {
        const box = new THREE.Box3().setFromObject(object);
        const size = box.getSize(new THREE.Vector3());
        const scale = height / Math.max(size.y, 1e-6);
        const center = box.getCenter(new THREE.Vector3());
        object.scale.multiplyScalar(scale);
        object.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
    }
    const mixer = new THREE.AnimationMixer(object);
    let current: THREE.AnimationAction | null = null;
    s.onFrame(({ dt }) => { mixer.update(dt); });
    const play = (clip: string | number, fade = 0.3): void => {
        const wanted = typeof clip === 'number' ? found.animations[clip] : THREE.AnimationClip.findByName(found.animations, clip);
        if (wanted === undefined || wanted === null) return;
        const next = mixer.clipAction(wanted);
        if (next === current) return;
        next.reset().play();
        if (current !== null) next.crossFadeFrom(current, fade, false);
        current = next;
    };
    play(0, 0);
    return { object, clips: found.animations.map((clip) => clip.name), play };
}
