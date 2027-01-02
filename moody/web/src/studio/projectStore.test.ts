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
Date.now = () => now;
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
    addEventListener: (_type: string, hear: unknown) => asking.add(hear),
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

/** The project's storage, which outlives every tab. */
class Storage {
  readonly kept = new Map<string, string>();
  mood: () => Mood = () => ({ does: 'take', ms: 0 });
  readMood: () => Mood = () => ({ does: 'take', ms: 0 });
  puts: string[] = [];

  /** The storage as one tab reaches it. */
  get files(): Files {
    return {
      read: async (name) => {
        const { does, ms } = this.readMood();
        await sleep(ms);
        if (does === 'refuse') {
          throw new ApiError(0, 'Could not reach the control plane.');
        }
        const text = this.kept.get(name);
        return text === undefined ? null : new TextEncoder().encode(text).buffer;
      },
      put: async (name, file, signal) => {
        const { does, ms } = this.mood();
        reading += 1;
        const text = await file.text();
        reading -= 1;
        this.puts.push(`${name}=${text}`);
        const land = (): unknown => this.kept.set(name, text);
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
const NAME = 'My film.ambient';
const put = (store: ProjectStore, text: string, uses: string[] | null = null, name = NAME): void => {
  store.save(name, bytesOf(text), uses);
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
  check(storage.project === 'three' && !store.state.storing && store.state.error === null, `after its limit the newest is stored: ${String(storage.project)}`);
  check(!storage.puts.includes(`${NAME}=two`) && asking.size === 0, 'and what is older than it is not');
  check(limitOf(10) < 60_000 && limitOf(50 * 1024 * 1024) > 300_000, 'a large file has longer');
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
  store.note('film.mp4', 'asset-1');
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
  // A tab without this rule wrote meanwhile.
  storage.mood = () => ({ does: 'refuse', ms: 0 });
  put(first, 'older than theirs', null, 'Other.ambient');
  await pass(0);
  first.takenOver();
  storage.mood = () => ({ does: 'take', ms: 0 });
  storage.kept.set('manifest.json', '{"document":"Theirs.ambient","media":[]}');
  storage.kept.set('Theirs.ambient', 'theirs');
  await pass(60_000);
  check(storage.project === 'theirs' && first.state.error?.includes('later version') === true && textOf(first.held?.bytes ?? null) === 'older than theirs', 'nothing is stored over a manifest this tab does not know, and what it has is held');
  check((await opening(first))?.includes('later version') === true, 'and neither is opened in place of the other');
  first.forget();
  check((await opening(first)) === 'theirs', 'until the person decided');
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
const counts = { saved: 0, opened: 0, refused: 0, discarded: 0, taken: 0 };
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
  storage.mood = () => pick(['take', 'refuse', 'mute', 'hang', 'after', 'late']);
  storage.readMood = () => pick(['refuse', 'take']);
  let tabs = 0;
  const open = (): { name: string; store: ProjectStore } => {
    tabs += 1;
    const name = `tab ${tabs}`;
    return { name, store: new ProjectStore(storage.files, 'a', locks.of(name)) };
  };
  const all = [open(), open()];
  /** The tab whose engine is open, the last bytes the person saved, and the media they need; `undefined` once they gave them up. */
  const turn: { tab: (typeof all)[number] | null } = { tab: null };
  let newest: string | null | undefined = null;
  let needs = new Set<string>();
  const fail = (what: string): never => {
    throw new Error(`run ${run}: ${what}\n${steps.join('\n')}`);
  };
  /** Opens the project in a tab, and holds what it is given against what was saved. */
  const start = async (tab: (typeof all)[number]): Promise<void> => {
    const project = await outcome(tab.store.open());
    if ('why' in project) {
      counts.refused += 1;
      steps.push(`${tab.name} does not open: ${project.why}`);
      tab.store.close();
      turn.tab = null;
      if (project.why.includes('later version')) {
        fail('a tab stored over another');
      }
      return;
    }
    const given = textOf(project.value.bytes);
    steps.push(`${tab.name} opens ${String(given)}`);
    counts.opened += 1;
    turn.tab = tab;
    if (newest === undefined) {
      newest = given;
      needs = new Set(project.value.media.map(({ name }) => name));
    }
    const has = project.value.media.map(({ name }) => name);
    if (given !== newest) {
      fail(`${String(newest)} was saved last, and ${String(given)} is opened`);
    }
    if ([...needs].some((name) => !has.includes(name))) {
      fail(`it is opened without media it needs: ${[...needs].join()} of ${has.join()}`);
    }
  };
  for (let step = 0; step < 25; step += 1) {
    const { tab } = turn;
    const does = random(10);
    if (tab === null) {
      await start(all[random(2)] ?? fail('no tab'));
    } else if (does < 4) {
      newest = `v${step}`;
      const uses = [...needs].filter(() => random(2) === 0);
      needs = new Set(uses);
      const name = random(8) === 0 ? 'Second.ambient' : NAME;
      steps.push(`${tab.name} saves ${newest} as ${name}, which uses ${uses.join()}`);
      counts.saved += 1;
      put(tab.store, newest, uses, name);
    } else if (does === 4) {
      steps.push(`${tab.name} notes m${step}`);
      needs.add(`m${step}`);
      tab.store.note(`m${step}`, 'asset');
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
  await pass(240_000);
  if (all.some(({ store }) => store.state.storing)) {
    fail(`something is not stored once the storage is well: ${all.map(({ name, store }) => `${name} ${JSON.stringify(store.state)}`).join(', ')}, ${JSON.stringify([...storage.kept])}\n${storage.puts.slice(-12).join('\n')}`);
  }
  if (newest !== undefined && storage.project !== newest) {
    fail(`${String(newest)} was saved last, and ${String(storage.project)} is stored`);
  }
}
turning.port1.close();
check(Object.values(counts).every((count) => count > RUNS / 10), `every kind of step happened often: ${JSON.stringify(counts)}`);
