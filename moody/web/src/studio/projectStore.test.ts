/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that the last project the person saved is stored, held, or said to be lost, whatever the
 * storage does (`projectStore.ts`), over stand-ins for the clock, the storage, and the browser's
 * locks (`npm test -- studio/projectStore`): the named cases first, then random sequences of them. A
 * failure throws.
 * @module
 */
import { ApiError } from '../lib/api';
import { LocksStandIn } from './locksStandIn';
import { limitOf, ProjectStore, type Files } from './projectStore';
import { wordsOf } from './waiting';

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

/** The clock of the page, which goes on only as {@link pass} says. */
let now = 0;
let timers: { id: number; at: number; work: () => void }[] = [];
let ids = 0;
/** How many reads of a file's bytes, which Node does in its own time, are under way. */
let reading = 0;
const asking = new Set<unknown>();
/** What hears that the connection is gone. */
const offline: unknown[] = [];
Date.now = () => now;
const { subtle } = crypto;
const digest = subtle.digest.bind(subtle);
subtle.digest = async (algorithm, data): Promise<ArrayBuffer> => {
  reading += 1;
  try {
    return await digest(algorithm, data);
  } finally {
    reading -= 1;
  }
};
Object.defineProperty(globalThis, 'window', {
  value: {
    setTimeout: (work: () => void, ms = 0) => {
      ids += 1;
      timers.push({ id: ids, at: now + ms, work });
      return ids;
    },
    clearTimeout: (id: number) => {
      timers = timers.filter((timer) => timer.id !== id);
    },
    addEventListener: (type: string, hear: unknown) => (type === 'offline' ? offline.push(hear) : asking.add(hear)),
    removeEventListener: (_type: string, hear: unknown) => asking.delete(hear),
  },
});

/** Called each once the work Node has at hand is done. */
const turns: (() => void)[] = [];
const turning = new MessageChannel();
turning.port1.onmessage = () => {
  turns.shift()?.();
};

/** Lets everything happen that waits for no clock. */
async function rest(): Promise<void> {
  for (let idle = 0; idle < 2; idle += reading === 0 ? 1 : 0) {
    await new Promise<void>((resolve) => {
      turns.push(resolve);
      turning.port2.postMessage(null);
    });
  }
}

/** Lets time pass, and everything happen that happens in it. */
async function pass(ms: number): Promise<void> {
  const end = now + ms;
  await rest();
  for (;;) {
    const next = timers.filter(({ at }) => at <= end).sort((one, other) => one.at - other.at || one.id - other.id)[0];
    if (next === undefined) {
      break;
    }
    timers = timers.filter((timer) => timer !== next);
    now = Math.max(now, next.at);
    next.work();
    await rest();
  }
  now = end;
}

/** What work gives or why it fails, with the time that takes passing. */
async function outcome<T>(work: Promise<T>): Promise<{ value: T } | { why: string }> {
  const ended: ({ value: T } | { why: string })[] = [];
  void work.then(
    (value) => ended.push({ value }),
    (failure: unknown) => ended.push({ why: wordsOf(failure) }),
  );
  for (let waited = 0; waited < 1200; waited += 1) {
    await rest();
    const [end] = ended;
    if (end !== undefined) {
      return end;
    }
    await pass(500);
  }
  throw new Error('it never ended');
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => window.setTimeout(resolve, ms));

/**
 * What the storage does with a file: takes it after a while; refuses it; takes it and loses the answer; never answers
 * and never takes it; takes it a while after it was cut off; or takes it then and answers as well.
 */
interface Mood {
  does: 'take' | 'refuse' | 'mute' | 'hang' | 'after' | 'late';
  ms: number;
}

const NAME = 'My film.ambient';

/** The project's storage, which outlives every tab. */
class Storage {
  readonly kept = new Map<string, string>();
  mood: (size: number) => Mood = () => ({ does: 'take', ms: 0 });
  readMood: () => Mood = () => ({ does: 'take', ms: 0 });
  puts: string[] = [];
  /** What another browser stored last, and when, until it is replaced. */
  theirs: { text: string; at: number } | null = null;
  /** Whether the manifest is the one another browser stored. */
  theirList = false;
  /** What replaced it that should not have: a store that neither was a save just made nor read it before. */
  readonly wrongs: string[] = [];

  /** Another browser saves the project here, which takes it no time. */
  elsewhere(text: string, name = NAME): void {
    this.kept.set(name, text);
    this.kept.set('manifest.json', JSON.stringify({ document: name, media: [] }));
    this.theirs = { text, at: now };
    this.theirList = true;
    this.landed.add(text);
    this.others.add(text);
  }

