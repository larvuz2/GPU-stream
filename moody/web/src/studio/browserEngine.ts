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
 * **An app beside the project's films asks for more** (`lib/engineHost.ts`, the Score Room): it
 * lists the library's videos, has one imported as the agent's import would, has a film from the
 * person's computer kept in the library, and delivers a finished sound, which is kept in the
 * library (`engineLibrary.ts`) and followed by the person's own message asking the agent to lay
 * it under the film. These are the person's presses in the app, so they need no request of the
 * agent's, and each is answered so the app can say how it went.
 *
 * **One tab runs it.** Two tabs on one project would each run the app, each save over the other, and
 * each answer the agent. So the engine is held under a lock the browser keeps across tabs (Web Locks):
 * a tab that finds it held says the app is open elsewhere, and taking it over there steals the lock,
 * which ends the engine in the tab that had it. A browser without such locks runs the engine unguarded,
 * as the only tab would. What the tab that had it was still storing is waited for (`projectStore.ts`).
 * A tab whose app never lets its page run again keeps what it holds until the tab is closed, and the
 * project does not open in another until then: nothing in the page can tell such a tab from one that is
 * slow.
 *
 * **What the page can do with an app is read from the app, never from its name.** The Craft apps
 * share two contracts, and each app's build takes up as much of them as it does. Most announce
 * themselves to a hosting page (`lib/engineHost.ts`: `<id>:ready`, `<id>:save`, `<id>:dirty`), take
 * files by `<id>:open`, and hand over every file they would download. One (VectorCraft) sends no
 * message at all and offers the same through its command interface instead: it takes a file by
 * `openFile`, keeps what it would download while `captureDownloads` is on, and lists and reads
 * those files back (`files`, `readFile`). So an app that announces itself is driven by the
 * messages, and one that does not but has `openFile` is taken as running once its interface
 * answers ({@link Bridge}). The command interface is likewise read for what it has
 * ({@link CraftApi}): `request(method, params)` where the app has it, else `command(id, JSON
 * text)` (LightCraft), whose answer is parsed; a picture of the screen by the app's `screenshot`,
 * else its `ui.screenshot` method, else read from its canvas, which its page keeps drawn for that
 * (`src/engines/host.ts`); files by the app's own `importUrl` where it has one, else fetched here
 * and opened as the person would open them. The app's Save and Save As are found in its own list
 * of commands, by the ids the Craft apps give them. What an app cannot do is answered at once
 * with what it can, never left to time out.
 *
 * **The project's files live with the project, not in the tab.** The app is started with its own bridge
 * for a hosting page on, in which it restores nothing of an earlier visit and hands every file it would
 * download to the page. So once it runs the engine is given what the project holds
 * ({@link ProjectStore}): each file of the library the project uses, and then the saved project itself, in that
 * order, because a project opened before its media is there marks it missing and a second copy of it is
 * imported beside the first. Until then the app takes no input (`BrowserFrame.tsx`) and nothing it
 * saves is taken, which would be the empty project it starts with. Every project the app saves is
 * stored with the project in the control plane's storage, whoever pressed Save: one the app says is its
 * document now (`saveAs`), one under the name the project has, and, since not every app says so
 * (CADCraft says it of none), a file with the app's project ending that is the document it has in front
 * as the file arrives. A copy or an export is not. A project has one document of an app: of two
 * drawings open in CADCraft, the one saved last is the project's, and the other stays stored under its
 * name without being opened. A project's first save is named after the Moody project, with the ending
 * the catalog gives the app's project files (`browser.project`); a project the page handed the app has
 * no file of the app's own, so where the app says so (its document has no path) it is saved by Save As
 * under the name it is stored by, and otherwise by Save. Unsaved changes are saved for the person a few
 * seconds after they appear, since the tab keeps nothing: where the app says when it has unsaved
 * changes (`<id>:dirty`), on that; where it does not, by asking its document every few seconds whether
 * it changed since it was stored, after every command the agent sends, and before the engine closes. A
 * file the person exported is handed to them as the download it would have been; one the agent had the
 * app write is kept for the agent to read, in the app's own table where it has one and here where it
 * has none. Media the person adds from their own computer is not stored: the app reads it where it is,
 * and asks for it again after a reload. An app with no Save (LightCraft) keeps its own work in the
 * browser's storage for the site, which a reload finds as it was; nothing of it is stored with the
 * project but what it hands over.
 *
 * **Nothing the person made is let go of unsaid.** What the app saves goes through one store that
 * outlives the engine (`projectStore.ts`), which stores it, holds it and says why it could not, and
 * gives it to the next engine. Closing has the app save what it has not, asks its document for a change
 * it has not told of yet, and waits for the store and the library; where that fails or takes longer
 * than {@link STOP_MS}, the engine stays open and the person is asked: try again, take the file, or
 * close without it. Leaving the project's page, or another tab taking the engine over, leaves no time
 * for the app to save, so what it had not saved is said to be lost. Of an app that is only asked every
 * few seconds, a change made since it was last asked is not known then.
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
  browserEngineId,
  BROWSER_TIER,
  type Asset,
  type BrowserRequest,
  type BrowserResult,
  type ControlPlane,
  type Session,
} from '../lib/api';
import type { BrowserBuild, CatalogApp } from '../lib/catalog';
import { answerMessage, hostMessage, openMessage, type HostMessage, type StudioMessage } from '../lib/engineHost';
import { arrayOf, isNumber, isRecord, isString } from '../lib/narrow';
import { assetNamed, choicesOf, keepScore, layMessage, libraryFile, type LibraryFile } from './engineLibrary';
import { KeptFiles } from './keptFiles';
import { storeOf, type ProjectStore } from './projectStore';
import { pause, within, wordsOf } from './waiting';

/**
 * What puts entries in the library. The control plane's client does, and the studio page gives its
 * own, which also shows them in the library at once: an entry the page does not know of reads as
 * gone where a message names it.
 */
export type LibraryWrites = Pick<ControlPlane, 'attach' | 'createAsset' | 'uploadMedia'>;

/** An app of the catalog that has a build for the browser. */
export type BrowserApp = CatalogApp & { browser: BrowserBuild };

/**
 * Where an engine in the tab is in its life: not open, coming up (the program loading, then the
 * project's files going in), running, broken, or open in another tab of this browser.
 */
export type EnginePhase = 'closed' | 'loading' | 'ready' | 'failed' | 'elsewhere';

/** Sends the person's message to the project's agent, with library entries attached. */
export type Ask = (text: string, attachments: string[]) => Promise<void>;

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
  /** Whether something the app saved is still on its way to the project, or held here because it was refused. */
  storing: boolean;
  /** The name of a saved project that is held here and not stored, which the person can take, or `null`. */
  held: string | null;
  /** Whether it is held because the project was changed somewhere else, which the person decides on. */
  changed: boolean;
  /** `saving` while what is unsaved is stored before the engine closes, `kept` where that failed and it was kept open. */
  closing: 'saving' | 'kept' | null;
  /** What of the person's work is gone, in a sentence, or `null`. */
  lost: string | null;
}

/**
 * The app's interface on its window (`window.<app id>` in its frame), as far as the page calls it.
 *
 * Every function but one of the two command interfaces is optional: an app has what its build
 * installs, and what the page does follows from what is there.
 */
