/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the documents a page writes around a card's document and around a published page's
 * (`sandbox.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen. The card's frame is delegated Web MIDI, and
 * stays sandboxed to scripts alone. A published page may compile WebAssembly, and a card may not,
 * and neither may `eval`. A page drawn small runs `beSmall` ahead of its own scripts, and
 * a page at its own size has none of it. With that script the page draws 24 frames a second whatever
 * the screen's rate, asked for from inside the last frame as animations ask; its frames can be
 * canceled, by one of the same frame too; one that fails takes none of the others with it; a slow
 * page rests half the time; its pixel ratio is the small size's and follows it with a `resize`; it
 * makes no sound and cannot take the focus; and for a person who asked for less motion it holds still after its opening, but
 * draws again when its size changes. The script meets a stand-in window whose clock the checks
 * move ({@link open}). The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ui/sandbox.test.ts --file /tmp/sandbox-test.mjs --platform node --transform.define 'import.meta.env:{}'
 * node /tmp/sandbox-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { beSmall, pageDocument, policy, shellDocument, type SmallPage } from './sandbox';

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

/** A small page's window, as a check drives it. */
interface Opened {
  /** Lets time pass: every frame and timer due in it comes, in order. */
  run: (milliseconds: number) => void;
  /** Spends time inside a frame, as a page's own work does. */
  work: (milliseconds: number) => void;
  /** What the page told the studio. */
  told: unknown[];
  /** What was thrown out of a frame. */
  failures: unknown[];
  /** Gives the page a message, from the studio or from a window that is not it. */
  say: (data: unknown, fromStudio: boolean) => void;
  /** How many times the page's window or an element of it took the focus. */
  focused: () => number;
  /** Tells the page's document that a media element started to load. */
  loading: (element: object) => void;
}

/**
 * Opens a stand-in window with {@link beSmall} run in it, in the place of the globals it reads.
 *
 * It has a clock that only {@link Opened.run} and {@link Opened.work} move, and a screen that calls
 * for the frames asked of it at the rate it is given.
 *
 * @param small How the page is small.
 * @param rate The screen's frames per second.
 * @returns The window's controls.
 */
function open(small: SmallPage, rate = 60): Opened {
  let clock = 0;
  let given = 0;
  let frames: FrameRequestCallback[] = [];
  let focused = 0;
  const takeFocus = (): void => {
    focused += 1;
  };
  let timers: { due: number; run: () => void }[] = [];
  const told: unknown[] = [];
  const failures: unknown[] = [];
  const studio = {
    postMessage: (data: unknown) => {
      told.push(data);
    },
  };

  class Media extends EventTarget {
    private quiet = false;
    get muted(): boolean {
      return this.quiet;
    }
    set muted(value: boolean) {
      this.quiet = value;
    }
    get silent(): boolean {
      return this.quiet;
    }
    play(): string {
      return 'playing';
    }
  }
  class Sounding {
    readonly to: unknown[] = [];
    context: object = {};
    connect(to: unknown): unknown {
      this.to.push(to);
      return to;
    }
  }
  class Speaker extends Sounding {}
  class Shown {
    focus(): void {
      takeFocus();
    }
  }
  class Drawn extends Shown {
    override focus(): void {
      takeFocus();
    }
  }
  class Offline extends EventTarget {}

  const target = new EventTarget();
  const page = Object.assign(target, {
    parent: { parent: studio },
    performance: { now: () => clock },
    devicePixelRatio: 2,
    focus: takeFocus,
    requestAnimationFrame: (callback: FrameRequestCallback) => {
      frames.push(callback);
      given += 1;
      return given;
    },
    cancelAnimationFrame: () => undefined,
    setTimeout: (run: () => void, wait: number) => {
      timers.push({ due: clock + wait, run });
      return timers.length;
    },
    reportError: (error: unknown) => {
      failures.push(error);
    },
  });
  const loaded = new EventTarget();
  Object.assign(loaded, { readyState: 'complete', getAnimations: () => [], querySelectorAll: () => [] });
  for (const [name, value] of Object.entries({
    window: page,
    document: loaded,
    HTMLElement: Shown,
    SVGElement: Drawn,
    HTMLMediaElement: Media,
    AudioNode: Sounding,
    AudioDestinationNode: Speaker,
    OfflineAudioContext: Offline,
  })) {
    Object.defineProperty(globalThis, name, { configurable: true, writable: true, value });
  }
  beSmall(small);

  const interval = 1000 / rate;
  return {
    run: (milliseconds) => {
      const end = clock + milliseconds;
      for (;;) {
        const shown = frames.length === 0 ? Infinity : (Math.floor(clock / interval + 1e-6) + 1) * interval;
        const timer = timers.reduce<{ due: number; run: () => void } | null>(
          (first, one) => (first === null || one.due < first.due ? one : first),
          null,
        );
        const due = Math.min(shown, timer?.due ?? Infinity);
        if (due > end) {
          clock = Math.max(clock, end);
          return;
        }
        clock = Math.max(clock, due);
        if (timer !== null && timer.due <= shown) {
          timers = timers.filter((one) => one !== timer);
          timer.run();
        } else {
          const batch = frames;
          frames = [];
          const now = clock;
          batch.forEach((callback) => {
            callback(now);
          });
        }
      }
    },
    work: (milliseconds) => {
      clock += milliseconds;
    },
    told,
    failures,
    focused: () => focused,
    say: (data, fromStudio) => {
      target.dispatchEvent(Object.assign(new Event('message'), { data, source: fromStudio ? studio : {} }));
    },
    loading: (element) => {
      const event = new Event('loadstart');
      Object.defineProperty(event, 'target', { value: element });
      loaded.dispatchEvent(event);
    },
  };
}

/**
 * Animates the page as pages do, each frame asking for the next.
 *
 * @param draw What each frame does.
 * @returns The times the frames were given, filled as they come.
 */
function animate(draw: () => void = () => undefined): number[] {
  const times: number[] = [];
  const frame = (now: number): void => {
    times.push(now);
    draw();
    window.requestAnimationFrame(frame);
  };
  window.requestAnimationFrame(frame);
  return times;
}

const frame = /<iframe [^>]*>/.exec(shellDocument('<p></p>', "default-src 'none'", 'Pads'))?.[0] ?? '';
check(frame.includes(' allow="midi" '), "the card's frame is delegated MIDI");
check(frame.includes(' sandbox="allow-scripts" '), "the card's frame is sandboxed to scripts alone");

const scripts = (csp: string): string => /script-src [^;]*/.exec(csp)?.[0] ?? '';
const published = scripts(policy([], { scripts: ['cdn.example'], styles: [], fonts: [] }));
check(published === "script-src 'unsafe-inline' 'wasm-unsafe-eval' https://cdn.example", "a published page compiles WebAssembly");
check(scripts(policy([])) === "script-src 'unsafe-inline'", 'a card compiles none');
check(!`${policy([])}${policy([], { scripts: [], styles: [], fonts: [] })}`.includes("'unsafe-eval'"), 'neither may eval');

const SMALL: SmallPage = { ratio: 0.3, still: false };
const written = '<script>const ratio = devicePixelRatio;</script>';
const own = pageDocument(written, {}, "default-src 'none'");
const small = pageDocument(written, {}, "default-src 'none'", {}, SMALL);
const script = `<script>(${beSmall.toString()})({"ratio":0.3,"still":false});</script>`;
check(!own.includes('moodyRatio'), 'a page at its own size runs nothing of the small one');
check(small.includes(script), 'a small page runs its script');
check(small.indexOf(script) < small.indexOf(written), "a small page's script runs ahead of the page's own");
check(small.replace(script, '') === own, 'a small page differs from its own size by the one script alone');

for (const rate of [30, 60, 90, 120, 144, 240]) {
  const page = open(SMALL, rate);
  const times = animate();
  page.run(10_000);
  const perSecond = times.length / 10;
  check(perSecond >= 22.5 && perSecond <= 24.2, `on a screen of ${rate} a page draws 24 a second, not ${perSecond}`);
  check(
    times.every((time, place) => place === 0 || time > (times[place - 1] ?? Infinity)),
    'each frame is given its own time, later than the last',
  );
}

{
  const page = open(SMALL);
  const ran: string[] = [];
  const canceled = window.requestAnimationFrame(() => ran.push('canceled'));
  window.cancelAnimationFrame(canceled);
  window.requestAnimationFrame(() => {
    ran.push('first');
    window.cancelAnimationFrame(second);
    window.requestAnimationFrame(() => ran.push('next'));
  });
  const second = window.requestAnimationFrame(() => ran.push('second'));
  window.requestAnimationFrame(() => {
    throw new Error('a frame of the page failed');
  });
  window.requestAnimationFrame(() => ran.push('last'));
  page.run(30);
  check(ran.join() === 'first,last', `a canceled frame does not run, and one asked for in a frame waits: ${ran.join()}`);
  check(page.failures.length === 1, 'a frame that fails is reported');
  page.run(100);
  check(ran.join() === 'first,last,next', `the frame asked for in a frame is the next one: ${ran.join()}`);
}

{
  const page = open(SMALL);
  const times = animate(() => {
    page.work(100);
  });
  page.run(10_000);
  check(times.length * 100 <= 5000, `a page of slow frames rests half the time, but drew ${times.length} of 100 ms in 10 s`);
  check(times.length >= 35, `a page of slow frames still moves, but drew ${times.length} in 10 s`);
}

{
  const page = open(SMALL);
  const seen: string[] = [];
  window.addEventListener('resize', () => seen.push(`resize ${window.devicePixelRatio}`));
  window.addEventListener('message', () => seen.push('message'));
  check(window.devicePixelRatio === 0.3, 'the pixel ratio is the small size’s');
  page.say({ moodyRatio: 0.3 }, true);
  check(seen.length === 0, 'the same ratio again changes nothing');
  page.say({ moodyRatio: 0.45 }, true);
  check(seen.join() === 'resize 0.45', `a new ratio is announced as a resize, and its message is kept: ${seen.join()}`);
  page.say({ moodyRatio: 3 }, false);
  check(window.devicePixelRatio === 0.45, 'only the studio sets the ratio');
  check(seen.at(-1) === 'message', 'a message that is not the studio’s reaches the page');
}

{
  const page = open({ ratio: 0.3, still: true });
  const times = animate();
  page.run(10_000);
  const last = times.at(-1) ?? 0;
  check(last > 1900 && last < 2200, `with less motion the page holds after two seconds, not ${last} ms`);
  const drawn = times.length;
  window.dispatchEvent(new Event('resize'));
  page.run(1000);
  check(times.length === drawn + 1, `a page that holds draws once more at a new size, not ${times.length - drawn} times`);
}

{
  const page = open(SMALL);
  const video = new HTMLMediaElement();
  void video.play();
  check(Reflect.get(video, 'silent') === true, 'what plays is muted');
  video.muted = false;
  check(Reflect.get(video, 'silent') === true, 'a page cannot unmute it');
  const film = new HTMLMediaElement();
  page.loading(film);
  check(Reflect.get(film, 'silent') === true, 'what plays by itself is muted as it loads');

  const heard = (node: AudioNode): number => [Reflect.get(node, 'to')].flat().length;
  const oscillator = new AudioNode();
  const speakers = new AudioDestinationNode();
  check(oscillator.connect(speakers) === speakers, 'a page that chains its sound to the speakers goes on');
  check(heard(oscillator) === 0, 'no sound of a page is connected to the speakers');
  oscillator.connect(new AudioNode());
  check(heard(oscillator) === 1, 'the nodes of a page still connect to each other');
  const buffer: unknown = Reflect.construct(OfflineAudioContext, []);
  const file = Object.assign(new AudioDestinationNode(), { context: buffer });
  oscillator.connect(file);
  check(heard(oscillator) === 2, 'a sound a page renders to a buffer is still rendered');
}

{
  const page = open(SMALL);
  window.focus();
  new HTMLElement().focus();
  new SVGElement().focus();
  check(page.focused() === 0, `a small page never takes the focus, but took it ${page.focused()} times`);
}

{
  const page = open(SMALL);
  window.dispatchEvent(new Event('load'));
  check(page.told.length === 0, 'a page that has loaded is not yet drawn');
  page.run(100);
  check(JSON.stringify(page.told) === '[{"moodyPage":"drawn"}]', 'the studio is told once the page is drawn');
}
