/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a person can do with a scene: hotspots with labels that stay on their points, a row of swatches that switches
 * a configuration, and hover and press on objects.
 *
 * The labels and swatches are HTML over the canvas, so their text is sharp and a screen reader reaches them. On a
 * phone: a hotspot costs a projection a frame; hover and press cast one ray a frame against the objects named.
 * @module
 */

import * as THREE from 'three';
import type { Stage3D } from './core.ts';

const STYLE = `
.spot { position: fixed; left: 0; top: 0; width: 26px; height: 26px; margin: -13px 0 0 -13px; padding: 0; border-radius: 50%;
    border: 1px solid rgba(255,255,255,.85); background: rgba(20,20,26,.35); cursor: pointer; touch-action: manipulation;
    -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px); transition: opacity .25s; box-shadow: 0 1px 8px rgba(0,0,0,.25); }
.spot::after { content: ""; position: absolute; inset: 8px; border-radius: 50%; background: #fff; }
.spot.away { opacity: 0; pointer-events: none; }
.note { position: fixed; z-index: 2; left: 0; top: 0; max-width: 220px; margin: 0; padding: 10px 14px; border-radius: 12px; pointer-events: none;
    background: rgba(16,16,20,.78); color: #f4f4f6; font: 400 13px/1.4 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); transition: opacity .25s; }
.note b { display: block; font-weight: 600; }
.note.away { opacity: 0; }
.picks { position: fixed; left: 50%; transform: translateX(-50%); bottom: calc(76px + env(safe-area-inset-bottom, 0px));
    display: flex; flex-direction: column; align-items: center; gap: 10px; white-space: nowrap;
    font: 500 13px/1 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; letter-spacing: .02em; }
.picks div { display: flex; gap: 12px; }
.picks button { width: 34px; height: 34px; border-radius: 50%; border: 2px solid rgba(255,255,255,.9); padding: 0;
    box-shadow: 0 2px 10px rgba(0,0,0,.25); }
.picks button[aria-pressed="true"] { outline: 2px solid currentColor; outline-offset: 3px; }
@media (max-height: 500px) {
    .picks { left: auto; right: 14px; transform: none; bottom: auto; top: 50%; margin-top: -90px; }
    .picks div { flex-direction: column; }
    .picks button { width: 30px; height: 30px; }
}
`;

let styled = false;

function style(): void {
    if (styled) return;
    styled = true;
    const sheet = document.createElement('style');
    sheet.textContent = STYLE;
    document.head.append(sheet);
}

/** A point of interest on a model. */
export interface Spot {
    /** In the space of `on`. */
    at: [number, number, number];
    /** The surface's direction there, which hides the spot when it faces away. */
    facing: [number, number, number];
    title: string;
    text: string;
}

/** Puts a button on each point of `on`; pressing it shows the point's note. */
export function hotspots(s: Stage3D, on: THREE.Object3D, spots: Spot[]): void {
    style();
    let open = -1;
    const made = spots.map((spot, i) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'spot';
        button.setAttribute('aria-label', spot.title);
        const note = document.createElement('p');
        note.className = 'note away';
        const title = document.createElement('b');
        title.textContent = spot.title;
        note.append(title, spot.text);
        button.addEventListener('click', () => { open = open === i ? -1 : i; });
        document.body.append(button, note);
        return { spot, button, note };
    });
    const at = new THREE.Vector3();
    const facing = new THREE.Vector3();
    const view = new THREE.Vector3();
    s.onSync(() => {
        s.camera.updateMatrixWorld();
        const box = s.canvas.getBoundingClientRect();
        made.forEach(({ spot, button, note }, i) => {
            at.set(...spot.at).applyMatrix4(on.matrixWorld);
            facing.set(...spot.facing).transformDirection(on.matrixWorld);
            const seen = facing.dot(view.copy(s.camera.position).sub(at).normalize()) > 0.15;
            at.project(s.camera);
            const x = box.left + (at.x * 0.5 + 0.5) * box.width;
            const y = box.top + (0.5 - at.y * 0.5) * box.height;
            button.style.transform = `translate(${x}px, ${y}px)`;
            button.classList.toggle('away', !seen);
            note.classList.toggle('away', !seen || open !== i);
            const left = x + 20 + note.offsetWidth > box.right ? x - 20 - note.offsetWidth : x + 20;
            note.style.transform = `translate(${Math.max(8, left)}px, ${y - 18}px)`;
        });
    });
}

/** A choice a swatch makes. */
export interface Swatch {
    name: string;
    color: string;
}

/**
 * A row of swatches; `pick` runs for the first at once and for each pressed. `ink` is the color of the name, chosen
 * against the backdrop.
 */
export function swatches(list: Swatch[], pick: (index: number) => void): { ink: (color: string) => void } {
    style();
    const picks = document.createElement('div');
    picks.className = 'picks';
    const name = document.createElement('span');
    const row = document.createElement('div');
    row.setAttribute('role', 'group');
    const choose = (index: number): void => {
        buttons.forEach((button, i) => { button.setAttribute('aria-pressed', String(i === index)); });
        name.textContent = list[index]?.name ?? '';
        pick(index);
    };
    const buttons = list.map((swatch, i) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.style.background = swatch.color;
        button.setAttribute('aria-label', swatch.name);
        button.addEventListener('click', () => { choose(i); });
        row.append(button);
        return button;
    });
    picks.append(name, row);
    document.body.append(picks);
    choose(0);
    return { ink: (color) => { picks.style.color = color; } };
}

/** Calls `over` when the pointer's ray enters or leaves one of the objects, and `press` when one is tapped. */
export function touchable(
    s: Stage3D, objects: THREE.Object3D[], on: { over?: (object: THREE.Object3D | null) => void; press?: (object: THREE.Object3D) => void },
): void {
    const raycaster = new THREE.Raycaster();
    let under: THREE.Object3D | null = null;
    let pressed: THREE.Object3D | null = null;
    let moved = 0;
    s.onFrame(({ pointer }) => {
        raycaster.ray.copy(pointer.ray);
        const found = pointer.over ? raycaster.intersectObjects(objects, true)[0]?.object ?? null : null;
        if (found !== under) {
            under = found;
            s.canvas.style.cursor = found === null ? '' : 'pointer';
            on.over?.(found);
        }
        moved += Math.abs(pointer.dragX) + Math.abs(pointer.dragY);
        if (pointer.down) {
            pressed ??= moved < 8 ? under : null;
        } else {
            if (pressed !== null && moved < 8) on.press?.(pressed);
            pressed = null;
            moved = 0;
        }
    });
}
