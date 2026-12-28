/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A product showcase: a speaker turned from profiles, in four colorways, with hotspots, a light ring the sound
 * drives, and a contact shadow. Drag turns it.
 * @module
 */

import * as THREE from 'three';
import { orbit } from './parts/camera.ts';
import { scene3d } from './parts/core.ts';
import { hotspots, swatches, touchable } from './parts/interact.ts';
import { fabric, glow, metal, patch } from './parts/materials.ts';
import { contactShadow, studio } from './parts/stage.ts';

/** Shell, sheen, metal, light, backdrop, and ink of each colorway. */
const WAYS = [
    { name: 'Sand', shell: '#b7a58a', sheen: '#fff0d8', metal: '#d9d2c5', light: '#ffb35c', back: '#c9c3ba', ink: '#2a2620' },
    { name: 'Graphite', shell: '#2b2e33', sheen: '#8d97a8', metal: '#8f949c', light: '#7ab8ff', back: '#4a4e57', ink: '#f0f0f2' },
    { name: 'Coral', shell: '#c4553f', sheen: '#ffc2a8', metal: '#e6c3a8', light: '#ffd0a0', back: '#d8b4a4', ink: '#3a1a12' },
    { name: 'Deep sea', shell: '#1f5a63', sheen: '#9fe4e0', metal: '#b9c9c6', light: '#6dffe0', back: '#2e5f68', ink: '#e8f6f4' },
];

/** A surface of revolution from `[radius, height]` pairs. */
function turned(profile: [number, number][], material: THREE.Material): THREE.Mesh {
    const mesh = new THREE.Mesh(new THREE.LatheGeometry(profile.map(([x, y]) => new THREE.Vector2(x, y)), 128), material);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
}

/** A quarter circle of a profile, from angle `from` to `to`, around `[cx, cy]`. */
function arc(cx: number, cy: number, r: number, from: number, to: number): [number, number][] {
    return Array.from({ length: 13 }, (_, i) => {
        const a = from + (to - from) * i / 12;
        return [cx + Math.cos(a) * r, cy + Math.sin(a) * r];
    });
}

