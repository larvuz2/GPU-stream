/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * An engine that runs in the person's own tab: the app itself in a frame of the page, on their
 * own computer, in place of a machine in the cloud that streams it.
 *
 * {@link BrowserEngine} is everything about one such engine that is not drawing: it holds the
 * engine's life, hands the app the project's files and keeps what the app saves, and carries
 * out what the agent asks of it. The Screen draws the frame (`BrowserFrame.tsx`) and gives it
 * here; nothing here touches React.
 *
 * **One tab runs it.** Two tabs on one project would each run the app, each save over the other,
 * and each answer the agent. So the engine is held under a lock the browser keeps across tabs
 * (Web Locks): a tab that finds it held says the app is open elsewhere, and taking it over
 * there steals the lock, which ends the engine in the tab that had it. A browser without such
 * locks runs the engine unguarded, as the only tab would.
 *
 * **The project's files live with the project, not in the tab.** The app is started with its
 * own bridge for a hosting page on (`lib/engineHost.ts`), in which it restores nothing of an
 * earlier visit and hands every file it would download to the page. So on `ready` the engine is
 * given what the project holds ({@link Manifest}): each file of the library the project uses,
 * and then the saved project itself, in that order, because a project opened before its media is
 * there marks it missing and a second copy of it is imported beside the first. Every project
 * the app saves is stored with the project in the control plane's storage; unsaved changes are
 * saved for the person a few seconds after they appear, since the tab keeps nothing; and a file
 * the person exported is handed to them as the download it would have been. Media the person
 * adds from their own computer is not stored: the app reads it where it is, and asks for it
 * again after a reload.
 *
 * **The agent reaches it through the project's log.** The agent runs on a server and the app
 * only here, so what it asks arrives as an event (`BrowserRequest`) and the answer goes back
 * through the control plane. A request is taken before it is carried out (`browserClaim`), so
 * of any number of pages on the project exactly one does it, and a page takes only what it can
 * do: one that holds the engine, or, for a request to open it, one that could. Requests are
 * carried out one after another.
 *
 * **It only runs while the tab is in front.** A browser gives a tab in the background no frames,
 * and the app does its work between frames, so a command sent then is never answered. A request
 * that arrives while the tab is hidden is answered at once with that reason, and one that
 * outlasts its time is answered with it too, rather than leaving the agent to wait out a
 * silence.
 * @module
 */
import {
  ApiError,
  browserEngineId,
  BROWSER_TIER,
  type Asset,
  type BrowserRequest,
  type BrowserResult,
  type ControlPlane,
  type Session,
} from '../lib/api';
import type { BrowserBuild, CatalogApp } from '../lib/catalog';
import { hostMessage, openMessage } from '../lib/engineHost';
import { arrayOf, isRecord, isString, nullable, type Guard } from '../lib/narrow';

/** An app of the catalog that has a build for the browser. */
export type BrowserApp = CatalogApp & { browser: BrowserBuild };

/**
 * Where an engine in the tab is in its life: not open, coming up (the program loading, then the
 * project's files going in), running, broken, or open in another tab of this browser.
 */
export type EnginePhase = 'closed' | 'loading' | 'ready' | 'failed' | 'elsewhere';

/** What the page shows of an engine in the tab. */
export interface EngineSnapshot {
  /** Where the engine is in its life. */
  phase: EnginePhase;
  /** Why it broke, for one that did; else `null`. */
  error: string | null;
  /** When it was started, as an ISO 8601 time, or `null` while it is not open. */
  since: string | null;
  /** What it is doing at the agent's request right now, in a few words, or `null`. */
  busy: string | null;
  /** Whether the app holds changes that are not saved to the project yet. */
  dirty: boolean;
  /** Why the last save to the project did not go through, or `null` when it did. */
  saveError: string | null;
}

/** What a project keeps of an app in the tab, beside the files themselves. */
interface Manifest {
  /** The name of the saved project file the app opens, or `null` before the first save. */
  document: string | null;
  /** The library files the project uses, each by its name in the app and the entry it is the newest file of. */
  media: { name: string; asset: string }[];
}

/** The name the manifest is stored under. */
const MANIFEST = 'manifest.json';

/** The app's command interface, as far as the page calls it (`window.<app id>` in its frame). */
interface CraftApi {
  /** Calls a method of the app's control protocol; what it gives is waited for. */
  request: (method: string, params: Record<string, unknown>) => unknown;
  /** Takes a picture of the app's canvas; what it gives is waited for. */
  screenshot: (params: Record<string, unknown>) => unknown;
  /** Lists the app's own file table. */
  files: () => unknown;
  /** Reads a file of that table; what it gives is waited for. */
  readFile: (path: string) => unknown;
  /** Fetches an address and imports what it serves; what it gives is waited for. */
  importUrl: (url: string, name: string) => unknown;
  /** Says what the app runs on. */
  info: () => unknown;
}

