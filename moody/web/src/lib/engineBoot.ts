/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the build of an app for the browser starts, as the release's own page starts it.
 *
 * Each app's release ships a page that loads its program with a script written into the page, and
 * the apps do not all start the same way. Some are built by wasm-bindgen alone, with fixed file
 * names, and start the program by calling an export of its loader with what the program needs
 * (FilmCraft passes the id of its canvas; LightCraft compiles the program itself, so its render
 * workers can share it, and passes the bytes of a font its page fetches). Others are built by
 * Trunk, with file names that carry a hash of the build, and start as the loader initializes
 * them, after which the page publishes the loader's exports and says the app started. One app's
 * page also publishes the app's command interface itself, from the loader's exports.
 *
 * The site cannot run that script (its content policy runs only scripts that are files of the
 * site), so its own page does the same work (`src/engines/host.ts`). It does it from these facts,
 * which the site's build reads out of the release's page when it fetches the build
 * (`scripts/engines.ts`) and keeps beside the program in the build's mark (`build.json`'s
 * `boot`), so the page acts on what the release says and not on names it assumes. A release whose
 * page the build cannot read this way fails the site's build rather than serving an app that
 * cannot start.
 * @module
 */
import { arrayOf, isBoolean, isRecord, isString, nullable, type Guard } from './narrow';

/**
 * What the page passes to the export that starts the program, one value per argument: a text as
 * it is, or the bytes of a file beside the page (empty bytes where the file cannot be fetched, as
 * the release's page does).
 */
export type BootArgument = { text: string } | { file: string };

/** The app's command interface where the release's page publishes it from the loader's exports. */
export interface BootApi {
  /** The name it is published under on the window. */
  global: string;
  /** The loader's exports it holds, each under its own name. */
  exports: string[];
}

/** The call that starts a program which does not start as it is initialized. */
export interface BootStart {
  /** The loader's export the page calls. */
  export: string;
  /** What it is passed. */
  args: BootArgument[];
}

/** How a build starts: the facts the site's page needs to do what the release's page does. */
export interface EngineBoot {
  /** The program's loader (wasm-bindgen's glue), by its path beside the page. */
  loader: string;
  /** The program, by its path beside the page. */
  program: string;
  /** The id of the canvas the program draws on, which the site's page has to have. */
  canvas: string;
  /**
   * Whether the page compiles the program itself and initializes the loader with the compiled
   * module, rather than handing the loader the program's address.
   */
  compile: boolean;
  /** The name the compiled module is published under on the window, for the program's workers; else `null`. */
  module: string | null;
  /** The loader's export that starts the program, with what it is passed; `null` for a program that starts as it is initialized. */
  start: BootStart | null;
  /** The name the loader's exports are published under on the window (Trunk's `wasmBindings`), or `null`. */
  bindings: string | null;
  /** The event dispatched on the window once the program started (Trunk's `TrunkApplicationStarted`), or `null`. */
  started: string | null;
  /** The command interface the page publishes, or `null` where the program installs its own. */
  api: BootApi | null;
}

/** Checks a value into a {@link BootArgument}. */
const isBootArgument: Guard<BootArgument> = (value): value is BootArgument =>
  isRecord(value) && (isString(value.text) || isString(value.file));

/** Checks a value into a {@link BootStart}. */
const isBootStart: Guard<BootStart> = (value): value is BootStart =>
  isRecord(value) && isString(value.export) && arrayOf(isBootArgument)(value.args);

/** Checks a value into a {@link BootApi}. */
const isBootApi: Guard<BootApi> = (value): value is BootApi =>
  isRecord(value) && isString(value.global) && arrayOf(isString)(value.exports);

/**
 * Checks a value into an {@link EngineBoot}, as the site's page reads it from the build's mark.
 *
 * @param value The value.
 * @returns Whether it is one.
 */
export function isEngineBoot(value: unknown): value is EngineBoot {
  return (
    isRecord(value) &&
    isString(value.loader) &&
    isString(value.program) &&
    isString(value.canvas) &&
    isBoolean(value.compile) &&
    nullable(isString)(value.module) &&
    nullable(isBootStart)(value.start) &&
    nullable(isString)(value.bindings) &&
    nullable(isString)(value.started) &&
    nullable(isBootApi)(value.api)
  );
}

/**
 * The file a fetched build is marked with, beside its program: the pin it was fetched for and, as
 * `boot`, how it starts. The build script names it too (`MARK` in `scripts/engines.ts`), since
 * Node runs that script without resolving this module.
 */
export const BUILD_MARK = 'build.json';
