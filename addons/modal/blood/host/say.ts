/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The sentences a page shows in place of a scene it cannot draw. A visitor reads one calm sentence over the scene's
 * background color; what happened goes to the console and `window.__moody.problems`.
 * @module
 */

/** The browser lacks something every scene needs. */
export const UNSUPPORTED = 'This scene needs a newer browser to be shown.';
/** The device would not draw it. */
export const UNDRAWN = 'This scene could not be drawn on this device.';
/** Its program failed. */
export const STOPPED = 'The scene stopped. Reload the page to start it again.';

/** A failure that says which sentence the visitor reads. */
export class Refused extends Error {
    /** What the visitor reads. */
    readonly sentence: string;

    /**
     * @param sentence What the visitor reads.
     * @param detail What happened, for the problems.
     */
    constructor(sentence: string, detail: string) {
        super(detail);
        this.sentence = sentence;
    }
}

/**
 * Shows a sentence in place of the scene.
 * @param text The sentence, or empty to take it away.
 */
export function say(text: string): void {
    const box = document.getElementById('say');
    if (box === null) return;
    box.textContent = text;
    box.hidden = text === '';
}
