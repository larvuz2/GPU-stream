/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pointer over the canvas: mouse, touch, and pen through pointer events, a pinch and the wheel as one zoom
 * amount, and no page scroll, zoom, selection, or context menu from anything done on it.
 * @module
 */

/** What the pointer did. `dragX`, `dragY`, and `wheel` add up until `spend` empties them, once a frame. */
export interface Pointer {
    /** -1 to 1 across the canvas. */
    x: number;
    /** -1 to 1 up the canvas. */
    y: number;
    down: boolean;
    /** CSS pixels dragged with one pointer. */
    dragX: number;
    dragY: number;
    /** The natural logarithm of the zoom asked for: positive is closer. */
    wheel: number;
}

/**
 * Empties what a frame has read.
 * @param pointer The pointer.
 */
export function spend(pointer: Pointer): void {
    pointer.dragX = 0;
    pointer.dragY = 0;
    pointer.wheel = 0;
}

/**
 * Follows the pointer over a canvas.
 * @param canvas The canvas.
 * @param touched Called when a pointer goes down.
 * @returns The pointer, updated as events arrive.
 */
export function follow(canvas: HTMLCanvasElement, touched: () => void): Pointer {
    const pointer: Pointer = { x: 0, y: 0, down: false, dragX: 0, dragY: 0, wheel: 0 };
    const fingers = new Map<number, { x: number; y: number }>();
    let apart = 0;
    const place = (event: PointerEvent): void => {
        const box = canvas.getBoundingClientRect();
        pointer.x = ((event.clientX - box.left) / Math.max(1, box.width)) * 2 - 1;
        pointer.y = 1 - ((event.clientY - box.top) / Math.max(1, box.height)) * 2;
    };
    const span = (): number => {
        const [a, b] = fingers.values();
        return a === undefined || b === undefined ? 0 : Math.hypot(a.x - b.x, a.y - b.y);
    };
    canvas.addEventListener('pointerdown', (event) => {
        fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
        canvas.setPointerCapture(event.pointerId);
        pointer.down = true;
        apart = span();
        place(event);
        touched();
    });
    canvas.addEventListener('pointermove', (event) => {
        const finger = fingers.get(event.pointerId);
        if (finger === undefined) {
            if (fingers.size === 0) place(event);
        } else if (fingers.size === 1) {
            pointer.dragX += event.clientX - finger.x;
            pointer.dragY += event.clientY - finger.y;
            place(event);
        }
        if (finger !== undefined) {
            finger.x = event.clientX;
            finger.y = event.clientY;
        }
        if (fingers.size === 2) {
            const now = span();
            if (apart > 0 && now > 0) pointer.wheel += Math.log(now / apart);
            apart = now;
        }
    });
    const lift = (event: PointerEvent): void => {
        fingers.delete(event.pointerId);
        pointer.down = fingers.size > 0;
        apart = span();
    };
    canvas.addEventListener('pointerup', lift);
    canvas.addEventListener('pointercancel', lift);
    canvas.addEventListener('wheel', (event) => {
        event.preventDefault();
        pointer.wheel -= event.deltaY * (event.deltaMode === WheelEvent.DOM_DELTA_PIXEL ? 0.002 : 0.04);
    }, { passive: false });
    for (const name of ['contextmenu', 'gesturestart', 'gesturechange', 'selectstart', 'dblclick']) {
        canvas.addEventListener(name, (event) => { event.preventDefault(); });
    }
    return pointer;
}
