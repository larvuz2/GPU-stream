/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The script of a `blood` page. The host's modules have their types stripped and are joined into one classic
 * script, each in a scope of its own that returns what it exports, which is all the bundling they need: they import
 * each other by name, one import to a line. A kind with a dependency of its own bundles the same modules with a
 * bundler instead.
 * @module
 */

import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';
import { join } from 'node:path';

/** The host's modules a `blood` page holds, each before those that import it. */
const MODULES = ['inflate', 'wasm', 'quality', 'signal', 'sound', 'say', 'controls', 'input', 'shell', 'wire', 'blood', 'main'];

/**
 * One host module as a statement of the joined script.
 * @param host The `host` folder.
 * @param name The module's name.
 * @returns The stripped module in a scope of its own, assigned to `__name`.
 */
function wrapped(host: string, name: string): string {
    const source = stripTypeScriptTypes(readFileSync(join(host, `${name}.ts`), 'utf8'));
    const exported = [...source.matchAll(/^export (?:async )?(?:function|const|class) (\w+)/gm)].map((match) => match[1]);
    const body = source
        .replace(/^import \{([^}]*)\} from '\.\/(\w+)\.ts';$/gm, (_all, names: string, from: string) => {
            const kept = names.split(',').map((part) => part.trim()).filter((part) => part !== '');
            return kept.length === 0 ? '' : `const { ${kept.join(', ')} } = __${from};`;
        })
        .replace(/^export /gm, '')
        .replace(/^[ \t]*\/\*[\s\S]*?\*\/\n/gm, '')
        .replace(/[ \t]+$/gm, '')
        .replace(/^\n/gm, '');
    return `const __${name} = (() => {\n${body}return { ${exported.join(', ')} };\n})();\n`;
}

/**
 * The host and the wire as the script of a page.
 * @param root The kit's root, which holds `host`.
 * @returns A classic script.
 */
export function hostScript(root: string): string {
    const host = join(root, 'host');
    return `'use strict';\n${MODULES.map((name) => wrapped(host, name)).join('')}`;
}
