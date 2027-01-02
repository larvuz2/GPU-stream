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
 * ({@link ProjectStore.forget}), after which whatever arrives late is stored nowhere until the project is
 * opened again. {@link ProjectStore.open} gives those bytes, or fails and says why: it never gives an
 * older project, or none, in their place without saying so. And bytes this store neither read nor wrote
 * are never replaced by anything but a save made just now, or the person's word
 * ({@link ProjectStore.overwrite}).
 *
 * **One store for one app of one project, for as long as the page lives** ({@link storeOf}). An engine
 * is let go of when the person leaves the project's page, and what it was storing is not: the next
 * engine of the project meets the same store, and is given what is held in place of what the storage has.
 *
 * **Stored one after another, the newest next.** The document is stored, then the manifest that
 * names it, so a manifest never names what is not there. What was saved while an earlier one was on its
 * way takes the place of any other waiting. Each has a time of its own ({@link limitOf}), after which it
 * is cut off and the newest is tried: enough for a slow connection, as nothing tells here how far one is,
 * and twice as long after every one that was cut off. What failed is tried again by itself, ever more
 * slowly, at the next save, and when asked ({@link ProjectStore.stored}); what the storage refused
 * outright waits for the last two.
 *
 * **Nothing that comes late goes over another's work.** The project may be saved in another browser or on
 * another computer meanwhile. So whatever is not stored at once as it is saved (what failed before, is
 * held for the next engine, or follows a loss of the connection) is stored only after the manifest and
 * the document the storage has were read, and are ones this store read or wrote itself. Where they are
 * not, nothing is stored, what is here is held ({@link StoreState.changed}), and the person decides; where
 * they cannot be read, it is tried later. A save stored at once, with all before it stored, is not preceded
 * by a reading and goes over whatever is there. And two things are still replaced: what another browser
 * stores between a reading and the end of the store that follows it, which is as long as the two take, and
 * what it stored before a file of this store's that was cut off lands over it, which nothing here can stop.
 *
 * **A store cut off may land all the same.** The storage may have the whole file and answer late, over
 * one stored after it. So for a minute after one was cut off or lost its answer, what is stored is read
 * back, and the newest is stored again where an older one of this store's own is found. The same goes
 * for one given up on its way, over what was opened after it. What another browser stored is left as it
 * is, also after the project was closed here. Only what lands later than that minute, or once the tab is
 * gone, is not noticed.
 *
 * **Other tabs wait.** While anything is on its way or held, the store has a lock the browser shares
 * across tabs (Web Locks). A tab that opens the project waits for it, and where it is still held then,
 * opens nothing and says which tab to look in. So a tab whose engine was taken over goes on to store
 * what it has, its manifest included. A tab that is frozen holds the lock until it is closed. A browser
 * without such locks is left with the reading above.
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
  /** Whether it is held because the project was changed somewhere else, which waits for the person's word. */
  changed: boolean;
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
  /** Whether it is as it was opened, and not one the app saved since. */
  opened: boolean;
  stored: boolean;
}

/** The project as the storage has it at one moment. */
interface Found extends Manifest {
  /** The manifest's text, or `null` where there is none. */
  text: string | null;
  /** The document it names, or `null`. */
  bytes: ArrayBuffer | null;
  /** What tells that document from others ({@link markOf}), or `null`. */
  mark: string | null;
  /** Whether this store read or wrote all of it itself. */
  ours: boolean;
}

/** The name the manifest is stored under. */
const MANIFEST = 'manifest.json';

/** How long a store may take whatever its size, how many bytes more a millisecond has to carry, and the most in all. */
const STORE_MS = 45_000;
const BYTES_PER_MS = 16;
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
const UNDER_WAY = 'Its last changes are still being stored. Start it again in a moment.';
const CHANGED = 'The project was changed somewhere else since it was opened here.';

/** Checks a value into a {@link Manifest}. */
const isManifest: Guard<Manifest> = (value): value is Manifest =>
  isRecord(value) &&
  nullable(isString)(value.document) &&
  arrayOf(
    (entry): entry is Manifest['media'][number] => isRecord(entry) && isString(entry.name) && isString(entry.asset),
  )(value.media);

