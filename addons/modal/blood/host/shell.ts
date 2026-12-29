/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The page's host, the same for every kind of scene. It runs the clock, sizes the canvas to the quality it
 * measures, hands each frame the pointer and the sound, and leaves the drawing to a `Driver`. It knows no wire,
 * scene, or material.
 *
 * The clock is `requestAnimationFrame` with a step of at most 0.1 s. A hidden page (`visibilitychange`) or one off
 * screen (`IntersectionObserver`) draws nothing, and resumes without a jump. A lost context is restored through the
 * drawing's `restore`. Every failure ends in one calm sentence over the scene's background color, with the detail
 * in the console and `window.__moody.problems`. A check drives the page through `window.__moody`; setting
 * `window.__moodyFreeze` before the page's script keeps the clock still until the check steps it.
 * @module
 */

import { controls, element } from './controls.ts';
import { follow, spend } from './input.ts';
import { type Device, type Meter, guess, measure, meter, rest } from './quality.ts';
import { Refused, STOPPED, UNDRAWN, UNSUPPORTED, say } from './say.ts';
import { type Named, signal } from './signal.ts';

/** One frame's inputs, the same for every kind of scene. */
export interface Frame {
    /**
     * By index: 0 seconds since the start, 1 the step in seconds, 2 and 3 the drawing buffer's size, 4 the pixel
     * ratio, 5 the tier, 6 the render scale, 7 and 8 the pointer, 9 whether it is down, 10 and 11 the drag, 12 the
     * wheel or pinch, 13 a coarse pointer, 14 reduced motion, 15 sound plays, 16 its sample rate, 17 seconds into
     * it, and 18 to 23 zero.
     */
    input: Float32Array<ArrayBuffer>;
    /** The newest samples, mono, -1 to 1; only the first `samples` count. */
    sound: Float32Array<ArrayBuffer>;
    /** 0 where nothing plays. */
    samples: number;
    /**
     * False for a frame `step` passes on its way: the scene moves by it, and a driver whose motion does not come from
     * its drawing may leave the drawing out.
     */
    seen: boolean;
}

/** A scene that can draw, whatever draws it. */
export interface Drawing {
    /** Its context, on the page's canvas, which the host sizes before each frame. */
    gl: WebGL2RenderingContext;
    /** Draws one frame. */
    draw: (frame: Frame) => void;
    /** Takes up a restored context; the next `draw` uploads everything again. */
    restore: () => void;
}

/**
 * Makes the drawing of one kind of scene on the page's canvas.
 * @throws {Refused} Naming the sentence the visitor reads.
 */
export type Driver = (canvas: HTMLCanvasElement, config: Config) => Promise<Drawing>;

/** What the build wrote into the page from `scene.json`. */
export interface Config {
    title: string;
    /** The scene's `sound`, or null where `scene.json` has none. */
    sound: { media: string | null } | null;
    seed: number;
    /** The module's size before compression. */
    size: number;
}

const INPUTS = 24;
const WINDOW = 2048;
const PIXELS = [1.0e6, 2.1e6, 3.7e6, 8.3e6];
const TEST_RATE = 48000;

/** The value of an object's field, whatever the object is. */
function field(value: unknown, name: string): unknown {
    return typeof value === 'object' && value !== null ? Reflect.get(value, name) : undefined;
}

/** The page's configuration. */
function configuration(): Config {
    const value: unknown = JSON.parse(document.getElementById('moody-scene')?.textContent ?? '{}');
    const title = field(value, 'title');
    const sound = field(value, 'sound');
    const media = field(sound, 'media');
    const seed = field(value, 'seed');
    const size = field(value, 'size');
    return {
        title: typeof title === 'string' ? title : '',
        sound: typeof sound === 'object' && sound !== null ? { media: typeof media === 'string' ? media : null } : null,
        seed: typeof seed === 'number' ? seed >>> 0 : 1,
        size: typeof size === 'number' ? size : 0,
    };
}

/** The graphics card's name. */
function cardName(gl: WebGL2RenderingContext): string {
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    const name: unknown = gl.getParameter(info === null ? gl.RENDERER : info.UNMASKED_RENDERER_WEBGL);
    return typeof name === 'string' ? name : '';
}

