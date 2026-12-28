/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The page's controls: play and pause, the person's own file (picked or dropped), the microphone where the page may
 * ask for it, and full screen where the page stands on its own. They are small, hide after a few idle seconds once
 * sound has been started (or at once where the scene has none), and a scene with no sound has no sound controls.
 * @module
 */

import { Player } from './sound.ts';

/** The element of the page with this id. */
export function element<T extends Element>(id: string, kind: new () => T): T {
    const found = document.getElementById(id);
    if (!(found instanceof kind)) throw new Error(`the page has no #${id}`);
    return found;
}

/**
 * Builds the controls.
 * @param sound The scene's `sound`, or null where it has none.
 * @param problem Takes what went wrong.
 * @returns The player, or null for a silent scene, and `show`, which brings the controls back.
 */
export function controls(
    sound: { media: string | null } | null, problem: (text: string) => void,
): { player: Player | null; show: () => void } {
    const bar = element('bar', HTMLDivElement);
    const play = element('play', HTMLButtonElement);
    let idle = 0;
    let used = false;
    const show = (): void => {
        bar.classList.remove('gone');
        window.clearTimeout(idle);
        idle = window.setTimeout(() => { if (used || sound === null) bar.classList.add('gone'); }, 3500);
    };
    let player: Player | null = null;
    if (sound !== null) {
        const made = new Player(sound.media, () => {
            used ||= made.playing;
            play.classList.toggle('on', made.playing);
            play.setAttribute('aria-label', made.playing ? 'Pause sound' : 'Play sound');
            show();
        }, problem);
        player = made;
    }
    window.addEventListener('pointermove', show, { passive: true });
    window.addEventListener('keydown', show);
    bar.addEventListener('focusin', show);
    const press = (button: HTMLButtonElement, act: () => void): void => {
        button.addEventListener('click', (event) => {
            act();
            if (event.detail > 0) button.blur();
            show();
        });
    };
    const full = element('full', HTMLButtonElement);
    const top = window.top === window;
    if (top && document.fullscreenEnabled === true) {
        full.hidden = false;
        press(full, () => {
            if (document.fullscreenElement === null) void document.documentElement.requestFullscreen();
            else void document.exitFullscreen();
        });
    }
    if (player !== null) {
        const made = player;
        const pick = element('pick', HTMLInputElement);
        play.hidden = false;
        press(play, () => { made.press(); });
        const file = element('file', HTMLButtonElement);
        file.hidden = false;
        press(file, () => {
            made.unlock();
            pick.click();
        });
        pick.addEventListener('change', () => {
            const chosen = pick.files?.[0];
            if (chosen !== undefined) made.load(chosen);
            pick.value = '';
        });
        window.addEventListener('dragover', (event) => { event.preventDefault(); });
        window.addEventListener('drop', (event) => {
            event.preventDefault();
            const dropped = event.dataTransfer?.files[0];
            if (dropped !== undefined) made.load(dropped);
        });
        window.addEventListener('keydown', (event) => {
            if (event.code !== 'Space' || event.repeat || event.target instanceof HTMLButtonElement) return;
            event.preventDefault();
            made.press();
        });
        if (top && window.isSecureContext && navigator.mediaDevices !== undefined) {
            const mic = element('mic', HTMLButtonElement);
            mic.hidden = false;
            press(mic, () => { made.listen(); });
        }
    }
    bar.hidden = player === null && full.hidden;
    show();

    return { player, show };
}
