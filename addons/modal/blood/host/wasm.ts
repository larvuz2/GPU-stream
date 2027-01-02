/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The WebAssembly module in the page: base64 of its raw DEFLATE stream, decompressed and instantiated with no
 * imports. Any kind of scene reads its module here.
 * @module
 */

import { inflate } from './inflate.ts';

/** An instantiated module: its memory and its exports as functions of numbers. */
export interface Wasm {
    memory: WebAssembly.Memory;
    /**
     * The export `name`.
     * @throws {Error} When the module has no function of that name.
     */
    call: (name: string) => (...args: (number | bigint)[]) => unknown;
}

/** The module's memory as typed views; all four cover the same buffer. */
export interface Memory {
    u8: Uint8Array;
    u32: Uint32Array;
    i32: Int32Array;
    f32: Float32Array;
}

/**
 * Instantiates the page's module and runs its constructors.
 * @param size The module's size before compression.
 * @returns The module.
 */
export async function instantiate(size: number): Promise<Wasm> {
    const text = atob((document.getElementById('moody-wasm')?.textContent ?? '').trim());
    const packed = new Uint8Array(text.length);
    for (let i = 0; i < text.length; i += 1) packed[i] = text.charCodeAt(i);
    const { instance } = await WebAssembly.instantiate(inflate(packed, size), {});
    const exported = instance.exports;
    const memory = exported['memory'];
    if (!(memory instanceof WebAssembly.Memory)) throw new Error('the module exports no memory');
    const call: Wasm['call'] = (name) => {
        const found = exported[name];
        if (typeof found !== 'function') throw new Error(`the module does not export ${name}`);
        return (...args) => {
            const result: unknown = found(...args);
            return result;
        };
    };
    const constructors = exported['__wasm_call_ctors'];
    if (typeof constructors === 'function') constructors();
    return { memory, call };
}

/**
 * The views of a module's memory.
 * @param memory The memory.
 * @returns A function giving the current views, made again only when the memory has grown.
 */
export function viewer(memory: WebAssembly.Memory): () => Memory {
    let held: Memory | null = null;
    return () => {
        const { buffer } = memory;
        if (held === null || held.u8.buffer !== buffer) {
            held = { u8: new Uint8Array(buffer), u32: new Uint32Array(buffer), i32: new Int32Array(buffer), f32: new Float32Array(buffer) };
        }
        return held;
    };
}