  /** The storage as one tab reaches it. */
  get files(): Files {
    return this.through({ sure: true });
  }

  /** The same, by a link that says whether all the tab stored before was answered. */
  through(link: { sure: boolean }): Files {
    /** When the tab first began to read what is there since its last store, or `null`. */
    let read: number | null = null;
    return {
      read: async (name) => {
        const { does, ms } = this.readMood();
        const began = now;
        await sleep(ms);
        if (does === 'refuse') {
          throw new ApiError(403, 'Could not read it from the project’s storage.');
        }
        if (name === 'manifest.json') {
          read ??= began;
        }
        const text = this.kept.get(name);
        return text === undefined ? null : new TextEncoder().encode(text).buffer;
      },
      put: async (name, file, signal) => {
        const { does, ms } = this.mood(file.size);
        reading += 1;
        const text = await file.text();
        reading -= 1;
        this.puts.push(`${name}=${text}`);
        // A save just made may replace what it does not know; anything else, only what came after it looked.
        const looked = link.sure ? -1 : (read ?? now);
        link.sure = false;
        read = null;
        const land = (): void => {
          const { theirs } = this;
          if (theirs !== null && this.kept.get(name) === theirs.text && text !== theirs.text) {
            if (this.project === theirs.text && theirs.at < looked && !this.known.has(theirs.text)) {
              this.wrongs.push(`${text} was stored over ${theirs.text}`);
            }
            this.theirs = null;
          }
          this.theirList &&= name !== 'manifest.json';
          this.kept.set(name, text);
          this.landed.add(text);
        };
        const cut = new Promise<never>((_, reject) => {
          signal.addEventListener('abort', () => {
            if (does === 'after') {
              window.setTimeout(land, ms);
            }
            reject(new Error('aborted'));
          });
        });
        cut.catch(() => undefined);
        switch (does) {
          case 'take':
            await Promise.race([sleep(ms), cut]);
            signal.throwIfAborted();
            land();
            link.sure = true;
            break;
          case 'refuse':
            await sleep(ms);
            throw new ApiError(503, 'The storage is down.');
          case 'mute':
            land();
            await sleep(ms);
            throw new ApiError(0, 'Could not reach the control plane.');
          case 'hang':
          case 'after':
            await cut;
            break;
          case 'late':
            await cut.catch(() => undefined);
            await sleep(ms);
            land();
            break;
        }
      },
    };
  }

  /** What the person was given of another browser’s, or put theirs over; and everything that was ever stored here. */
  readonly known = new Set<string>();
  readonly landed = new Set<string>();
  /** Everything another browser stored. */
  readonly others = new Set<string>();

  /** The project as anyone who reads it finds it. */
  get project(): string | null {
    const manifest: unknown = JSON.parse(this.kept.get('manifest.json') ?? '{"document":null}');
    const name = typeof manifest === 'object' && manifest !== null && 'document' in manifest ? manifest.document : null;
    return typeof name === 'string' ? (this.kept.get(name) ?? null) : null;
  }
}

const bytesOf = (text: string): ArrayBuffer => new TextEncoder().encode(text).buffer;
const textOf = (bytes: ArrayBuffer | null): string | null => (bytes === null ? null : new TextDecoder().decode(bytes));
/** What a store is given to open, as text, or why not. */
const opening = async (store: ProjectStore): Promise<string | null> => {
  const project = await outcome(store.open());
  return 'why' in project ? `not opened: ${project.why}` : textOf(project.value.bytes);
};
const put = (store: ProjectStore, text: string, uses: string[] | null = null, name = NAME): void => {
  store.save(name, bytesOf(text), uses, store.session);
};

// A store that is never answered holds up no later one.
{
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  check((await opening(store)) === null, 'a project nothing was saved of opens empty');
  check(asking.size === 0 && !store.state.storing, 'and nothing of it is to be stored');
  storage.mood = () => ({ does: 'hang', ms: 0 });
  put(store, 'one');
  await pass(10_000);
  put(store, 'two');
  put(store, 'three');
  storage.mood = () => ({ does: 'take', ms: 100 });
  check(asking.size === 1 && store.state.held === NAME, 'leaving the page asks while it is held');
  await pass(60_000);
  await pass(1000);
  check(storage.project === 'three' && !store.state.storing && store.state.error === null, `after its limit the newest is stored: ${String(storage.project)}`);
  check(!storage.puts.includes(`${NAME}=two`) && asking.size === 0, 'and what is older than it is not');
  check(limitOf(10, 0) < 60_000 && limitOf(3_000_000, 0) > 180_000 && limitOf(50 * 1024 * 1024, 0) === 600_000, 'a large file has longer');
  check(limitOf(10, 1) > 80_000 && limitOf(10, 9) === 600_000, 'and one tried again after it was cut off has longer as well');
}

