/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A scene's page, the same shell for every kind of scene: `host/page.html` holding the kind's script and its
 * module, compressed with raw DEFLATE, which the page's own decompressor reads, in base64. Everything is in the one
 * file, which stays under `PAGE_LIMIT`.
 * @module
 */

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { deflateRawSync } from 'node:zlib';

/** What a kind of scene puts in the page. */
export interface Bundle {
    /** A classic script. */
    script: string;
    /** The compiled module, which `host/wasm.ts` reads. */
    wasm: Uint8Array;
}

/** The most bytes a page may be. */
export const PAGE_LIMIT = 1024 * 1024;

/** The part of `scene.json` a page is made from. */
export interface SceneFile {
    /** Which drawing the scene uses (`cli/kinds.ts`), `blood` where absent. */
    kind?: string;
    title?: string;
    background?: string;
    sound?: { media?: string };
    /** What the scene's random numbers start from. */
    seed?: number;
}

/** Text as HTML holds it. */
function escape(text: string): string {
    return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/**
 * The page of a scene.
 * @param root The kit's root.
 * @param scene What `scene.json` says.
 * @param bundle The kind's script and module.
 * @returns The HTML.
 * @throws {Error} When the background is not a plain color or the page is over `PAGE_LIMIT`.
 */
export function page(root: string, scene: SceneFile, { script, wasm }: Bundle): string {
    const title = scene.title ?? 'Scene';
    const background = scene.background ?? '#0b0c10';
    if (!/^(#[0-9a-fA-F]{3,8}|(rgb|hsl)a?\([0-9.,%/ ]+\)|[a-zA-Z]+)$/.test(background)) {
        throw new Error(`scene.json: background must be a color such as "#0b0c10", not ${JSON.stringify(background)}`);
    }
    const media = scene.sound?.media;
    const config = {
        title,
        sound: scene.sound === undefined ? null : {
            media: media === undefined ? null : media.includes(':') ? media : `moody-media://${media}`,
        },
        seed: scene.seed ?? 1,
        size: wasm.length,
    };
    const values = new Map([
        ['title', escape(title)],
        ['background', background],
        ['config', JSON.stringify(config).replace(/</g, '\\u003c')],
        ['wasm', deflateRawSync(wasm, { level: 9 }).toString('base64')],
        ['script', script.replace(/<\/script/gi, '<\\/script')],
    ]);
    const html = readFileSync(join(root, 'host', 'page.html'), 'utf8')
        .replace(/\{\{(title|background|config|wasm|script)\}\}/g, (_all, key: string) => values.get(key) ?? '');
    const bytes = Buffer.byteLength(html);
    if (bytes > PAGE_LIMIT) throw new Error(`the page is ${bytes} bytes, over the limit of ${PAGE_LIMIT}`);
    return html;
}
