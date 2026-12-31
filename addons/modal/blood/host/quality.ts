/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Which quality tier and render scale a device draws at. A guess from what the device says about itself starts it,
 * and measured frame intervals move it along one ladder of (tier, scale) rungs: scale gives way before tier, a
 * rung that proved too slow is never tried again, and climbing waits for a long steady stretch, so the picture does
 * not pump. A display or a power saver that caps the frame rate is told apart from a slow device by whether
 * drawing less made frames any faster. Everything here is a function of its arguments, so the policy is tested on
 * simulated frame times.
 * @module
 */

/** What a device says about itself. */
export interface Device {
    /** The main pointer is a finger. */
    coarse: boolean;
    /** The screen's shorter side in CSS pixels. */
    side: number;
    /** Logical processors, 0 where the browser does not say. */
    cores: number;
    /** The graphics card's name, which Safari masks to `Apple GPU`. */
    renderer: string;
}

/** Where a device starts and how far it may go. */
export interface Guess {
    tier: number;
    /** The highest tier measurement may climb to. */
    most: number;
    /** The most device pixels per CSS pixel drawn. */
    ratio: number;
}

/**
 * The starting tier of a device.
 * @param device What it says about itself.
 * @returns A phone starts at most at medium, may climb to high where it holds the frame rate, and draws at most two pixels per CSS pixel.
 */
export function guess(device: Device): Guess {
    const name = device.renderer.toLowerCase();
    const software = /swiftshader|llvmpipe|software|basic render/.test(name);
    const weak = /mali-[4t]|mali-g[35]\d\b|adreno \(tm\) [345]\d\d|powervr|videocore/.test(name)
        || (device.cores > 0 && device.cores <= 2);
    if (software) return { tier: 0, most: 1, ratio: 1 };
    if (device.coarse && device.side < 600) return { tier: weak ? 0 : 1, most: weak ? 1 : 2, ratio: 2 };
    if (device.coarse) return { tier: weak ? 0 : 1, most: 2, ratio: 2 };
    if (weak) return { tier: 0, most: 2, ratio: 1.5 };
    if (/rtx|radeon (rx|pro)|geforce gtx 1[06-9]|arc\(?t?m?\)? a\d|apple m\d/.test(name)) return { tier: 3, most: 3, ratio: 2 };
    if (/intel|uhd|iris|radeon\(tm\) graphics|vega/.test(name)) return { tier: 1, most: 3, ratio: 2 };
    return { tier: 2, most: 3, ratio: 2 };
}

/** One step of the ladder. */
export interface Rung {
    tier: number;
    scale: number;
}

/**
 * The rungs from best to cheapest for a device that may reach `most`.
 * @param most The highest tier allowed.
 * @returns The ladder: each tier gives up resolution before the next tier down is used.
 */
export function ladder(most: number): Rung[] {
    const rungs: Rung[] = [{ tier: most, scale: 1 }, { tier: most, scale: 0.85 }, { tier: most, scale: 0.72 }];
    for (let tier = most - 1; tier >= 0; tier -= 1) rungs.push({ tier, scale: 0.85 }, { tier, scale: 0.72 });
    rungs.push({ tier: 0, scale: 0.6 }, { tier: 0, scale: 0.5 });
    return rungs;
}

const WINDOW = 45;
const SLOW = 1.22;
const CLIMB_AFTER = 8;

/** The measurement so far. */
export interface Meter {
    rungs: Rung[];
    /** The rung drawn at. */
    at: number;
    /** The best rung still worth trying. */
    ceiling: number;
    /** The frame interval in milliseconds the device is held to. */
    target: number;
    intervals: Float32Array;
    count: number;
    /** Frames still to ignore while a change settles. */
    settle: number;
    good: number;
    bad: number;
    /** Windows since the last climb, to lay a slowdown at its door. */
    climbed: number;
    /** The rung a run of steps down started from, and the interval measured there. */
    from: number;
    before: number;
    /** The median interval of the last full window, in milliseconds. */
    median: number;
}

/**
 * A meter standing on the guessed tier.
 * @param first The device's guess.
 * @returns The meter.
 */
export function meter(first: Guess): Meter {
    const rungs = ladder(first.most);
    const at = Math.max(0, rungs.findIndex((rung) => rung.tier === first.tier));
    return {
        rungs, at, ceiling: 0, target: 1000 / 60, intervals: new Float32Array(WINDOW), count: 0, settle: 30, good: 0, bad: 0,
        climbed: 99, from: -1, before: 0, median: 0,
    };
}

/**
 * Forgets the window in progress, after a pause or a resize whose frames say nothing about the device.
 * @param m The meter.
 */
export function rest(m: Meter): void {
    m.count = 0;
    m.settle = 15;
}

/** Moves to another rung and lets it settle. */
function move(m: Meter, to: number): void {
    m.at = to;
    m.good = 0;
    m.bad = 0;
    rest(m);
}

/**
 * Takes one frame interval.
 * @param m The meter.
 * @param interval Milliseconds between two drawn frames.
 * @returns Whether the rung changed.
 */
export function measure(m: Meter, interval: number): boolean {
    if (interval <= 0 || interval > 250) return false;
    if (m.settle > 0) {
        m.settle -= 1;
        return false;
    }
    m.intervals[m.count] = interval;
    m.count += 1;
    if (m.count < WINDOW) return false;
    m.count = 0;
    m.intervals.sort();
    const median = m.intervals[WINDOW >> 1] ?? interval;
    const late = m.intervals[Math.floor(WINDOW * 0.9)] ?? interval;
    m.median = median;
    m.climbed += 1;
    const last = m.rungs.length - 1;
    if (median > m.target * SLOW) {
        m.good = 0;
        m.bad += 1;
        if (m.climbed <= 3) {
            m.ceiling = m.at + 1;
            m.climbed = 99;
            move(m, Math.min(last, m.at + 1));
            return true;
        }
        if (m.bad < 2 && median < m.target * 2) return false;
        if (m.from >= 0 && m.at >= m.from + 2 && median > m.before * 0.92) {
            const from = m.from;
            m.target = median;
            m.from = -1;
            move(m, from);
            return true;
        }
        if (m.at === last) return false;
        if (m.from < 0) {
            m.from = m.at;
            m.before = median;
        }
        move(m, m.at + 1);
        return true;
    }
    m.bad = 0;
    m.from = -1;
    m.good = late <= m.target * 1.3 ? m.good + 1 : 0;
    if (m.good >= CLIMB_AFTER && m.at > m.ceiling) {
        move(m, m.at - 1);
        m.climbed = 0;
        return true;
    }
    return false;
}
