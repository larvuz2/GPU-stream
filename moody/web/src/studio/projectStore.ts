/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one way an app's saved project goes to the project's storage and comes back from it.
 *
 * **The contract.** The bytes last given to {@link ProjectStore.save} are, at any moment, stored,
 * held here with {@link StoreState.error} saying why they are not, or given up by someone's word
 * ({@link ProjectStore.forget}). {@link ProjectStore.open} gives those bytes, or fails and says why:
 * it never gives an older project, or none, in their place without saying so.
 *
 * **One store for one app of one project, for as long as the page lives** ({@link storeOf}). An engine
 * is let go of when the person leaves the project's page, and what it was storing is not: the next
 * engine of the project meets the same store, and is given what is held in place of what the storage has.
 *
 * **Stored one after another, the newest next.** The document is stored, then the manifest that
 * names it, so a manifest never names what is not there. What was saved while an earlier one was on its
 * way takes the place of any other waiting. Each has a time of its own ({@link limitOf}), after which it
 * is cut off and the newest is tried. What failed is tried again by itself, ever more slowly, at
 * the next save, and when asked ({@link ProjectStore.stored}); what the storage refused outright
 * waits for the last two.
 *
 * **A store cut off may land all the same.** The storage may have the whole file and answer late, over
 * one stored after it. So for a minute after one was cut off or lost its answer, what is stored is read
 * back and stored again where it is not the newest, and one that says it landed is answered with the
 * newest at once. The same goes for one given up on its way, over what was opened after it. Only what
 * lands later than that, or once the tab is gone, is not noticed.
 *
 * **Other tabs wait.** While anything is on its way or held, the store has a lock the browser shares
 * across tabs (Web Locks). A tab that opens the project waits for it, and where it is still held then,
 * opens nothing and says which tab to look in. So a tab whose engine was taken over goes on to store
 * what it has, its manifest included; should the storage's manifest be one it does not know by then, it
 * stores nothing over it and says so. A tab that is frozen holds the lock until it is closed.
 *
 * The browser asks before the page is left while anything is not stored.
 * @module
 */
import { ApiError, type ControlPlane } from '../lib/api';
import { arrayOf, isRecord, isString, nullable, type Guard } from '../lib/narrow';
import { sortedByUse } from './engineLibrary';
import { within, wordsOf } from './waiting';

/** What a project keeps of an app in the tab, beside the files themselves. */
export interface Manifest {
  /** The name of the saved project file the app opens, or `null` before the first save. */
  document: string | null;
  /** The library files the project uses, each by its name in the app and the entry it is the newest file of. */
  media: { name: string; asset: string }[];
}

/** The project as an app is given it. */
export interface Opened extends Manifest {
  /** The document, or `null` where there is none, or the storage has no file of its name. */
  bytes: ArrayBuffer | null;
  /** What of the person's work did not make it, in a sentence, or `null`. */
  lost: string | null;
}

/** How the store stands, for those who follow it. */
export interface StoreState {
  /** Whether anything is not stored yet. */
  storing: boolean;
  /** Why the last try failed, or `null` where it did not. */
  error: string | null;
  /** The name of the document that is held and not stored, or `null`. */
  held: string | null;
}

/** The project's storage: reads a file, `null` where there is none, and puts one in place of any of its name. */
export interface Files {
  read: (name: string) => Promise<ArrayBuffer | null>;
  put: (name: string, file: Blob, signal: AbortSignal) => Promise<void>;
}

/** A document the app saved. */
interface Saved {
  name: string;
  bytes: ArrayBuffer;
  /** The names of the media it needs, or `null` for an app that does not say. */
  uses: readonly string[] | null;
  stored: boolean;
}

/** The name the manifest is stored under. */
const MANIFEST = 'manifest.json';

/** How long a store may take whatever its size, how many bytes more a millisecond has to carry, and the most in all. */
const STORE_MS = 45_000;
const BYTES_PER_MS = 128;
const MOST_MS = 600_000;

/** How long what failed waits for its next try, the last for every one after. */
const AGAIN_MS = [5_000, 10_000, 20_000, 40_000, 60_000];

/** How long a store that was cut off may still land, and how soon what is stored is first read back. */
const DOUBT_MS = 60_000;
const CHECK_MS = 5_000;

/** How soon it is read back again where the storage did not give it. */
const LOOK_AGAIN_MS = 20_000;