interface CraftApi {
  /** Calls a method of the app's control protocol (`craft-web-api`); what it gives is waited for. */
  request: ((method: string, params: Record<string, unknown>) => unknown) | null;
  /** Runs one of the app's commands by its id, with its parameters as JSON text; gives JSON text, waited for. */
  command: ((id: string, params: string) => unknown) | null;
  /** Lists the app's commands, each with its id and the other names it answers to; waited for. */
  commands: (() => unknown) | null;
  /** Takes a picture of the app's canvas; what it gives is waited for. */
  screenshot: ((params: Record<string, unknown>) => unknown) | null;
  /** Describes the document the app has in front; what it gives is waited for. */
  docInspect: ((params: Record<string, unknown>) => unknown) | null;
  /** Lists the app's own file table, or the files it kept while `captureDownloads` was on. */
  files: (() => unknown) | null;
  /** Reads a file of that table; what it gives is waited for. */
  readFile: ((path: string) => unknown) | null;
  /** Fetches an address and imports what it serves; what it gives is waited for. */
  importUrl: ((url: string, name: string) => unknown) | null;
  /** Says what the app runs on. */
  info: (() => unknown) | null;
  /** Opens a file as one dropped on the app opens; gives `true` once it is queued. */
  openFile: ((name: string, bytes: Uint8Array) => unknown) | null;
  /** While on, has the app keep what it would download, for `files` and `readFile`. */
  captureDownloads: ((on: boolean) => unknown) | null;
}

/**
 * How the page and the app pass files and changes: by the hosting messages, for an app that
 * announced itself with `<id>:ready`, or through its interface, for one that did not and opens
 * files by `openFile`.
 */
type Bridge = 'host' | 'api';

/** The app's own Save and Save As, by the ids it runs them by, each `null` where it has none. */
interface SaveCommands {
  /** Saves the document in front where it was last saved. */
  save: string | null;
  /** Saves it under a path it is given. */
  saveAs: string | null;
}

/** The ids, or other names, the Craft apps give their Save and Save As. */
const SAVE_NAMES = ['file.save', 'save'];
const SAVE_AS_NAMES = ['file.saveAs', 'saveas'];

/** How long a request may take once taken, by what it asks, in milliseconds. */
export const OP_LIMIT_MS: Readonly<Record<BrowserRequest['op'], number>> = {
  open: 110_000,
  close: 12_000,
  call: 110_000,
  screenshot: 25_000,
  read: 110_000,
  import: 280_000,
};

/** How long the program may take to load and say it is ready. */
const LOAD_LIMIT_MS = 100_000;

/** How often the frame is looked at for an interface that runs without announcing itself, while the program loads. */
const API_POLL_MS = 250;

/** How long an app that answers is given to announce itself before it is taken for one that never does. */
const ANNOUNCE_GRACE_MS = 300;

/** How often an app that does not say when it has unsaved changes is asked whether its document changed. */
const CHECK_MS = 8000;

/** How long a file handed to the app may take to appear in its file table. */
const FILE_LIMIT_MS = 30_000;

/**
 * How long a file handed to an app that shows it only by its page's title may take to be named
 * there: the app may already hold the file (a photo its library has) and name nothing new.
 */
const TITLE_LIMIT_MS = 10_000;

/** How often the app's file table is read while a file is awaited. */
const FILE_POLL_MS = 150;

/** How long changes stay unsaved before they are saved for the person. */
const AUTOSAVE_MS = 5000;

/** How long a save asked of the app may take to reach the page. */
const SAVE_LIMIT_MS = 15_000;

/** How long closing may take, the app's own saving included, before the engine is kept open instead. */
const STOP_MS = 10_000;

/** How long an app is given to describe its document where the answer decides something the person waits for. */
const DESCRIBE_MS = 3000;

/** How many times closing has the app save, where it says that it changed meanwhile. */
const SAVE_ROUNDS = 3;

/** How long the control plane is given to note that the engine runs before the person is let in. */
const NOTE_MS = 5000;

/** How many times a lock found held is asked for again, and how long apart, before the engine is said to be elsewhere. */
const HOLD_TRIES = 3;
const HOLD_RETRY_MS = 200;

/** How long a file the agent had the app write is taken for the agent's when the app hands it over. */
const AGENT_FILE_MS = 600_000;

/** How many files, and how many bytes, an app with no file table of its own has kept here for the agent to read. */
const HANDED_FILES = 16;
const HANDED_BYTES = 512 * 1024 * 1024;

/** What a request is told when the tab is not in front. */
const HIDDEN =
  'The person’s Moody tab is in the background, where the browser gives the app no frames and it cannot work. ' +
  'Ask them to bring the tab to the front, or use the cloud engine.';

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
 * Reads the app's interface out of its frame.
 *
 * @param frame The frame.
 * @param app The app's identifier, which is also the name of its interface on the window.
 * @returns The interface, or `null` while the program has not put one there with a command
 * interface of either kind.
 */
function apiOf(frame: HTMLIFrameElement, app: string): CraftApi | null {
  const found: unknown = frame.contentWindow === null ? undefined : Reflect.get(frame.contentWindow, app);
  if (!isRecord(found)) {
    return null;
  }
  const take = (key: string): ((...given: unknown[]) => unknown) | null => {
    const value = found[key];
    return isCallable(value) ? (...given: unknown[]) => Reflect.apply(value, found, given) : null;
  };
  const request = take('request');
  const command = take('command');
  if (request === null && command === null) {
    return null;
  }
  return {
    request,
    command,
    commands: take('commands'),
    screenshot: take('screenshot'),
    docInspect: take('docInspect'),
    files: take('files'),
    readFile: take('readFile'),
    importUrl: take('importUrl'),
    info: take('info'),
    openFile: take('openFile'),
    captureDownloads: take('captureDownloads'),
  };
}

/**
 * Calls a method of the app's control protocol through whichever command interface it has.
 *
 * An interface that runs commands by id (`command`) takes `engine.execute` as the command it
 * names, with that command's parameters, and any other method as a command of that id; what it
 * answers is JSON text, read back into a value where it is one.
 *
 * @param api The app's interface.
 * @param method The method.
 * @param params Its parameters.
 * @returns What the app answered.
 * @throws Error with the app's own words where it refuses.
 */
async function control(api: CraftApi, method: string, params: Record<string, unknown>): Promise<unknown> {
  if (api.request !== null) {
    return api.request(method, params);
  }
  if (api.command === null) {
    throw new Error('The app has no command interface.');
  }
  const named = params.command;
  const executes = method === 'engine.execute' && isString(named);
  const inner = executes ? (isRecord(params.params) ? params.params : {}) : params;
  const answer: unknown = await api.command(executes ? named : method, JSON.stringify(inner));
  if (!isString(answer)) {
    return answer;
  }
  try {
    const value: unknown = JSON.parse(answer);
    return value;
  } catch {
    return answer;
  }
}

/**
 * What tells one document of an app from another, as the app describes it.
 *
 * @param document The app's description of the document in front, or `null` for none.
 * @returns Its identifier, name, and path as one text, or `null` for none.
 */
function identityOf(document: Record<string, unknown> | null): string | null {
  return document === null ? null : JSON.stringify([document.uid, document.title, document.path]);
}

/**
 * Copies bytes an app gave into this window's own buffer.
 *
 * The bytes are an array of the app's own window, which this window's `Uint8Array` does not
 * recognize, so they are read through the view's shape rather than by what it is an instance of.
 *
 * @param file What the app gave.
 * @returns A copy, or `null` for anything that is not bytes.
 */
function ownBytes(file: unknown): Uint8Array<ArrayBuffer> | null {
  if (!ArrayBuffer.isView(file)) {
    return null;
  }
  const bytes = new Uint8Array(file.byteLength);
  bytes.set(new Uint8Array(file.buffer, file.byteOffset, file.byteLength));
  return bytes;
}

/**
 * Decodes a PNG the app gave as base64.
 *
 * @param data The base64.
 * @returns The PNG's bytes.
 */