/**
 * Runs the page with one kind of scene.
 * @param driver Makes its drawing.
 */
export async function start(driver: Driver): Promise<void> {
    window.addEventListener('error', (event) => { window.__moody?.problems.push(`${event.message}`); });
    window.addEventListener('unhandledrejection', (event) => { window.__moody?.problems.push(String(event.reason)); });
    const config = configuration();
    const canvas = element('view', HTMLCanvasElement);
    const problems: string[] = [];
    const problem = (text: string): void => {
        if (problems.length < 50 && !problems.includes(text)) problems.push(text);
        console.warn(`[moody] ${text}`);
    };
    let dead = false;
    const fail = (sentence: string, detail: unknown): void => {
        dead = true;
        problem(detail instanceof Error ? `${detail.name}: ${detail.message}` : String(detail));
        element('bar', HTMLDivElement).hidden = true;
        canvas.hidden = true;
        say(sentence);
    };

    let time = 0;
    let frames = 0;
    let frozen = window.__moodyFreeze === true;
    let lost = false;
    let onscreen = true;
    let raf = 0;
    let last = 0;
    let fps = 0;
    let ready = false;
    let fixed: { tier: number; scale: number } | null = null;
    let override: Float32Array | null = null;
    let redrawNow = (): void => {};
    let advance = (_seconds: number, _stride: number): void => {};
    let update = (): void => {};
    let pace: Meter | null = null;
    let gpu = '';

    const tierNow = (): number => fixed?.tier ?? pace?.rungs[pace.at]?.tier ?? 1;
    const scaleNow = (): number => fixed?.scale ?? pace?.rungs[pace.at]?.scale ?? 1;

    window.__moody = {
        get ready() { return ready; },
        get tier() { return tierNow(); },
        get scale() { return scaleNow(); },
        get fps() { return fps; },
        get gpu() { return gpu; },
        get frames() { return frames; },
        problems,
        step: (seconds, stride = 1 / 30) => {
            frozen = true;
            update();
            advance(seconds, stride);
        },
        setTier: (tier, scale = 1) => {
            fixed = { tier: Math.max(0, Math.min(3, Math.trunc(tier))), scale: Math.max(0.1, Math.min(1, scale)) };
            redrawNow();
        },
        setSound: (sound) => {
            const named = (name: Named): Float32Array => signal(name, TEST_RATE);
            override = sound === null ? null : typeof sound === 'string' ? named(sound) : Float32Array.from(sound);
        },
        run: () => {
            frozen = false;
            update();
        },
    };

    let drawing: Drawing;
    try {
        drawing = await driver(canvas, config);
    } catch (error) {
        const lacking = error instanceof WebAssembly.CompileError;
        fail(error instanceof Refused ? error.sentence : lacking ? UNSUPPORTED : STOPPED, error);
        return;
    }
    const { gl } = drawing;

    gpu = cardName(gl);
    const coarse = window.matchMedia('(pointer: coarse)');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const device: Device = {
        coarse: coarse.matches,
        side: Math.min(screen.width, screen.height),
        cores: navigator.hardwareConcurrency || 0,
        renderer: gpu,
    };
    const first = guess(device);
    pace = meter(first);
    const measuring = pace;
    const frame: Frame = { input: new Float32Array(INPUTS), sound: new Float32Array(WINDOW), samples: 0, seen: true };
    const { player, show } = controls(config.sound, problem);

    let cssWidth = canvas.clientWidth;
    let cssHeight = canvas.clientHeight;
    let ratio = window.devicePixelRatio || 1;
    const size = (): void => {
        let k = Math.min(ratio, first.ratio) * scaleNow();
        const budget = PIXELS[tierNow()] ?? PIXELS[1] ?? 2e6;
        const pixels = cssWidth * cssHeight * k * k;
        if (pixels > budget) k *= Math.sqrt(budget / pixels);
        const width = Math.max(1, Math.round(cssWidth * k));
        const height = Math.max(1, Math.round(cssHeight * k));
        if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
        }
    };

    /** Writes the newest samples into the frame; returns how many there are. */
    const listen = (): number => {
        const heard = frame.sound;
        if (override !== null && override.length > 0) {
            const end = Math.floor(time * TEST_RATE);
            for (let i = 0; i < WINDOW; i += 1) {
                const at = end - WINDOW + i;
                heard[i] = at < 0 ? 0 : override[at % override.length] ?? 0;
            }
            return WINDOW;
        }
        return player?.samples(heard) === true ? WINDOW : 0;
    };
    const pointer = follow(canvas, show);

    const draw = (dt: number): void => {
        if (dead || lost) return;
        size();
        try {
            const count = listen();
            const f = frame.input;
            f[0] = time;
            f[1] = dt;
            f[2] = canvas.width;
            f[3] = canvas.height;
            f[4] = ratio;
            f[5] = tierNow();
            f[6] = scaleNow();
            f[7] = pointer.x;
            f[8] = pointer.y;
            f[9] = pointer.down ? 1 : 0;
            f[10] = pointer.dragX;
            f[11] = pointer.dragY;
            f[12] = pointer.wheel;
            f[13] = coarse.matches ? 1 : 0;
            f[14] = reduced.matches ? 1 : 0;
            f[15] = count > 0 ? 1 : 0;
            f[16] = override === null ? player?.rate ?? 0 : TEST_RATE;
            f[17] = override === null ? player?.seconds ?? 0 : time;
            frame.samples = count;
            spend(pointer);
            drawing.draw(frame);
            frames += 1;
            ready = true;
        } catch (error) {
            const trap = error instanceof WebAssembly.RuntimeError;
            if (!gl.isContextLost()) fail(trap ? STOPPED : UNDRAWN, error);
        }
    };

    const tick = (now: number): void => {
        raf = window.requestAnimationFrame(tick);
        const interval = last === 0 ? 0 : now - last;
        last = now;
        if (window.devicePixelRatio !== ratio) {
            ratio = window.devicePixelRatio || 1;
            rest(measuring);
        }
        if (interval > 0) {
            fps = fps === 0 ? 1000 / interval : fps * 0.95 + 50 / interval;
            if (fixed === null) measure(measuring, interval);
        }
        const dt = Math.min(interval / 1000, 0.1);
        time += dt;
        draw(dt);
        if (dead) update();
    };

    update = () => {
        const running = !document.hidden && onscreen && !frozen && !lost && !dead;
        if (running && raf === 0) {
            last = 0;
            rest(measuring);
            raf = window.requestAnimationFrame(tick);
        } else if (!running && raf !== 0) {
            window.cancelAnimationFrame(raf);
            raf = 0;
        }
    };
    redrawNow = () => { if (frozen) draw(0); };
    advance = (seconds, stride) => {
        const steps = Math.max(1, Math.round(seconds / stride));
        for (let i = 0; i < steps; i += 1) {
            time += seconds / steps;
            frame.seen = i === steps - 1;
            draw(seconds / steps);
        }
        const error = gl.getError();
        if (error !== gl.NO_ERROR && error !== gl.CONTEXT_LOST_WEBGL) problem(`WebGL error 0x${error.toString(16)}`);
    };

    new ResizeObserver(() => {
        cssWidth = canvas.clientWidth;
        cssHeight = canvas.clientHeight;
        rest(measuring);
        if (!document.hidden && onscreen) redrawNow();
    }).observe(canvas);
    new IntersectionObserver((entries) => {
        onscreen = entries[entries.length - 1]?.isIntersecting ?? true;
        update();
    }).observe(canvas);
    document.addEventListener('visibilitychange', () => {
        player?.hold(document.hidden);
        update();
    });

    let gone = 0;
    canvas.addEventListener('webglcontextlost', (event) => {
        event.preventDefault();
        gone = window.setTimeout(() => { say(UNDRAWN); }, 8000);
        lost = true;
        update();
    });
    canvas.addEventListener('webglcontextrestored', () => {
        window.clearTimeout(gone);
        say('');
        try {
            drawing.restore();
        } catch (error) {
            fail(UNDRAWN, error);
            return;
        }
        lost = false;
        update();
        redrawNow();
    });

    show();

    size();
    if (frozen) draw(0);
    update();
}

