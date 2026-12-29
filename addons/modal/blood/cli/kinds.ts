/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The kinds of scene. `scene.json` names one with `kind`, `blood` where absent, and this table is the one place a
 * kind plugs in: how `new` completes its template and what `build` puts in the page. Every kind's page carries the
 * host, so `look` treats them alike, and `check` runs the compiler on any folder that has a `workspace.blood`.
 * @module
 */

import { cpSync, existsSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { hostScript } from './bundle.ts';
import { TOOLCHAIN, compile } from './compiler.ts';
import type { Bundle, SceneFile } from './page.ts';
import * as three from './three.ts';

/** How one kind of scene is made and built. */
export interface Kind {
    /** Completes a folder `new` has copied a template into. */
    prepare: (root: string, folder: string) => void;
    /** Compiles the scene in `folder`. */
    build: (root: string, folder: string) => Bundle | Promise<Bundle>;
    /** Writes the scene as a static site and returns its folder; a kind without it is one page only. */
    site?: (root: string, folder: string, settings: SceneFile) => Promise<string>;
}

/** A Blood module that draws and simulates, over the wire. */
const blood: Kind = {
    prepare: (root, folder) => {
        cpSync(join(root, 'kit'), join(folder, 'kit'), { recursive: true });
        const workspace = join(folder, 'workspace.blood');
        if (!existsSync(workspace)) {
            writeFileSync(workspace, `Workspace {\n    members: ["kit/moody", "scene"]\n    toolchain: "${TOOLCHAIN}"\n}\n`);
        }
    },
    build: (root, folder) => ({ wasm: compile(folder), script: hostScript(root) }),
};

/** The kinds by the name `scene.json` gives. */
export const KINDS = new Map<string, Kind>([['blood', blood], ['three', three]]);
