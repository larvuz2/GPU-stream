/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the tabs of Settings against a control plane, which run under Node with no page.
 *
 * The site is published before the control plane, so one that keeps no video or image model must
 * show neither the settings nor their tab. The package has no test runner, so the file runs as a
 * bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/settings/tabs.test.ts --file /tmp/tabs-test.mjs --platform node
 * node /tmp/tabs-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { catalog } from '../../lib/catalog';
import { settingsOn, settingsTabs } from './tabs';

/**
 * Throws where a check does not hold.
 *
 * @param holds Whether it does.
 * @param name What it holds, as a sentence.
 */
function expect(holds: boolean, name: string): void {
  if (!holds) {
    throw new Error(name);
  }
}

/**
 * The names of the tabs for an account's settings.
 *
 * @param values The settings the control plane keeps, or `undefined` before the account loads.
 * @returns The names.
 */
function names(values: Record<string, string> | undefined): string[] {
  return settingsTabs({ connected: true, limits: true, settings: true, values }).map((tab) => tab.name);
}

const models = { id: 'models', name: 'Models' };
const without = Object.fromEntries(
  catalog.settings.filter((setting) => setting.kind !== 'media_model').map((setting) => [setting.id, '']),
);
const kept = { ...without, video_model: '', image_model: '' };

expect(!names(without).includes('Models'), 'a control plane with neither model setting has no Models tab');
expect(settingsOn(models, without).length === 0, 'and offers neither setting');
expect(
  names(kept).indexOf('Models') === names(kept).indexOf('Memory') - 1,
  'the Models tab sits before Memory once the control plane keeps the settings',
);
expect(settingsOn(models, kept).length === 2, 'with both settings');
expect(names(undefined).includes('Models'), 'a tab is assumed until the account loads, so a link opens on it');

console.log('the tabs of Settings: every check passed');