// One that was cut off and lands late does not win.
for (const does of ['after', 'late'] as const) {
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  put(store, 'first');
  await pass(1000);
  storage.mood = () => ({ does, ms: 30_000 });
  put(store, 'older');
  await pass(1000);
  storage.mood = () => ({ does: 'take', ms: 0 });
  put(store, 'newer');
  await pass(60_000);
  store.close();
  check((await opening(store)) === 'newer', 'what is opened meanwhile is the newest');
  await pass(120_000);
  check(storage.project === 'newer' && storage.kept.get(NAME) === 'newer', `an older file that lands ${does} its time is replaced by the newest: ${String(storage.project)}`);
  check(timers.length === 0, 'and the watch for it ends');
}

// What is refused is held, said, tried again by itself, and given to the next engine of the page.
{
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  store.note('film.mp4', 'asset-1', store.session);
  await pass(0);
  storage.mood = () => ({ does: 'refuse', ms: 0 });
  put(store, 'mine', ['film.mp4']);
  const tried = await outcome(store.stored());
  check('why' in tried && tried.why.includes('down') && store.state.error !== null && textOf(store.held?.bytes ?? null) === 'mine', 'what the storage refuses is held, and why is said');
  store.close();
  const again = await outcome(store.open());
  check('value' in again && textOf(again.value.bytes) === 'mine' && again.value.document === NAME && again.value.media[0]?.asset === 'asset-1', 'the next engine of the project is given it, and its media');
  storage.mood = () => ({ does: 'take', ms: 0 });
  await pass(60_000);
  check(storage.project === 'mine' && store.state.error === null, 'and it is stored without being asked for');
  storage.mood = () => ({ does: 'refuse', ms: 0 });
  put(store, 'unwanted');
  await pass(0);
  store.forget();
  storage.mood = () => ({ does: 'take', ms: 0 });
  await pass(120_000);
  check(!store.state.storing && asking.size === 0 && (await opening(store)) === 'mine', 'what the person gives up is gone, and the one before it is there');
}

// Given up while it is on its way, it is not named by the manifest afterwards.
{
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  storage.mood = () => ({ does: 'hang', ms: 0 });
  put(store, 'unwanted');
  await pass(1000);
  store.forget();
  storage.mood = () => ({ does: 'take', ms: 0 });
  await pass(120_000);
  check(storage.kept.size === 0 && timers.length === 0, 'a store that is given up ends');
}

// Another tab waits for what this one still stores, with its manifest.
{
  const storage = new Storage();
  const locks = new LocksStandIn();
  const first = new ProjectStore(storage.files, 'a', locks.of('first'));
  const second = new ProjectStore(storage.files, 'a', locks.of('second'));
  await opening(first);
  storage.mood = () => ({ does: 'take', ms: 8000 });
  put(first, 'first save');
  await pass(100);
  first.takenOver();
  check((await opening(second)) === 'first save', 'a tab that takes over during the first save opens what was saved');
  storage.mood = () => ({ does: 'refuse', ms: 0 });
  put(second, 'second save');
  second.takenOver();
  const refused = await opening(first);
  check(refused?.includes('Another tab') === true, `and where it is not stored, opens nothing and says so: ${String(refused)}`);
  storage.mood = () => ({ does: 'take', ms: 0 });
  await pass(60_000);
  check((await opening(first)) === 'second save', 'until it is');
}

// What ends after the project was given up, an upload to the library or a save, empties nothing.
for (const again of [false, true]) {
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  put(store, 'three strokes');
  await pass(1000);
  store.close();
  await opening(store);
  const { session } = store;
  store.track(sleep(25_000).then(() => {
    store.note('Picture.html', 'asset-1', session);
    store.save(NAME, bytesOf('given up'), null, session);
  }));
  store.forget();
  if (again) {
    check((await opening(store)) === 'three strokes', 'what the person gave up is not waited for');
  }
  await pass(200_000);
  check(storage.project === 'three strokes' && storage.kept.get('manifest.json')?.includes('Picture') === false && !store.state.storing && asking.size === 0, `${again ? 'opened again' : 'closed'}, the project is as it was: ${JSON.stringify([...storage.kept])}`);
}