export default scene3d((s) => {
    const background = new THREE.Color();
    s.scene.background = background;
    const lights = studio(s, { backdrop: false, rim: '#ffe9d6', key: '#fff3e4', keyFrom: [6, 5, 1], environment: 0.62, keyIntensity: 2.6, shadowArea: 2 });
    lights.rim.intensity = 0.5;
    orbit(s, { target: [0, -0.16, 0], fit: 1.34, elevation: 21, azimuth: 0.55, turn: 0.1, zoom: true, lift: 0.04 });

    const shell = fabric('#888888');
    shell.side = THREE.FrontSide;
    // A knit: rows of loops, offset on every other row, darkening between them.
    patch(s, shell, {
        head: 'varying vec3 vKnit;', vertex: 'vKnit = transformed;',
        color: `{ vec2 k = vec2(atan(vKnit.z, vKnit.x) * 46.0, vKnit.y * 62.0);
k.x += 0.5 * mod(floor(k.y), 2.0);
vec2 c = fract(k) - 0.5;
float loop = 1.0 - smoothstep(0.2, 0.52, length(c * vec2(1.0, 0.8)));
float fade = clamp(1.0 - fwidth(k.x) * 1.4, 0.0, 1.0);
diffuseColor.rgb *= mix(1.0, 0.68 + 0.5 * loop, fade); }`,
    });
    const alloy = metal('#d9d2c5', 0.42);
    const rubber = new THREE.MeshStandardMaterial({ color: '#17181b', roughness: 0.75 });
    const light = glow('#ffb35c', 3);

    const speaker = new THREE.Group();
    const top = Math.PI / 2;
    const body = turned([[0.001, -0.62], ...arc(0.52, -0.5, 0.12, -top, 0), ...arc(0.52, 0.42, 0.12, 0, top), [0.001, 0.54]], shell);
    const foot = turned([[0.001, -0.68], [0.5, -0.68], [0.545, -0.65], [0.55, -0.6], [0.001, -0.6]], rubber);
    const plate = turned([[0.001, 0.52], [0.48, 0.52], [0.49, 0.54], [0.475, 0.565], [0.44, 0.575], [0.001, 0.575]], alloy);
    const dial = turned([[0.001, 0.575], [0.2, 0.575], [0.195, 0.652], [0.17, 0.665], [0.001, 0.665]], alloy);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.265, 0.011, 16, 128), light);
    ring.rotation.x = top;
    ring.position.y = 0.578;
    speaker.add(body, foot, plate, dial, ring);
    // The dial's knurl and the grooves around the plate.
    const tooth = new THREE.InstancedMesh(new THREE.BoxGeometry(0.009, 0.066, 0.012), alloy, 72);
    const place = new THREE.Object3D();
    for (let i = 0; i < 72; i += 1) {
        const a = i / 72 * Math.PI * 2;
        place.position.set(Math.cos(a) * 0.2, 0.613, Math.sin(a) * 0.2);
        place.rotation.y = -a;
        place.updateMatrix();
        tooth.setMatrixAt(i, place.matrix);
    }
    speaker.add(tooth);
    for (const radius of [0.34, 0.37, 0.4, 0.43]) {
        const groove = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.0025, 8, 128), alloy);
        groove.rotation.x = top;
        groove.position.y = 0.576;
        speaker.add(groove);
    }
    // A leather pull on one side.
    const strap = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.016, 10, 48, Math.PI), new THREE.MeshStandardMaterial({ color: '#6b4a32', roughness: 0.6 }));
    strap.position.set(-0.45, 0.2, 0.45);
    strap.rotation.set(0, Math.PI / 4, top, 'YXZ');
    // Drawn wide and thin, as a band of leather.
    strap.scale.z = 4.5;
    strap.castShadow = true;
    speaker.add(strap);
    s.scene.add(speaker);
    contactShadow(s, speaker, { y: -0.682, size: 3, height: 1, opacity: 0.8, blur: 3 });

    hotspots(s, speaker, [
        { at: [0, -0.1, 0.645], facing: [0, 0, 1], title: 'Knit shell', text: 'One piece of acoustic yarn, open to sound all the way round.' },
        { at: [-0.02, 0.6, 0.4], facing: [0, 1, 0.2], title: 'Machined dial', text: 'Turn for volume, press to pause.' },
        { at: [0.54, -0.64, 0], facing: [1, -0.1, 0], title: 'Soft foot', text: 'Damps the table so the bass stays in the air.' },
    ]);

    const want = { shell: new THREE.Color(), sheen: new THREE.Color(), metal: new THREE.Color(), light: new THREE.Color(), back: new THREE.Color() };
    let first = true;
    let way = 0;
    const bar = swatches(WAYS.map((w) => ({ name: w.name, color: w.shell })), (index) => {
        const w = WAYS[index];
        if (w === undefined) return;
        way = index;
        want.shell.set(w.shell);
        want.sheen.set(w.sheen);
        want.metal.set(w.metal);
        want.light.set(w.light);
        want.back.set(w.back);
        if (first) {
            shell.color.copy(want.shell);
            shell.sheenColor.copy(want.sheen);
            alloy.color.copy(want.metal);
            light.emissive.copy(want.light);
            background.copy(want.back);
            first = false;
        }
    });
    let shown = -1;
    let nod = 0;
    touchable(s, [dial, tooth], { press: () => { nod = 1; } });

    s.effects.toneMapping = 'neutral';
    s.effects.bloom = { strength: 0.35, threshold: 2.2 };
    s.effects.ao = { radius: 0.12, strength: 1.1 };
    s.effects.grade = { contrast: 1.03, vignette: 0.34 };
    s.onFrame(({ time, dt, sound }) => {
        if (way !== shown) {
            shown = way;
            bar.ink(WAYS[way]?.ink ?? '#111111');
        }
        const k = 1 - Math.exp(-8 * dt);
        shell.color.lerp(want.shell, k);
        shell.sheenColor.lerp(want.sheen, k);
        alloy.color.lerp(want.metal, k);
        light.emissive.lerp(want.light, k);
        background.lerp(want.back, k);
        const beat = sound.beat * sound.presence;
        light.emissiveIntensity = 1.6 + Math.sin(time * 1.4) * 0.25 + beat * 4 + sound.level * sound.presence * 2;
        nod *= Math.exp(-6 * dt);
        dial.position.y = tooth.position.y = -nod * 0.025;
        const pump = 1 + sound.bass * sound.presence * 0.012;
        body.scale.set(pump, 1, pump);
    });
});
