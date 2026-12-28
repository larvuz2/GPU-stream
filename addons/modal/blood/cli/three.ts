/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `three` kind of scene: three.js draws, and a Blood module simulates. A scene is `scene.ts`, the parts it
 * imports from `parts/`, and `scene/*.blood`.
 *
 * `build` bundles the script with esbuild (from `NODE_PATH`, as three is; nothing is fetched) and puts it in the
 * host's page compressed with raw DEFLATE, which the host's own decompressor expands into a script element: a page
 * stays under its limit and needs nothing newer than the host does. `build --site` writes the same scene as a static
 * folder instead, with no limit: `index.html`, a hashed script and module, `assets/` as it is, fetched on demand,
 * and a `_headers` file saying what a server should send.
 * @module
 */

import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createRequire, stripTypeScriptTypes } from 'node:module';
import { delimiter, join } from 'node:path';
import { deflateRawSync } from 'node:zlib';
import { Refusal, TOOLCHAIN, compile } from './compiler.ts';
import { type Bundle, type SceneFile, page } from './page.ts';

/** The part of esbuild this file uses. */
interface Esbuild {
    build: (options: Record<string, unknown>) => Promise<{ outputFiles: { text: string }[] }>;
}

function isEsbuild(value: unknown): value is Esbuild {
    return typeof value === 'object' && value !== null && typeof Reflect.get(value, 'build') === 'function';
}

/** Where the machine keeps its Node packages. */
function modules(): string[] {
    return (process.env['NODE_PATH'] ?? '').split(delimiter).filter((folder) => folder !== '');
}

function esbuild(): Esbuild {
    let found: unknown;
    try {
        found = createRequire(import.meta.url)('esbuild');
    } catch {
        throw new Refusal('a three scene needs esbuild and three on NODE_PATH');
    }
    if (!isEsbuild(found)) throw new Refusal('esbuild on NODE_PATH is not esbuild');
    return found;
}

/** The scene's script: the host's page around `scene.ts`. */
async function script(root: string, folder: string, site: boolean, module: string): Promise<string> {
    try {
        const made = await esbuild().build({
            stdin: {
                contents: "import { start } from 'moody-host/shell.ts';\nimport scene from './scene.ts';\nvoid start(scene);\n",
                resolveDir: folder, loader: 'ts',
            },
            bundle: true, format: 'iife', minify: true, write: false, target: ['safari16.4', 'chrome111', 'firefox115'],
            alias: { 'moody-host': join(root, 'host') }, nodePaths: modules(), logLevel: 'silent', legalComments: 'none',
            define: { __SITE__: String(site), __WASM__: JSON.stringify(module) },
            loader: { '.glsl': 'text' }, banner: { js: '/* three.js (c) its authors, MIT */' },
        });
        return made.outputFiles[0]?.text ?? '';
    } catch (error) {
        throw new Refusal(`the scene does not bundle:\n${error instanceof Error ? error.message : String(error)}`);
    }
}

/** What `scene.json` names under `media`, as the addresses Moody fills in when it publishes. */
function media(folder: string): Record<string, string> {
    const settings: unknown = JSON.parse(readFileSync(join(folder, 'scene.json'), 'utf8'));
    const named: unknown = typeof settings === 'object' && settings !== null ? Reflect.get(settings, 'media') : undefined;
    const out: Record<string, string> = {};
    if (typeof named !== 'object' || named === null) return out;
    for (const [name, value] of Object.entries(named)) {
        if (typeof value === 'string') out[name] = value.includes(':') ? value : `moody-media://${value}`;
    }
    return out;
}

/** The files of `assets/`, in base64 by their path within it. */
function embedded(folder: string): Record<string, string> {
    const assets = join(folder, 'assets');
    const out: Record<string, string> = {};
    if (!existsSync(assets)) return out;
    for (const entry of readdirSync(assets, { recursive: true, encoding: 'utf8' })) {
        const file = join(assets, entry);
        if (statSync(file).isFile()) out[entry.replaceAll('\\', '/')] = readFileSync(file).toString('base64');
    }
    return out;
}

