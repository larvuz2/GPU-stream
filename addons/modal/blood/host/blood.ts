/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `blood` kind of scene: a Blood module that decides every pass and writes each frame as words of the wire,
 * which the runner turns into WebGL2 calls. The module's exports are `moody_open`, `moody_frame`, `moody_redraw`,
 * and `moody_restore`.
 * @module
 */

import { Refused, UNDRAWN, UNSUPPORTED } from './say.ts';
import type { Driver } from './shell.ts';
import { instantiate, viewer } from './wasm.ts';
import { Runner } from './wire.ts';

/** Words of room the first frame is given; a longer one grows it. */
const ROOM = 1 << 16;

/** Makes the drawing of a Blood scene. */
export const blood: Driver = async (canvas, config) => {
    const gl = canvas.getContext('webgl2', {
        alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance',
    });
    if (gl === null) throw new Refused(UNSUPPORTED, 'WebGL2 is not available');
    const run = (): Runner => {
        if (gl.getExtension('EXT_color_buffer_float') === null) {
            throw new Refused(UNDRAWN, 'EXT_color_buffer_float is not available');
        }
        return new Runner(gl);
    };
    let runner = run();
    const module = await instantiate(config.size);
    const allocate = module.call('blood_alloc');
    const free = module.call('blood_free');
    const open = module.call('moody_open');
    const step = module.call('moody_frame');
    const redraw = module.call('moody_redraw');
    const restore = module.call('moody_restore');
    const alloc = (bytes: number): number => {
        const at = Number(allocate(bytes, 16)) >>> 0;
        if (at === 0) throw new Error(`the module has no room for ${bytes} bytes`);
        return at;
    };
    const handle = open(config.seed);
    if (typeof handle !== 'bigint' || handle === 0n) throw new Error('moody_open returned no scene');
    const views = viewer(module.memory);
    let inputAt = 0;
    let soundAt = 0;
    let outAt = 0;
    let room = ROOM;
    return {
        gl,
        draw: ({ input, sound, samples }) => {
            if (inputAt === 0) {
                inputAt = alloc(input.byteLength);
                soundAt = alloc(sound.byteLength);
                outAt = alloc(room * 4);
            }
            let m = views();
            m.f32.set(input, inputAt >> 2);
            if (samples > 0) m.f32.set(sound, soundAt >> 2);
            let length = Number(step(handle, inputAt, input.length, soundAt, samples, outAt, room)) >>> 0;
            if (length > room) {
                free(outAt, room * 4);
                room = length + (length >> 1);
                outAt = alloc(room * 4);
                length = Number(redraw(handle, outAt, room)) >>> 0;
                if (length > room) throw new Error('moody_redraw wrote another frame');
            }
            m = views();
            runner.run(m, outAt >> 2, length);
        },
        restore: () => {
            runner = run();
            restore(handle);
        },
    };
};
