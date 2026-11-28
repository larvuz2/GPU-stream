/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Loads an app that runs in the browser into its page (`engines/<id>/index.html`).
 *
 * The app's release ships a page of its own that does this with a script written into the page.
 * The site's content policy lets a page run only scripts that are files of the site, so the site
 * has its own page and this module in that script's place. It does what a loader has to: import
 * the program's loader (`<id>_web.js`, beside the page), have it compile the program
 * (`<id>_web_bg.wasm`), and start it on the canvas whose id the program looks for
 * (`<id>_canvas`). Both files are asked for with the build's version, since the site serves them
 * as never changing.
 *
 * Three things can go wrong, and each is said rather than left as a blank page. A program whose
 * GPU could not be started is loaded once more on WebGL, which the app falls back to by a flag
 * in the address. A program that could not be loaded at all leaves its reason where the loading
 * line was. And a program that breaks after it ran (a trap in the WebAssembly, which stops it
 * for good) is covered by a notice with what it last said and a way to load it again. The last
 * two are also told to the page that frames this one ({@link EngineNotice}), which is the one
 * that knows what to do about the project.
 * @module
 */
import { ENGINE_NOTICE, type EngineNotice } from '../lib/engineHost';
import { isRecord } from '../lib/narrow';

/** What a start that failed for want of a GPU says, in the words the program and the browser use. */
const GPU_FAILURE = /wgpu|webgpu|requestDevice|requestAdapter|GPUDevice|surface/i;

/** What the program writes to the console as it breaks. */
const PANIC = /panicked at|memory allocation of/;

/** What an error that ends the program says. */
const TRAP = /panicked at|unreachable|memory access out of bounds/;

/** The program's loader, as far as this page calls it. */
interface Loader {
  /** Compiles the program from its file; what it gives is waited for. */
  init: (input: { module_or_path: URL }) => unknown;
  /** Starts the program on the canvas with this id; what it gives is waited for. */
  start: (canvas: string) => unknown;
}

/**
 * Whether a value can be called.
 *
 * Nothing can show what a function imported by address takes or gives, so this says only that
 * it is one; the loader's two functions are called as their documentation gives them.
 *
 * @param value The value.
 * @returns Whether it is a function.
 */
function isCallable(value: unknown): value is (...given: unknown[]) => unknown {
  return typeof value === 'function';
}

/**
 * Reads the module the program's loader is, by the two functions this page calls.
 *
 * @param module What the import gave.
 * @returns The loader, or `null` for a module that is not one.
 */
function loaderOf(module: unknown): Loader | null {
  if (!isRecord(module) || !isCallable(module.default) || !isCallable(module.start)) {
    return null;
  }
  const { default: init, start } = module;
  return { init: (input) => init(input), start: (canvas) => start(canvas) };
}

/**
 * Words an error for a person.
 *
 * @param error What was thrown.
 * @returns Its message, or itself as text.
 */
function wordsOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

const root = document.documentElement;
const app = root.dataset.app ?? '';
const name = root.dataset.name ?? app;
const params = new URLSearchParams(location.search);
const version = params.get('v') ?? '';
const suffix = version === '' ? '' : `?v=${encodeURIComponent(version)}`;

let running = false;
let lastPanic: string | null = null;

/**
 * Tells the page that frames this one, if one of the site's does.
 *
 * @param state What happened to the program.
 * @param error Why.
 */
function tell(state: EngineNotice['state'], error: string): void {
  if (window.parent !== window) {
    const notice: EngineNotice = { type: ENGINE_NOTICE, app, state, error };
    window.parent.postMessage(notice, location.origin);
  }
}

/**
 * Covers the program with the notice that it stopped.
 *
 * @param error What ended it.
 */
function stopped(error: unknown): void {
  const notice = document.getElementById('stopped');
  if (notice?.hidden !== true) {
    return;
  }
  const why = (lastPanic ?? wordsOf(error)).split('\n\nStack:')[0] ?? '';
  const line = document.getElementById('stopped-why');
  if (line !== null) {
    line.textContent = why;
  }
  notice.hidden = false;
  tell('stopped', why);
}

// The program reports a panic on the console before the trap that follows it, which says nothing.
const consoleError = console.error.bind(console);
console.error = (...given: unknown[]): void => {
  const text = given.map(String).join(' ');
  if (PANIC.test(text)) {
    lastPanic = text;
  }
  consoleError(...given);
};

/**
 * Whether an error is one that ends the program.
 *
 * @param error What was thrown or rejected.
 * @returns Whether it is a trap of the WebAssembly, or says what one says.
 */
function ends(error: unknown): boolean {
  return error instanceof WebAssembly.RuntimeError || TRAP.test(wordsOf(error));
}

window.addEventListener('error', (event) => {
  const error: unknown = event.error ?? event.message;
  if (running && ends(error)) {
    stopped(error);
  }
});
window.addEventListener('unhandledrejection', (event) => {
  const reason: unknown = event.reason;
  if (running && ends(reason)) {
    stopped(reason);
  }
});
document.getElementById('stopped-reload')?.addEventListener('click', () => {
  location.reload();
});

try {
  const address = new URL(`${app}_web.js${suffix}`, location.href).href;
  const imported: unknown = await import(/* @vite-ignore */ address);
  const loader = loaderOf(imported);
  if (loader === null) {
    throw new Error(`${app}_web.js is not ${name}’s loader.`);
  }
  await loader.init({ module_or_path: new URL(`${app}_web_bg.wasm${suffix}`, location.href) });
  await loader.start(`${app}_canvas`);
  running = true;
} catch (error) {
  const text = error instanceof Error ? (error.stack ?? error.message) : String(error);
  if (!params.has('webgl') && !params.has('cpu') && GPU_FAILURE.test(text)) {
    // The GPU was found and could not be started: once more, on WebGL.
    params.set('webgl', '');
    location.replace(`${location.pathname}?${params.toString().replace(/=(&|$)/g, '$1')}${location.hash}`);
  } else {
    const line = document.getElementById('loading');
    if (line !== null) {
      line.dataset.failed = 'true';
      line.textContent = `${name} could not start in this browser.\n${wordsOf(error)}`;
    }
    tell('failed', wordsOf(error));
  }
}