/** How long an opening waits for another tab, and for files still on their way to the library. */
const OPEN_WAIT_MS = 30_000;

/** The statuses of a refusal that may pass by itself: a sign-in being renewed, a request that took long, too many at once. */
const PASSING = [401, 408, 425, 429];

const LATE = 'The project’s storage did not answer in time.';

/** Checks a value into a {@link Manifest}. */
const isManifest: Guard<Manifest> = (value): value is Manifest =>
  isRecord(value) &&
  nullable(isString)(value.document) &&
  arrayOf(
    (entry): entry is Manifest['media'][number] => isRecord(entry) && isString(entry.name) && isString(entry.asset),
  )(value.media);

/**
 * How long a store of a file may take: the same for every small one, and more for one a slow connection needs more for.
 *
 * @param size The file's size in bytes.
 * @returns The limit in milliseconds.
 */
export function limitOf(size: number): number {
  return Math.min(STORE_MS + size / BYTES_PER_MS, MOST_MS);
}

/** Whether the storage refused a file as it is, so that the same one is refused again. */
function refused(failure: unknown): boolean {
  return failure instanceof ApiError && failure.status >= 400 && failure.status < 500 && !PASSING.includes(failure.status);
}

/** Whether the storage said itself that it has not taken a file, and no gateway ahead of it. */
function answered(failure: unknown): boolean {
  return failure instanceof ApiError && failure.status >= 400 && ![502, 504].includes(failure.status);
}

/** Whether two files are the same. */
function same(one: ArrayBuffer, other: ArrayBuffer): boolean {
  const left = new Uint8Array(one);
  const right = new Uint8Array(other);
  return left.length === right.length && left.every((byte, index) => byte === right[index]);
}

/** What one app of one project has stored, and has yet to. */
export class ProjectStore {
  private readonly files: Files;
  private readonly lockName: string;
  private readonly locks: LockManager | null;
  private readonly listeners = new Set<() => void>();
  /** The manifest the storage is to have, by what is stored. */
  private kept: Manifest = { document: null, media: [] };
  /** The manifest as the storage has it, or `null` where that is not known or there is none. */
  private text: string | null = null;
  /** Whether the storage has no manifest, as nothing was ever stored of the project. */
  private bare = true;
  /** The manifests the storage may have by this store's doing, or had as the project was opened. */
  private readonly ours = new Set<string>();
  /** The media an earlier document of this opening used, and the newest does not. */
  private left: Manifest['media'] = [];
  /** The newest document saved, for as long as it may have to be stored again. */
  private last: Saved | null = null;
  /** Work whose end the project's files wait for: uploads to the library, and files not told apart yet. */
  private readonly tracked = new Set<Promise<void>>();
  /** The names whose file may be replaced by one cut off, each with when that is over. */
  private readonly doubts = new Map<string, number>();
  private running = false;
  /** Ends the store on its way, and counts how often what was held was given up. */
  private cut: AbortController | null = null;
  private epoch = 0;
  private tries = 0;
  private timer = 0;
  private checking = 0;
  private failure: unknown = null;
  private waiters: { done: () => void; failed: (failure: unknown) => void }[] = [];
  /** Whether an engine of this page has the project open, and whether another tab took it from it. */
  private opened = false;
  /** Whether what is here is how the project is to be: from its opening until it is closed and settled, or given up. */
  private known = false;
  private taken = false;
  private lost: string | null = null;
  /** Lets go of the lock other tabs wait for, while it is held. */
  private release: (() => void) | null = null;
  /** Whether it waits for that lock of the other tabs itself. */
  private asking = false;

  /**
   * @param files The project's storage.
   * @param lockName What the lock other tabs wait for is called.
   * @param locks The browser's locks, or `null` where it has none.
   */
  constructor(files: Files, lockName: string, locks: LockManager | null) {
    this.files = files;
    this.lockName = lockName;
    this.locks = locks;
  }

  /**
   * Follows the store.
   *
   * @param listener Called whenever what {@link state} gives may have changed.
   * @returns What stops following.
   */
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /** How the store stands now. */
  get state(): StoreState {
    return {
      storing: !this.done,
      error: this.failure === null ? null : wordsOf(this.failure),
      held: this.last !== null && !this.done ? this.last.name : null,
    };
  }

