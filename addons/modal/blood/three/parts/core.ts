/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The core every scene starts from: the renderer and its color, the camera, the clock, size and quality, input,
 * sound, failure, and the Blood world. A scene is one call, `scene3d(setup)`, whose `setup` switches parts on:
 *
 *     export default scene3d((s) => {
 *         studio(s);
 *         orbit(s, { radius: 4 });
 *         s.effects.bloom = { strength: 0.6 };
 *         s.onFrame(({ time }) => { ... });
 *     });
 *
 * The page around it, its controls and its `window.__moody` hook are the host's (`host/shell.ts`), as for every kind
 * of scene. A frame runs `onFrame`, then steps the world, then `onSync` (the uploads), then draws.
 *
 * On a phone the core costs one pass of the scene into a floating-point target with 4 samples a pixel and one
 * full-screen pass; every effect and part says what it adds.
 * @module
 */

import * as THREE from 'three';
import { guess } from 'moody-host/quality.ts';
import { Refused, UNSUPPORTED } from 'moody-host/say.ts';
import type { Config, Driver, Frame } from 'moody-host/shell.ts';
import { instantiate } from 'moody-host/wasm.ts';
import { Assets } from './assets.ts';
import { type Heard, type Outside, type Wasm, World, loadBlood } from './bridge.ts';
import { type Effects, Post } from './post.ts';

/** True in a `--site` build; the bundler sets it. */
declare const __SITE__: boolean;
/** The module's file in a site build. */
declare const __WASM__: string;

/** The pointer: where it is, what it did since the last frame, and its ray into the scene. */
export interface Pointer {
    /** -1 to 1, y up. */
    x: number;
    y: number;
    down: boolean;
    /** It has been over the picture. */
    over: boolean;
    /** CSS pixels dragged this frame; a part that uses the drag sets these to 0. */
    dragX: number;
    dragY: number;
    /** Zoom asked for this frame: positive is closer. */
    wheel: number;
    ray: THREE.Ray;
}

/** One frame, as a part reads it. */
export interface Tick {
    time: number;
    dt: number;
    pointer: Pointer;
    sound: Heard;
    /** Sound is playing. */
    playing: boolean;
}

/** What `setup` is given. */
export interface Stage3D {
    renderer: THREE.WebGLRenderer;
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    canvas: HTMLCanvasElement;
    /** The Blood world: particles, bodies, cloth, colliders, terrain, walking. */
    world: World;
    assets: Assets;
    effects: Effects;
    /** A phone: a finger and a small screen. */
    phone: boolean;
    /** The person asked for reduced motion. */
    reduced: boolean;
    seed: number;
    /** The tier now, 0 to 3; it may drop while the scene runs. */
    tier: () => number;
    /** A count for this device, fixed for the page: `desktop` scaled down on a phone or a weak machine. */
    count: (desktop: number, phone?: number) => number;
    onFrame: (run: (tick: Tick) => void) => void;
    /** Runs after the world has stepped. */
    onSync: (run: (tick: Tick) => void) => void;
    onResize: (run: (width: number, height: number) => void) => void;
    onTier: (run: (tier: number) => void) => void;
    /** Runs when a lost context is restored: make render targets again. */
    onRestore: (run: () => void) => void;
}

/** The module: from the page itself, or from the site's file. */
function module(config: Config): Promise<Wasm> {
    return __SITE__ ? loadBlood(__WASM__) : instantiate(config.size);
}