function decodedPng(data: string): Uint8Array<ArrayBuffer> {
  return Uint8Array.from(atob(data), (character) => character.charCodeAt(0));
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
 * Answers a request a page took.
 *
 * An answer the control plane will not keep (one too large, say) is still an answer: the agent is
 * told why it was not kept, and where even that fails, it hears that the page did not answer in time.
 *
 * @param client The control plane.
 * @param projectId The project.
 * @param request The request's identifier.
 * @param clientId What tells the page that took it from another.
 * @param result The answer.
 */
export async function reply(
  client: ControlPlane,
  projectId: string,
  request: string,
  clientId: string,
  result: BrowserResult,
): Promise<void> {
  await client.browserResult(projectId, request, clientId, result).catch(async (failure: unknown) => {
    await client
      .browserResult(projectId, request, clientId, { ok: false, error: wordsOf(failure).slice(0, 500) })
      .catch(() => {
        // The agent hears that the page did not answer in time.
      });
  });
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
    storing: false,
    held: null,
    changed: false,
    closing: null,
    lost: null,
  };
  private frame: HTMLIFrameElement | null = null;
  /** What the project's storage has of the app, and is yet to have: the page's one, whichever engine is open. */
  private readonly store: ProjectStore;
  private unfollow: (() => void) | null = null;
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
  /** Why the app itself did not save, or `null` where it did. */
  private unsaid: string | null = null;
  /** What the store was opened as, which what is brought in or saved goes by: once it was given up, whatever still comes is not stored. */
  private openedAs = -1;
  /** The closing under way, which a second asking waits for. */
  private ending: Promise<void> | null = null;
  /** How many times the project was given to the app, which tells the newest giving from one before it. */
  private givings = 0;
  private disposed = false;
  /** How many times the lock has been asked for, which tells the newest asking from an older one. */
  private holds = 0;
  /** How the page and the app pass files, once the app runs; `null` before. */
  private bridge: Bridge | null = null;
  /** Whether the app announced itself (`<id>:ready`) in this opening. */
  private announced = false;
  /** Whether the app says when it has unsaved changes (`<id>:dirty`), which spares asking it. */
  private reportsDirty = false;
  /** The timer that looks for an app that runs without announcing itself, while the program loads. */
  private looking = 0;
  /** The timer that asks an app that does not report its changes whether its document changed. */
  private checking = 0;
  /** The save under way, which a second save waits for rather than repeating. */
  private saving: Promise<void> | null = null;
  /** The name of the project file a save under way writes, so the file it hands over is taken as the project. */
  private asked: string | null = null;
  /** The files the app handed over that are still being told apart, each after the one before it, and how many. */
  private sorting: Promise<void> = Promise.resolve();
  private sorts = 0;
  /** How many pieces of work want the app to keep what it would download (`captureDownloads`). */
  private capturing = 0;
  /** The files an app with no file table of its own handed over, the oldest first, for the agent to read. */
  private readonly handed = new Map<string, ArrayBuffer>();
  /** The app's Save and Save As, once read from its list of commands in this opening. */
  private known: SaveCommands | null = null;
  /** The revision of the document as last stored, for an app that does not report its changes. */
  private storedRevision: number | null = null;
  /** Sends the person's message, as the page last gave it; `null` where the page can send none. */
  private ask: Ask | null = null;
  /** What puts entries in the library, the page's own once it has given it. */
  private writes: LibraryWrites | null = null;
  /** The entry to bring into the app once it runs, or `null`. */
  private wanted: string | null = null;
  /** The files the library did not take, each with why. */
  private readonly unkept = new Map<string, string>();
  /** The files of the app's own kept in the library. */
  private readonly keeping = new KeptFiles(
    async (name) => this.readOut(this.api(), `/files/${name}`),
    (file) => (this.writes ?? this.client).attach(this.projectId, file),
  );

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
    this.store = storeOf(client, projectId, app.id);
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
   * Takes what sends the person's message, which a delivery from the app is followed by.
   *
   * @param ask It, or `null` where no message can be sent.
   * @param writes What puts entries in the library, or `null` for the control plane's client.
   */
  speaks(ask: Ask | null, writes: LibraryWrites | null = null): void {
    this.ask = ask;
    this.writes = writes;
  }

  /**
   * Opens the engine with a library entry brought into it, for an action on that entry.
   *
   * @param assetId The entry.
   */
  openWith(assetId: string): void {
    this.wanted = assetId;
    if (this.state.phase === 'ready') {
      this.bringWanted();
    } else {
      this.start();
    }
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
    this.unfollow?.();
    this.unfollow = this.store.subscribe(this.onStore);
    this.onStore();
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
   * @throws Error where the app or the project's storage does not take it in time.
   */
  async saveNow(): Promise<void> {
    if (this.state.phase === 'ready') {
      await within(this.settle(), STOP_MS, 'The project is not stored yet.');
    }
  }

  /**
   * Closes the engine once everything the person made is stored with the project.
   *
   * @returns A promise that resolves once it is closed.
   * @throws Error where the app or the storage did not take it, or not in time: the engine is then
   * still open ({@link EngineSnapshot.closing}), for the person to try again, take the file, or {@link discard} it.
   */
  stop(): Promise<void> {
    this.ending ??= this.finish().finally(() => {
      this.ending = null;
    });
    return this.ending;
  }

  /** Closes the engine without what is not stored, as the person asked; one that another tab has is left to it. */
  async discard(): Promise<void> {
    this.store.forget();
    this.unkept.clear();
    this.unsaid = null;
    if (this.state.phase === 'elsewhere') {
      this.onStore();
    } else {
      await this.end();
    }
  }

  /** Hands the person the saved project that is not stored, as a download. */
  takeHeld(): void {
    const { held } = this.store;
    if (held !== null) {
      download(held.name, held.bytes);
    }
  }

  /** Tries again at once to store what is held, for an engine that is no longer open here. */
  retry(): void {
    void this.store.stored().catch(() => {
      // Why is on screen (`saveError`).
    });
  }

  /** Gives up what is held here for what was stored somewhere else since, and opens that, as the person asked. */
  async openNewer(): Promise<void> {
    await this.discard();
    this.start();
  }

  /** Puts what is held here over what was stored somewhere else since, as the person asked. */
  keepMine(): void {
    this.store.overwrite();
    if (this.state.phase === 'failed') {
      this.start();
    }
  }

  /** Takes away what {@link EngineSnapshot.lost} says, once it was read. */
  noted(): void {
    this.set({ lost: null });
  }

  private async finish(): Promise<void> {
    if (this.state.phase === 'ready') {
      // A change so late that the app has not said it yet is asked for, so the person is kept from making another.
      this.set({ closing: 'saving' });
      try {
        await within(this.settle(), STOP_MS, 'The project is not stored yet.');
      } catch (failure) {
        if (this.running()) {
          if (!this.store.state.storing) {
            this.unsaid ??= wordsOf(failure);
          }
          this.set({ closing: 'kept' });
          this.onStore();
          throw new Error(`${this.app.name} was kept open, because closing it would lose changes: ${this.state.saveError ?? wordsOf(failure)}`, { cause: failure });
        }
      }
      if (this.snapshot().phase === 'elsewhere') {
        return;
      }
    }
    await this.end();
  }

  /** Has the app save what is unsaved until nothing is, and waits until the project has it all. */
  private async settle(): Promise<void> {
    for (let round = 0; round < SAVE_ROUNDS; round += 1) {
      const unsaved = await this.unsaved();
      if (unsaved !== false) {
        await this.save(unsaved === true);
      }
      await this.store.stored();
      if (unsaved !== true) {
        break;
      }
    }
    const refused = [...this.unkept].map(([name, why]) => `${name} could not be kept in your library: ${why}`);
    if (refused.length > 0) {
      throw new Error(refused.join(' '));
    }
  }

  private async end(): Promise<void> {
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
    this.frame?.removeEventListener('load', this.onFrameLoad);
    this.frame = frame;
    frame?.addEventListener('load', this.onFrameLoad);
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
    if (this.changed()) {
      this.store.lose(`The last changes made in ${this.app.name} before you left the project were not saved.`);
    }
    for (const [name, why] of this.unkept) {
      this.store.lose(`${name} could not be kept in your library, and the project opens without it: ${why}`);
    }
    this.close(null);
    window.removeEventListener('message', this.onMessage);
    window.removeEventListener('beforeunload', this.onLeave);
    this.unfollow?.();
    this.unfollow = null;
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
        // Another tab took the engine over: it waits until this one has stored what the app saved here.
        const lost = this.changed();
        this.store.takenOver();
        this.close(null, 'elsewhere');
        if (lost) {
          this.set({ lost: `The last changes made in ${this.app.name} here were not saved.` });
        }
      } else if (this.state.phase !== 'loading' && this.state.phase !== 'ready') {
        // The browser keeps no locks for this page: the engine runs unguarded.
        this.open();
      }
    }
  }

  /** Begins the engine's life in this tab: the Screen draws its frame, and the program loads. */
  private open(): void {
    remember(this.memory, true);
    this.keeping.clear();
    this.bridge = null;
    this.announced = false;
    this.reportsDirty = false;
    this.known = null;
    this.storedRevision = null;
    this.capturing = 0;
    this.handed.clear();
    this.set({
      phase: 'loading',
      error: null,
      since: new Date().toISOString(),
      busy: null,
      dirty: false,
      closing: null,
      lost: null,
    });
    this.unsaid = null;
    this.onStore();
    const started = this.state.since;
    window.setTimeout(() => {
      if (this.state.phase === 'loading' && this.state.since === started) {
        this.fail(`${this.app.name} did not start in time. It may still be downloading: try again.`);
      }
    }, LOAD_LIMIT_MS);
    this.watch(started);
  }

  /**
   * Starts looking for an app that runs without announcing itself ({@link look}).
   *
   * @param started When the opening being looked for began, as the engine's `since`.
   */
  private watch(started: string | null): void {
    window.clearInterval(this.looking);
    this.looking = window.setInterval(() => {
      void this.look(started);
    }, API_POLL_MS);
  }

  /**
   * Notices a frame whose page loaded anew while its app ran without announcing itself.
   *
   * A program that loads itself anew holds nothing, and one that announces itself says so with
   * `<id>:ready`; one that does not is found by its page's load, and given the project again once
   * it answers.
   */
  private readonly onFrameLoad = (): void => {
    if (this.state.phase !== 'ready' || this.bridge !== 'api') {
      return;
    }
    this.bridge = null;
    window.clearInterval(this.checking);
    this.set({ phase: 'loading', dirty: false });
    this.watch(this.state.since);
  };

  /**
   * Looks once for an app that runs without announcing itself: one whose interface opens files by
   * `openFile` and answers, and that has not said `<id>:ready` by a moment after it answered.
   *
   * @param started When the opening being looked for began, as the engine's `since`.
   */
  private async look(started: string | null): Promise<void> {
    if (!this.loading(started) || this.announced || this.bridge !== null) {
      window.clearInterval(this.looking);
      return;
    }
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (!api?.openFile) {
      return;
    }
    window.clearInterval(this.looking);
    try {
      // The interface is installed before the program runs, and answers only once it does.
      await within(control(api, 'ui.inspect', {}), FILE_LIMIT_MS, 'not yet');
      await pause(ANNOUNCE_GRACE_MS);
    } catch {
      if (this.unannounced(started)) {
        this.watch(started);
      }
      return;
    }
    if (this.unannounced(started)) {
      this.bridge = 'api';
      void this.restore();
    }
  }

  /**
   * Whether an opening is still coming up with no bridge chosen and no announcement heard.
   *
   * @param started When the opening began, as the engine's `since`.
   * @returns Whether the app may still be taken for one that runs without announcing itself.
   */
  private unannounced(started: string | null): boolean {
    return this.loading(started) && !this.announced && this.bridge === null;
  }

  /**
   * Whether the engine runs, read anew after a wait.
   *
   * @returns Whether its phase is `ready`.
   */
  private running(): boolean {
    return this.state.phase === 'ready';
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
    this.saveWaiters = [];
    window.clearInterval(this.looking);
    window.clearInterval(this.checking);
    this.handed.clear();
    this.release?.();
    this.release = null;
    const waiting = this.readyWaiters;
    this.readyWaiters = [];
    this.givings += 1;
    this.store.close();
    this.set({ phase, error, since: phase === 'failed' ? this.state.since : null, busy: null, dirty: false, closing: null });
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

  /** Whether the app holds changes it has not saved, as far as it said. */
  private changed(): boolean {
    return this.state.phase === 'ready' && (this.state.dirty || this.saving !== null);
  }

  /** Asks before the page is left with changes the app has not saved, or files the library did not take; the store asks for the rest. */
  private readonly onLeave = (event: BeforeUnloadEvent): void => {
    if (this.changed() || (this.state.phase === 'ready' && this.unkept.size > 0)) {
      event.preventDefault();
    }
  };

  /** Shows how the store stands. */
  private readonly onStore = (): void => {
    const { storing, error, held, changed } = this.store.state;
    const kept = this.state.closing === 'kept' && (storing || this.unsaid !== null);
    this.set({
      storing,
      held,
      changed,
      saveError: error ?? this.unsaid ?? (kept ? 'The project’s storage has not answered yet.' : null),
      closing: kept || this.state.closing !== 'kept' ? this.state.closing : null,
    });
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
        this.announced = true;
        this.bridge = 'host';
        // Said again by a program that loaded itself anew: it holds nothing, so it is given the project again.
        if (this.state.phase === 'ready') {
          this.set({ phase: 'loading', dirty: false });
        }
        void this.restore();
        break;
      case 'save':
        // Until the app has been given the project, what it saves is the empty one it starts with.
        if (this.state.phase === 'ready') {
          this.keep(message.name, message.saveAs, message.bytes, message.uses);
        }
        break;
      case 'dirty':
        this.reportsDirty = true;
        window.clearInterval(this.checking);
        this.set({ dirty: message.dirty });
        window.clearTimeout(this.autosave);
        if (message.dirty && this.state.phase === 'ready') {
          this.saveSoon();
        }
        break;
      case 'pick':
      case 'bring':
      case 'deliver':
        if (this.state.phase === 'ready') {
          void this.serve(message);
        }
        break;
      case 'add':
        if (this.state.phase === 'ready') {
          this.store.track(this.serve(message));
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

  /** Has the app save after a while, and again after as long while the tab is in the background, where it cannot. */
  private saveSoon(): void {
    window.clearTimeout(this.autosave);
    this.autosave = window.setTimeout(() => {
      if (document.visibilityState === 'hidden') {
        this.saveSoon();
        return;
      }
      void this.save().catch(() => {
        // The save's own failure is on screen (`saveError`).
      });
    }, AUTOSAVE_MS);
  }

  /**
   * Hands the app a file, as its bridge takes one, and waits until the app shows it took it.
   *
   * @param name The file's name.
   * @param bytes The file.
   * @returns Whether the app showed it took the file; `false` only for an app that shows it by
   * nothing but its page's title, which did not change in time.
   * @throws Error where the app is not on screen, refused the file, or showed in time it did not take it.
   */
  private async give(name: string, bytes: ArrayBuffer): Promise<boolean> {
    const target = this.frame?.contentWindow ?? null;
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (target === null || api === null) {
      throw new Error(`${this.app.name} is not on screen.`);
    }
    const before = identityOf(await this.inspect(api));
    if (this.bridge === 'api' && api.openFile !== null) {
      if (api.openFile(name, new Uint8Array(bytes)) !== true) {
        throw new Error(`${this.app.name} did not take ${name}.`);
      }
    } else {
      target.postMessage(openMessage(this.app.id, name, bytes), location.origin);
    }
    const started = Date.now();
    for (;;) {
      const shown = await this.shows(api, name, before);
      if (shown === true) {
        return true;
      }
      if (shown === null && Date.now() > started + TITLE_LIMIT_MS) {
        return false;
      }
      if (Date.now() > started + FILE_LIMIT_MS) {
        throw new Error(
          `${this.app.name} did not open ${name} within ${FILE_LIMIT_MS / 1000} seconds: it does not read such a file, or could not read this one.`,
        );
      }
      await pause(FILE_POLL_MS);
    }
  }

  /**
   * Whether the app shows it has a file it was handed: its own file table lists it; the document
   * in front is it by name, or is another than the one in front when it was handed the file (an
   * app may title a document it opens by the title the file holds); or, for an app that shows
   * none of these, its page's title names it.
   *
   * @param api The app's interface.
   * @param name The file's name.
   * @param before What told the document in front apart when the file was handed over ({@link identityOf}).
   * @returns Whether it does, or `null` where only the title could have shown it and did not.
   */
  private async shows(api: CraftApi, name: string, before: string | null): Promise<boolean | null> {
    if (api.files !== null && api.captureDownloads === null) {
      const listed: unknown = api.files();
      return Array.isArray(listed) && listed.some((file) => isRecord(file) && isString(file.path) && baseName(file.path) === name);
    }
    if (api.docInspect !== null) {
      const document = await this.inspect(api);
      return (
        document !== null &&
        (document.title === name ||
          (isString(document.path) && baseName(document.path) === name) ||
          identityOf(document) !== before)
      );
    }
    return (this.frame?.contentDocument?.title ?? '').startsWith(name) ? true : null;
  }

  /**
   * Describes the document the app has in front, as briefly as the app describes it.
   *
   * @param api The app's interface.
   * @param milliseconds How long it may take to answer.
   * @returns What the app says of it, or `null` where it has none in front or cannot say.
   */
  private async inspect(api: CraftApi, milliseconds = FILE_LIMIT_MS): Promise<Record<string, unknown> | null> {
    if (api.docInspect === null) {
      return null;
    }
    try {
      // `limit: 0` lists none of the document's objects: what is asked here is its name and state.
      const document: unknown = await within(Promise.resolve(api.docInspect({ limit: 0 })), milliseconds, 'late');
      return isRecord(document) ? document : null;
    } catch {
      return null;
    }
  }

  /**
   * The revision of the document the app has in front, where it counts them.
   *
   * @param api The app's interface.
   * @returns The revision, or `null`.
   */
  private async revision(api: CraftApi): Promise<number | null> {
    const document = await this.inspect(api);
    return document !== null && isNumber(document.revision) ? document.revision : null;
  }

  /**
   * Whether the app holds changes the project does not have yet.
   *
   * An app that reports its changes does so a moment after they are made, as it draws, so its document is asked as
   * well, where it describes one; where it describes none (FilmCraft), its window is, which it answers
   * after it has worked through what came before and reported it. One that does not is asked whether its document
   * is unsaved, or has changed since it was stored (a save the person made in the app itself
   * leaves it saved there but not with the project). A file the library did not take is unsaved
   * whatever the app says, since the app asks for it again as it saves.
   *
   * @returns Whether it does, or `null` where the app cannot say.
   */
  private async unsaved(): Promise<boolean | null> {
    if (this.unkept.size > 0) {
      return true;
    }
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    const document = api === null ? null : await this.inspect(api, DESCRIBE_MS);
    if (!this.state.dirty && api !== null && api.docInspect === null) {
      await within(control(api, 'ui.inspect', {}), DESCRIBE_MS, 'late').catch(() => {
        // An app that does not answer has said what it will.
      });
      await pause(0);
    }
    if (this.reportsDirty) {
      return this.state.dirty || document?.dirty === true;
    }
    if (!api?.docInspect) {
      return null;
    }
    if (document === null) {
      // No document in front: nothing to save.
      return false;
    }
    const revision = isNumber(document.revision) ? document.revision : null;
    return document.dirty === true || (revision !== null && revision !== this.storedRevision);
  }

  /** Asks an app that does not report its changes whether it has any, and saves them to the project. */
  private async check(): Promise<void> {
    if (this.reportsDirty) {
      window.clearInterval(this.checking);
      return;
    }
    if (this.state.phase !== 'ready' || document.visibilityState === 'hidden' || this.forAgent || this.saving !== null) {
      return;
    }
    if (this.frame === null || apiOf(this.frame, this.app.id)?.docInspect === null) {
      return;
    }
    const unsaved = await this.unsaved();
    if (unsaved !== null && unsaved !== this.state.dirty && this.running()) {
      this.set({ dirty: unsaved });
    }
    if (unsaved === true) {
      await this.save().catch(() => {
        // The save's own failure is on screen (`saveError`).
      });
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

  /** Gives the app what the project holds, once the program runs: its media, then its project. */
  private async restore(): Promise<void> {
    const started = this.state.since;
    // A program that says twice that it runs is given the project by the last asking alone.
    this.givings += 1;
    const giving = this.givings;
    const current = (): boolean => giving === this.givings && this.loading(started);
    this.unkept.clear();
    let lost: string | null = null;
    try {
      const project = await this.store.open();
      this.openedAs = this.store.session;
      ({ lost } = project);
      if (!current()) {
        this.unheard(lost);
        if (!this.loading(started)) {
          this.store.close();
        }
        return;
      }
      if (project.document !== null && project.bytes !== null) {
        const assets = project.media.length === 0 ? [] : (await this.client.getLibrary(this.projectId)).assets;
        for (const media of project.media) {
          const file = newestFile(assets, media.asset);
          if (file === null) {
            // The entry left the library: the app shows the media as missing, which it is.
            continue;
          }
          try {
            const response = await fetch(file.url);
            if (response.ok) {
              await this.give(media.name, await response.arrayBuffer());
            }
          } catch {
            // One file that cannot be given back does not keep the project from opening: the app shows it as missing.
          }
        }
        await this.give(project.document, project.bytes);
      } else if (project.document !== null) {
        lost = [lost, `${project.document}, the saved project, is gone from the project’s storage, so ${this.app.name} opened empty.`].filter(isString).join(' ');
      }
      const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
      this.storedRevision = api === null ? null : await this.revision(api);
    } catch (failure) {
      this.unheard(lost);
      if (current()) {
        this.fail(`${this.app.name} could not open the project’s files: ${wordsOf(failure)}`);
      }
      return;
    }
    if (!current()) {
      return;
    }
    // Said before anyone waiting is told: the agent's request to open is answered once the engine is ready, and what
    // the control plane knows of the engine has to say so by then, or the agent's next look at its engines misses it.
    await within(this.client.browserState(this.projectId, this.app.id, 'ready'), NOTE_MS, 'late').catch(() => {
      // The agent finds out when it next asks.
    });
    if (!current()) {
      return;
    }
    this.set({ phase: 'ready', dirty: false, lost });
    if (!this.reportsDirty) {
      window.clearInterval(this.checking);
      this.checking = window.setInterval(() => {
        void this.check();
      }, CHECK_MS);
    }
    const waiting = this.readyWaiters;
    this.readyWaiters = [];
    for (const waiter of waiting) {
      waiter(null);
    }
    this.bringWanted();
  }

  /** Keeps what was lost for the next opening to say, where this one came to nothing. */
  private unheard(lost: string | null): void {
    if (lost !== null) {
      this.store.lose(lost);
    }
  }

  /** Brings in the entry an action asked the engine to be opened with. */
  private bringWanted(): void {
    const wanted = this.wanted;
    if (wanted !== null) {
      this.wanted = null;
      void this.serve({ kind: 'bring', tag: wanted });
    }
  }

  /**
   * Answers the framed app.
   *
   * @param answer What to tell it.
   */
  private tell(answer: Exclude<StudioMessage, { kind: 'open' }>): void {
    this.frame?.contentWindow?.postMessage(answerMessage(this.app.id, answer), location.origin);
  }

  /**
   * Does what the app asked of the library, and tells it how that went.
   *
   * @param message What it asked.
   */
  private async serve(message: Extract<HostMessage, { kind: 'pick' | 'bring' | 'add' | 'deliver' }>): Promise<void> {
    const session = this.openedAs;
    try {
      switch (message.kind) {
        case 'pick': {
          const { assets } = await this.client.getLibrary(this.projectId);
          this.tell({ kind: 'choices', entries: choicesOf(assets, message.kinds), error: null });
          break;
        }
        case 'bring':
          await this.bring(message.tag);
          break;
        case 'add': {
          const asset = await this.keeping.keep(message.name);
          this.store.note(message.name, asset.id, session);
          this.unkept.delete(message.name);
          this.tell({ kind: 'brought', added: true, tag: asset.tag, name: message.name, error: null });
          break;
        }
        case 'deliver': {
          const score = await this.deliver(message);
          this.tell({ kind: 'delivered', name: message.name, tag: score.tag, error: null });
          break;
        }
      }
    } catch (failure) {
      const error = wordsOf(failure).slice(0, 500);
      if (message.kind === 'add' && session === this.store.session) {
        this.unkept.set(message.name, error);
        if (this.disposed) {
          this.store.lose(`${message.name} could not be kept in your library, and the project opens without it: ${error}`);
        }
      }
      this.tell(
        message.kind === 'pick'
          ? { kind: 'choices', entries: [], error }
          : message.kind === 'deliver'
            ? { kind: 'delivered', name: message.name, tag: null, error }
            : message.kind === 'add'
              ? { kind: 'brought', added: true, tag: null, name: message.name, error }
              : { kind: 'brought', added: false, tag: message.tag, name: null, error },
      );
    }
  }

  /**
   * Imports a library entry into the app, as an import the agent asked for does.
   *
   * @param tag The entry's tag or identifier.
   * @throws Error where the entry is gone or the app does not take its file.
   */
  private async bring(tag: string): Promise<void> {
    const api = this.api();
    const { assets } = await this.client.getLibrary(this.projectId);
    const asset = assetNamed(assets, tag);
    const file: LibraryFile | null = asset === null ? null : libraryFile(asset);
    if (file === null) {
      throw new Error('It is no longer in your library.');
    }
    if (api.importUrl === null) {
      throw new Error(`${this.app.name} cannot import it.`);
    }
    const { imported, errors } = await this.importFiles(api.importUrl, [{ tag: file.tag, name: file.name, url: file.url }]);
    if (imported.length === 0) {
      throw new Error(errors.join(' '));
    }
    this.tell({ kind: 'brought', added: false, tag: file.tag, name: file.name, error: null });
  }

  /**
   * Keeps a delivered sound in the library and, where it is for a film, asks the agent in the
   * person's name to lay it under it. While a turn runs the message waits for it, as any does.
   *
   * @param delivery The sound.
   * @returns The sound's entry.
   * @throws Error where the library or the message does not take it.
   */
  private async deliver(delivery: Extract<HostMessage, { kind: 'deliver' }>): Promise<Asset> {
    const { under } = delivery;
    const session = this.openedAs;
    let filmId: string | null = null;
    if (under !== null) {
      filmId = this.store.manifest.media.find((media) => media.name === under)?.asset ?? null;
      if (filmId === null) {
        filmId = (await this.keeping.keep(under)).id;
        this.store.note(under, filmId, session);
      }
    }
    let { assets } = await this.client.getLibrary(this.projectId);
    let film = filmId === null ? null : (assets.find((asset) => asset.id === filmId) ?? null);
    if (under !== null && film === null) {
      // The film left the library since it was brought in: the app still holds it.
      film = await this.keeping.again(under);
      this.store.note(under, film.id, session);
      assets = (await this.client.getLibrary(this.projectId)).assets;
    }
    const score = await keepScore(this.writes ?? this.client, this.projectId, assets, new Blob([delivery.bytes], { type: 'audio/wav' }), film);
    if (film !== null) {
      if (this.ask === null) {
        throw new Error('It is in your library, but Moody cannot take a message right now.');
      }
      await this.ask(layMessage(score, film), [score.id, film.id]);
    }
    return score;
  }

  /**
   * Keeps a file the app handed over: its document is stored with the project, after any stored
   * before it; anything else is the agent's to read while it works, and the person's download
   * otherwise.
   *
   * @param name The file's name.
   * @param saveAs Whether the app says the file is its document from now on.
   * @param bytes The file.
   * @param uses The names of the media the saved project still needs, or `null` for an app that does not say.
   */
  private keep(name: string, saveAs: boolean, bytes: ArrayBuffer, uses: readonly string[] | null): void {
    const session = this.openedAs;
    const agents = this.forAgent || Date.now() <= (this.agentFiles.get(name) ?? 0);
    const { document } = this.store.manifest;
    const { project } = this.app.browser;
    const known = saveAs || name === this.asked || name === document;
    const may = known || (project !== undefined && name.toLowerCase().endsWith(`.${project}`));
    // Asked now, while the app has the document in front that it saved, and answered in the order they were saved.
    const asked = known || !may ? Promise.resolve(known) : this.isDocument(name);
    if (!this.sorts && (known || !may)) {
      this.sort(known, name, bytes, uses, agents, session);
      return;
    }
    const before = this.sorting;
    this.sorts += 1;
    this.sorting = (async (): Promise<void> => {
      await before;
      this.sort(await asked, name, bytes, uses, agents, session);
      this.sorts -= 1;
    })();
    this.store.track(this.sorting);
  }

  /**
   * Stores a file the app handed over where it is the project, and hands it on where it is not.
   *
   * @param project Whether it is the project.
   * @param name The file's name.
   * @param bytes The file.
   * @param uses The names of the media the saved project still needs, or `null` for an app that does not say.
   * @param agents Whether the agent had the app write it.
   * @param session What of the store's sessions it was handed over in.
   */
  private sort(project: boolean, name: string, bytes: ArrayBuffer, uses: readonly string[] | null, agents: boolean, session: number): void {
    if (!project) {
      this.handOver(name, bytes, agents);
      return;
    }
    this.store.save(name, bytes, uses, session);
    const waiting = this.saveWaiters;
    this.saveWaiters = [];
    for (const waiter of waiting) {
      waiter();
    }
  }

  /**
   * Whether a file is the document the app has in front, as the app tells it: an app's Save gives
   * its document the file's path, and a copy or an export does not.
   *
   * @param name The file's name.
   * @returns Whether it is; `false` where the app cannot say.
   */
  private async isDocument(name: string): Promise<boolean> {
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    const document = api === null ? null : await this.inspect(api, DESCRIBE_MS);
    return document !== null && isString(document.path) && baseName(document.path) === name;
  }

  /**
   * Gives a copy or an export to whoever asked for it.
   *
   * @param name The file's name.
   * @param bytes The file.
   * @param agents Whether the agent had the app write it.
   */
  private handOver(name: string, bytes: ArrayBuffer, agents: boolean): void {
    this.agentFiles.delete(name);
    // An app with no table of its own keeps nothing it hands over, so it is kept here for the agent to read.
    if (this.frame !== null && apiOf(this.frame, this.app.id)?.readFile === null) {
      this.hand(name, bytes);
    }
    if (!agents) {
      download(name, bytes);
    }
  }

  /**
   * Keeps a file the app handed over for the agent to read, the newest in place of an older one of
   * its name, dropping the oldest past what is kept.
   *
   * @param name The file's name.
   * @param bytes The file.
   */
  private hand(name: string, bytes: ArrayBuffer): void {
    this.handed.delete(name);
    this.handed.set(name, bytes);
    let total = [...this.handed.values()].reduce((sum, file) => sum + file.byteLength, 0);
    for (const [oldest, file] of this.handed) {
      if (this.handed.size <= HANDED_FILES && total <= HANDED_BYTES) {
        break;
      }
      this.handed.delete(oldest);
      total -= file.byteLength;
    }
  }

  /**
   * Has the app keep what it would download, or stop keeping it once no work wants it kept.
   *
   * @param api The app's interface.
   * @param on Whether a piece of work starts wanting it, or stops.
   */
  private capture(api: CraftApi, on: boolean): void {
    if (api.captureDownloads === null) {
      return;
    }
    this.capturing = Math.max(0, this.capturing + (on ? 1 : -1));
    api.captureDownloads(this.capturing > 0);
  }

  /**
   * Has the app save its project, and waits until the store has it; a save asked for while one
   * is under way waits for that one.
   *
   * @param needed Whether what is not saved now is lost, so that a tab that cannot save says so.
   * @throws Error where the app does not save, or not in time.
   */
  private async save(needed = false): Promise<void> {
    const api = this.frame === null ? null : apiOf(this.frame, this.app.id);
    if (api === null || this.state.phase !== 'ready' || document.visibilityState === 'hidden') {
      if (needed) {
        throw new Error(`${this.app.name} has unsaved changes, and can save them only while its tab is in front.`);
      }
      return;
    }
    if (this.saving !== null) {
      await this.saving;
      return;
    }
    this.saving = this.saveWith(api).then(
      () => {
        this.unsaid = null;
      },
      (failure: unknown) => {
        this.unsaid = wordsOf(failure);
        throw failure;
      },
    );
    try {
      await this.saving;
    } finally {
      this.saving = null;
      this.onStore();
    }
  }

  /**
   * Saves the project through the app's own Save or Save As.
   *
   * @param api The app's interface.
   * @throws Error where the app has a Save and does not save, or not in time.
   */
  private async saveWith(api: CraftApi): Promise<void> {
    const commands = await this.saveCommands(api);
    if (commands.save === null && commands.saveAs === null) {
      // The app keeps its own work (LightCraft, in the browser's storage): there is nothing to store.
      return;
    }
    const path = await this.savePath(api);
    const command = path === null ? commands.save : (commands.saveAs ?? commands.save);
    if (command === null) {
      throw new Error(`${this.app.name} has no Save that writes the project where it was.`);
    }
    const session = this.openedAs;
    // A project that was never saved has no name of its own yet: it takes the Moody project's.
    this.asked = path === null ? this.store.manifest.document : baseName(path);
    const asked = { command, params: path === null ? {} : { path } };
    const late = `${this.app.name} did not save in time.`;
    if (this.bridge === 'api' && api.captureDownloads !== null && api.readFile !== null) {
      this.capture(api, true);
      try {
        const reply = await within(control(api, 'engine.execute', asked), SAVE_LIMIT_MS, late);
        await this.refusePending(api, reply);
        const name = isRecord(reply) && isString(reply.path) ? baseName(reply.path) : this.asked;
        if (name === null) {
          throw new Error(`${this.app.name} did not say what it saved.`);
        }
        // The revision is read first, so that a change made while the file is read counts as one.
        const revision = await this.revision(api);
        this.store.save(name, await this.captured(api, name), null, session);
        this.storedRevision = revision;
        const unsaved = await this.unsaved();
        if (this.running()) {
          this.set({ dirty: unsaved === true });
        }
      } finally {
        this.capture(api, false);
        this.asked = null;
      }
      return;
    }
    const handed = new Promise<void>((resolve) => {
      this.saveWaiters.push(resolve);
    });
    try {
      await this.refusePending(api, await within(control(api, 'engine.execute', asked), SAVE_LIMIT_MS, late));
      await within(handed, SAVE_LIMIT_MS, `${this.app.name} did not hand its project over in time.`);
    } finally {
      this.asked = null;
    }
  }

  /**
   * Finds the app's own Save and Save As in its list of commands.
   *
   * An app whose only command interface runs commands by id (`command`) has no control protocol
   * to list them by, and is taken to have neither.
   *
   * @param api The app's interface.
   * @returns Each by the id the app runs it by; neither where the app lists no commands.
   */
  private async saveCommands(api: CraftApi): Promise<SaveCommands> {
    if (this.known !== null) {
      return this.known;
    }
    let listed: unknown = [];
    try {
      listed = api.commands !== null ? await api.commands() : await api.request?.('engine.commands', {});
    } catch {
      // An app that cannot list its commands has no Save the page can find.
    }
    const entries: unknown[] = Array.isArray(listed) ? listed : isRecord(listed) && Array.isArray(listed.commands) ? listed.commands : [];
    const find = (names: readonly string[]): string | null => {
      for (const entry of entries) {
        if (isRecord(entry) && isString(entry.id)) {
          const aliases = arrayOf(isString)(entry.aliases) ? entry.aliases : [];
          if ([entry.id, ...aliases].some((id) => names.includes(id))) {
            return entry.id;
          }
        }
      }
      return null;
    };
    this.known = { save: find(SAVE_NAMES), saveAs: find(SAVE_AS_NAMES) };
    return this.known;
  }

  /**
   * Where a save writes the project: a path to Save As to, or `null` to Save where it was.
   *
   * @param api The app's interface.
   * @returns The path, or `null`.
   */
  private async savePath(api: CraftApi): Promise<string | null> {
    const { document } = this.store.manifest;
    if (document === null) {
      // Without an ending for the app's project files, the app's own Save names an untitled project.
      return this.app.browser.project === undefined
        ? null
        : `/projects/${fileName(this.projectName)}.${this.app.browser.project}`;
    }
    // A document the page handed the app has no file of the app's own, so its Save would ask for a name.
    const shown = await this.inspect(api);
    return shown !== null && shown.path === null ? `/projects/${document}` : null;
  }

  /**
   * Refuses a save the app answered with a question instead of saving (a dialog for options or a
   * name), and answers the dialog with Cancel, so that nothing waits on it.
   *
   * @param api The app's interface.
   * @param reply What the app answered.
   * @throws Error where it asked something.
   */
  private async refusePending(api: CraftApi, reply: unknown): Promise<void> {
    if (!isRecord(reply) || !isString(reply.pending)) {
      return;
    }
    await control(api, 'ui.dialog.cancel', {}).catch(() => {
      // A dialog that cannot be cancelled stays for the person to answer.
    });
    throw new Error(`${this.app.name} asked something before saving (${reply.pending}), which was answered with Cancel.`);
  }

  /**
   * Reads a file the app kept while it was keeping what it would download.
   *
   * @param api The app's interface.
   * @param name The file's name.
   * @returns The file.
   * @throws Error where the app did not keep it in time.
   */
  private async captured(api: CraftApi, name: string): Promise<ArrayBuffer> {
    const deadline = Date.now() + FILE_LIMIT_MS;
    for (;;) {
      const bytes = await Promise.resolve(api.readFile?.(name)).then(ownBytes, () => null);
      if (bytes !== null) {
        return bytes.buffer;
      }
      if (Date.now() > deadline) {
        throw new Error(`${this.app.name} did not hand ${name} over.`);
      }
      await pause(FILE_POLL_MS);
    }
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
    // An app that keeps what it would download only when asked keeps it while the agent works, for the agent to read.
    const keeping = this.bridge === 'api' && this.frame !== null ? apiOf(this.frame, this.app.id) : null;
    if (keeping !== null) {
      this.capture(keeping, true);
    }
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
      if (keeping !== null) {
        this.capture(keeping, false);
      }
      this.forAgent = false;
      this.set({ busy: null });
    }
    await reply(this.client, this.projectId, request.request, this.clientId, result);
    // An app that does not report its changes is asked after each command, which is when the agent changes it.
    if (request.op === 'call' && !this.reportsDirty) {
      void this.check();
    }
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
      const info: unknown = this.api().info?.();
      return {
        ok: true,
        result: {
          state: 'ready',
          version: this.app.browser.version,
          backend: isRecord(info) && isString(info.backend) ? info.backend : null,
          document: this.store.manifest.document,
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
        // A file the command writes (an export, a frame) is handed over later, when its job is done. Its path is
        // among the parameters of a control method (`app.export`), or of the command `engine.execute` runs.
        const inner = request.params?.params;
        for (const path of [request.params?.path, isRecord(inner) ? inner.path : undefined]) {
          if (isString(path)) {
            this.agentFiles.set(baseName(path), Date.now() + AGENT_FILE_MS);
          }
        }
        return { ok: true, result: { result: await control(api, request.method ?? '', request.params ?? {}) } };
      }
      case 'screenshot': {
        const shot = await this.picture(api);
        const name = `result-${request.request}-screen.png`;
        await this.client.browserPutFile(this.projectId, this.app.id, name, new Blob([shot.png], { type: 'image/png' }));
        return { ok: true, result: { width: shot.width, height: shot.height }, files: [name] };
      }
      case 'read': {
        const path = request.path ?? '';
        const bytes = await this.readOut(api, path);
        const name = `result-${request.request}-${baseName(path)}`;
        await this.client.browserPutFile(this.projectId, this.app.id, name, new Blob([bytes]));
        return { ok: true, result: { path, size: bytes.byteLength }, files: [name] };
      }
      case 'import':
        return {
          ok: true,
          result:
            api.importUrl === null
              ? await this.openFiles(request.files ?? [])
              : await this.importFiles(api.importUrl, request.files ?? []),
        };
    }
  }

  /**
   * Takes a picture of the app's screen: by the app's own `screenshot`, else by its control
   * protocol's `ui.screenshot`, else from its canvas, which its page keeps drawn for this.
   *
   * @param api The app's interface.
   * @returns The picture as a PNG, with its size.
   * @throws Error where the app gives no picture.
   */
  private async picture(api: CraftApi): Promise<{ png: Uint8Array<ArrayBuffer> | Blob; width: unknown; height: unknown }> {
    if (api.screenshot !== null || api.request !== null) {
      const shot: unknown = await (api.screenshot === null ? control(api, 'ui.screenshot', { data: true }) : api.screenshot({}));
      // The app names the base64 PNG as its control method does; `craft-web-api` copies it into `data` too.
      const data = isRecord(shot) ? [shot.pngBase64, shot.data].find(isString) : undefined;
      if (!isRecord(shot) || data === undefined) {
        throw new Error(`${this.app.name} gave no picture of its screen.`);
      }
      return { png: decodedPng(data), width: shot.width, height: shot.height };
    }
    const canvas = this.frame?.contentDocument?.querySelector('canvas') ?? null;
    const png =
      canvas === null
        ? null
        : await new Promise<Blob | null>((resolve) => {
            canvas.toBlob(resolve, 'image/png');
          });
    if (canvas === null || png === null) {
      throw new Error(`${this.app.name} has no picture of its screen to give.`);
    }
    return { png, width: canvas.width, height: canvas.height };
  }

  /**
   * Reads a file of the app's for the agent: from the app's own table where it has one, else from
   * the files it handed over here.
   *
   * @param api The app's interface.
   * @param path The file's path in the app's table, or its name.
   * @returns The file.
   * @throws Error where there is none, saying what there is.
   */
  private async readOut(api: CraftApi, path: string): Promise<Uint8Array<ArrayBuffer>> {
    if (api.readFile !== null) {
      const bytes = ownBytes(await api.readFile(path));
      if (bytes === null) {
        throw new Error(`${this.app.name} has no file at ${path}.`);
      }
      return bytes;
    }
    const kept = this.handed.get(baseName(path));
    if (kept === undefined) {
      const names = [...this.handed.keys()];
      throw new Error(
        `${this.app.name} keeps no files of its own in the browser, and has handed over no file named ${baseName(path)}. ` +
          (names.length === 0
            ? 'It has handed over nothing yet: a file it saves or exports while the agent works is handed over and can then be read by its name.'
            : `It has handed over: ${names.join(', ')}.`),
      );
    }
    return new Uint8Array(kept.slice(0));
  }

  /**
   * Imports library files into the app and notes them as the project's media.
   *
   * @param importUrl The app's own import of a file by its address.
   * @param files The files.
   * @returns What was imported, by tag, and what was not, in words.
   */
  private async importFiles(
    importUrl: NonNullable<CraftApi['importUrl']>,
    files: NonNullable<BrowserRequest['files']>,
  ): Promise<{ imported: Record<string, unknown>[]; errors: string[] }> {
    const session = this.openedAs;
    const assets = files.length === 0 ? [] : (await this.client.getLibrary(this.projectId)).assets;
    const imported: Record<string, unknown>[] = [];
    const errors: string[] = [];
    for (const file of files) {
      const answer: unknown = await importUrl(file.url, file.name);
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
      const asset = assetNamed(assets, file.tag);
      if (asset !== null) {
        this.store.note(baseName(path), asset.id, session);
      }
    }
    await within(this.store.stored(), STOP_MS, 'late').catch(() => {
      // It is stored later, and why not is on screen (`saveError`).
    });
    return { imported, errors };
  }

  /**
   * Brings library files into an app with no import of its own: each is fetched here and opened in
   * the app as a file the person drops on it opens (a drawing or a picture as a document of its
   * own, a photo into the library). Nothing is noted as the project's media, since what opens is
   * in the project's own file once the app saves it, or in the app's own storage.
   *
   * @param files The files.
   * @returns What was opened, by tag (`opened` says whether the app showed it took the file), and
   * what was not, in words.
   */
  private async openFiles(
    files: NonNullable<BrowserRequest['files']>,
  ): Promise<{ imported: Record<string, unknown>[]; errors: string[]; how: string }> {
    const imported: Record<string, unknown>[] = [];
    const errors: string[] = [];
    for (const file of files) {
      try {
        const response = await fetch(file.url);
        if (!response.ok) {
          throw new Error(`the library answered ${response.status}`);
        }
        const opened = await this.give(file.name, await response.arrayBuffer());
        imported.push({ tag: file.tag, name: file.name, path: null, item: null, opened });
      } catch (failure) {
        errors.push(`${file.tag}: ${wordsOf(failure)}`);
      }
    }
    return {
      imported,
      errors,
      how:
        `${this.app.name} has no import of its own in the browser: each file was opened as a file dropped on it opens ` +
        '(as a document of its own, or into its library), and one it does not read is listed under errors.',
    };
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
