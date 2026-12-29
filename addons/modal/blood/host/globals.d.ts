/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the host's modules declare beyond the DOM's types: WebKit's audio session, and the hook a check drives the
 * page through.
 */
interface Navigator {
    audioSession?: { type: string };
}

interface MoodyHook {
    /** The first frame has been drawn. */
    ready: boolean;
    readonly tier: number;
    readonly scale: number;
    readonly fps: number;
    problems: string[];
    /** The graphics card's name as the browser gives it. */
    gpu: string;
    /** Freezes the clock and draws `seconds` more, a frame every `stride` seconds. */
    step(seconds: number, stride?: number): void;
    /** Fixes the tier, and the render scale where given; measurement stops. */
    setTier(tier: number, scale?: number): void;
    /** Gives the scene a signal instead of the player's: samples at 48 kHz, or a named one. */
    setSound(sound: ArrayLike<number> | 'beat' | 'quiet' | 'sweep' | null): void;
    /** Lets the clock run again after `step`. */
    run(): void;
    /** Frames drawn since the page opened. */
    readonly frames: number;
}

interface Window {
    /** Set by a check before the page's script: the clock waits to be stepped. */
    __moodyFreeze?: boolean;
    __moody?: MoodyHook;
}