/** Makes the driver of a three scene. */
export function scene3d(setup: (stage: Stage3D) => void | Promise<void>): Driver {
    return async (canvas, config) => {
        let renderer: THREE.WebGLRenderer;
        try {
            renderer = new THREE.WebGLRenderer({
                canvas, antialias: false, alpha: false, stencil: false, powerPreference: 'high-performance',
            });
        } catch (error) {
            throw new Refused(UNSUPPORTED, `WebGL2 is not available: ${String(error)}`);
        }
        renderer.setPixelRatio(1);
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        const gl = renderer.getContext();
        if (!(gl instanceof WebGL2RenderingContext)) throw new Refused(UNSUPPORTED, 'WebGL2 is not available');

        const coarse = window.matchMedia('(pointer: coarse)').matches;
        const side = Math.min(screen.width, screen.height);
        const first = guess({ coarse, side, cores: navigator.hardwareConcurrency || 0, renderer: '' }).tier;
        const phone = coarse && side < 600;
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const world = new World(await module(config), config.seed);
        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 200);
        camera.position.set(0, 1.5, 6);
        const post = new Post(renderer, scene, camera);
        const pointer: Pointer = { x: 0, y: 0, down: false, over: false, dragX: 0, dragY: 0, wheel: 0, ray: new THREE.Ray() };
        const raycaster = new THREE.Raycaster();
        const hover = new THREE.Vector2();
        const frames: ((tick: Tick) => void)[] = [];
        const syncs: ((tick: Tick) => void)[] = [];
        const resizes: ((width: number, height: number) => void)[] = [];
        const tiers: ((tier: number) => void)[] = [];
        const restores: (() => void)[] = [];
        let tier = first;
        let width = 0;
        let height = 0;

        await setup({
            renderer, scene, camera, canvas, world, assets: new Assets(), effects: post.effects, phone, reduced,
            seed: config.seed,
            tier: () => tier,
            count: (desktop, small) => {
                if (phone) return Math.round(small ?? desktop * 0.3);
                return first >= 2 ? desktop : Math.round(desktop * 0.6);
            },
            onFrame: (run) => { frames.push(run); },
            onSync: (run) => { syncs.push(run); },
            onResize: (run) => { resizes.push(run); if (width > 0) run(width, height); },
            onTier: (run) => { tiers.push(run); run(tier); },
            onRestore: (run) => { restores.push(run); },
        });
        canvas.addEventListener('pointerdown', () => { pointer.over = true; });
        canvas.addEventListener('pointermove', () => { pointer.over = true; });
        canvas.addEventListener('pointerleave', () => { pointer.over = false; });
        canvas.addEventListener('pointerup', (event) => { if (event.pointerType === 'touch') pointer.over = false; });

        const outside: Outside = {};
        const draw = ({ input, sound, samples, seen }: Frame): void => {
            const [time = 0, dt = 0, w = 1, h = 1, , now = 1] = input;
            if (now !== tier) {
                tier = now;
                for (const run of tiers) run(tier);
            }
            if (w !== width || h !== height) {
                width = w;
                height = h;
                renderer.setSize(w, h, false);
                camera.aspect = w / h;
                camera.updateProjectionMatrix();
                for (const run of resizes) run(w, h);
            }
            pointer.x = input[7] ?? 0;
            pointer.y = input[8] ?? 0;
            pointer.down = input[9] === 1;
            pointer.dragX = input[10] ?? 0;
            pointer.dragY = input[11] ?? 0;
            pointer.wheel = input[12] ?? 0;
            camera.updateMatrixWorld();
            raycaster.setFromCamera(hover.set(pointer.x, pointer.y), camera);
            pointer.ray.copy(raycaster.ray);
            const heard = world.hear(sound.subarray(0, samples), input[16] || 44100, dt, time);
            const tick: Tick = { time, dt, pointer, sound: heard, playing: input[15] === 1 };
            for (const run of frames) run(tick);
            if (world.systems.length > 0) {
                const { origin, direction } = pointer.ray;
                outside.ray = pointer.over
                    ? { origin: [origin.x, origin.y, origin.z], direction: [direction.x, direction.y, direction.z] } : null;
                outside.down = pointer.down;
                const loud = heard.presence;
                outside.bass = heard.bass * loud;
                outside.mid = heard.mid * loud;
                outside.treble = heard.treble * loud;
                outside.level = heard.level * loud;
                outside.beat = heard.beat * loud;
                world.step(dt, outside);
            }
            for (const run of syncs) run(tick);
            if (seen) post.render(tier, time, width, height);
        };
        return {
            gl,
            draw,
            restore: () => {
                post.restore();
                for (const run of restores) run();
            },
        };
    };
}
