/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Takes a snapshot of what is on offer before the site is built, so the prerendered pages quote
 * the plans the control plane sells now rather than the catalog's seed.
 *
 * Plans and their prices live in the control plane's database and change at run time, while the
 * public pages are written once at build time. This reads the control plane's public
 * `GET /v1/offers` (anonymous, the answer any visitor gets) and writes it to
 * `src/lib/offers.snapshot.json`, which git ignores; `src/lib/catalog.ts` reads each plan's monthly
 * list price and credits a week from it in place of `catalog.json`'s. Nothing time-limited reaches a page
 * from it: the pricing page renders the snapshot's monthly list prices and reads the live offers,
 * the promotion included, once it is open in a browser.
 *
 * The control plane is the one the build points the site at (`VITE_MOODY_API_URL`, from the
 * environment or Vite's `.env` files). A build without one, or one whose control plane cannot be
 * read now, removes any snapshot left from an earlier build, so the pages fall back to the catalog's
 * seed rather than quoting another deployment's or an old answer; the build itself goes on, since
 * the seed is a complete and honest price list. The answer is checked only for the fields the
 * catalog takes; `catalog.ts` checks the whole shape where it reads the file and ignores one it does
 * not understand.
 *
 * Run by `npm run build`; `npm run offers` runs it alone. Node runs the file as it is, with its types
 * stripped, as `scripts/engines.ts` is.
 * @module
 */
import { rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadEnv } from 'vite';
import { isNumber, isRecord, isString } from '../src/lib/narrow.ts';

/** The site's package, whose `.env` files name the control plane. */
const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/** Where the snapshot is written, beside the module that reads it. */
const SNAPSHOT = path.join(SITE, 'src', 'lib', 'offers.snapshot.json');

/** How long the control plane has to answer, in milliseconds. */
const TIMEOUT_MS = 15_000;

/**
 * Whether an answer carries what the catalog takes from it: plans with an id, a name, a blurb,
 * credits a week, and a monthly list price.
 *
 * @param value The parsed answer.
 * @returns `true` where every plan has those fields.
 */
function hasPlans(value: unknown): boolean {
  return (
    isRecord(value) &&
    Array.isArray(value.plans) &&
    value.plans.length > 0 &&
    value.plans.every(
      (plan: unknown) =>
        isRecord(plan) &&
        isString(plan.id) &&
        isString(plan.name) &&
        isString(plan.blurb) &&
        isNumber(plan.credits_per_week) &&
        isRecord(plan.prices) &&
        isRecord(plan.prices.month) &&
        isNumber(plan.prices.month.list_cents),
    )
  );
}

/**
 * Reads the control plane's offers.
 *
 * @param base The control plane's base URL, with no trailing slash.
 * @returns The answer, or a sentence saying why there is none.
 */
async function readOffers(base: string): Promise<{ body: unknown } | { failure: string }> {
  try {
    const response = await fetch(`${base}/v1/offers`, {
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!response.ok) {
      return { failure: `it answered with status ${response.status}` };
    }
    const body: unknown = await response.json();
    return hasPlans(body) ? { body } : { failure: 'its answer lists no plans this build can read' };
  } catch (error) {
    return { failure: error instanceof Error ? error.message : String(error) };
  }
}

/**
 * Writes the snapshot, or removes an old one where there is none to write.
 *
 * @returns Nothing; the build goes on either way.
 */
async function snapshot(): Promise<void> {
  const base = (loadEnv('production', SITE, 'VITE_').VITE_MOODY_API_URL ?? '').trim().replace(/\/+$/, '');
  if (base === '') {
    await rm(SNAPSHOT, { force: true });
    console.log('No control plane is set (VITE_MOODY_API_URL): the pages quote the catalog’s plans.');
    return;
  }
  const read = await readOffers(base);
  if ('failure' in read) {
    await rm(SNAPSHOT, { force: true });
    console.warn(`The offers were not read from ${base} (${read.failure}): the pages quote the catalog’s plans.`);
    return;
  }
  await writeFile(SNAPSHOT, `${JSON.stringify(read.body, null, 2)}\n`);
  console.log(`Wrote the offers of ${base} to ${path.relative(SITE, SNAPSHOT)}.`);
}

await snapshot();