/** How long a request may take once taken, by what it asks, in milliseconds. */
const OP_LIMIT_MS: Readonly<Record<BrowserRequest['op'], number>> = {
  open: 110_000,
  close: 12_000,
  call: 110_000,
  screenshot: 25_000,
  read: 110_000,
  import: 280_000,
};

/** How long the program may take to load and say it is ready. */
const LOAD_LIMIT_MS = 100_000;

/** How long a file handed to the app may take to appear in its file table. */
const FILE_LIMIT_MS = 30_000;

/** How often the app's file table is read while a file is awaited. */
const FILE_POLL_MS = 150;

/** How long changes stay unsaved before they are saved for the person. */
const AUTOSAVE_MS = 5000;

/** How long a save asked of the app may take to reach the page. */
const SAVE_LIMIT_MS = 15_000;

/** How many times a lock found held is asked for again, and how long apart, before the engine is said to be elsewhere. */
const HOLD_TRIES = 3;
const HOLD_RETRY_MS = 200;

/** How long a file the agent had the app write is taken for the agent's when the app hands it over. */
const AGENT_FILE_MS = 600_000;

/** What a request is told when the tab is not in front. */
const HIDDEN =
  'The person’s Moody tab is in the background, where the browser gives the app no frames and it cannot work. ' +
  'Ask them to bring the tab to the front, or use the cloud engine.';

/** Checks a value into a {@link Manifest}. */
const isManifest: Guard<Manifest> = (value): value is Manifest =>
  isRecord(value) &&
  nullable(isString)(value.document) &&
  arrayOf(
    (entry): entry is Manifest['media'][number] => isRecord(entry) && isString(entry.name) && isString(entry.asset),
  )(value.media);

/**
 * Whether a value can be called.
 *
 * Nothing can show what a function of another window's program takes or gives, so this says
 * only that it is one; the app's interface is called as its documentation gives it, and what it
 * answers is checked where it is used.
 *
 * @param value The value.
 * @returns Whether it is a function.
 */
function isCallable(value: unknown): value is (...given: unknown[]) => unknown {
  return typeof value === 'function';
}

/**
 * Reads the app's command interface out of its frame.
 *
 * @param frame The frame.
 * @param app The app's identifier, which is also the name of its interface on the window.
 * @returns The interface, or `null` while the program has not put it there.
 */
function apiOf(frame: HTMLIFrameElement, app: string): CraftApi | null {
  const found: unknown = frame.contentWindow === null ? undefined : Reflect.get(frame.contentWindow, app);
  if (
    !isRecord(found) ||
    !isCallable(found.request) ||
    !isCallable(found.screenshot) ||
    !isCallable(found.files) ||
    !isCallable(found.readFile) ||
    !isCallable(found.importUrl) ||
    !isCallable(found.info)
  ) {
    return null;
  }
  const { request, screenshot, files, readFile, importUrl, info } = found;
  return {
    request: (method, params) => request(method, params),
    screenshot: (params) => screenshot(params),
    files: () => files(),
    readFile: (path) => readFile(path),
    importUrl: (url, name) => importUrl(url, name),
    info: () => info(),
  };
}

/**
 * The last part of a path.
 *
 * @param path The path.
 * @returns What follows its last slash.
 */
function baseName(path: string): string {
  return path.slice(path.lastIndexOf('/') + 1);
}

/**
 * Words what went wrong for the agent or the person.
 *
 * An error the app threw is one of its own window's, which this window's `Error` does not
 * recognize, so it is read by its message rather than by what it is an instance of.
 *
 * @param failure What was thrown.
 * @returns Its message.
 */
function wordsOf(failure: unknown): string {
  return isRecord(failure) && isString(failure.message) ? failure.message : String(failure);
}

/**
 * Waits.
 *
 * @param milliseconds How long.
 * @returns A promise that resolves then.
 */