/** A classic script that expands `code` and runs it, with the host's decompressor. */
function packed(root: string, code: string): string {
    const inflate = stripTypeScriptTypes(readFileSync(join(root, 'host', 'inflate.ts'), 'utf8')).replace(/^export /gm, '')
        .replace(/^[ \t]*\/\*[\s\S]*?\*\/\n/gm, '').replace(/^\s*\n/gm, '');
    const bytes = Buffer.from(code);
    return `(() => {
${inflate}const text = atob('${deflateRawSync(bytes, { level: 9 }).toString('base64')}');
const packed = new Uint8Array(text.length);
for (let i = 0; i < text.length; i += 1) packed[i] = text.charCodeAt(i);
const run = document.createElement('script');
run.textContent = new TextDecoder().decode(inflate(packed, ${bytes.length}));
document.body.append(run);
})();`;
}

/** `new`: the parts, the kit, the simulation, and the module beside the template's `scene.ts`. */
export function prepare(root: string, folder: string): void {
    cpSync(join(root, 'three', 'parts'), join(folder, 'parts'), { recursive: true });
    cpSync(join(root, 'kit'), join(folder, 'kit'), { recursive: true });
    cpSync(join(root, 'sim'), join(folder, 'sim'), { recursive: true });
    cpSync(join(root, 'three', 'scene'), join(folder, 'scene'), { recursive: true });
    const kit = existsSync(join(folder, 'kit', 'package.blood')) ? 'kit' : 'kit/moody';
    writeFileSync(join(folder, 'workspace.blood'),
        `Workspace {\n    members: ["${kit}", "sim", "scene"]\n    toolchain: "${TOOLCHAIN}"\n}\n`);
}

/** `build`: the module and the script of the one page. */
export async function build(root: string, folder: string): Promise<Bundle> {
    const wasm = compile(folder);
    const code = await script(root, folder, false, '');
    const assets = embedded(folder);
    const given = `window.__moodyMedia = ${JSON.stringify(media(folder))};\nwindow.__moodyAssets = ${JSON.stringify(assets)};\n`;
    return { wasm, script: given.replace(/</g, '\\u003c') + packed(root, code) };
}

/** What a server of a site build should send, in the `_headers` form Netlify and Cloudflare read. */
function headers(module: string, code: string): string {
    const policy = "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
        + "img-src 'self' data: blob: https:; media-src 'self' blob: https:; connect-src 'self' data: blob:; "
        + "worker-src 'self' blob:; font-src 'self' data:";
    return `/*
  Content-Security-Policy: ${policy}
  X-Content-Type-Options: nosniff

/${module}
  Content-Type: application/wasm
  Cache-Control: public, max-age=31536000, immutable

/${code}
  Cache-Control: public, max-age=31536000, immutable
`;
}

/** `build --site`: writes `folder/site` and returns it. */
export async function site(root: string, folder: string, settings: SceneFile): Promise<string> {
    const wasm = compile(folder);
    const hash = (data: string | Buffer): string => createHash('sha256').update(data).digest('hex').slice(0, 10);
    const module = `sim-${hash(wasm)}.wasm`;
    const code = `${await script(root, folder, true, `./${module}`)}`;
    const name = `app-${hash(code)}.js`;
    const out = join(folder, 'site');
    rmSync(out, { recursive: true, force: true });
    mkdirSync(out, { recursive: true });
    writeFileSync(join(out, module), wasm);
    writeFileSync(join(out, name), `window.__moodyMedia = ${JSON.stringify(media(folder))};\n${code}`);
    if (existsSync(join(folder, 'assets'))) cpSync(join(folder, 'assets'), join(out, 'assets'), { recursive: true });
    for (const [decoder, from] of [['draco', 'draco/gltf'], ['basis', 'basis']] as const) {
        const found = modules().map((base) => join(base, 'three', 'examples', 'jsm', 'libs', from)).find((path) => existsSync(path));
        if (found !== undefined && code.includes(`decoders/${decoder}/`)) cpSync(found, join(out, 'decoders', decoder), { recursive: true });
    }
    const html = page(root, settings, { script: '__APP__', wasm: new Uint8Array() })
        .replace('<script>__APP__</script>', `<script src="./${name}"></script>`);
    writeFileSync(join(out, 'index.html'), html);
    writeFileSync(join(out, '_headers'), headers(module, name));
    return out;
}
