/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `moody-blood` commands.
 *
 * - `new NAME [--from TEMPLATE]` makes `./scenes/NAME` from a template, `pulse` unless another is named.
 * - `check NAME` runs `blood check`, `blood lint`, and `blood test`.
 * - `build NAME` compiles the scene and writes `dist/index.html`; with `--site`, a static folder `site/` instead, for
 *   a kind that has one (`three`).
 * - `look NAME [--at 1,3,6] [--sound beat|quiet|sweep] [--out DIR] [--stride S]` pictures the built page.
 *
 * `NAME` is a folder under `./scenes`, or a path to a scene's folder. Templates are the folders of `templates`, and
 * a scene's `kind` (`cli/kinds.ts`) says how it is built. Nothing here uses the network.
 * @module
 */

import { chmodSync, cpSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Refusal, blood, placed } from './compiler.ts';
import { KINDS, type Kind } from './kinds.ts';
import { look } from './look.ts';
import { PAGE_LIMIT, type SceneFile, page } from './page.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const USAGE = `usage: moody-blood new NAME [--from TEMPLATE]
       moody-blood check NAME
       moody-blood build NAME [--site]
       moody-blood look NAME [--at 1,3,6] [--sound beat|quiet|sweep] [--out DIR] [--stride SECONDS]`;

/** The folder of the scene `name`. */
function sceneFolder(name: string | undefined): string {
    if (name === undefined) throw new Refusal(USAGE);
    const inside = resolve('scenes', name);
    const found = [inside, resolve(name)].find((folder) => existsSync(join(folder, 'scene.json')));
    if (found === undefined) throw new Refusal(`no scene ${name}: there is no ${inside}/scene.json`);
    return found;
}

/** What `scene.json` says. */
function settings(folder: string): SceneFile {
    let value: unknown;
    try {
        value = JSON.parse(readFileSync(join(folder, 'scene.json'), 'utf8'));
    } catch (error) {
        throw new Refusal(`${join(folder, 'scene.json')}: ${error instanceof Error ? error.message : String(error)}`);
    }
    const of = (from: unknown, key: string): unknown => (typeof from === 'object' && from !== null ? Reflect.get(from, key) : undefined);
    const kind = of(value, 'kind');
    const title = of(value, 'title');
    const background = of(value, 'background');
    const sound = of(value, 'sound');
    const media = of(sound, 'media');
    const seed = of(value, 'seed');
    return {
        ...(typeof kind === 'string' ? { kind } : {}),
        ...(typeof title === 'string' ? { title } : {}),
        ...(typeof background === 'string' ? { background } : {}),
        ...(typeof sound === 'object' && sound !== null ? { sound: typeof media === 'string' ? { media } : {} } : {}),
        ...(typeof seed === 'number' ? { seed } : {}),
    };
}

/** The kind a scene's folder is. */
function kindOf(folder: string): Kind {
    const name = settings(folder).kind ?? 'blood';
    const kind = KINDS.get(name);
    if (kind === undefined) throw new Refusal(`scene.json: no kind "${name}"; the kinds are ${[...KINDS.keys()].join(', ')}`);
    return kind;
}

/** Makes a copy the person's own to change: an installed kit is read-only, and a copy keeps its modes. */
function writable(path: string): void {
    const found = statSync(path);
    chmodSync(path, found.mode | 0o200);
    if (found.isDirectory()) for (const name of readdirSync(path)) writable(join(path, name));
}

/** `new`. */
function create(name: string | undefined, template: string): void {
    if (name === undefined || !/^[a-z0-9][a-z0-9_-]*$/.test(name)) {
        throw new Refusal('a scene\'s name is lowercase letters, digits, "-", and "_"');
    }
    const folder = resolve('scenes', name);
    if (existsSync(folder)) throw new Refusal(`${folder} already exists`);
    const templates = join(ROOT, 'templates');
    const names = existsSync(templates)
        ? readdirSync(templates, { withFileTypes: true }).filter((entry) => entry.isDirectory()).map((entry) => entry.name)
        : [];
    if (!names.includes(template)) throw new Refusal(`no template ${template}; the templates are ${names.join(', ') || 'none'}`);
    mkdirSync(folder, { recursive: true });
    cpSync(join(templates, template), folder, { recursive: true });
    writable(folder);
    kindOf(folder).prepare(ROOT, folder);
    writable(folder);
    console.log(`made ${folder}`);
}

/** `check`. */
function check(folder: string): void {
    if (!existsSync(join(folder, 'workspace.blood'))) {
        console.log('check: the scene has no Blood to check');
        return;
    }
    for (const verb of ['check', 'lint', 'test']) {
        const { status, output } = blood(folder, [verb]);
        const untested = verb === 'test' && status === 2 && output.includes('no matching tests');
        if (status !== 0 && !untested) throw new Refusal(`blood ${verb} failed:\n${placed(folder, output)}`);
        console.log(untested ? 'test: there are no tests' : `${verb}: ok`);
    }
}

/** `build`; returns the page's path. */
async function build(folder: string): Promise<string> {
    const bundle = await kindOf(folder).build(ROOT, folder);
    const html = page(ROOT, settings(folder), bundle);
    const dist = join(folder, 'dist');
    mkdirSync(dist, { recursive: true });
    const file = join(dist, 'index.html');
    writeFileSync(file, html);
    const bytes = Buffer.byteLength(html);
    console.log(`${file}  ${(bytes / 1024).toFixed(0)} KiB of ${PAGE_LIMIT / 1024} (module ${(bundle.wasm.length / 1024).toFixed(0)} KiB)`);
    return file;
}

/** The arguments as the name and the flags' values. */
function parse(args: string[]): { name: string | undefined; flags: Map<string, string> } {
    const flags = new Map<string, string>();
    let name: string | undefined;
    for (let i = 0; i < args.length; i += 1) {
        const arg = args[i] ?? '';
        if (!arg.startsWith('--')) {
            if (name !== undefined) throw new Refusal(USAGE);
            name = arg;
            continue;
        }
        if (arg === '--site') {
            flags.set('site', '');
            continue;
        }
        const value = args[i + 1];
        if (value === undefined) throw new Refusal(`${arg} needs a value`);
        flags.set(arg.slice(2), value);
        i += 1;
    }
    return { name, flags };
}

/** Runs one command. */
async function main(): Promise<void> {
    const [verb, ...rest] = process.argv.slice(2);
    const { name, flags } = parse(rest);
    const known = new Map([['new', ['from']], ['check', []], ['build', ['site']], ['look', ['at', 'sound', 'out', 'stride']]]);
    const allowed = known.get(verb ?? '');
    if (allowed === undefined || [...flags.keys()].some((flag) => !allowed.includes(flag))) throw new Refusal(USAGE);
    if (verb === 'new') {
        create(name, flags.get('from') ?? 'pulse');
        return;
    }
    const folder = sceneFolder(name);
    if (verb === 'check') {
        check(folder);
        return;
    }
    if (flags.has('site')) {
        const site = kindOf(folder).site;
        if (site === undefined) throw new Refusal('this kind of scene is one page only');
        console.log(await site(ROOT, folder, settings(folder)));
        return;
    }
    const file = await build(folder);
    if (verb !== 'look') return;
    const at = (flags.get('at') ?? '1,3').split(',').map(Number).sort((a, b) => a - b);
    const sound = flags.get('sound') ?? 'beat';
    const stride = Number(flags.get('stride') ?? 0.05);
    if (at.some((second) => !(second >= 0))) throw new Refusal('--at takes seconds such as 1,3,6');
    if (sound !== 'beat' && sound !== 'quiet' && sound !== 'sweep') throw new Refusal('--sound is beat, quiet, or sweep');
    if (!(stride > 0 && stride <= 0.1)) throw new Refusal('--stride is between 0 and 0.1 seconds');
    const problems = await look(file, { at, sound, stride, out: resolve(flags.get('out') ?? join(folder, 'dist', 'look')) });
    console.log('speed is not measured: this rendering is in software');
    if (problems.length > 0) throw new Refusal(`problems:\n${problems.map((text) => `  ${text}`).join('\n')}`);
    console.log('no problems');
}

main().catch((error: unknown) => {
    console.error(error instanceof Refusal ? error.message : error instanceof Error ? error.stack : String(error));
    process.exitCode = 1;
});