  /** The project as it is now, whether or not it is stored yet. */
  get manifest(): Manifest {
    const { last } = this;
    return last === null || last.stored ? this.kept : { document: last.name, media: sortedByUse(this.kept.media, this.left, last.uses).media };
  }

  /** The document that is held and not stored, for the person to take, or `null`. */
  get held(): { name: string; bytes: ArrayBuffer } | null {
    return this.done ? null : this.last;
  }

  /**
   * Opens the project: what is held here, and otherwise what the storage has.
   *
   * @returns The project.
   * @throws Error where the storage does not give it, where files of it are still on their way, here or in another
   * tab, or where another tab stored a later one than is held here.
   */
  async open(): Promise<Opened> {
    if (this.tracked.size > 0) {
      await within(Promise.all(this.tracked), OPEN_WAIT_MS, 'Files of it are still on their way to your library. Start it again in a moment.');
    }
    let doubted: string[] = [];
    if (this.settled || !this.known) {
      await this.others();
      // What may land while this reads is looked for once more after it.
      doubted = [...this.doubts.keys()];
      this.left = [];
      this.last = null;
      const kept = await this.files.read(MANIFEST);
      const text = kept === null ? null : new TextDecoder().decode(kept);
      const manifest: unknown = text === null ? { document: null, media: [] } : JSON.parse(text);
      if (!isManifest(manifest)) {
        throw new Error('The list of the project’s files cannot be read.');
      }
      this.kept = manifest;
      this.text = text;
      this.bare = text === null;
      if (this.doubts.size === 0) {
        this.ours.clear();
      }
      if (text !== null) {
        this.ours.add(text);
      }
    } else {
      await this.allowed();
    }
    const { document, media } = this.manifest;
    const held: Saved | null = this.last;
    const bytes = held?.bytes ?? (document === null ? null : await this.files.read(document));
    for (const name of doubted) {
      this.doubts.set(name, this.doubts.get(name) ?? Date.now());
    }
    if (held === null && !this.settled && document !== null && bytes !== null) {
      // What was given up before may still land over it.
      this.last = { name: document, bytes, uses: null, stored: true };
    }
    this.opened = true;
    this.known = true;
    this.taken = false;
    this.look(CHECK_MS);
    const { lost } = this;
    this.lost = null;
    this.follow();
    return { document, media, bytes: bytes?.slice(0) ?? null, lost };
  }

  /**
   * Takes a project the app saved, as the newest there is, and stores it.
   *
   * @param name The file's name, which the manifest names as the project's from then on.
   * @param bytes The file.
   * @param uses The names of the media it needs, or `null` for an app that does not say; the others are
   * dropped once it is stored.
   */
  save(name: string, bytes: ArrayBuffer, uses: readonly string[] | null): void {
    this.last = { name, bytes, uses, stored: false };
    this.start();
  }

  /**
   * Notes a file of the app's as the project's media, in place of any of its name, newest last,
   * which is the order they are given back in.
   *
   * @param name The file's name in the app.
   * @param asset The entry it is the newest file of.
   */
  note(name: string, asset: string): void {
    this.kept = { ...this.kept, media: [...this.kept.media.filter((media) => media.name !== name), { name, asset }] };
    const { last } = this;
    if (last !== null && last.uses !== null) {
      // A document saved before says nothing of a file that came after it.
      last.uses = [...last.uses, name];
    }
    this.start();
  }

  /**
   * Counts work whose end the project's files wait for as not stored until it ends.
   *
   * @param work The work, which sees to its own failures.
   */
  track(work: Promise<void>): void {
    this.tracked.add(work);
    this.follow();
    void work.finally(() => {
      this.tracked.delete(work);
      this.follow();
    });
  }

  /**
   * Waits until everything is stored, trying at once what failed before.
   *
   * @throws Error with why, where a try fails.
   */
  async stored(): Promise<void> {
    await Promise.all(this.tracked);
    if (this.done) {
      return;
    }
    await new Promise<void>((done, failed) => {
      this.waiters.push({ done, failed });
      this.start();
    });
  }

  /** Learns that another tab has the project now: what is not stored yet is stored only where that tab has stored nothing. */
  takenOver(): void {
    this.taken = true;
    this.close();
  }

  /** Learns that no engine of this page has the project open. What is not stored goes on being stored. */
  close(): void {
    this.opened = false;
    this.follow();
  }