/** A project stored as `first`, and then `mine` in this browser without the storage taking it. */
const offlineWith = async (mine: string): Promise<{ storage: Storage; store: ProjectStore }> => {
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  put(store, 'first');
  await pass(1000);
  storage.mood = () => ({ does: 'refuse', ms: 0 });
  storage.readMood = () => ({ does: 'refuse', ms: 0 });
  put(store, mine);
  await pass(1000);
  return { storage, store };
};
const connect = (storage: Storage): void => {
  storage.mood = () => ({ does: 'take', ms: 0 });
  storage.readMood = () => ({ does: 'take', ms: 0 });
};

// Held work does not go over what another browser saved meanwhile, whether the engine is still open or not.
for (const open of [true, false]) {
  const { storage, store } = await offlineWith('mine');
  if (!open) {
    store.close();
  }
  storage.elsewhere('theirs');
  await pass(120_000);
  connect(storage);
  await pass(120_000);
  check(storage.project === 'theirs' && textOf(store.held?.bytes ?? null) === 'mine' && store.state.changed, `${open ? 'open' : 'left'}: the other browser’s work stays, and what is held is held`);
  check(store.state.error?.includes('somewhere else') === true && asking.size === 1, 'and the person is told');
  if (open) {
    put(store, 'mine, later');
    await pass(60_000);
    check(storage.project === 'theirs' && textOf(store.held?.bytes ?? null) === 'mine, later', 'a later save waits for the decision as well');
    store.overwrite();
    await pass(1000);
    check(storage.project === 'mine, later' && !store.state.changed && !store.state.storing, 'the person’s word puts theirs in its place');
  } else {
    check((await opening(store))?.includes('somewhere else') === true && textOf(store.held?.bytes ?? null) === 'mine', 'neither is opened in place of the other');
    store.forget();
    check((await opening(store)) === 'theirs', 'until the person takes the one that was stored');
  }
}

// What is held and has nobody else’s in its place is stored, also by a save made once the connection is back.
{
  const { storage, store } = await offlineWith('mine');
  connect(storage);
  put(store, 'mine, later');
  await pass(1000);
  check(storage.project === 'mine, later' && !store.state.storing, 'what nobody changed is stored without a word');
  for (const hear of offline) {
    if (typeof hear === 'function') {
      Reflect.apply(hear, null, []);
    }
  }
  storage.elsewhere('theirs');
  put(store, 'after the connection was gone');
  await pass(1000);
  check(storage.project === 'theirs' && store.state.changed, 'the first save after the connection was gone looks first');
}

// What an engine still saves once another tab has the project does not go over what that tab stored.
{
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  put(store, 'first');
  await pass(1000);
  store.takenOver();
  storage.elsewhere('theirs');
  put(store, 'late');
  await pass(1000);
  check(storage.project === 'theirs' && textOf(store.held?.bytes ?? null) === 'late' && store.state.changed, 'the tab that has it now keeps what it stored');
}

// The look after a lost answer leaves alone what another browser stored since.
for (const open of [true, false]) {
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  storage.mood = () => ({ does: 'mute', ms: 0 });
  put(store, 'mine');
  await pass(1000);
  storage.mood = () => ({ does: 'take', ms: 0 });
  check(!('why' in (await outcome(store.stored()))), 'a store whose answer was lost is stored again');
  if (!open) {
    store.close();
  }
  storage.elsewhere('theirs');
  await pass(200_000);
  check(storage.project === 'theirs' && !store.state.storing && timers.length === 0, 'the other browser’s work stays after a lost answer');
  if (open) {
    put(store, 'on top');
    await pass(1000);
    check(storage.project === 'theirs' && store.state.changed, 'and once it was seen, a save asks');
  }
}

// A store that is only slow gets there.
{
  const storage = new Storage();
  const store = new ProjectStore(storage.files, 'a', null);
  await opening(store);
  storage.mood = (size) => ({ does: 'take', ms: 100 + size / 35 });
  put(store, 'x'.repeat(2_970_000));
  await pass(200_000);
  check(storage.project?.length === 2_970_000 && !store.state.storing && storage.puts.length === 2, `a large file on a slow connection is stored at the first try: ${storage.puts.length}`);
  storage.mood = () => ({ does: 'take', ms: 170_000 });
  put(store, 'small');
  await pass(1_200_000);
  check(storage.project === 'small' && !store.state.storing, 'one that takes longer than anyone would think gets there at a later try');
}

