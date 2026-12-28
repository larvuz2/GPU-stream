/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a scene loads by name, from either build. The one-page build carries the files of `assets/` inside the page
 * (the frame it runs in may fetch nothing); the site build fetches them beside `index.html` as they are asked for,
 * showing how far it has got. A scene asks the same way in both. Pictures, video, and sound from the person's
 * library are named in `scene.json` under `media` and arrive as addresses.
 * @module
 */

import { say } from 'moody-host/say.ts';

/** True in a `--site` build; the bundler sets it. */
declare const __SITE__: boolean;

/** The loader. */
export class Assets {
    private readonly loaded = new Map<string, Promise<ArrayBuffer>>();
    private wanted = 0;
    private got = 0;

    /** The bytes of `assets/<name>`. */
    bytes(name: string): Promise<ArrayBuffer> {
        let found = this.loaded.get(name);
        if (found === undefined) {
            found = __SITE__ ? this.fetched(name) : this.embedded(name);
            this.loaded.set(name, found);
        }
        return found;
    }

    /** The text of `assets/<name>`. */
    async text(name: string): Promise<string> {
        return new TextDecoder().decode(await this.bytes(name));
    }

    /**
     * The address of a picture, video, or sound: one `scene.json` names under `media`, else a file of `assets/`.
     * Load it with `crossOrigin = 'anonymous'`.
     */
    url(name: string): string {
        const media = window.__moodyMedia?.[name];
        if (media !== undefined) return media;
        if (__SITE__) return `assets/${name}`;
        const data = window.__moodyAssets?.[name];
        if (data === undefined) throw new Error(`there is no asset or media named ${name}`);
        const types = new Map([
            ['png', 'image/png'], ['jpg', 'image/jpeg'], ['jpeg', 'image/jpeg'], ['webp', 'image/webp'],
            ['svg', 'image/svg+xml'], ['mp4', 'video/mp4'], ['mp3', 'audio/mpeg'],
        ]);
        const type = types.get(name.slice(name.lastIndexOf('.') + 1).toLowerCase()) ?? 'application/octet-stream';
        return `data:${type};base64,${data}`;
    }

    private embedded(name: string): Promise<ArrayBuffer> {
        const data = window.__moodyAssets?.[name];
        if (data === undefined) return Promise.reject(new Error(`there is no assets/${name} in this page`));
        const text = atob(data);
        const out = new Uint8Array(text.length);
        for (let i = 0; i < text.length; i += 1) out[i] = text.charCodeAt(i);
        return Promise.resolve(out.buffer);
    }

    private async fetched(name: string): Promise<ArrayBuffer> {
        this.wanted += 1;
        try {
            const response = await fetch(`assets/${name}`);
            if (!response.ok) throw new Error(`assets/${name}: ${response.status}`);
            const length = Number(response.headers.get('content-length') ?? 0);
            const reader = response.body?.getReader();
            if (reader === undefined) return await response.arrayBuffer();
            const parts: Uint8Array[] = [];
            let size = 0;
            for (;;) {
                const { done, value } = await reader.read();
                if (done) break;
                parts.push(value);
                size += value.length;
                const share = length > 0 ? Math.min(1, size / length) : 0;
                say(`Loading ${Math.round((this.got + share) / this.wanted * 100)}%`);
            }
            const out = new Uint8Array(size);
            let at = 0;
            for (const part of parts) {
                out.set(part, at);
                at += part.length;
            }
            return out.buffer;
        } finally {
            this.got += 1;
            if (this.got === this.wanted) say('');
        }
    }
}
