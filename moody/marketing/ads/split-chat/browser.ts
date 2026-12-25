/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The browser both renderers draw in: the Playwright installed beside this Node, typed by the part
 * of it they use, since the studio's own packages do not include it.
 * @module
 */
import { createRequire } from 'node:module';
import path from 'node:path';

/** What of Playwright the renderers use. */
export interface Page {
  goto(url: string): Promise<unknown>;
  waitForSelector(selector: string, options: { timeout: number }): Promise<unknown>;
  evaluate(script: string): Promise<unknown>;
  on(event: 'pageerror', listener: (error: Error) => void): void;
  screenshot(options: { type: 'png'; scale: 'device' }): Promise<Buffer>;
}
export interface Browser {
  newPage(options: { viewport: { width: number; height: number }; deviceScaleFactor: number }): Promise<Page>;
  close(): Promise<void>;
}
export interface Playwright {
  chromium: { launch(options: { args: string[] }): Promise<Browser> };
}

/** Whether a module is Playwright. */
function isPlaywright(value: unknown): value is Playwright {
  return typeof value === 'object' && value !== null && 'chromium' in value;
}

/** Playwright as installed beside this Node. */
export function playwright(): Playwright {
  const found: unknown = createRequire(path.resolve(process.execPath, '../../lib/node_modules/x'))('playwright');
  if (!isPlaywright(found)) {
    throw new Error('Playwright is not installed globally.');
  }
  return found;
}