function pause(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

/**
 * Bounds how long a piece of work may take.
 *
 * @param work The work.
 * @param milliseconds Its limit.
 * @param late What the error says when the limit passes first.
 * @returns What the work gave.
 * @throws Error with `late` when it did not finish in time; the work's own error otherwise.
 */
async function within<T>(work: Promise<T>, milliseconds: number, late: string): Promise<T> {
  let timer = 0;
  const limit = new Promise<never>((_, reject) => {
    timer = window.setTimeout(() => {
      reject(new Error(late));
    }, milliseconds);
  });
  try {
    return await Promise.race([work, limit]);
  } finally {
    window.clearTimeout(timer);
  }
}

/** One engine in the tab: an app of one project. */
export class BrowserEngine {
  /** The app. */
  readonly app: BrowserApp;

  private readonly projectId: string;
  /** The project's name as the page last gave it, which a first save is named by. */
  private projectName = '';
  private readonly client: ControlPlane;
  /** What tells this page's requests from another page's. */
  private readonly clientId = crypto.randomUUID();
  private readonly listeners = new Set<() => void>();
  private state: EngineSnapshot = {
    phase: 'closed',
    error: null,
    since: null,
    busy: null,
    dirty: false,
    saveError: null,
  };
  private frame: HTMLIFrameElement | null = null;
  private manifest: Manifest = { document: null, media: [] };
  /** Ends the hold on the lock, while this tab holds it. */
  private release: (() => void) | null = null;
  /** The requests still to carry out, the oldest first, and whether one is being carried out. */
  private readonly queue: BrowserRequest[] = [];
  private working = false;
  /** Whether a request is being carried out, so what the app saves meanwhile is the agent's, not a download. */
  private forAgent = false;
  /** The names of files the agent had the app write, each with when it stops being taken for the agent's. */
  private readonly agentFiles = new Map<string, number>();
  private autosave = 0;
  /** Those waiting for the app to say it is ready, or to hand over a saved project. */
  private readyWaiters: ((failure: string | null) => void)[] = [];
  private saveWaiters: (() => void)[] = [];
  private disposed = false;
  /** How many times the lock has been asked for, which tells the newest asking from an older one. */
  private holds = 0;

  /**
   * Makes the engine, closed and listening to nothing until {@link connect}.
   *
   * @param app The app.
   * @param projectId The project the engine is one of.
   * @param client The control plane.
   */
  constructor(app: BrowserApp, projectId: string, client: ControlPlane) {
    this.app = app;
    this.projectId = projectId;
    this.client = client;
  }

  /**
   * Takes the project's name, at first and whenever the person changes it.
   *
   * @param name The name.
   */
  rename(name: string): void {
    this.projectName = name;
  }

  /**
   * Starts listening to the page, when the page takes the engine up, and opens the engine where
   * this tab had it open before a reload, or was opened to take it over.
   *
   * @param takeOver Whether the tab was opened to have the engine, from the tab that had it.
   */
  connect(takeOver: boolean): void {
    this.disposed = false;
    window.addEventListener('message', this.onMessage);
    window.addEventListener('beforeunload', this.onLeave);
    if (takeOver) {
      this.takeOver();
    } else if (remembered(this.memory)) {
      this.start();
    }
  }

  /** The engine's identifier, the same the agent names it by. */
  get id(): string {
    return browserEngineId(this.app.id);
  }

  /**
   * Follows the engine.
   *
   * @param listener Called whenever what {@link snapshot} gives changed.
   * @returns What stops following.
   */
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /**
   * What the page shows of the engine now.
   *
   * @returns The same object until something changes.
   */
  snapshot = (): EngineSnapshot => this.state;

  /**
   * The engine as one of the project's engines, for everything that lists and shows them.
   *
   * @returns A session with the browser's tier, or `null` while the engine is not open.
   */
  session(): Session | null {
    const { phase, since, error } = this.state;
    if (phase === 'closed' || since === null) {
      return null;
    }
    return {
      id: this.id,
      app: this.app.id,
      tier: BROWSER_TIER,
      region: 'auto',
      status: phase === 'ready' ? 'running' : phase === 'loading' ? 'starting' : 'failed',
      created_at: since,
      started_at: phase === 'ready' ? since : null,
      ended_at: null,
      end_reason: error,
      credits_used: 0,
      queue_position: null,
      project_id: this.projectId,
    };
  }

  /** Opens the engine in this tab, unless it is open here already or in another tab. */
  start(): void {
    if (this.state.phase === 'loading' || this.state.phase === 'ready') {
      return;
    }
    void this.hold(false);
  }

  /** Opens the engine in this tab, taking it from the tab that has it. */
  takeOver(): void {
    void this.hold(true);
  }

  /**
   * Saves what is unsaved to the project now, before something that would lose it.
   *
   * @returns A promise that resolves once the project has it, or at once where nothing is unsaved.
   */
  async saveNow(): Promise<void> {
    if (this.state.phase === 'ready' && this.state.dirty) {
      await this.save();
    }
  }

  /**
   * Closes the engine: what is unsaved is saved to the project first, then the app is let go.
   *
   * @returns A promise that resolves once it is closed.
   */
  async stop(): Promise<void> {
    if (this.state.phase === 'ready' && this.state.dirty) {
      await this.save().catch(() => {
        // The save's own failure is on screen (`saveError`); closing goes on.
      });
    }
    this.close(null);
    await this.client.browserState(this.projectId, this.app.id, 'closed').catch(() => {
      // The agent finds out when it next asks: a request no page takes says the same.
    });
  }

  /**
   * Takes the frame the Screen drew for the engine, or learns that it is gone.
   *
   * @param frame The frame, or `null`.
   */
  attach = (frame: HTMLIFrameElement | null): void => {
    this.frame = frame;
  };

  /**
   * Takes in a request of the agent's that just arrived.
   *
   * @param request The request.
   */
  handle(request: BrowserRequest): void {
    if (request.app !== this.app.id || this.disposed) {
      return;
    }
    this.queue.push(request);
    void this.work();
  }

  /** Lets everything go, when the page leaves the project. */
  dispose(): void {
    this.disposed = true;
    if (this.state.phase === 'loading' || this.state.phase === 'ready') {
      void this.client.browserState(this.projectId, this.app.id, 'closed').catch(() => {
        // The agent finds out when it next asks.
      });
    }
    this.close(null);
    window.removeEventListener('message', this.onMessage);
    window.removeEventListener('beforeunload', this.onLeave);
  }

  /**
   * Changes what the page shows and tells those following.
   *
   * @param changes What changed.
   */
  private set(changes: Partial<EngineSnapshot>): void {
    this.state = { ...this.state, ...changes };
    for (const listener of this.listeners) {
      listener();
    }
  }

  /**
   * Whether an asking for the lock is still the newest, on an engine the page still has.
   *
   * @param hold The asking's number.
   * @returns Whether what it finds still says something of the engine.
   */
  private newest(hold: number): boolean {
    return hold === this.holds && !this.disposed;
  }

  /** The name the engine is locked under across the tabs of this browser. */
  private get lockName(): string {
    return `moody-engine:${this.projectId}:${this.app.id}`;
  }

  /** The key under which this tab remembers, across a reload, that it had the engine open. */
  private get memory(): string {
    return `moody.engine.${this.projectId}.${this.app.id}`;
  }

  /**
   * Takes the lock and opens the engine under it.
   *
   * A lock found held is asked for again a few times before the engine is said to be elsewhere:
   * the holder may be this very tab letting go of it, a moment after closing the engine.
   *
   * @param steal Whether to take the lock from the tab that holds it.
   * @param tries How many times the lock was found held already.
   */
  private async hold(steal: boolean, tries = 0): Promise<void> {
    if (!('locks' in navigator)) {
      this.open();
      return;
    }
    // A hold that ends after a later one began says nothing of the engine as it is now.
    this.holds += 1;
    const hold = this.holds;
    try {
      const taken = await navigator.locks.request(
        this.lockName,
        steal ? { steal: true } : { ifAvailable: true },
        async (lock): Promise<boolean> => {
          if (lock === null || !this.newest(hold)) {
            return lock !== null;
          }
          this.open();
          await new Promise<void>((resolve) => {
            this.release = resolve;
          });
          return true;
        },
      );
      if (!taken && this.newest(hold)) {
        if (tries < HOLD_TRIES) {
          await pause(HOLD_RETRY_MS);
          if (this.newest(hold)) {
            await this.hold(false, tries + 1);
          }
        } else {
          this.close(null, 'elsewhere');
        }
      }
    } catch (failure) {
      if (hold !== this.holds) {
        return;
      }
      this.release = null;
      if (isRecord(failure) && failure.name === 'AbortError') {
        // Another tab took the engine over: this one lets it go without touching what that tab now saves.
        this.close(null, 'elsewhere');
      } else if (this.state.phase !== 'loading' && this.state.phase !== 'ready') {
        // The browser keeps no locks for this page: the engine runs unguarded.
        this.open();
      }
    }
  }

  /** Begins the engine's life in this tab: the Screen draws its frame, and the program loads. */
  private open(): void {
    remember(this.memory, true);
    this.manifest = { document: null, media: [] };
    this.set({
      phase: 'loading',
      error: null,
      since: new Date().toISOString(),
      busy: null,
      dirty: false,
      saveError: null,
    });
    const started = this.state.since;
    window.setTimeout(() => {
      if (this.state.phase === 'loading' && this.state.since === started) {
        this.fail(`${this.app.name} did not start in time. It may still be downloading: try again.`);
      }
    }, LOAD_LIMIT_MS);
  }

  /**
   * Ends the engine in this tab.
   *
   * @param error Why, for one that broke; `null` for one that was closed.
   * @param phase Where that leaves it.
   */
  private close(error: string | null, phase: EnginePhase = error === null ? 'closed' : 'failed'): void {
    // A reload opens the engine again only where the person had it open here and did not close it.
    if (!this.disposed) {
      remember(this.memory, false);
    }
    window.clearTimeout(this.autosave);
    this.release?.();
    this.release = null;
    const waiting = this.readyWaiters;
    this.readyWaiters = [];
    this.set({ phase, error, since: phase === 'failed' ? this.state.since : null, busy: null, dirty: false });
    const why =
      error ??
      (phase === 'elsewhere'
        ? `${this.app.name} is open in another tab of the person’s browser.`
        : `${this.app.name} was closed.`);
    for (const waiter of waiting) {
      waiter(why);
    }
  }

  /**
   * Ends the engine because it broke, and says so to the control plane.
   *
   * @param error Why.
   */
  private fail(error: string): void {
    this.close(error);
    void this.client.browserState(this.projectId, this.app.id, 'failed', error.slice(0, 500)).catch(() => {
      // The agent finds out when it next asks.
    });
  }

  /** Asks before the page is left with changes the project does not have yet. */
  private readonly onLeave = (event: BeforeUnloadEvent): void => {
    if (this.state.phase === 'ready' && this.state.dirty) {
      event.preventDefault();
    }
  };

  /** Takes in what the framed page said, and nothing any other window did. */
  private readonly onMessage = (event: MessageEvent<unknown>): void => {
    const framed = this.frame?.contentWindow ?? null;
    if (framed === null || event.source !== framed || event.origin !== location.origin) {
      return;
    }
    const message = hostMessage(this.app.id, event.data);
    if (message === null || (this.state.phase !== 'loading' && this.state.phase !== 'ready')) {
      return;
    }
    switch (message.kind) {
      case 'ready':
        // Said again by a program that loaded itself anew: it holds nothing, so it is given the project again.
        if (this.state.phase === 'ready') {
          this.set({ phase: 'loading', dirty: false });
        }
        void this.restore();
        break;
      case 'save':
        void this.keep(message.name, message.saveAs, message.bytes);
        break;
      case 'dirty':
        this.set({ dirty: message.dirty });
        window.clearTimeout(this.autosave);
        if (message.dirty && this.state.phase === 'ready') {
          this.autosave = window.setTimeout(() => {
            void this.save().catch(() => {
              // The save's own failure is on screen (`saveError`).
            });
          }, AUTOSAVE_MS);
        }
        break;
      case 'failed':
      case 'stopped':
        this.fail(
          message.kind === 'failed'
            ? `${this.app.name} could not start in this browser: ${message.error}`
            : `${this.app.name} stopped working: ${message.error} Start it again: the project opens as it was last saved.`,
        );
        break;
    }
  };

  /**
   * Reads a file the project keeps for the app.
   *
   * @param name The file's name.
   * @returns The file, or `null` where the project keeps none of that name.
   */
  private read(name: string): Promise<ArrayBuffer | null> {
    return this.client.browserReadFile(this.projectId, this.app.id, name);
  }

  /**
   * Hands the app a file and waits until its file table lists it.
   *
   * @param name The file's name.
   * @param bytes The file.
   * @throws Error where the app does not list the file in time.
   */
  private async give(name: string, bytes: ArrayBuffer): Promise<void> {
    const target = this.frame?.contentWindow ?? null;
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (target === null || api === null) {
      throw new Error(`${this.app.name} is not on screen.`);
    }
    target.postMessage(openMessage(this.app.id, name, bytes), location.origin);
    const deadline = Date.now() + FILE_LIMIT_MS;
    for (;;) {
      const listed: unknown = api.files();
      if (Array.isArray(listed) && listed.some((file) => isRecord(file) && isString(file.path) && baseName(file.path) === name)) {
        return;
      }
      if (Date.now() > deadline) {
        throw new Error(`${this.app.name} did not take ${name}.`);
      }
      await pause(FILE_POLL_MS);
    }
  }

  /**
   * Whether the engine is still coming up as it was at a moment: not closed, broken, or opened anew since.
   *
   * @param started When the opening being asked about began, as the engine's `since`.
   * @returns Whether that opening is still under way.
   */
  private loading(started: string | null): boolean {
    return this.state.phase === 'loading' && this.state.since === started;
  }

  /** Gives the app what the project holds, once the program says it is ready: its media, then its project. */
  private async restore(): Promise<void> {
    const started = this.state.since;
    try {
      const kept = await this.read(MANIFEST);
      const manifest: unknown = kept === null ? null : JSON.parse(new TextDecoder().decode(kept));
      this.manifest = isManifest(manifest) ? manifest : { document: null, media: [] };
      const stored = this.manifest.document === null ? null : await this.read(this.manifest.document);
      if (this.manifest.document !== null && stored !== null) {
        const assets = this.manifest.media.length === 0 ? [] : (await this.client.getLibrary(this.projectId)).assets;
        for (const media of this.manifest.media) {
          const file = newestFile(assets, media.asset);
          if (file === null) {
            // The entry left the library: the app shows the media as missing, which it is.
            continue;
          }
          const response = await fetch(file.url);
          if (response.ok) {
            await this.give(media.name, await response.arrayBuffer());
          }
        }
        await this.give(this.manifest.document, stored);
      }
    } catch (failure) {
      if (this.state.since === started) {
        this.fail(`${this.app.name} could not open the project’s files: ${wordsOf(failure)}`);
      }
      return;
    }
    if (!this.loading(started)) {
      return;
    }
    // Said before anyone waiting is told: the agent's request to open is answered once the engine is ready, and what
    // the control plane knows of the engine has to say so by then, or the agent's next look at its engines misses it.
    await this.client.browserState(this.projectId, this.app.id, 'ready').catch(() => {
      // The agent finds out when it next asks.
    });
    if (!this.loading(started)) {
      return;
    }
    this.set({ phase: 'ready', dirty: false });
    const waiting = this.readyWaiters;
    this.readyWaiters = [];
    for (const waiter of waiting) {
      waiter(null);
    }
  }

  /**
   * Keeps a file the app handed over: a project is stored with the project; anything else is the
   * agent's to read while it works, and the person's download otherwise.
   *
   * @param name The file's name.
   * @param saveAs Whether the file becomes the project the app's next save writes.
   * @param bytes The file.
   */
  private async keep(name: string, saveAs: boolean, bytes: ArrayBuffer): Promise<void> {
    const project = saveAs || name === this.manifest.document;
    if (!project) {
      const untilAgents = this.agentFiles.get(name) ?? 0;
      this.agentFiles.delete(name);
      if (!this.forAgent && Date.now() > untilAgents) {
        download(name, bytes);
      }
      return;
    }
    try {
      await this.client.browserPutFile(this.projectId, this.app.id, name, new Blob([bytes]));
      if (this.manifest.document !== name) {
        this.manifest = { ...this.manifest, document: name };
        await this.writeManifest();
      }
      this.set({ saveError: null });
    } catch (failure) {
      this.set({ saveError: failure instanceof ApiError ? failure.message : wordsOf(failure) });
    }
    const waiting = this.saveWaiters;
    this.saveWaiters = [];
    for (const waiter of waiting) {
      waiter();
    }
  }

  /** Stores the manifest with the project. */
  private async writeManifest(): Promise<void> {
    await this.client.browserPutFile(
      this.projectId,
      this.app.id,
      MANIFEST,
      new Blob([JSON.stringify(this.manifest)], { type: 'application/json' }),
    );
  }

  /**
   * Has the app save its project, and waits until the project has it.
   *
   * @throws Error where the app does not save in time.
   */
  private async save(): Promise<void> {
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (api === null || this.state.phase !== 'ready' || document.visibilityState === 'hidden') {
      return;
    }
    const handed = new Promise<void>((resolve) => {
      this.saveWaiters.push(resolve);
    });
    // A project that was never saved has no name of its own yet: it takes the Moody project's.
    const command =
      this.manifest.document === null
        ? { command: 'file.saveAs', params: { path: `/projects/${fileName(this.projectName)}.fcproj` } }
        : { command: 'file.save', params: {} };
    await within(
      Promise.resolve(api.request('engine.execute', command)),
      SAVE_LIMIT_MS,
      `${this.app.name} did not save in time.`,
    );
    await within(handed, SAVE_LIMIT_MS, `${this.app.name} did not hand its project over in time.`);
  }

  /** Carries out the requests waiting, one after another. */
  private async work(): Promise<void> {
    if (this.working) {
      return;
    }
    this.working = true;
    try {
      for (let request = this.queue.shift(); request !== undefined; request = this.queue.shift()) {
        await this.answer(request);
      }
    } finally {
      this.working = false;
    }
  }

  /**
   * Whether this page is the one to answer a request: it holds the engine, or no tab does.
   *
   * @returns `false` while another tab of this browser holds it.
   */
  private async mine(): Promise<boolean> {
    if (this.state.phase === 'loading' || this.state.phase === 'ready') {
      return true;
    }
    if (!('locks' in navigator)) {
      return true;
    }
    const held = await navigator.locks.query();
    return !(held.held ?? []).some((lock) => lock.name === this.lockName);
  }

  /**
   * Takes one request and answers it.
   *
   * @param request The request.
   */
  private async answer(request: BrowserRequest): Promise<void> {
    let result: BrowserResult;
    try {
      if (!(await this.mine()) || !(await this.client.browserClaim(this.projectId, request.request, this.clientId))) {
        return;
      }
    } catch {
      // Not taken: the agent hears that no page answered, which is what happened.
      return;
    }
    this.forAgent = true;
    this.set({ busy: describe(request) });
    try {
      if (document.visibilityState === 'hidden' && request.op !== 'close') {
        throw new Error(HIDDEN);
      }
      result = await within(
        this.carryOut(request),
        OP_LIMIT_MS[request.op],
        document.visibilityState === 'hidden' ? HIDDEN : `${this.app.name} did not answer in time.`,
      );
    } catch (failure) {
      result = { ok: false, error: wordsOf(failure).slice(0, 500) };
    } finally {
      this.forAgent = false;
      this.set({ busy: null });
    }
    await this.client.browserResult(this.projectId, request.request, this.clientId, result).catch(async (failure: unknown) => {
      // An answer the control plane will not keep (too large, say) is still an answer: why it was not kept.
      await this.client
        .browserResult(this.projectId, request.request, this.clientId, { ok: false, error: wordsOf(failure).slice(0, 500) })
        .catch(() => {
          // The agent hears that the page did not answer in time.
        });
    });
  }

  /**
   * Does what a request asks.
   *
   * @param request The request.
   * @returns The answer.
   * @throws Error with why not, in words for the agent.
   */
  private async carryOut(request: BrowserRequest): Promise<BrowserResult> {
    if (request.op === 'open') {
      await this.ready();
      const info: unknown = this.api().info();
      return {
        ok: true,
        result: {
          state: 'ready',
          version: this.app.browser.version,
          backend: isRecord(info) && isString(info.backend) ? info.backend : null,
          document: this.manifest.document,
        },
      };
    }
    if (request.op === 'close') {
      await this.stop();
      return { ok: true, result: { state: 'closed' } };
    }
    if (this.state.phase !== 'ready') {
      throw new Error(
        `${this.app.name} is not open in the person’s browser. Start it first (engine_start with the tier browser).`,
      );
    }
    const api = this.api();
    switch (request.op) {
      case 'call': {
        // A file the command writes (an export, a frame) is handed over later, when its job is done.
        const inner = request.params?.params;
        if (isRecord(inner) && isString(inner.path)) {
          this.agentFiles.set(baseName(inner.path), Date.now() + AGENT_FILE_MS);
        }
        return { ok: true, result: { result: await api.request(request.method ?? '', request.params ?? {}) } };
      }
      case 'screenshot': {
        const shot: unknown = await api.screenshot({});
        if (!isRecord(shot) || !isString(shot.pngBase64)) {
          throw new Error(`${this.app.name} gave no picture of its screen.`);
        }
        const name = `result-${request.request}-screen.png`;
        const picture = Uint8Array.from(atob(shot.pngBase64), (character) => character.charCodeAt(0));
        await this.client.browserPutFile(this.projectId, this.app.id, name, new Blob([picture], { type: 'image/png' }));
        return { ok: true, result: { width: shot.width, height: shot.height }, files: [name] };
      }
      case 'read': {
        const path = request.path ?? '';
        // The bytes are an array of the app's own window, which this window's `Uint8Array` does not recognize.
        const file: unknown = await api.readFile(path);
        if (!ArrayBuffer.isView(file)) {
          throw new Error(`${this.app.name} has no file at ${path}.`);
        }
        const bytes = new Uint8Array(file.byteLength);
        bytes.set(new Uint8Array(file.buffer, file.byteOffset, file.byteLength));
        const name = `result-${request.request}-${baseName(path)}`;
        await this.client.browserPutFile(this.projectId, this.app.id, name, new Blob([bytes]));
        return { ok: true, result: { path, size: bytes.byteLength }, files: [name] };
      }
      case 'import':
        return { ok: true, result: await this.importFiles(api, request.files ?? []) };
    }
  }

  /**
   * Imports library files into the app and notes them as the project's media.
   *
   * @param api The app's interface.
   * @param files The files.
   * @returns What was imported, by tag, and what was not, in words.
   */
  private async importFiles(
    api: CraftApi,
    files: NonNullable<BrowserRequest['files']>,
  ): Promise<{ imported: Record<string, unknown>[]; errors: string[] }> {
    const assets = files.length === 0 ? [] : (await this.client.getLibrary(this.projectId)).assets;
    const imported: Record<string, unknown>[] = [];
    const errors: string[] = [];
    for (const file of files) {
      const answer: unknown = await api.importUrl(file.url, file.name);
      const paths = isRecord(answer) && arrayOf(isString)(answer.paths) ? answer.paths : [];
      const path = paths[0];
      if (!isRecord(answer) || path === undefined) {
        errors.push(`${file.tag}: ${this.app.name} did not import ${file.name}.`);
        continue;
      }
      if (Array.isArray(answer.errors)) {
        errors.push(...answer.errors.map((error) => `${file.tag}: ${String(error)}`));
      }
      imported.push({ tag: file.tag, name: file.name, path, item: Array.isArray(answer.items) ? answer.items[0] : null });
      const asset = assets.find((entry) => entry.tag === file.tag);
      if (asset !== undefined && !this.manifest.media.some((media) => media.name === baseName(path))) {
        this.manifest = { ...this.manifest, media: [...this.manifest.media, { name: baseName(path), asset: asset.id }] };
      }
    }
    await this.writeManifest();
    return { imported, errors };
  }

  /**
   * The app's interface, for a request that needs it.
   *
   * @returns The interface.
   * @throws Error while the app is not on screen.
   */
  private api(): CraftApi {
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (api === null) {
      throw new Error(`${this.app.name} is not on the person’s screen.`);
    }
    return api;
  }

  /**
   * Opens the engine if it is not open, and waits until it runs.
   *
   * @throws Error where it is open in another tab, breaks, or does not start in time.
   */
  private async ready(): Promise<void> {
    if (this.state.phase === 'ready') {
      return;
    }
    const waited = new Promise<string | null>((resolve) => {
      this.readyWaiters.push(resolve);
    });
    this.start();
    const failure = await waited;
    if (failure !== null) {
      throw new Error(failure);
    }
  }
}

/**
 * Whether this tab remembers having an engine open.
 *
 * @param key The engine's key.
 * @returns Whether it does; `false` where the browser keeps nothing for the page.
 */
function remembered(key: string): boolean {
  try {
    return window.sessionStorage.getItem(key) !== null;
  } catch {
    return false;
  }
}

/**
 * Has this tab remember, or forget, having an engine open.
 *
 * @param key The engine's key.
 * @param open Whether it is open.
 */
function remember(key: string, open: boolean): void {
  try {
    if (open) {
      window.sessionStorage.setItem(key, '1');
    } else {
      window.sessionStorage.removeItem(key);
    }
  } catch {
    // A browser that keeps nothing for the page: a reload then finds the engine closed.
  }
}

/**
 * The newest file of a library entry.
 *
 * @param assets The library's entries.
 * @param id The entry's identifier.
 * @returns The file, or `null` where the entry is gone or holds none.
 */
function newestFile(assets: readonly Asset[], id: string): Asset['media'][number] | null {
  return assets.find((asset) => asset.id === id)?.media[0] ?? null;
}

/**
 * Makes a file name of a project's name.
 *
 * @param name The project's name.
 * @returns It with nothing a path or a file system objects to, or `Project` for one that leaves nothing.
 */
function fileName(name: string): string {
  const plain = name.replace(/[^\p{L}\p{N} ._-]+/gu, ' ').trim().slice(0, 60);
  return plain === '' ? 'Project' : plain;
}

/**
 * Says what a request has the engine doing, for the Screen.
 *
 * @param request The request.
 * @returns A few words.
 */
function describe(request: BrowserRequest): string {
  switch (request.op) {
    case 'open':
      return 'Opening';
    case 'close':
      return 'Closing';
    case 'call':
      return request.method === 'engine.execute' && isString(request.params?.command)
        ? request.params.command
        : (request.method ?? 'Working');
    case 'screenshot':
      return 'Looking at the screen';
    case 'read':
      return `Reading ${baseName(request.path ?? '')}`;
    case 'import':
      return 'Importing from the library';
  }
}

/**
 * Hands a file to the person as a download.
 *
 * @param name The file's name.
 * @param bytes The file.
 */
function download(name: string, bytes: ArrayBuffer): void {
  const address = URL.createObjectURL(new Blob([bytes]));
  const link = document.createElement('a');
  link.href = address;
  link.download = name;
  link.click();
  window.setTimeout(() => {
    URL.revokeObjectURL(address);
  }, 60_000);
}
