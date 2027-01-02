/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that an engine in the tab loses no saved work (`browserEngine.ts`), over stand-ins for the
 * page, the control plane’s storage, and an app of each way of saving there is (`npm test -- studio/browserEngine`). A failure throws.
 * @module
 */
import type { Asset, ControlPlane } from '../lib/api';
import { isRecord, isString } from '../lib/narrow';
import { BrowserEngine, type BrowserApp } from './browserEngine';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/** How much faster than a person’s the page’s clock runs. */
const SPEED = 20;
const pause = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

/** Waits for a condition. */
async function until(done: () => boolean, what: string): Promise<void> {
  for (let tries = 0; !done(); tries += 1) {
    check(tries < 1000, `it did not come to ${what}`);
    await pause(5);
  }
}

const origin = 'https://studio.test';
const downloads: string[] = [];
const listeners: { type: string; hear: (event: unknown) => void }[] = [];
const page = {
  addEventListener: (type: string, hear: (event: unknown) => void) => listeners.push({ type, hear }),
  removeEventListener: (type: string, hear: (event: unknown) => void) => {
    listeners.splice(0, listeners.length, ...listeners.filter((one) => one.type !== type || one.hear !== hear));
  },
  setTimeout: (work: () => void, ms: number) => setTimeout(work, ms / SPEED),
  clearTimeout: (timer: ReturnType<typeof setTimeout>) => {
    clearTimeout(timer);
  },
  setInterval: (work: () => void, ms: number) => setInterval(work, ms / SPEED),
  clearInterval: (timer: ReturnType<typeof setInterval>) => {
    clearInterval(timer);
  },
};
const link = { href: '', download: '', click: () => downloads.push(link.download) };
Object.defineProperty(globalThis, 'window', { value: page });
Object.defineProperty(globalThis, 'location', { value: { origin } });
Object.defineProperty(globalThis, 'document', { value: { visibilityState: 'visible', createElement: () => link } });

/** What the project keeps, and what the library is given. */
const stored = new Map<string, string>();
const library: Asset[] = [];
/** How long the library takes, and what it refuses with. */
let slowly = 0;
let full: string | null = null;
let down = false;
const assetOf = (name: string): Asset => ({
  id: `asset-${library.length}`, section: 'Pages', name, tag: null, description: null, metadata: null, created_at: '', updated_at: '', media: [], thumbnail_url: null,
});
const plane = {
  browserReadFile: (_project: string, _app: string, name: string): Promise<ArrayBuffer | null> => {
    const text = stored.get(name);
    return Promise.resolve(text === undefined ? null : new TextEncoder().encode(text).buffer);
  },
  browserPutFile: async (_project: string, _app: string, name: string, file: Blob): Promise<void> => {
    if (down) {
      throw new Error('The project could not be reached');
    }
    stored.set(name, await file.text());
  },
  browserState: () => Promise.resolve(),
  getLibrary: () => Promise.resolve({ assets: library }),
  attach: async (_project: string, file: File): Promise<Asset> => {
    await pause(slowly);
    if (full !== null) {
      throw new Error(full);
    }
    const asset = assetOf(file.name);
    library.push(asset);
    return asset;
  },
};
const isPlane = (value: unknown): value is ControlPlane => isRecord(value) && 'attach' in value;
const isFrame = (value: unknown): value is HTMLIFrameElement => isRecord(value) && 'contentWindow' in value;

/** The project as the next opening finds it. */
const manifest = (): { document: unknown; media: string[] } => {
  const kept: unknown = JSON.parse(stored.get('manifest.json') ?? '{}');
  const media: unknown[] = isRecord(kept) && Array.isArray(kept.media) ? kept.media : [];
  return { document: isRecord(kept) ? kept.document : null, media: media.map((one) => (isRecord(one) ? String(one.name) : '')) };
};

