/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Runs every `*.test.ts` under `src`, each as a Node program of its own.
 *
 * The tests import the page's modules as Vite resolves them, which Node alone does not, so each is
 * bundled first with what lets it load outside a browser: stylesheets are empty, `import.meta.env`
 * holds nothing, and the worker the PDF reader names by a Vite address is left out. A test passes
 * by ending with 0, and one that does not has its output printed.
 *
 * ```bash
 * npm test
 * npm test -- src/studio/schedule
 * ```
 *
 * Words after `--` keep the run to the tests whose path holds one of them.
 *
 * @module
 */

import { spawn } from 'node:child_process';
import { globSync, mkdtempSync, rmSync } from 'node:fs';
import { availableParallelism, tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { build } from 'rolldown';

/** A test's end: its path, whether it passed, and what it printed. */
interface Ended {
  readonly test: string;
  readonly passed: boolean;
  readonly output: string;
}

/**
 * Bundles a test and runs it.
 *
 * @param test The test's path from the site's folder.
 * @param into A folder of its own for the bundle.
 * @returns How it ended.
 */
async function run(test: string, into: string): Promise<Ended> {
  await build({
    input: test,
    platform: 'node',
    external: [/\?url$/],
    moduleTypes: { '.css': 'empty' },
    transform: { define: { 'import.meta.env': '{}' } },
    logLevel: 'silent',
    output: { dir: into, format: 'esm', entryFileNames: '[name].mjs', chunkFileNames: '[name]-[hash].mjs' },
  });
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [join(into, `${basename(test, '.ts')}.mjs`)], { stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    const keep = (chunk: Buffer): void => {
      output += chunk.toString();
    };
    child.stdout.on('data', keep);
    child.stderr.on('data', keep);
    child.on('close', (code) => {
      resolve({ test, passed: code === 0, output });
    });
  });
}

const wanted = process.argv.slice(2);
const tests = globSync('src/**/*.test.ts')
  .filter((test) => wanted.length === 0 || wanted.some((words) => test.includes(words)))
  .sort();
if (tests.length === 0) {
  throw new Error('No test has such a path.');
}
const folder = mkdtempSync(join(tmpdir(), 'moody-tests-'));
const waiting = [...tests.entries()];
const failed: string[] = [];

/** Takes the tests still waiting, one after another, until none is left. */
async function work(): Promise<void> {
  for (let next = waiting.shift(); next !== undefined; next = waiting.shift()) {
    const [index, test] = next;
    const ended = await run(test, join(folder, String(index))).catch(
      (error: unknown): Ended => ({ test, passed: false, output: String(error) }),
    );
    console.log(`${ended.passed ? 'ok    ' : 'FAILED'} ${ended.test}`);
    if (!ended.passed) {
      failed.push(ended.test);
      console.log(ended.output);
    }
  }
}

try {
  await Promise.all(Array.from({ length: availableParallelism() }, work));
} finally {
  rmSync(folder, { recursive: true, force: true });
}
console.log(`${String(tests.length - failed.length)} of ${String(tests.length)} passed`);
process.exitCode = failed.length === 0 ? 0 : 1;
