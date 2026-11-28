/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What passes between the studio page and the page an app runs in when it runs in the browser.
 *
 * Such an app is framed from the site's own origin (`/engines/<id>/`, `engines/<id>/index.html`)
 * with `?host=parent`, which turns on the app's own bridge for a page that hosts it: the Craft
 * apps' shared contract, plain window messages whose `type` starts with the app's identifier.
 * The app says `<id>:ready` once it runs and listens, `<id>:save` with each file it would
 * otherwise have the browser download (a saved project, an export), `<id>:dirty` when unsaved
 * changes appear or go, and `<id>:failed` when it could not start; the host sends `<id>:open`
 * with a file, which opens as a project where its name says it is one and is imported as media
 * otherwise. {@link hostMessage} reads what the app sent and {@link openMessage} writes what it
 * is sent, so the names live here and nowhere else.
 *
 * The page the app runs in is the site's own, and has one message of its own
 * ({@link EngineNotice}): the program could not be loaded, or stopped after it ran, which the
 * app cannot say for itself.
 *
 * Both directions are posted to the site's own origin alone and believed only from the framed
 * window, so no other page can stand in for either side.
 * @module
 */
import type { BrowserBuild, CatalogApp } from './catalog';
import { isBoolean, isRecord, isString } from './narrow';

/** The `type` of the message the app's page sends about the program itself. */
export const ENGINE_NOTICE = 'moody:engine';

/** The app's page says the program could not be loaded, or stopped after it ran. */
export interface EngineNotice {
  /** What marks the message. */
  type: typeof ENGINE_NOTICE;
  /** The app's identifier. */
  app: string;
  /** `failed` for a program that never ran, `stopped` for one that ran and then broke. */
  state: 'failed' | 'stopped';
  /** What went wrong, in the program's or the browser's words. */
  error: string;
}

/** What the app, or its page, told the studio page. */
export type HostMessage =
  | { kind: 'ready'; version: string }
  | { kind: 'save'; name: string; saveAs: boolean; bytes: ArrayBuffer }
  | { kind: 'dirty'; dirty: boolean }
  | { kind: 'failed'; error: string }
  | { kind: 'stopped'; error: string };

/**
 * Reads a message from the framed page as one of the app's, or of its page's.
 *
 * @param app The app's identifier.
 * @param data What the message carries.
 * @returns What it says, or `null` for anything else.
 */
export function hostMessage(app: string, data: unknown): HostMessage | null {
  if (!isRecord(data) || !isString(data.type)) {
    return null;
  }
  if (data.type === ENGINE_NOTICE) {
    return data.app === app && (data.state === 'failed' || data.state === 'stopped') && isString(data.error)
      ? { kind: data.state, error: data.error }
      : null;
  }
  switch (data.type) {
    case `${app}:ready`:
      return { kind: 'ready', version: isString(data.appVersion) ? data.appVersion : '' };
    case `${app}:save`:
      return isString(data.name) && data.bytes instanceof ArrayBuffer
        ? { kind: 'save', name: data.name, saveAs: data.saveAs === true, bytes: data.bytes }
        : null;
    case `${app}:dirty`:
      return isBoolean(data.dirty) ? { kind: 'dirty', dirty: data.dirty } : null;
    case `${app}:failed`:
      return { kind: 'failed', error: isString(data.error) ? data.error : 'It could not start.' };
    default:
      return null;
  }
}

/**
 * Writes the message that hands the app a file.
 *
 * @param app The app's identifier.
 * @param name The file's name: a project where the app's own ending says so, else media.
 * @param bytes The file.
 * @returns The message, for the framed window.
 */
export function openMessage(app: string, name: string, bytes: ArrayBuffer): Record<string, unknown> {
  return { type: `${app}:open`, name, bytes };
}

/**
 * The address of the page an app runs in, framed by a page that hosts it.
 *
 * The build's version rides in the address so that the program's files, which the site serves
 * as never changing, are fetched again when the pin moves.
 *
 * @param app The app's identifier.
 * @param build The pin of its build.
 * @returns The address, from the site's root.
 */
export function enginePage(app: string, build: BrowserBuild): string {
  return `/engines/${app}/?host=parent&v=${encodeURIComponent(build.version)}`;
}

/**
 * The parameter of the studio's address that names the app a tab was opened to run: the Screen's
 * "open in a new tab" for an app in the browser opens the studio itself there, on the same project,
 * with this set.
 */
export const ENGINE_PARAMETER = 'engine';

/**
 * Reads the app the address says this tab was opened to run.
 *
 * @returns The app's identifier, or `null`.
 */
export function engineInAddress(): string | null {
  return new URLSearchParams(window.location.search).get(ENGINE_PARAMETER);
}

/**
 * The apps that can run in the browser.
 *
 * @param apps The catalog's apps.
 * @returns Those with a build for it.
 */
export function browserApps(apps: readonly CatalogApp[]): CatalogApp[] {
  return apps.filter((app) => app.browser !== undefined);
}