/** Random numbers that are the same at every run. */
const randomOf = (seed: number): ((below: number) => number) => {
  let state = seed;
  return (below) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return Math.floor((state / 2 ** 32) * below);
  };
};

const RUNS = 2000;
const counts = { saved: 0, opened: 0, refused: 0, discarded: 0, taken: 0, elsewhere: 0, decided: 0, late: 0 };
for (let run = 0; run < RUNS; run += 1) {
  const random = randomOf(run * 7919 + 1);
  const storage = new Storage();
  const locks = new LocksStandIn();
  const steps: string[] = [];
  /** How bad the storage is: now and then, mostly, or not at all. */
  let bad = 0;
  const pick = (moods: readonly Mood['does'][]): Mood => {
    const does = random(100) < bad ? (moods[random(moods.length)] ?? 'take') : 'take';
    return { does, ms: random(3) === 0 ? random(40_000) : random(300) };
  };
  /** How much longer every file takes to get there: on some connections, longer than a first try may take. */
  const slow = random(4) === 0 ? 20_000 + random(150_000) : 0;
  storage.mood = () => {
    const { does, ms } = pick(['take', 'refuse', 'mute', 'hang', 'after', 'late']);
    return { does, ms: does === 'take' ? ms + slow : ms };
  };
  storage.readMood = () => pick(['refuse', 'take']);
  let tabs = 0;
  const open = (): { name: string; link: { sure: boolean }; store: ProjectStore } => {
    tabs += 1;
    const name = `tab ${tabs}`;
    const link = { sure: true };
    return { name, link, store: new ProjectStore(storage.through(link), 'a', locks.of(name)) };
  };
  const all = [open(), open()];
  /** The tab whose engine is open, the last bytes the person saved, and the media they need; `undefined` once they gave them up. */
  const turn: { tab: (typeof all)[number] | null } = { tab: null };
  let newest: string | null | undefined = null;
  let needs = new Set<string>();
  const fail = (what: string): never => {
    throw new Error(`run ${run}: ${what}\n${steps.join('\n')}`);
  };
  /** Has the person decide, where a tab asks: for theirs, which ends what is open there, or for the other browser’s. */
  const decide = (tab: (typeof all)[number]): void => {
    if (storage.others.size === 0) {
      fail('it says that the project was changed, and it was not');
    }
    if (textOf(tab.store.held?.bytes ?? null) !== newest) {
      fail(`${String(newest)} was saved last, and is not held`);
    }
    counts.decided += 1;
    if (tab.store.held !== null && random(2) === 0) {
      steps.push(`${tab.name} puts ${String(newest)} over it`);
      if (storage.theirs !== null) {
        storage.known.add(storage.theirs.text);
      }
      tab.store.overwrite();
    } else {
      steps.push(`${tab.name} gives up ${String(newest)}`);
      tab.store.forget();
      turn.tab = null;
      newest = undefined;
      needs = new Set();
    }
  };
  /** Opens the project in a tab, and holds what it is given against what was saved. */
  const start = async (tab: (typeof all)[number]): Promise<void> => {
    const project = await outcome(tab.store.open());
    if ('why' in project) {
      counts.refused += 1;
      steps.push(`${tab.name} does not open: ${project.why}`);
      tab.store.close();
      turn.tab = null;
      if (tab.store.state.changed) {
        decide(tab);
      }
      return;
    }
    const given = textOf(project.value.bytes);
    steps.push(`${tab.name} opens ${String(given)}`);
    counts.opened += 1;
    turn.tab = tab;
    if (given !== null && storage.others.has(given) && newest === undefined) {
      storage.known.add(given);
    }
    if (newest === undefined) {
      newest = given;
      needs = new Set(project.value.media.map(({ name }) => name));
    }
    if (given !== newest && given !== null && storage.others.has(given) && (newest === null || storage.landed.has(newest))) {
      // Another browser saved it after the newest here was stored.
      storage.known.add(given);
      newest = given;
      needs = new Set();
    }
    if (newest === null && given !== null && storage.landed.has(given)) {
      // What was cut off and given up landed in an empty project, or over what another browser stored, which nobody can stop.
      newest = given;
      needs = new Set();
    }
    const has = project.value.media.map(({ name }) => name);
    if (given !== newest) {
      fail(`${String(newest)} was saved last, and ${String(given)} is opened`);
    }
    // A save goes over another browser’s document and leaves its list of files, where no file came with it.
    if (storage.theirList) {
      needs = new Set([...needs].filter((name) => has.includes(name)));
    }
    if ([...needs].some((name) => !has.includes(name))) {
      fail(`it is opened without media it needs: ${[...needs].join()} of ${has.join()}`);
    }
  };
  for (let step = 0; step < 25; step += 1) {
    const { tab } = turn;
    const does = random(12);
    if (storage.wrongs.length > 0) {
      fail(storage.wrongs.join());
    }
    if (does === 10) {
      const text = `b${step}`;
      steps.push(`another browser saves ${text}`);
      counts.elsewhere += 1;
      storage.elsewhere(text);
    } else if (tab?.store.state.changed === true) {
      decide(tab);
    } else if (tab === null) {
      await start(all[random(2)] ?? fail('no tab'));
    } else if (does < 4) {
      newest = `v${step}`;
      const uses = [...needs].filter(() => random(2) === 0);
      needs = new Set(uses);
      const name = random(8) === 0 ? 'Second.ambient' : NAME;
      steps.push(`${tab.name} saves ${newest} as ${name}, which uses ${uses.join()}`);
      counts.saved += 1;
      tab.link.sure ||= !tab.store.state.storing;
      put(tab.store, newest, uses, name);
    } else if (does === 4) {
      steps.push(`${tab.name} notes m${step}`);
      needs.add(`m${step}`);
      tab.store.note(`m${step}`, 'asset', tab.store.session);
    } else if (does === 11) {
      const name = `u${step}`;
      const { session } = tab.store;
      const ms = random(60_000);
      steps.push(`${tab.name} uploads ${name} for ${ms} ms`);
      const wanted = needs;
      tab.store.track(
        sleep(ms).then(() => {
          if (session !== tab.store.session) {
            counts.late += 1;
          } else if (wanted === needs) {
            needs.add(name);
          }
          tab.store.note(name, 'asset', session);
        }),
      );
    } else if (does === 5) {
      steps.push(`${tab.name} is closed`);
      const stored = await outcome(Promise.race([tab.store.stored().then(() => true), sleep(10_000).then(() => false)]));
      if ('value' in stored && stored.value) {
        tab.store.close();
        turn.tab = null;
      } else if (random(3) === 0) {
        steps.push('without saving');
        counts.discarded += 1;
        tab.store.forget();
        turn.tab = null;
        newest = undefined;
        needs = new Set();
      }
    } else if (does === 6) {
      steps.push(`${tab.name} leaves the project’s page`);
      tab.store.close();
      turn.tab = null;
    } else if (does === 7) {
      counts.taken += 1;
      steps.push(`${tab.name} is taken over`);
      tab.store.takenOver();
      await start(all.find((one) => one !== tab) ?? fail('no other tab'));
    } else if (does === 8 && !locks.has(tab.name)) {
      steps.push(`${tab.name} is gone`);
      locks.gone(tab.name);
      all[all.indexOf(tab)] = open();
      turn.tab = null;
    } else {
      bad = [0, 30, 90][random(3)] ?? 0;
      const ms = random(4) === 0 ? random(90_000) : random(3000);
      steps.push(`${ms} ms pass, and the storage is ${bad}% bad`);
      await pass(ms);
    }
  }
  bad = 0;
  await pass(3_600_000);
  if (storage.wrongs.length > 0) {
    fail(storage.wrongs.join());
  }
  const asks = all.find(({ store }) => store.state.changed);
  if (asks !== undefined) {
    if (textOf(asks.store.held?.bytes ?? null) !== newest) {
      fail(`${String(newest)} was saved last, and is not held`);
    }
    continue;
  }
  if (all.some(({ store }) => store.state.storing)) {
    fail(`something is not stored once the storage is well: ${all.map(({ name, store }) => `${name} ${JSON.stringify(store.state)}`).join(', ')}, ${JSON.stringify([...storage.kept])}\n${storage.puts.slice(-12).join('\n')}`);
  }
  // Another browser’s, saved after the newest here, or what was cut off and given up, which landed over theirs.
  const theirs = newest === null ? storage.landed.has(storage.project ?? '') : storage.theirs !== null && storage.project === storage.theirs.text && (newest === undefined || storage.landed.has(newest));
  if (newest !== undefined && storage.project !== newest && !theirs) {
    fail(`${String(newest)} was saved last, and ${String(storage.project)} is stored`);
  }
}
turning.port1.close();
check(Object.values(counts).every((count) => count > RUNS / 10), `every kind of step happened often: ${JSON.stringify(counts)}`);
