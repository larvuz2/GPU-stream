/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Blood compiler as the commands run it: `MOODY_BLOOD`, else `blood` on `PATH`, else the installer's
 * `~/.blood/bin/blood`, else `/opt/blood/blood`, run in a scene's folder with no network. It keeps its caches where
 * its own `BLOOD_CACHE_DIR`, `BLOOD_DB`, and `BLOOD_PKG_CACHE` say, so an installation can be read-only.
 * @module
 */

import { spawnSync } from 'node:child_process';
import { accessSync, constants, mkdirSync, readFileSync, statSync } from 'node:fs';
import { homedir } from 'node:os';
import { delimiter, join, relative } from 'node:path';

/** The compiler version a new scene pins. */
export const TOOLCHAIN = '0.0.26';

/** An error whose message is the whole report. */
export class Refusal extends Error {}

/** Whether a file can be run. */
function runs(path: string): boolean {
    try {
        accessSync(path, constants.X_OK);
        return statSync(path).isFile();
    } catch {
        return false;
    }
}

/** The compiler's path. */
function compiler(): string {
    const places = [
        process.env['MOODY_BLOOD'],
        ...(process.env['PATH'] ?? '').split(delimiter).map((folder) => join(folder, 'blood')),
        join(homedir(), '.blood', 'bin', 'blood'),
        '/opt/blood/blood',
    ];
    const found = places.find((path) => path !== undefined && path !== '' && runs(path));
    if (found === undefined) throw new Refusal('the Blood compiler is not installed (set MOODY_BLOOD to it)');
    return found;
}

/**
 * Runs one compiler command.
 * @param folder The workspace.
 * @param args The command and its arguments.
 * @returns Its exit status and everything it printed.
 */
export function blood(folder: string, args: string[]): { status: number; output: string } {
    const result = spawnSync(compiler(), ['--format=compact', ...args], {
        cwd: folder, encoding: 'utf8', env: { ...process.env, BLOOD_OFFLINE: '1' }, maxBuffer: 32 * 1024 * 1024,
    });
    if (result.error !== undefined) throw new Refusal(`blood could not run: ${result.error.message}`);
    return { status: result.status ?? 1, output: `${result.stdout}${result.stderr}`.trim() };
}

/**
 * Compiler output as the person reads it.
 * @param folder The workspace it came from.
 * @param output What the compiler printed.
 * @returns At most sixty lines, with file names relative to where the command was run.
 */
export function placed(folder: string, output: string): string {
    const prefix = relative(process.cwd(), folder);
    const named = output.replace(/(^|[\s(])((?:scene|kit)\/[\w./-]+\.blood)/g, (_all, before: string, file: string) =>
        `${before}${join(prefix, file)}`);
    const lines = named.split('\n');
    return lines.length > 60 ? `${lines.slice(0, 60).join('\n')}\n... ${lines.length - 60} more lines` : named;
}

/**
 * Compiles the package in `folder/scene` to WebAssembly.
 * @param folder A folder with a `workspace.blood` whose `scene` member names its `entry`.
 * @returns The module.
 * @throws {Refusal} With the compiler's errors.
 */
export function compile(folder: string): Buffer {
    const manifest = readFileSync(join(folder, 'scene', 'package.blood'), 'utf8');
    const entry = /^\s*entry:\s*"([\w.]+)"/m.exec(manifest)?.[1];
    if (entry === undefined) throw new Refusal('scene/package.blood names no entry');
    mkdirSync(join(folder, 'dist'), { recursive: true });
    const wasm = join(folder, 'dist', 'scene.wasm');
    const { status, output } = blood(folder, [
        'build', entry, '--target', 'wasm32-unknown-unknown', '--emit', 'cdylib', '--opt', '3', '-o', wasm,
    ]);
    if (status !== 0) throw new Refusal(`blood build failed:\n${placed(folder, output)}`);
    return readFileSync(wasm);
}