  /**
   * Notes work of the person's that is gone, to be said at the next opening.
   *
   * @param what It, in a sentence.
   */
  lose(what: string): void {
    this.lost = this.lost === null ? what : `${this.lost} ${what}`;
  }

  /** Gives up what is not stored, as the person asked. The next opening gives what the storage has. */
  forget(): void {
    window.clearTimeout(this.timer);
    this.epoch += 1;
    this.cut?.abort();
    this.opened = false;
    this.known = false;
    this.last = null;
    this.failure = null;
    this.kept = { document: null, media: [] };
    this.text = JSON.stringify(this.kept);
    this.look(CHECK_MS);
    this.follow();
  }

  /** Whether everything is stored. */
  private get done(): boolean {
    const { last } = this;
    return this.tracked.size === 0 && (last === null || last.stored) && this.named;
  }

  /** Whether the storage has the manifest as it is to be. A project nothing was ever saved of needs none. */
  private get named(): boolean {
    return this.text === JSON.stringify(this.kept) || (this.bare && this.kept.document === null && this.kept.media.length === 0);
  }

  /** Whether everything is stored, and nothing that was cut off can come after it. */
  private get settled(): boolean {
    return this.done && !this.running && this.doubts.size === 0;
  }

  /** Waits until no other tab has anything of the project on its way. */
  private async others(): Promise<void> {
    if (this.locks === null) {
      return;
    }
    const waiting = new AbortController();
    // Its own hold is let go of meanwhile, which would keep it waiting as well.
    this.asking = true;
    this.release?.();
    this.release = null;
    try {
      await within(this.locks.request(this.lockName, { signal: waiting.signal }, () => undefined), OPEN_WAIT_MS, LATE);
    } catch {
      waiting.abort();
      throw new Error('Another tab of this browser is not done storing its changes to this project. Look at that tab, or close it, and start it here again in a minute.');
    } finally {
      this.asking = false;
      this.follow();
    }
  }

  /** Tells those following, and holds the lock, the question before leaving, and the newest document for as long as they are needed. */
  private follow(): void {
    if (this.done) {
      window.removeEventListener('beforeunload', this.ask);
    } else {
      window.addEventListener('beforeunload', this.ask);
    }
    if (!this.settled) {
      this.hold();
    } else {
      this.release?.();
      this.release = null;
      if (!this.opened) {
        this.last = null;
        this.known = false;
      }
    }
    for (const listener of this.listeners) {
      listener();
    }
  }

  private readonly ask = (event: BeforeUnloadEvent): void => {
    event.preventDefault();
  };

  private hold(): void {
    if (this.release !== null || this.locks === null || this.asking) {
      return;
    }
    const over = new Promise<void>((resolve) => {
      this.release = resolve;
    });
    this.locks.request(this.lockName, { mode: 'shared' }, () => over).catch(() => {
      // A browser that keeps no locks for the page: then no other tab asks for one.
    });
  }

  /** Stores what is not stored, now. */
  private start(): void {
    window.clearTimeout(this.timer);
    if (!this.running) {
      void this.run();
    }
    this.follow();
  }

  /** Stores the newest until nothing newer is left, or one fails. */
  private async run(): Promise<void> {
    this.running = true;
    const { epoch } = this;
    let failure: unknown = null;
    try {
      for (;;) {
        const { last } = this;
        const unstored = last !== null && !last.stored;
        if (!unstored && this.named) {
          break;
        }
        await this.allowed();
        if (epoch !== this.epoch) {
          break;
        }
        if (unstored) {
          await this.put(last.name, new Blob([last.bytes]));
          if (epoch !== this.epoch) {
            break;
          }
          last.stored = true;
          const { media, left } = sortedByUse(this.kept.media, this.left, last.uses);
          this.left = left;
          this.kept = { document: last.name, media };
        }
        const text = JSON.stringify(this.kept);
        if (this.text !== text) {
          this.text = null;
          this.bare = false;
          this.ours.add(text);
          await this.put(MANIFEST, new Blob([text], { type: 'application/json' }));
          if (epoch !== this.epoch) {
            break;
          }
          this.text = text;
        }
      }
    } catch (thrown) {
      failure = thrown;
    }
    this.running = false;
    if (epoch !== this.epoch) {
      // What this was storing is given up; what came since is not.
      this.look(CHECK_MS);
      this.start();
      return;
    }
    this.failure = failure;
    const { waiters } = this;
    this.waiters = [];
    if (failure === null) {
      this.tries = 0;
      this.look(CHECK_MS);
    } else if (!refused(failure)) {
      this.timer = window.setTimeout(
        () => {
          this.start();
        },
        AGAIN_MS[Math.min(this.tries, AGAIN_MS.length - 1)],
      );
      this.tries += 1;
    }
    this.follow();
    for (const { done, failed } of waiters) {
      if (failure === null) {
        done();
      } else {
        failed(failure);
      }
    }
  }