/** An app in its frame, which speaks as the Craft apps do. */
class Stand {
  /** What is open: its text, the path it was saved at, and whether it changed since. */
  text = '';
  path: string | null = null;
  dirty = false;
  /** What it was given since it loaded. */
  opened: string[] = [];
  readonly heard: Record<string, unknown>[] = [];
  /** A page of its own the piece uses, which the studio is asked to keep at each save until it says it has it. */
  page: string | null = null;
  private readonly files = new Map<string, string>();
  readonly engine: BrowserEngine;
  private readonly window: Record<string, unknown>;
  private readonly id: string;
  /** Whether its saves say that they make a file the document. */
  private readonly says: boolean;

  constructor(id: string, project: string, { says, tells }: { says: boolean; tells: boolean }) {
    this.id = id;
    this.says = says;
    const api: Record<string, unknown> = {
      request: (method: string, params: unknown) => Promise.resolve(this.answer(method, isRecord(params) ? params : {})),
      files: () => [...this.files.keys()].map((path) => ({ path })),
      readFile: (path: string) => Promise.resolve(new TextEncoder().encode(this.files.get(path) ?? '')),
      ...(tells ? { docInspect: () => Promise.resolve({ title: 'x', path: this.path, dirty: this.dirty }) } : {}),
    };
    this.window = {
      [id]: api,
      postMessage: (message: unknown) => {
        if (isRecord(message)) {
          this.hear(message);
        }
      },
    };
    const app: BrowserApp = { id, name: id, version: '1', status: 'available', tagline: '', accent: '', disciplines: [], source: '', browser: { version: '1', sha256: '', project } };
    const client: unknown = plane;
    if (!isPlane(client)) {
      throw new Error('the stand-in is not there');
    }
    this.engine = new BrowserEngine(app, 'project', client);
    this.engine.rename('My film');
    this.engine.connect(false);
  }

  private hear(message: Record<string, unknown>): void {
    this.heard.push(message);
    if (message.type === `${this.id}:open` && isString(message.name) && message.bytes instanceof ArrayBuffer) {
      this.opened.push(message.name);
      this.text = new TextDecoder().decode(message.bytes);
      this.files.set(`/projects/${message.name}`, this.text);
    }
    if (message.type === `${this.id}:brought` && message.added === true && message.error === null) {
      this.page = null;
    }
  }

  private answer(method: string, params: Record<string, unknown>): unknown {
    if (method === 'engine.commands') {
      return { commands: [{ id: 'file.save' }, { id: 'file.saveAs' }] };
    }
    const given = isRecord(params.params) && isString(params.params.path) ? params.params.path : null;
    this.save(given ?? this.path ?? '/projects/Untitled.ambient');
    return {};
  }

  /** Opens it, and waits until it runs with what the project holds. */
  async open(): Promise<void> {
    this.opened = [];
    this.text = '';
    this.path = null;
    const frame: unknown = { contentWindow: this.window, addEventListener: () => undefined, removeEventListener: () => undefined };
    this.engine.attach(isFrame(frame) ? frame : null);
    this.engine.start();
    await until(() => this.engine.snapshot().phase === 'loading', 'load');
    this.post({ type: `${this.id}:ready`, appVersion: '1' });
    await until(() => this.engine.snapshot().phase === 'ready', 'run');
  }

  post(data: Record<string, unknown>): void {
    for (const { hear } of listeners.filter(({ type }) => type === 'message')) {
      hear({ source: this.window, origin, data });
    }
  }

  /** Works on what is open. */
  edit(text: string): void {
    this.text = text;
    this.dirty = true;
    this.post({ type: `${this.id}:dirty`, dirty: true });
  }

  /** Hands a file to the page that hosts it. */
  hand(name: string, text: string, saveAs: boolean): void {
    this.post({ type: `${this.id}:save`, name, saveAs, bytes: new TextEncoder().encode(text).buffer });
  }

