/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the connect dialog's first step lists (`connectionRows.ts`) and of the colors it
 * draws it in (`brandTiles.ts`), which run under Node with no page. The package has no test runner,
 * so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/connectionRows.test.ts --file /tmp/connection-rows-test.mjs --platform node
 * node /tmp/connection-rows-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Health } from '../lib/api';
import { adPlatforms, catalog } from '../lib/catalog';
import { adWaysFor } from './adConnect';
import { brandTile, CONNECT_BUTTONS } from './brandTiles';
import { connectionSections, type ConnectionRow, type Reach } from './connectionRows';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless two values are written the same as JSON.
 *
 * @param actual What the code gave.
 * @param wanted What it should give.
 * @param message What failed.
 * @throws Error Where they differ.
 */
function same(actual: unknown, wanted: unknown, message: string): void {
  const [one, two] = [JSON.stringify(actual), JSON.stringify(wanted)];
  if (one !== two) {
    throw new Error(`${message}: ${one}, not ${two}`);
  }
}

/** A server that connects every network and platform Moody has a step for. */
const HEALTH: Pick<Health, 'socials' | 'ads'> = {
  socials: {
    discord: ['webhook', 'oauth'],
    instagram: ['upload-post'],
    tiktok: ['upload-post'],
    youtube: ['upload-post'],
    x: ['upload-post'],
  },
  ads: { meta: ['pipeboard'], google: ['pipeboard'] },
};

/** A project with nothing connected, whose person can connect everything the server does. */
const OPEN: Reach = { health: HEALTH, adWays: adWaysFor(HEALTH, { ads_open: true }), socials: [], adAccounts: [] };

/**
 * Every row of every section.
 *
 * @param reach What they depend on.
 * @returns The rows, in order.
 */
function rows(reach: Reach): ConnectionRow[] {
  return connectionSections(reach).flatMap((section) => section.rows);
}

/**
 * The identifiers of the rows that have a button.
 *
 * @param reach What they depend on.
 * @returns The identifiers, sorted.
 */
function open(reach: Reach): string[] {
  return rows(reach)
    .filter((row) => row.action !== null)
    .map((row) => row.id)
    .sort();
}

/**
 * One row.
 *
 * @param reach What it depends on.
 * @param id Its identifier.
 * @returns The row.
 * @throws Error Where there is none.
 */
function row(reach: Reach, id: string): ConnectionRow {
  const found = rows(reach).find((one) => one.id === id);
  if (found === undefined) {
    throw new Error(`no row ${id}`);
  }
  return found;
}

/**
 * Reads a color's channels.
 *
 * @param hex The color, as `#rrggbb`.
 * @returns Its red, green, and blue, from 0 to 1.
 * @throws Error Where it is written another way.
 */
function channels(hex: string): number[] {
  if (!/^#[0-9a-f]{6}$/.test(hex)) {
    throw new Error(`${hex} is not a color`);
  }
  return [1, 3, 5].map((at) => Number.parseInt(hex.slice(at, at + 2), 16) / 255);
}

/**
 * A color's relative luminance, as WCAG 2 defines it.
 *
 * @param color Its channels.
 * @returns The luminance, from 0 to 1.
 */
