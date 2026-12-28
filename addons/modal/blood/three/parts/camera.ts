/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Cameras: an orbit that frames its subject on any screen, a path driven by scroll or progress, a first-person walk,
 * and cut-and-ease shots. A scene picks one. None costs anything to speak of on a phone.
 *
 * The page never scrolls (it may sit in a frame), so "scroll" is the wheel, a swipe, or the arrow keys, which the
 * path turns into its progress.
 * @module
 */

import * as THREE from 'three';
import type { TerrainOptions } from './bridge.ts';
import type { Stage3D } from './core.ts';

type Point = [number, number, number];

/** A turntable the pointer drags. */
export interface OrbitOptions {
    target?: Point;
    /** The radius of what must stay in view: the camera stands back as far as a narrow screen needs. */
    fit?: number;
    /** Or a fixed distance. */
    distance?: number;
    azimuth?: number;
    /** Degrees above the horizon. */
    elevation?: number;
    /** Radians a second it turns by itself. */
    turn?: number;
    zoom?: boolean;
    /** How far the view leans after a hovering pointer. */
    parallax?: number;
    /** Where the subject stands on a portrait screen: above 0 raises it, leaving room for text below. */
    lift?: number;
}

/** An orbit. Its `target` may be moved. */
export function orbit(s: Stage3D, o: OrbitOptions = {}): { target: THREE.Vector3 } {
    const target = new THREE.Vector3(...(o.target ?? [0, 0, 0]));
    let azimuth = o.azimuth ?? 0.5;
    let elevation = THREE.MathUtils.degToRad(o.elevation ?? 12);
    let zoom = 1;
    let spin = 0;
    const lean = new THREE.Vector2();
    const turn = s.reduced ? 0 : o.turn ?? 0.08;
    s.onResize((w, h) => {
        if (h > w && o.lift !== undefined) s.camera.setViewOffset(w, h, 0, Math.round(h * o.lift), w, h);
        else s.camera.clearViewOffset();
    });
    s.onFrame(({ dt, pointer }) => {
        const dragging = pointer.down && (pointer.dragX !== 0 || pointer.dragY !== 0);
        if (pointer.down) spin = dragging && dt > 0 ? -pointer.dragX * 0.006 / dt : 0;
        else spin *= Math.exp(-3 * dt);
        azimuth += pointer.down ? -pointer.dragX * 0.006 : (spin + turn) * dt;
        elevation = THREE.MathUtils.clamp(elevation + pointer.dragY * 0.005, -0.15, 1.3);
        if (o.zoom !== false) zoom = THREE.MathUtils.clamp(zoom * Math.exp(-pointer.wheel), 0.5, 1.8);
        const half = THREE.MathUtils.degToRad(s.camera.fov) / 2;
        const narrow = Math.min(half, Math.atan(Math.tan(half) * s.camera.aspect));
        const distance = (o.distance ?? (o.fit ?? 2) / Math.sin(narrow)) * zoom;
        const lean_ = pointer.over && !pointer.down && !s.reduced ? o.parallax ?? 0.04 : 0;
        lean.lerp(new THREE.Vector2(pointer.x * lean_, pointer.y * lean_), 1 - Math.exp(-4 * dt));
        const a = azimuth + lean.x * 2;
        const e = elevation - lean.y;
        s.camera.position.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)).multiplyScalar(distance).add(target);
        s.camera.lookAt(target);
    });
    return { target };
}

/** One stop of a path: where the camera is and what it looks at. */
export interface Stop {
    at: Point;
    look: Point;
}

/**
 * A camera that moves along stops as the reader scrolls, swipes, or presses the arrows. `progress` (0 to 1, eased)
 * is what the rest of a scroll story reads.
 */
export function path(s: Stage3D, stops: Stop[], o: { drift?: number } = {}): { progress: () => number; go: (to: number) => void } {
    const at = new THREE.CatmullRomCurve3(stops.map((stop) => new THREE.Vector3(...stop.at)), false, 'centripetal');
    const look = new THREE.CatmullRomCurve3(stops.map((stop) => new THREE.Vector3(...stop.look)), false, 'centripetal');
    let wanted = 0;
    let now = 0;
    const eye = new THREE.Vector3();
    const go = (to: number): void => { wanted = THREE.MathUtils.clamp(to, 0, 1); };
    window.addEventListener('keydown', (event) => {
        if (event.code === 'ArrowDown' || event.code === 'PageDown') go(wanted + 0.08);
        if (event.code === 'ArrowUp' || event.code === 'PageUp') go(wanted - 0.08);
    });
    s.onFrame(({ dt, pointer }) => {
        go(wanted - pointer.wheel * 0.25 - (pointer.down ? pointer.dragY + pointer.dragX * 0.3 : 0) * 0.0012 + (o.drift ?? 0) * dt);
        pointer.dragX = 0;
        pointer.dragY = 0;
        now += (wanted - now) * (1 - Math.exp(-(s.reduced ? 20 : 3.5) * dt));
        at.getPoint(now, s.camera.position);
        look.getPoint(now, eye);
        s.camera.position.x += pointer.x * 0.08;
        s.camera.position.y += pointer.y * 0.05;
        s.camera.lookAt(eye);
    });
    return { progress: () => now, go };
}

/** A shot: a move from one stop to another. */
export interface Shot {
    from: Stop;
    to: Stop;
    seconds: number;
    fov?: number;
}