/**
 * How long a store of a file may take: longer for a larger one, and for one tried after others were cut off.
 *
 * @param size The file's size in bytes.
 * @param cuts How many were cut off since one was stored.
 * @returns The limit in milliseconds.
 */
export function limitOf(size: number, cuts: number): number {
  return Math.min((STORE_MS + size / BYTES_PER_MS) * 2 ** cuts, MOST_MS);
}

/** Whether the storage refused a file as it is, so that the same one is refused again. */
function refused(failure: unknown): boolean {
  return failure instanceof ApiError && failure.status >= 400 && failure.status < 500 && !PASSING.includes(failure.status);
}

/** Whether the storage said itself that it has not taken a file, and no gateway ahead of it. */
function answered(failure: unknown): boolean {
  return failure instanceof ApiError && failure.status >= 400 && ![502, 504].includes(failure.status);
}

/** What tells a file from every other: its SHA-256, in hexadecimal. */
async function markOf(bytes: ArrayBuffer): Promise<string> {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), (byte) => byte.toString(16).padStart(2, '0')).join('');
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
  /** The document the storage's manifest is known to name, `null` where it names none, or `undefined` where that is not known. */
  private names: string | null | undefined = undefined;
  /** The manifests the storage may have by this store's doing, or had as the project was opened, and the marks of such documents. */
  private readonly ours = new Set<string>();
  private readonly seen = new Set<string>();
  /** Whether the storage is read before the next store, as what is stored there may be another's. */
  private unsure = false;
  /** What another browser stored in the meantime, until the person decides between it and what is held. */
  private foreign: Found | null = null;
  /** The media an earlier document of this opening used, and the newest does not. */
  private left: Manifest['media'] = [];
  /** The newest document saved, for as long as it may have to be stored again. */
  private last: Saved | null = null;
  /** Work whose end the project's files wait for: uploads to the library, and files not told apart yet. */
  private readonly tracked = new Set<Promise<void>>();
  /** Until when one that was cut off may still land, or 0. */
  private doubt = 0;
  /** Counts each put as it begins and as it ends, which tells whether one was under way between two moments. */
  private puts = 0;
  /** How many were cut off since one was stored. */
  private cuts = 0;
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
  /** How many are opening it, for whom nothing is let go meanwhile. */
  private opening = 0;
  /** Whether what is here is how the project is to be: from its opening until it is closed and settled, or given up. */
  private known = false;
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
    // For the page's life, as the store is: nobody knows what was stored while this page could not see it.
    window.addEventListener('offline', () => {
      this.unsure = true;
    });
  }

  /** What tells apart what came before {@link forget} from what comes after it, for {@link save} and {@link note}. */
  get session(): number {
    return this.epoch;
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
      changed: this.foreign !== null,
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
   * tab, or where the project was changed somewhere else and something is held here ({@link StoreState.changed}).
   */
  async open(): Promise<Opened> {
    this.opening += 1;
    try {
      return await this.give();
    } finally {
      this.opening -= 1;
      this.follow();
    }
  }

  private async give(): Promise<Opened> {
    if (this.tracked.size > 0) {
      await within(Promise.all(this.tracked), OPEN_WAIT_MS, 'Files of it are still on their way to your library. Start it again in a moment.');
    }
    const { last, kept, epoch, puts } = this;
    const held = this.known && !this.done;
    let bytes = last?.bytes ?? null;
    if (!held) {
      await this.others();
    }
    let found: Found | null = null;
    try {
      found = await this.survey();
    } catch (failure) {
      if (!held || last === null) {
        throw failure;
      }
      // It is given what is held, which is stored only once the storage can be read.
    }
    if (epoch !== this.epoch) {
      throw new Error('The project was closed without saving meanwhile. Start it again.');
    }
    if (last !== this.last || (!held && kept !== this.kept) || (held && found?.ours === false && (this.running || puts !== this.puts))) {
      // What was read, or is held, is no longer what it was when the reading began.
      throw new Error(UNDER_WAY);
    }
    if (held && found?.ours === false && !this.yields(found)) {
      this.foreign = found;
      this.failure = new ApiError(409, CHANGED);
      this.follow();
      throw this.failure;
    }
    if (found !== null && (!held || !found.ours)) {
      if (this.known && last !== null && this.doubt > 0 && (await this.behind(found))) {
        this.again();
      } else {
        if (held) {
          this.epoch += 1;
          this.cut?.abort();
        }
        this.adopt(found);
        ({ bytes } = found);
      }
    } else {
      bytes ??= found?.bytes ?? null;
    }
    this.opened = true;
    this.known = true;
    this.look(CHECK_MS);
    const { lost } = this;
    this.lost = null;
    if (!this.done) {
      this.start();
    }
    return { ...this.manifest, bytes: bytes?.slice(0) ?? null, lost };
  }

  /**
   * Takes a project the app saved, as the newest there is, and stores it.
   *
   * @param name The file's name, which the manifest names as the project's from then on.
   * @param bytes The file.
   * @param uses The names of the media it needs, or `null` for an app that does not say; the others are
   * dropped once it is stored.
   * @param session The {@link session} it was made in: one given up since stores nothing.
   */
  save(name: string, bytes: ArrayBuffer, uses: readonly string[] | null, session: number): void {
    if (!this.takes(session)) {
      return;
    }
    this.last = { name, bytes, uses, opened: false, stored: false };
    this.start();
  }

  /**
   * Notes a file of the app's as the project's media, in place of any of its name, newest last,
   * which is the order they are given back in.
   *
   * @param name The file's name in the app.
   * @param asset The entry it is the newest file of.
   * @param session The {@link session} it was brought in: one given up since stores nothing.
   */
  note(name: string, asset: string, session: number): void {
    if (!this.takes(session)) {
      return;
    }
    this.kept = { ...this.kept, media: [...this.kept.media.filter((media) => media.name !== name), { name, asset }] };
    const { last } = this;
    if (last !== null && last.uses !== null) {
      // A document saved before says nothing of a file that came after it.
      last.uses = [...last.uses, name];
    }
    // No save: it may come long after the last one.
    this.unsure ||= !this.running;
    this.start();
  }

  /** Whether what comes from a {@link session} is stored: also once it was closed, while it was not given up. */
  private takes(session: number): boolean {
    if (session !== this.epoch) {
      return false;
    }
    this.unsure ||= !this.known;
    this.known = true;
    return true;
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
    this.unsure = true;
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

  /** Gives up what is not stored, as the person asked, and whatever of it is still to come. The next opening gives what the storage has. */
  forget(): void {
    window.clearTimeout(this.timer);
    this.epoch += 1;
    this.cut?.abort();
    this.opened = false;
    this.known = false;
    this.last = null;
    this.failure = null;
    this.foreign = null;
    this.tries = 0;
    this.tracked.clear();
    this.look(CHECK_MS);
    this.follow();
  }

  /** Puts what is held over what was found to be stored somewhere else, as the person asked. With no document here there is nothing to put. */
  overwrite(): void {
    if (this.foreign === null || this.last === null) {
      return;
    }
    this.learn(this.foreign);
    this.has(this.foreign);
    this.foreign = null;
    this.failure = null;
    this.last.stored = false;
    this.start();
  }

  /** Whether everything is stored. */
  private get done(): boolean {
    const { last } = this;
    return this.tracked.size === 0 && (last === null || last.stored) && this.named;
  }

  /** Whether the storage has the manifest as it is to be. A project nothing was ever saved of needs none. */
  private get named(): boolean {
    return !this.known || this.text === JSON.stringify(this.kept) || (this.bare && this.kept.document === null && this.kept.media.length === 0);
  }

  /**
   * Whether what is here gives way to what another browser stored without a word: a document that is as it was opened,
   * or was stored before theirs, and no more that is not stored than which files were brought in, which stay in the
   * person's library.
   */
  private yields({ mark }: Found): boolean {
    const { last } = this;
    return last === null || last.opened || (last.stored && this.names === last.name && mark !== null && !this.seen.has(mark));
  }

  /** Whether nothing is on its way, and nothing waits for it. */
  private idle(): boolean {
    return this.done && !this.running;
  }

  /** Whether everything is stored, and nothing that was cut off can come after it. */
  private get settled(): boolean {
    return this.idle() && this.doubt === 0;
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
      if (!this.opened && this.opening === 0) {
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
        if (this.unsure) {
          await this.allowed();
          if (epoch !== this.epoch) {
            break;
          }
          this.unsure = false;
          continue;
        }
        if (unstored) {
          const mark = await markOf(last.bytes);
          if (epoch !== this.epoch) {
            break;
          }
          this.seen.add(mark);
          await this.put(last.name, new Blob([last.bytes]));
          if (epoch !== this.epoch) {
            break;
          }
          last.stored = true;
          const { media, left } = sortedByUse(this.kept.media, this.left, last.uses);
          this.left = left;
          this.kept = { document: last.name, media };
        }
        if (this.named) {
          continue;
        }
        if (this.kept.document === null && this.names !== null) {
          // Whatever came before this line, a project is never emptied by the list of its files.
          throw new ApiError(409, 'The list of the project’s files is not known here.');
        }
        const text = JSON.stringify(this.kept);
        this.text = null;
        this.bare = false;
        const { document } = this.kept;
        this.names = this.names === document ? document : undefined;
        this.ours.add(text);
        await this.put(MANIFEST, new Blob([text], { type: 'application/json' }));
        if (epoch !== this.epoch) {
          break;
        }
        this.text = text;
        this.names = document;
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
    this.unsure ||= failure !== null;
    this.failure = failure;
    const { waiters } = this;
    this.waiters = [];
    if (failure === null) {
      this.foreign = null;
      this.tries = 0;
      this.cuts = 0;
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
   * Reads the project as the storage has it.
   *
   * @param limited Whether the reading ends by the time a store would.
   * @returns What is there, and whether all of it is this store's.
   * @throws Error where the storage does not give it, or not in time.
   */
  private async survey(limited = false): Promise<Found> {
    const read = (file: string, size: number): Promise<ArrayBuffer | null> => {
      const reading = this.files.read(file);
      return limited ? within(reading, limitOf(size, this.cuts), LATE) : reading;
    };
    const kept = await read(MANIFEST, 0);
    const text = kept === null ? null : new TextDecoder().decode(kept);
    const manifest: unknown = text === null ? { document: null, media: [] } : JSON.parse(text);
    if (!isManifest(manifest)) {
      throw new Error('The list of the project’s files cannot be read.');
    }
    const size = this.last?.bytes.byteLength ?? 0;
    const bytes = manifest.document === null ? null : await read(manifest.document, size);
    const mark = bytes === null ? null : await markOf(bytes);
    return { ...manifest, text, bytes, mark, ours: (text === null || this.ours.has(text)) && (mark === null || this.seen.has(mark)) };
  }

  /** Takes what the storage has as the project. */
  private adopt(found: Found): void {
    this.left = [];
    this.last = found.document === null || found.bytes === null ? null : { name: found.document, bytes: found.bytes, uses: null, opened: true, stored: true };
    this.failure = null;
    this.foreign = null;
    this.kept = { document: found.document, media: found.media };
    this.has(found);
    this.unsure = false;
    this.learn(found);
  }

  /** Counts what was read as known here, so that it may be replaced. */
  private learn({ text, mark }: Found): void {
    if (text !== null) {
      this.ours.add(text);
    }
    if (mark !== null) {
      this.seen.add(mark);
    }
  }

  /** Whether what was found is an older one of this store's own, which was cut off and landed since, in place of its newest. */
  private async behind({ document, text, mark, ours }: Found): Promise<boolean> {
    const { last } = this;
    if (text === null) {
      return false;
    }
    if (last === null) {
      // A document given up before its first store was done is no reason to empty the project.
      return ours && document === null && text !== JSON.stringify(this.kept);
    }
    const newest = await markOf(last.bytes);
    if (!ours) {
      return mark !== null && mark !== newest && this.seen.has(mark);
    }
    return text !== JSON.stringify(this.kept) || document !== last.name || mark !== newest;
  }

  /** Has the newest stored again, over an older one of this store's that was found in its place. */
  private again(): void {
    this.text = null;
    this.bare = false;
    if (this.last !== null) {
      this.last.stored = false;
    }
    this.unsure = true;
  }

  /**
   * Makes sure that nothing another browser stored is replaced.
   *
   * @throws ApiError where it stored something, until the person decided; Error where that cannot be told now.
   */
  private async allowed(): Promise<void> {
    const { epoch } = this;
    const found = this.foreign ?? (await this.survey(true).catch((failure: unknown) => {
      this.late(failure);
      // Whatever its status, it is no refusal of what is to be stored, so it is tried again.
      throw new Error(wordsOf(failure), { cause: failure });
    }));
    if (!found.ours && epoch === this.epoch) {
      if (!this.opened && this.opening === 0 && this.yields(found)) {
        this.adopt(found);
        return;
      }
      this.foreign = found;
      throw new ApiError(409, CHANGED);
    }
    if (epoch === this.epoch) {
      this.has(found);
      if (this.last === null && found.document !== null) {
        // One given up landed all the same, in a project that had none: a file brought in since joins its list, and does not empty it.
        const names = new Set(this.kept.media.map(({ name }) => name));
        this.kept = { document: found.document, media: [...found.media.filter(({ name }) => !names.has(name)), ...this.kept.media] };
      }
    }
  }

  /** Takes note of the manifest the storage has, so that the one here is stored where it is another. */
  private has({ document, text }: Found): void {
    this.text = text;
    this.bare = text === null;
    this.names = document;
  }

  /** Counts what took longer than it may. */
  private late(failure: unknown): void {
    if (wordsOf(failure) === LATE) {
      this.cuts += 1;
    }
  }

  /** Puts one file in the storage, within its time. */
  private async put(name: string, file: Blob): Promise<void> {
    const cut = new AbortController();
    this.cut = cut;
    const ended = new Promise<never>((_, reject) => {
      cut.signal.addEventListener('abort', () => {
        reject(new Error('Given up.'));
      });
    });
    this.puts += 1;
    const put = this.files.put(name, file, cut.signal);
    try {
      await within(Promise.race([put, ended]), limitOf(file.size, this.cuts), LATE);
    } catch (failure) {
      this.late(failure);
      if (!answered(failure)) {
        this.doubt = Date.now() + DOUBT_MS;
        put.then(
          () => {
            this.look(0);
          },
          () => undefined,
        );
        cut.abort();
      }
      throw failure;
    } finally {
      this.puts += 1;
    }
  }

  /** Reads back, after a while, what may have been replaced by a file that was cut off. */
  private look(milliseconds: number): void {
    window.clearTimeout(this.checking);
    if (this.doubt > 0) {
      this.checking = window.setTimeout(() => {
        void this.check();
      }, milliseconds);
    }
  }

  private async check(): Promise<void> {
    const { doubt, last, epoch } = this;
    const over = Date.now() >= doubt;
    if (this.known) {
      if (!this.idle()) {
        // Looked at again once everything is stored.
        return;
      }
      const found = await this.survey(true).catch(() => null);
      const behind = found !== null && (await this.behind(found));
      if (!this.idle() || last !== this.last || epoch !== this.epoch) {
        return;
      }
      if (found === null) {
        this.look(LOOK_AGAIN_MS);
        return;
      }
      if (behind) {
        this.again();
        this.start();
        return;
      }
      // What another browser stored since is left as it is, and the next save asks.
      this.unsure ||= !found.ours;
    }
    if (over && this.doubt === doubt) {
      this.doubt = 0;
    }
    this.follow();
    this.look(Math.max(0, this.doubt - Date.now()));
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