function luminance(color: readonly number[]): number {
  const [red = 0, green = 0, blue = 0] = color.map((value) =>
    value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4,
  );
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

/**
 * The least contrast of words on a button, anywhere along its gradient.
 *
 * @param ink The words' color.
 * @param colors The button's colors, from left to right.
 * @returns The contrast ratio, from 1 to 21.
 */
function leastContrast(ink: string, colors: readonly string[]): number {
  const stops = colors.map(channels);
  const samples = stops.flatMap((from, at) => {
    const to = stops[at + 1] ?? from;
    return Array.from({ length: 20 }, (_, step) => from.map((value, channel) => value + ((to[channel] ?? value) - value) * (step / 20)));
  });
  const words = luminance(channels(ink));
  return Math.min(
    ...samples.map((sample) => {
      const under = luminance(sample);
      return (Math.max(words, under) + 0.05) / (Math.min(words, under) + 0.05);
    }),
  );
}

check('the sections are the socials, the ad platforms, analytics and commerce, and creative assets', () => {
  same(
    connectionSections(OPEN).map((section) => section.title),
    ['Socials', 'Ad platforms', 'Analytics and commerce', 'Creative assets'],
    'titles',
  );
});

check('the catalog’s networks and platforms are all listed, in its order, before what is only announced', () => {
  const [socials, ads] = connectionSections(OPEN);
  same(socials?.rows.map((one) => one.name), catalog.socials.map((one) => one.name), 'the networks');
  same(
    ads?.rows.map((one) => one.name),
    [
      ...adPlatforms.map((one) => one.name),
      'TikTok Ads',
      'LinkedIn Ads',
      'Pinterest Ads',
      'Snapchat Ads',
      'Reddit Ads',
      'Microsoft Ads',
      'Amazon Ads',
    ],
    'the platforms',
  );
});

check('only what the server connects has a button', () => {
  same(open(OPEN), ['discord', 'google', 'instagram', 'meta', 'tiktok', 'x', 'youtube'], 'every way on');
  same(
    open({ ...OPEN, health: { socials: { discord: ['webhook'] } }, adWays: { meta: ['pipeboard'] } }),
    ['discord', 'meta'],
    'a server with only a webhook and Meta Ads',
  );
});

check('a network the server does not connect is not here yet, and one the catalog announces is soon', () => {
  const closed: Reach = { ...OPEN, health: { socials: {} } };
  same([row(closed, 'instagram').waiting, row(closed, 'linkedin').waiting], ['Not here yet', 'Soon'], 'the words');
});

check('before the server answers, the catalog says which networks are open, and no ad platform is', () => {
  const unknown: Reach = { ...OPEN, health: null, adWays: adWaysFor(null, null) };
  same(open(unknown), ['discord', 'instagram', 'tiktok', 'x', 'youtube'], 'open');
});

check('ad platforms are soon for a person ads are not for, whatever the server connects', () => {
  const closed: Reach = { ...OPEN, adWays: adWaysFor(HEALTH, { ads_open: false }) };
  for (const id of ['meta', 'google']) {
    const { action, waiting, opensTab } = row(closed, id);
    same([action, waiting, opensTab], [null, 'Soon', false], id);
  }
});

check('what is only announced never has a button, even where the server names it', () => {
  const eager: Reach = { ...OPEN, health: { socials: { ...HEALTH.socials, linkedin: ['upload-post'] } } };
  same(open(eager), open(OPEN), 'no step connects it');
  for (const section of connectionSections(OPEN).slice(2)) {
    same(section.rows.map((one) => one.waiting), section.rows.map(() => 'Soon'), section.title);
  }
});

check('each button opens the service’s own step, and only an ad platform’s says it opens a tab', () => {
  same(row(OPEN, 'discord').action?.start, { step: 'discord', failed: false }, 'Discord');
  same(row(OPEN, 'x').action?.start, { step: 'hosted', network: 'x', reconnect: false }, 'X');
  same(row(OPEN, 'meta').action?.start, { step: 'ad', platform: 'meta', reconnect: false }, 'Meta Ads');
  same(
    rows(OPEN)
      .filter((one) => one.opensTab)
      .map((one) => one.id),
    ['meta', 'google'],
    'tabs',
  );
});

check('a service with accounts offers another, or a change where the project has only one', () => {
  const reach: Reach = {
    ...OPEN,
    socials: [{ network: 'discord' }, { network: 'discord' }, { network: 'instagram', needs_reconnect: false }],
    adAccounts: [{ platform: 'meta', needs_reconnect: false }],
  };
  same(
    ['discord', 'instagram', 'meta', 'google'].map((id) => [row(reach, id).connected, row(reach, id).action?.label]),
    [
      [2, 'Add another'],
      [1, 'Change account'],
      [1, 'Add another'],
      [0, 'Connect'],
    ],
    'counts and words',
  );
});

check('an account that needs signing in to again is reconnected from its row', () => {
  const reach: Reach = {
    ...OPEN,
    socials: [{ network: 'instagram', needs_reconnect: true }],
    adAccounts: [
      { platform: 'google', needs_reconnect: true },
      { platform: 'google', needs_reconnect: false },
    ],
  };
  same(row(reach, 'instagram').action?.start, { step: 'hosted', network: 'instagram', reconnect: true }, 'Instagram');
  same(row(reach, 'google').action, { service: 'google', label: 'Reconnect', start: { step: 'ad', platform: 'google', reconnect: true } }, 'Google Ads');
});

check('accounts connected while ads were open still count once they are not, without a button or a “Soon”', () => {
  const reach: Reach = { ...OPEN, adWays: {}, adAccounts: [{ platform: 'meta', needs_reconnect: false }] };
  const { connected, action, waiting } = row(reach, 'meta');
  same([connected, action, waiting], [1, null, null], 'Meta Ads');
});

check('no two rows share an identifier, and each has its brand’s tile and a line about it', () => {
  const all = rows(OPEN);
  same(new Set(all.map((one) => one.id)).size, all.length, 'identifiers');
  for (const one of all) {
    same([brandTile(one.mark) !== undefined, one.detail !== ''], [true, true], one.name);
  }
});

check('the words of every button read at 4.5:1 or better all along it', () => {
  for (const [service, { ink, colors }] of Object.entries(CONNECT_BUTTONS)) {
    const ratio = leastContrast(ink, colors);
    console.log(`  ${service}: ${ratio.toFixed(2)}:1`);
    if (ratio < 4.5) {
      throw new Error(`${service} reads at ${ratio.toFixed(2)}:1`);
    }
  }
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
