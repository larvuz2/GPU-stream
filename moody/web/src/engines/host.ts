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
 * has its own page and this module in that script's place. The apps do not all start alike, so
 * this does what the release's page does, as the site's build read it from that page and kept it
 * in the build's mark (`build.json`'s `boot`, `lib/engineBoot.ts`): import the program's loader,
 * have it compile the program, or compile the program here and hand it over compiled where the
 * release's page does (LightCraft, whose render workers take the compiled module from the
 * window), publish on the window what that page publishes, and start the program the way it does
 * (FilmCraft by an export called with its canvas's id, LightCraft by one called with a font the
 * page fetches, a Trunk build by initializing it). The loader, the program, and every file handed
 * to the program are asked for with the build's version, so a file the site serves as never
 * changing is fetched again when the pin moves.
 *
 * Where the release's page publishes the app's command interface itself and that interface has no
 * way to take a picture of the app (LightCraft's), the canvas keeps what it last drew, so the
 * studio can read its picture from the canvas at any moment (`browserEngine.ts`): a WebGL canvas
 * otherwise clears what it drew once it has been shown.
 *
 * Three things can go wrong, and each is said rather than left as a blank page. A program whose
 * GPU could not be started is loaded once more on WebGL, which the apps fall back to by a flag in
 * the address. A program that could not be loaded at all leaves its reason where the loading line
 * was. And a program that breaks after it ran (a trap in the WebAssembly, which stops it for good)
 * is covered by a notice with what it last said and a way to load it again. The last two are also
 * told to the page that frames this one ({@link EngineNotice}), which is the one that knows what
 * to do about the project.
 * @module
 */
import { BUILD_MARK, isEngineBoot, type BootArgument, type EngineBoot } from '../lib/engineBoot';
import { ENGINE_NOTICE, type EngineNotice } from '../lib/engineHost';
import { isRecord } from '../lib/narrow';

/** What a start that failed for want of a GPU says, in the words the program and the browser use. */
const GPU_FAILURE = /wgpu|webgpu|requestDevice|requestAdapter|GPUDevice|surface/i;

/** What the program writes to the console as it breaks. */
const PANIC = /panicked at|memory allocation of/;

/** What an error that ends the program says. */
const TRAP = /panicked at|unreachable|memory access out of bounds/;

/** A function the program's loader exports. */
type Export = (...given: unknown[]) => unknown;

/**
 * Whether a value can be called.
 *
 * Nothing can show what a function imported by address takes or gives, so this says only that
 * it is one; the loader's functions are called as the release's own page calls them.
 *
 * @param value The value.
 * @returns Whether it is a function.
 */
function isCallable(value: unknown): value is Export {
  return typeof value === 'function';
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
 * The address of a file beside the page, with the build's version.
 *
 * @param file The file's path beside the page.
 * @returns Its address.
 */
function besidePage(file: string): URL {
  return new URL(`${file}${suffix}`, location.href);
}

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

/**
 * Reads how the build starts from its mark.
 *
 * @returns The facts.
 * @throws Error where the mark cannot be read or does not say.
 */
async function bootOf(): Promise<EngineBoot> {
  const response = await fetch(besidePage(BUILD_MARK));
  const mark: unknown = response.ok ? await response.json() : null;
  if (!isRecord(mark) || !isEngineBoot(mark.boot)) {
    throw new Error(`The site holds no record of how this build of ${name} starts.`);
  }
  return mark.boot;
}

/**
 * Has the app's canvas keep what it last drew, for an app whose picture the studio reads from it.
 *
 * The program finds its context through the canvas's own `getContext`, so the canvas is given
 * one that asks a WebGL context to keep its drawing buffer and leaves every other request as it
 * was.
 *
 * @param canvas The canvas.
 */
function keepDrawing(canvas: HTMLCanvasElement): void {
  const getContext = canvas.getContext.bind(canvas);
  Object.defineProperty(canvas, 'getContext', {
    configurable: true,
    value: (kind: string, options?: unknown): RenderingContext | null =>
      getContext(kind, kind.startsWith('webgl') ? { ...(isRecord(options) ? options : {}), preserveDrawingBuffer: true } : options),
  });
}

/**
 * Fetches a file the program is handed as it starts, as the release's page does: its bytes, or
 * none where it cannot be fetched, which the program runs without.
 *
 * @param file The file's path beside the page.
 * @returns Its bytes.
 */
async function bytesOf(file: string): Promise<Uint8Array> {
  try {
    const response = await fetch(besidePage(file));
    return response.ok ? new Uint8Array(await response.arrayBuffer()) : new Uint8Array();
  } catch {
    return new Uint8Array();
  }
}

/**
 * Makes what the start export is passed.
 *
 * @param args What the release's page passes.
 * @returns The values, fetched where they are files.
 */
function argumentsOf(args: readonly BootArgument[]): Promise<unknown[]> {
  return Promise.all(args.map((arg) => ('text' in arg ? Promise.resolve(arg.text) : bytesOf(arg.file))));
}

/**
 * Loads the program and starts it as the release's page does.
 *
 * @param boot How the build starts.
 * @throws Error where the loader is not one, or the program does not load or start.
 */
async function load(boot: EngineBoot): Promise<void> {
  const canvas = document.getElementById(boot.canvas);
  if (!(canvas instanceof HTMLCanvasElement)) {
    throw new Error(`This page has no canvas ${boot.canvas} for ${name} to draw on.`);
  }
  if (boot.api !== null && !boot.api.exports.includes('screenshot')) {
    keepDrawing(canvas);
  }
  const imported: unknown = await import(/* @vite-ignore */ besidePage(boot.loader).href);
  if (!isRecord(imported) || !isCallable(imported.default)) {
    throw new Error(`${boot.loader} is not ${name}’s loader.`);
  }
  const exported = (key: string): Export => {
    const found = imported[key];
    if (!isCallable(found)) {
      throw new Error(`${boot.loader} has no ${key}, which ${name} starts with.`);
    }
    return found;
  };
  // Both are started at once, as the release's page starts them: the files handed to the program
  // are not waited for before the program is fetched.
  const handed = argumentsOf(boot.start?.args ?? []);
  const address = besidePage(boot.program);
  const program = boot.compile ? await WebAssembly.compileStreaming(fetch(address)) : address;
  if (program instanceof WebAssembly.Module && boot.module !== null) {
    Reflect.set(window, boot.module, program);
  }
  const wasm: unknown = await imported.default({ module_or_path: program });
  if (boot.bindings !== null) {
    Reflect.set(window, boot.bindings, imported);
  }
  if (boot.api !== null) {
    Reflect.set(window, boot.api.global, Object.fromEntries(boot.api.exports.map((key) => [key, exported(key)])));
  }
  if (boot.start !== null) {
    await exported(boot.start.export)(...(await handed));
  }
  if (boot.started !== null) {
    window.dispatchEvent(new CustomEvent(boot.started, { detail: { wasm } }));
  }
}

try {
  await load(await bootOf());
  running = true;
} catch (error) {
  const text = error instanceof Error ? (error.stack ?? error.message) : String(error);
  if (!params.has('webgl') && !params.has('cpu') && GPU_FAILURE.test(text)) {
    // The GPU was found and could not be started: once more, on WebGL.
    params.set('webgl', '');
    location.replace(`${location.pathname}?${params.toString().replace(/=(&|$)/g, '$1')}${location.hash}`);
  } else {
    const line = document.querySelector<HTMLElement>('[data-loading]');
    if (line !== null) {
      line.dataset.failed = 'true';
      line.textContent = `${name} could not start in this browser.\n${wordsOf(error)}`;
    }
    tell('failed', wordsOf(error));
  }
}
