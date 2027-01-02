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
import { ApiError, type Asset, type ControlPlane } from '../lib/api';
import { isRecord, isString } from '../lib/narrow';
import { BrowserEngine, type BrowserApp } from './browserEngine';
import { LocksStandIn } from './locksStandIn';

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

/** The engine opened last, for what a failure says. */
let current: BrowserEngine | null = null;

/** How much faster than a person’s the page’s clock runs. */
const SPEED = 20;
Date.now = () => 1_700_000_000_000 + performance.now() * SPEED;
const pause = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

/** Waits for a condition. */
async function until(done: () => boolean, what: string): Promise<void> {
  for (let tries = 0; !done(); tries += 1) {
    check(tries < 1000, `it did not come to ${what}: ${JSON.stringify(current?.snapshot())}`);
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
const shown = { visibilityState: 'visible', createElement: () => link };
Object.defineProperty(globalThis, 'document', { value: shown });
const locks = new LocksStandIn();
Object.defineProperty(globalThis, 'navigator', { value: { locks: locks.of('tab') } });

/** What the project keeps, and what the library is given. */
const stored = new Map<string, string>();
const library: Asset[] = [];
/** How long the library takes, and what it refuses with. */
let slowly = 0;
let full: string | null = null;
/** How long the project’s storage takes to take a file and to give one, whether it refuses, and whether it never answers. */
let storing = 0;
let giving = 0;
let down = false;
let silent = false;
const assetOf = (name: string): Asset => ({
  id: `asset-${library.length}`, section: 'Pages', name, tag: null, description: null, metadata: null, created_at: '', updated_at: '', media: [], thumbnail_url: null,
});
/** The control plane as one page reaches it: what its project stores is one for every page. */
const planeOf = (): object => ({
  browserReadFile: async (_project: string, _app: string, name: string): Promise<ArrayBuffer | null> => {
    await pause(giving);
    const text = stored.get(name);
    return text === undefined ? null : new TextEncoder().encode(text).buffer;
  },
  browserPutFile: async (_project: string, _app: string, name: string, file: Blob): Promise<void> => {
    const never = silent;
    const refuses = down;
    await pause(storing);
    if (never) {
      await new Promise(() => undefined);
    }
    if (refuses) {
      throw new ApiError(503, 'The project could not be reached');
    }
    stored.set(name, await file.text());
  },
  browserState: () => Promise.resolve(),
  browserClaim: () => Promise.resolve(true),
  browserResult: (_project: string, _request: string, _client: string, result: unknown) => {
    answers.push(result);
    return Promise.resolve();
  },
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
});
const plane = planeOf();
/** What the agent was answered. */
const answers: unknown[] = [];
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
  engine: BrowserEngine;
  private readonly window: Record<string, unknown>;
  private readonly app: BrowserApp;
  private readonly id: string;
  /** Whether its saves say that they make a file the document. */
  private readonly says: boolean;
  /** Whether it sends the page no message, and is asked for everything (VectorCraft). */
  private readonly speechless: boolean;

  constructor(id: string, project: string, { says, tells, silent: speechless = false }: { says: boolean; tells: boolean; silent?: boolean }, client: object = plane) {
    this.id = id;
    this.says = says;
    const api: Record<string, unknown> = {
      request: (method: string, params: unknown) => Promise.resolve(this.answer(method, isRecord(params) ? params : {})),
      files: () => [...this.files.keys()].map((path) => ({ path })),
      readFile: (path: string) => Promise.resolve(new TextEncoder().encode(this.files.get(path) ?? '')),
      ...(tells ? { docInspect: () => Promise.resolve({ title: 'x', path: this.path, dirty: this.dirty }) } : {}),
      ...(speechless
        ? {
            openFile: (name: string, bytes: Uint8Array) => {
              this.opened.push(name);
              this.text = new TextDecoder().decode(bytes);
              this.path = name;
              return true;
            },
            captureDownloads: () => undefined,
          }
        : {}),
    };
    this.speechless = speechless;
    this.window = {
      [id]: api,
      postMessage: (message: unknown) => {
        if (isRecord(message)) {
          this.hear(message);
        }
      },
    };
    this.app = { id, name: id, version: '1', status: 'available', tagline: '', accent: '', disciplines: [], source: '', browser: { version: '1', sha256: '', project } };
    this.engine = this.meet(client);
  }

  /** The page’s engine of the app, as the person comes to the project’s page. */
  meet(client: object = plane): BrowserEngine {
    if (!isPlane(client)) {
      throw new Error('the stand-in is not there');
    }
    this.engine = new BrowserEngine(this.app, 'project', client);
    this.engine.rename('My film');
    this.engine.connect(false);
    return this.engine;
  }

  private hear(message: Record<string, unknown>): void {
    this.heard.push(message);
    if (message.type === `${this.id}:open` && isString(message.name) && message.bytes instanceof ArrayBuffer) {
      this.opened.push(message.name);
      this.text = new TextDecoder().decode(message.bytes);
      this.files.set(`/projects/${message.name}`, this.text);
      if (this.says) {
        // FilmCraft takes what it is given as saved there; the others take it as a document of no file.
        this.path = `/projects/${message.name}`;
      }
    }
    if (message.type === `${this.id}:brought` && message.added === true && message.error === null) {
      this.page = null;
    }
  }

  private answer(method: string, params: Record<string, unknown>): unknown {
    if (method === 'engine.commands') {
      return { commands: [{ id: 'file.save' }, { id: 'file.saveAs' }] };
    }
    if (method === 'ui.inspect') {
      // Answered as it draws next, which is when it says what has changed.
      if (!this.speechless && this.dirty) {
        this.post({ type: `${this.id}:dirty`, dirty: true });
      }
      return {};
    }
    const given = isRecord(params.params) && isString(params.params.path) ? params.params.path : null;
    const path = given ?? this.path ?? '/projects/Untitled.ambient';
    if (this.speechless) {
      this.files.set(path.replace(/^.*\//, ''), this.text);
      this.path = path;
      this.dirty = false;
      return { path };
    }
    this.save(path);
    return {};
  }

  /** Opens it, and waits until it runs with what the project holds. */
  async open(): Promise<void> {
    await this.load();
    await until(() => this.engine.snapshot().phase === 'ready', 'run');
  }

  /** Opens it, and has the program say that it runs. */
  async load(): Promise<void> {
    current = this.engine;
    this.opened = [];
    this.text = '';
    this.path = null;
    const frame: unknown = { contentWindow: this.window, addEventListener: () => undefined, removeEventListener: () => undefined };
    this.engine.attach(isFrame(frame) ? frame : null);
    this.engine.start();
    await until(() => this.engine.snapshot().phase === 'loading', 'load');
    if (!this.speechless) {
      this.post({ type: `${this.id}:ready`, appVersion: '1' });
    }
  }

  /** Tells the page something, which hears it once the app is done with what it does, as of any window’s message. */
  post(data: Record<string, unknown>): void {
    void Promise.resolve().then(() => {
      for (const { hear } of listeners.filter(({ type }) => type === 'message')) {
        hear({ source: this.window, origin, data });
      }
    });
  }

  /** Works on what is open, and says so unless it is too early for that. */
  edit(text: string, says = true): void {
    this.text = text;
    this.dirty = true;
    if (!says || this.speechless) {
      return;
    }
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

/** Why a closing was refused, or `null` where it was not. */
const closing = (stand: Stand): Promise<string | null> =>
  stand.engine.stop().then(
    () => null,
    (failure: unknown) => (failure instanceof Error ? failure.message : 'unknown'),
  );

// What the app saves before it was given the project is the empty one it starts with.
await room.engine.stop();
giving = 40;
await room.load();
room.hand('Untitled.ambient', '', true);
room.hand('My film.ambient', '', true);
room.post({ type: 'scoreroom:add', name: 'Nothing.html' });
await until(() => room.engine.snapshot().phase === 'ready', 'run');
giving = 0;
await pause(50);
check(stored.get('Untitled.ambient') === 'three strokes' && !stored.has('My film.ambient') && room.text === 'three strokes' && library.length === 0, 'a save while the project is being opened replaces nothing');

// A change the app has not told of yet, and one made as the engine closes.
room.edit('a moment ago', false);
check((await closing(room)) === null && stored.get('Untitled.ambient') === 'a moment ago', 'a change is asked for as the engine closes');
await room.open();

// A page the library does not take, or is slow to.
full = 'The library is full';
room.edit('with a page');
room.page = 'Creation.html';
room.save('/projects/Untitled.ambient');
await until(() => room.heard.some((one) => one.type === 'scoreroom:brought'), 'an answer');
const refused = room.heard.find((one) => one.type === 'scoreroom:brought');
check(refused?.added === true && refused.name === 'Creation.html' && String(refused.error).includes('full'), 'the app is told which file was not kept, and why');
check(asksToLeave(), 'leaving the page then asks first');
check((await closing(room))?.includes('Creation.html') === true && room.engine.snapshot().phase === 'ready', 'and the engine is not closed without it');
full = null;
slowly = 150;
const ended = closing(room);
check(room.engine.snapshot().closing === 'saving' && room.engine.snapshot().busy === null, 'closing says at once that it saves, and nothing of the agent');
check((await ended) === null && manifest().media.join() === 'Creation.html', 'closing asks for it again, and waits until it is there');
slowly = 0;
await room.open();
check(!asksToLeave() && manifest().document === 'Untitled.ambient', 'nothing is left to ask about');

// A storage that is slow, or refuses, keeps the engine open with the only copy.
storing = 700;
room.edit('slow');
const from = performance.now();
const why = await closing(room);
check(why?.includes('kept open') === true && performance.now() - from < 680, `closing waits so long and no longer: ${String(why)}`);
check(room.engine.snapshot().phase === 'ready' && room.engine.snapshot().closing === 'kept' && room.engine.snapshot().saveError !== null, 'the engine is still open, and says why');
check(asksToLeave(), 'and the tab is still worth staying in');
await until(() => !room.engine.snapshot().storing, 'store it');
check(stored.get('Untitled.ambient') === 'slow' && room.engine.snapshot().closing === null && room.engine.snapshot().saveError === null, 'once it is stored there is nothing to decide');
storing = 0;
down = true;
room.edit('while the connection was gone');
check((await closing(room))?.includes('could not be reached') === true && room.engine.snapshot().held === 'Untitled.ambient', 'a project that is refused is held, with why');
const taken = downloads.length;
room.engine.takeHeld();
check(downloads.length === taken + 1 && downloads.at(-1) === 'Untitled.ambient', 'the person can take it as a file');
const agents = answers.length;
room.engine.handle({ request: 'r1', app: 'scoreroom', op: 'close' });
await until(() => answers.length > agents, 'an answer to the agent');
check(JSON.stringify(answers.at(-1)).includes('kept open') && room.engine.snapshot().phase === 'ready', 'the agent cannot close it either');
down = false;
check((await closing(room)) === null && stored.get('Untitled.ambient') === 'while the connection was gone', 'trying again stores it, and closes');
await room.open();
down = true;
room.edit('unwanted');
await closing(room);
await room.engine.discard();
down = false;
check(room.engine.snapshot().phase === 'closed' && !asksToLeave(), 'closing without saving is the person’s to choose');
await room.open();
check(room.text === 'while the connection was gone', 'and gives the version before');

// A file still on its way to the library as the person closes without saving.
slowly = 250;
room.page = 'Picture.html';
room.save('/projects/Untitled.ambient');
await pause(20);
await room.engine.discard();
room.page = null;
await pause(400);
slowly = 0;
check(manifest().document === 'Untitled.ambient' && !manifest().media.includes('Picture.html') && !asksToLeave(), `what arrives after that changes nothing: ${JSON.stringify(manifest())}`);
await room.open();
check(room.text === 'while the connection was gone', 'and the project opens as it was');

// The project is saved in another browser while this one could not store its own.
for (const mine of [true, false]) {
  const theirs = `theirs, ${mine ? 'not wanted' : 'wanted'}`;
  down = true;
  room.edit('mine');
  room.save('/projects/Untitled.ambient');
  await until(() => room.engine.snapshot().saveError !== null, 'refuse it');
  stored.set('Untitled.ambient', theirs);
  down = false;
  room.engine.retry();
  await until(() => room.engine.snapshot().changed, 'see theirs');
  check(stored.get('Untitled.ambient') === theirs && room.engine.snapshot().held === 'Untitled.ambient' && asksToLeave(), 'theirs stays, and this one is held');
  check((await closing(room))?.includes('somewhere else') === true && room.engine.snapshot().phase === 'ready', 'closing says so, and does not lose it');
  if (mine) {
    room.engine.keepMine();
    await until(() => !room.engine.snapshot().storing, 'store it');
    check(stored.get('Untitled.ambient') === 'mine' && !room.engine.snapshot().changed && room.engine.snapshot().closing === null, 'the person puts theirs over it');
  } else {
    await room.engine.openNewer();
    await room.load();
    await until(() => room.engine.snapshot().phase === 'ready', 'open');
    check(room.text === theirs && !asksToLeave() && room.engine.snapshot().saveError === null, 'or opens the one stored since');
  }
}

// The same, found as the person comes back to a project they left with something held.
down = true;
room.edit('mine, left');
room.save('/projects/Untitled.ambient');
await until(() => room.engine.snapshot().saveError !== null, 'refuse it');
room.engine.dispose();
stored.set('Untitled.ambient', 'theirs, meanwhile');
down = false;
room.meet();
await room.load();
await until(() => room.engine.snapshot().phase === 'failed', 'be refused');
check(room.engine.snapshot().changed && room.engine.snapshot().held === 'Untitled.ambient' && stored.get('Untitled.ambient') === 'theirs, meanwhile', 'neither is opened unasked');
await room.engine.openNewer();
await room.load();
await until(() => room.engine.snapshot().phase === 'ready', 'open');
check(room.text === 'theirs, meanwhile' && !room.engine.snapshot().changed, 'the person opens the one stored since');

// A store that is never answered ends by itself.
silent = true;
room.edit('into nothing');
room.save('/projects/Untitled.ambient');
await pause(50);
silent = false;
room.edit('after it');
room.save('/projects/Untitled.ambient');
await until(() => stored.get('Untitled.ambient') === 'after it', 'the newest stored');

// The person leaves the project’s page while it is stored, and comes back.
storing = 300;
room.edit('left behind');
room.save('/projects/Untitled.ambient');
await pause(20);
room.edit('never saved');
await pause(5);
room.engine.dispose();
check(asksToLeave(), 'leaving the site asks also from another page of it');
room.meet();
await room.open();
check(room.text === 'left behind' && room.engine.snapshot().lost?.includes('not saved') === true, `the next engine has what the one before saved, and says what it had not: ${room.text}`);
room.engine.noted();
await until(() => !room.engine.snapshot().storing, 'store it');
storing = 0;
await room.engine.stop();
room.engine.dispose();

// Another tab takes the engine over during the first save.
stored.clear();
const one = new Stand('shared', 'ambient', { says: false, tells: true }, planeOf());
await one.open();
storing = 150;
one.edit('the first save');
one.save('/projects/Untitled.ambient');
await pause(20);
const other = new Stand('shared', 'ambient', { says: false, tells: true }, planeOf());
other.engine.takeOver();
await until(() => one.engine.snapshot().phase === 'elsewhere', 'taken over');
await other.open();
check(other.text === 'the first save' && manifest().document === 'Untitled.ambient', `the tab that took it over opens what was being saved: ${other.text}`);
storing = 0;
down = true;
other.edit('stuck');
other.save('/projects/Untitled.ambient');
one.engine.takeOver();
await one.load();
await until(() => one.engine.snapshot().phase === 'failed', 'refused');
check(one.engine.snapshot().error?.includes('Another tab') === true && other.engine.snapshot().held !== null, 'where that tab cannot store it, nothing older is opened, and it is held there');
down = false;
other.engine.retry();
await until(() => !other.engine.snapshot().storing, 'store it');
await one.open();
check(one.text === 'stuck', 'once it is stored it opens');
await one.engine.stop();
one.engine.dispose();
other.engine.dispose();

// An app that says of no save that it makes a file the document (CADCraft).
stored.clear();
downloads.length = 0;
const cad = new Stand('cadcraft', 'dxf', { says: false, tells: true });
await cad.open();
cad.edit('a plan');
cad.hand('detail.dxf', 'a part of it', false);
await until(() => downloads.length === 1, 'a download');
check(downloads.join() === 'detail.dxf' && manifest().document === undefined, 'an export with the project’s own ending is the person’s, and not the document');
storing = 100;
cad.save('plan.dxf');
await pause(20);
cad.path = 'plan-2.dxf';
cad.hand('plan-2.dxf', 'a second plan', false);
await pause(5);
// Another drawing is brought to the front while the first is still being stored.
cad.path = 'notes.dxf';
await cad.engine.stop();
storing = 0;
check(manifest().document === 'plan-2.dxf' && stored.get('plan-2.dxf') === 'a second plan' && downloads.length === 1, `its Save is the document, by the name last saved under: ${JSON.stringify(manifest())}`);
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
await film.open();
film.post({ type: 'filmcraft:dirty', dirty: false });
await pause(5);
film.edit('a cut as it closes', false);
check((await closing(film)) === null && stored.get('first.fcproj') === 'a cut as it closes', 'a change it has not reported yet is waited for');
film.engine.dispose();

// An app that is asked for everything (VectorCraft).
stored.clear();
const vector = new Stand('vectorcraft', 'vectorcraft', { says: false, tells: true, silent: true });
await vector.open();
vector.edit('a drawing');
silent = true;
const since = performance.now();
check((await closing(vector)) !== null && performance.now() - since < 680 && vector.engine.snapshot().phase === 'ready', 'closing it waits no longer than for any other');
silent = false;
await vector.engine.discard();
await vector.open();
vector.edit('a drawing');
shown.visibilityState = 'hidden';
check((await closing(vector))?.includes('in front') === true, 'a tab in the background cannot save, and is not closed over it');
shown.visibilityState = 'visible';
check((await closing(vector)) === null && stored.get('My film.vectorcraft') === 'a drawing', 'in front it can');
await vector.open();
storing = 300;
vector.edit('saved by itself');
await until(() => vector.engine.snapshot().storing, 'save by itself');
await pause(20);
vector.engine.dispose();
vector.meet();
await vector.open();
check(vector.text === 'saved by itself' && vector.engine.snapshot().lost === null, `what it saved as the person left is there, and not said to be lost: ${String(vector.engine.snapshot().lost)}`);
storing = 0;
await vector.engine.stop();
vector.engine.dispose();