/** Plays shots one after another, cutting through a short dip of the picture, and loops. */
export function shots(s: Stage3D, list: Shot[], o: { dip?: number } = {}): { index: () => number } {
    let index = 0;
    let t = 0;
    const eye = new THREE.Vector3();
    const look = new THREE.Vector3();
    const dip = o.dip ?? 0.25;
    s.onFrame(({ dt }) => {
        let shot = list[index];
        if (shot === undefined) return;
        t += dt;
        if (t >= shot.seconds) {
            t -= shot.seconds;
            index = (index + 1) % list.length;
            shot = list[index] ?? shot;
        }
        const k = THREE.MathUtils.smootherstep(t / shot.seconds, 0, 1) * 0.6 + t / shot.seconds * 0.4;
        s.camera.position.set(...shot.from.at).lerp(eye.set(...shot.to.at), k);
        s.camera.lookAt(look.set(...shot.from.look).lerp(eye.set(...shot.to.look), k));
        if (shot.fov !== undefined && s.camera.fov !== shot.fov) {
            s.camera.fov = shot.fov;
            s.camera.updateProjectionMatrix();
        }
        s.effects.fade = dip > 0 ? Math.max(0, 1 - Math.min(t, shot.seconds - t) / dip) : 0;
    });
    return { index: () => index };
}

/** A walk in first person. */
export interface WalkOptions {
    start?: [number, number];
    /** Degrees the walker faces at the start; 0 looks along -z. */
    facing?: number;
    speed?: number;
    terrain?: TerrainOptions;
    eye?: number;
}

/**
 * Walking: W A S D or arrows and Space with a mouse drag to look; on a touch screen the left third is a stick and the
 * rest looks. Blood keeps the walker out of the world's colliders and on the terrain.
 */
export function walk(s: Stage3D, o: WalkOptions = {}): { position: THREE.Vector3; heading: () => number } {
    const [sx, sz] = o.start ?? [0, 0];
    const state = s.world.walker(sx, o.terrain === undefined ? 0 : s.world.height(o.terrain, sx, sz), sz);
    const position = new THREE.Vector3(sx, 0, sz);
    const keys = new Set<string>();
    let yaw = THREE.MathUtils.degToRad(o.facing ?? 0);
    let pitch = 0;
    let jump = false;
    let finger: { id: number; x: number; y: number } | null = null;
    const stick = new THREE.Vector2();
    const ring = document.createElement('div');
    ring.style.cssText = 'position:fixed;width:96px;height:96px;margin:-48px 0 0 -48px;border-radius:50%;border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.07);pointer-events:none;display:none';
    const knob = document.createElement('div');
    knob.style.cssText = 'position:absolute;left:28px;top:28px;width:40px;height:40px;border-radius:50%;background:rgba(255,255,255,.4)';
    ring.append(knob);
    document.body.append(ring);
    s.canvas.addEventListener('pointerdown', (event) => {
        if (event.pointerType !== 'touch' || finger !== null || event.clientX > window.innerWidth * 0.4) return;
        finger = { id: event.pointerId, x: event.clientX, y: event.clientY };
        ring.style.display = 'block';
        ring.style.left = `${event.clientX}px`;
        ring.style.top = `${event.clientY}px`;
    });
    window.addEventListener('pointermove', (event) => {
        if (finger?.id !== event.pointerId) return;
        stick.set((event.clientX - finger.x) / 48, (event.clientY - finger.y) / 48).clampLength(0, 1);
        knob.style.transform = `translate(${stick.x * 28}px, ${stick.y * 28}px)`;
    });
    const lift = (event: PointerEvent): void => {
        if (finger?.id !== event.pointerId) return;
        finger = null;
        stick.set(0, 0);
        knob.style.transform = '';
        ring.style.display = 'none';
    };
    window.addEventListener('pointerup', lift);
    window.addEventListener('pointercancel', lift);
    window.addEventListener('keydown', (event) => {
        keys.add(event.code);
        if (event.code === 'Space') jump = true;
    });
    window.addEventListener('keyup', (event) => { keys.delete(event.code); });
    window.addEventListener('blur', () => { keys.clear(); });
    s.camera.fov = 65;
    s.camera.updateProjectionMatrix();
    s.onFrame(({ dt, pointer }) => {
        if (finger === null && pointer.down) {
            yaw += pointer.dragX * 0.004;
            pitch = THREE.MathUtils.clamp(pitch + pointer.dragY * 0.003, -1.2, 1.2);
        }
        pointer.dragX = 0;
        pointer.dragY = 0;
        const down = (...codes: string[]): number => (codes.some((c) => keys.has(c)) ? 1 : 0);
        const forward = down('KeyW', 'ArrowUp') - down('KeyS', 'ArrowDown') - stick.y;
        const right = down('KeyD', 'ArrowRight') - down('KeyA', 'ArrowLeft') + stick.x;
        const speed = (o.speed ?? 3.2) / Math.max(1, Math.hypot(forward, right));
        const vx = (Math.sin(yaw) * forward + Math.cos(yaw) * right) * speed;
        const vz = (-Math.cos(yaw) * forward + Math.sin(yaw) * right) * speed;
        s.world.walk(state, [vx, vz], jump, dt, o.terrain);
        jump = false;
        const [x = 0, y = 0, z = 0, , , walked = 0] = state.view;
        position.set(x, y, z);
        const bob = s.reduced ? 0 : Math.sin(walked * 4.2) * 0.025;
        s.camera.position.set(x, y + (o.eye ?? 1.6) + bob, z);
        s.camera.rotation.set(-pitch, -yaw, 0, 'YXZ');
    });
    return { position, heading: () => yaw };
}