  /**
   * Makes sure that nothing is stored over what another tab stored.
   *
   * @throws ApiError where it stored something.
   */
  private async allowed(): Promise<void> {
    if (!this.taken) {
      return;
    }
    const found = await within(this.files.read(MANIFEST), STORE_MS, LATE);
    if (found !== null && !this.ours.has(new TextDecoder().decode(found))) {
      throw new ApiError(409, 'Another tab stored a later version of this project.');
    }
  }

  /** Puts one file in the storage, within its time. */
  private async put(name: string, file: Blob): Promise<void> {
    const cut = new AbortController();
    this.cut = cut;
    const ended = new Promise<never>((_, reject) => {
      cut.signal.addEventListener('abort', () => {
        reject(new Error(LATE));
      });
    });
    const put = this.files.put(name, file, cut.signal);
    try {
      await within(Promise.race([put, ended]), limitOf(file.size), LATE);
    } catch (failure) {
      if (!answered(failure)) {
        this.doubts.set(name, Date.now() + DOUBT_MS);
        put.then(
          () => {
            this.landed(name);
          },
          () => undefined,
        );
        cut.abort();
      }
      throw failure;
    }
  }

  /** Stores the newest again, as an older one of a name may have come over it. */
  private landed(name: string): void {
    if (!this.known) {
      return;
    }
    if (name === MANIFEST) {
      this.text = null;
      this.bare = false;
    }
    if (this.last?.name === name) {
      this.last.stored = false;
    }
    this.start();
  }

  /** Reads back, after a while, what may have been replaced by a file that was cut off. */
  private look(milliseconds: number): void {
    window.clearTimeout(this.checking);
    if (this.doubts.size > 0) {
      this.checking = window.setTimeout(() => {
        void this.check();
      }, milliseconds);
    }
  }

  private async check(): Promise<void> {
    for (const [name, until] of this.doubts) {
      const { last } = this;
      const over = Date.now() >= until;
      const listed = name === MANIFEST && this.known;
      const newest = listed ? new TextEncoder().encode(JSON.stringify(this.kept)).buffer : last?.name === name ? last.bytes : null;
      const found = newest === null ? null : await within(this.files.read(name), STORE_MS, LATE).catch(() => undefined);
      if (this.running || last !== this.last) {
        // Looked at again once what is on its way is stored.
        return;
      }
      if (found === undefined) {
        this.look(LOOK_AGAIN_MS);
        return;
      }
      if (newest !== null && (found === null ? !(listed && this.bare) : !same(found, newest))) {
        this.landed(name);
        return;
      }
      if (over && this.doubts.get(name) === until) {
        this.doubts.delete(name);
      }
    }
    this.follow();
    this.look(Math.max(0, Math.min(...this.doubts.values()) - Date.now()));
  }
}

/** The stores of this page, by the control plane they store with, then by project and app. */
const stores = new WeakMap<object, Map<string, ProjectStore>>();

/**
 * The page's store of an app's project: the same for every engine of the app on the project.
 *
 * @param client The control plane.
 * @param projectId The project.
 * @param app The app.
 * @returns The store.
 */
export function storeOf(client: Pick<ControlPlane, 'browserReadFile' | 'browserPutFile'>, projectId: string, app: string): ProjectStore {
  const all = stores.get(client) ?? new Map<string, ProjectStore>();
  stores.set(client, all);
  const key = `${projectId}:${app}`;
  const store =
    all.get(key) ??
    new ProjectStore(
      {
        read: (name) => client.browserReadFile(projectId, app, name),
        put: (name, file, signal) => client.browserPutFile(projectId, app, name, file, signal),
      },
      `moody-store:${key}`,
      'locks' in navigator ? navigator.locks : null,
    );
  all.set(key, store);
  return store;
}