  /** Its own Save, whoever presses it. */
  save(path: string): void {
    const name = path.replace(/^.*\//, '');
    if (this.page !== null) {
      this.files.set(`/files/${this.page}`, '<p>page');
      this.post({ type: `${this.id}:add`, name: this.page });
    }
    this.hand(name, this.text, this.says && this.path !== path);
    this.path = path;
    this.dirty = false;
    this.post({ type: `${this.id}:dirty`, dirty: false });
  }
}

/** Whether leaving the page now is asked about first. */
const asksToLeave = (): boolean => {
  let asked = false;
  for (const { hear } of listeners.filter(({ type }) => type === 'beforeunload')) {
    hear({ preventDefault: () => (asked = true) });
  }
  return asked;
};

// The first save of a piece, pressed in the app or sent by the agent, before the page saved it for anyone.
const room = new Stand('scoreroom', 'ambient', { says: false, tells: true });
await room.open();
room.edit('three strokes');
room.save('/projects/Untitled.ambient');
await room.engine.stop();
check(manifest().document === 'Untitled.ambient' && downloads.length === 0, `a first save is the project’s document: ${JSON.stringify(manifest())}, ${downloads.join()}`);
await room.open();
check(room.text === 'three strokes' && room.opened.join() === 'Untitled.ambient', 'which the next opening gives back');

// A page the library does not take, or is slow to.
full = 'The library is full';
room.edit('with a page');
room.page = 'Creation.html';
room.save('/projects/Untitled.ambient');
await until(() => room.heard.some((one) => one.type === 'scoreroom:brought'), 'an answer');
const refused = room.heard.find((one) => one.type === 'scoreroom:brought');
check(refused?.added === true && refused.name === 'Creation.html' && String(refused.error).includes('full'), 'the app is told which file was not kept, and why');
check(asksToLeave(), 'leaving the page then asks first');
full = null;
slowly = 150;
await room.engine.stop();
check(manifest().media.join() === 'Creation.html', 'closing asks for it again, and waits until it is there');
slowly = 0;
await room.open();
check(!asksToLeave() && manifest().document === 'Untitled.ambient', 'nothing is left to ask about');

// An upload that does not end keeps nobody: it goes on, and the next opening has what it brought.
slowly = 1500;
room.edit('with another');
room.page = 'Second.html';
room.save('/projects/Untitled.ambient');
const began = Date.now();
await room.engine.stop();
check(Date.now() - began < 1400 && room.engine.snapshot().phase === 'closed', `closing waits so long and no longer: ${Date.now() - began} ms`);
check(asksToLeave(), 'and the tab is still worth staying in');
await room.open();
slowly = 0;
check(manifest().media.includes('Second.html') && manifest().document === 'Untitled.ambient' && room.text === 'with another', `what was still on its way is there when it opens again: ${JSON.stringify(manifest())}`);

// A project that could not be stored is not saved, whatever the app says.
down = true;
room.edit('while the connection was gone');
room.save('/projects/Untitled.ambient');
await until(() => room.engine.snapshot().saveError !== null, 'a failure on screen');
check(asksToLeave(), 'a project that is not stored is asked about');
down = false;
await room.engine.stop();
check(stored.get('Untitled.ambient') === 'while the connection was gone', 'and stored as the engine closes');
room.engine.dispose();

// An app that says of no save that it makes a file the document (CADCraft).
stored.clear();
const cad = new Stand('cadcraft', 'dxf', { says: false, tells: true });
await cad.open();
cad.edit('a plan');
cad.hand('detail.dxf', 'a part of it', false);
await until(() => downloads.length === 1, 'a download');
check(downloads.join() === 'detail.dxf' && manifest().document === undefined, 'an export with the project’s own ending is the person’s, and not the document');
cad.save('plan.dxf');
await until(() => manifest().document === 'plan.dxf', 'its first save stored');
cad.save('plan-2.dxf');
await cad.engine.stop();
check(manifest().document === 'plan-2.dxf' && stored.get('plan-2.dxf') === 'a plan' && downloads.length === 1, `its Save is the document, by the name last saved under: ${JSON.stringify(manifest())}`);
cad.engine.dispose();

// An app that does say it, and describes no document (FilmCraft).
stored.clear();
const film = new Stand('filmcraft', 'fcproj', { says: true, tells: false });
await film.open();
film.edit('a cut');
film.hand('copy.fcproj', 'a cut', false);
await until(() => downloads.length === 2, 'a download');
check(manifest().document === undefined, 'a copy it says is none is not the document');
film.save('/projects/first.fcproj');
await film.engine.stop();
check(manifest().document === 'first.fcproj' && stored.get('first.fcproj') === 'a cut', 'its first Save is');
film.engine.dispose();
