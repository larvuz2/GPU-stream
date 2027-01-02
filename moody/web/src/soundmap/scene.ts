/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sound and a picture on one clock: what a page opens, binds its parts to, and draws from.
 *
 * ```js
 * const sm = await SoundMap.open({ audio: 'track.mp3' });           // analyzed here, once
 * sm.bind(mesh, 'scale', { from: 'kick', release: 0.2, to: [1, 1.25] });
 * sm.onFrame((t, v) => renderer.render(scene, camera));
 * button.onclick = () => sm.play();
 * ```
 *
 * **Where the numbers come from**, by what it is opened with (`open.ts`): a control track made before
 * (`control`), which the picture then follows exactly and on every machine alike; a sound alone
 * (`audio`), which is fetched, decoded, and analyzed in the page; a sound heard as it comes
 * (`live`), from the element, the microphone, or a node; or a host's messages (`live: 'parent'`),
 * where the page is shown inside the Score Room.
 *
 * **Drawing.** Everything a page draws from is worked out from one moment, {@link Scene.time}. In a
 * live page the scene keeps it in step with the sound and calls the page on every animation frame,
 * stopped or not; a page with a loop of its own calls {@link Scene.update} in it instead. To render,
 * {@link Scene.frame} puts the scene at frame `n` of a film and draws at once, with no sound and no
 * clock: with a control track, the same frame is the same numbers in any order and every time.
 * A picture that keeps something from frame to frame by itself, a trail or a simulation, has to be
 * drawn in order all the same.
 *
 * ```js
 * window.seek = (t) => sm.draw(t);   // what the machine's renderer calls, a frame at a time
 * ```
 *
 * **Sound starts on a click.** Browsers refuse it before the person has clicked, tapped, or typed.
 * {@link Scene.play} tries, and where it is refused waits for the first of those and answers `false`,
 * so that the page can say what to do ({@link Scene.waiting}).
 *
 * **One scene at a time.** A scene draws, listens, and keeps its player until {@link Scene.close}: a
 * page that opens another over the same picture closes the first.
 * @module
 */
import { isNumber, isRecord } from '../lib/narrow';
import { SPECTRUM_BANDS, SPECTRUM_HIGH, SPECTRUM_LOW } from './analyzer';
import { slotOf, type Slot } from './bind';
import { Calm, wantsLessMotion } from './calm';
import { onGesture, type Clock } from './clock';
import { Control, countUntil, type Cue, type Hit, type Tempo } from './control';
import { filmOf } from './film';
import { METER_MS, posted, readHostMessage, type HostMessage, type Knob, type PageMessage } from './link';
import { countOn, HAIR, Mapper, readerOf, readMapping, type Mapping, type Reader } from './mapper';
import type { LookLane } from './presets';
import { Stream } from './stream';

/** What a scene needs to know of how it was opened (`open.ts` tells the whole of it). */
export interface SceneOptions {
  /** Seconds the picture waits for the sound beyond what the browser says, for a screen or speaker that is late. */
  readonly latency?: number;
  /** Whether what flashes is held to three flashes a second, as it is where this is left out (`calm.ts`). */
  readonly calm?: boolean;
  /** What the page is called, for a host around it. */
  readonly title?: string;
}

/** How a bound value is written. */
export interface BindOptions {
  /** A unit to write after the number (`px`, `deg`, `%`). */
  readonly unit?: string;
  /** Makes what is written from the number, in place of it. */
  readonly format?: (value: number) => string | number;
  /** Whether it flashes a large part of the picture, and is calmed; `'invert'` where it turns light to dark. */
  readonly flash?: boolean | 'invert';
  /** What `add` and `multiply` start from, where it is not what the target holds when it is bound. */
  readonly base?: number;
}

/** What is called on every frame: with the moment, the exposed knobs' values, and the scene. */
export type FrameListener = (second: number, values: Readonly<Record<string, number>>, scene: Scene) => void;

/** One mapping of a bound number. */
interface Lane {
  readonly mapping: Mapping;
  readonly flash: boolean | 'invert';
}

/** A number bound to the sound, with every mapping that moves it, in the order they were bound. */
interface Bound {
  readonly target: unknown;
  readonly property: string;
  readonly slot: Slot;
  readonly base: number;
  readonly lanes: Lane[];
  readonly options: BindOptions;
}

/** The sound as a picture reads it. */
interface Reading {
  readonly reader: Reader;
  readonly mapper: Mapper;
  /** Reads what flashes, in a calm scene: `null` until a lane does, and stale once other lanes do. */
  calm: { readonly reads: Calm; readonly fresh: boolean } | null;
  /** The second each cue happens at. */
  readonly cues: readonly number[] | null;
}

/** Something to be called when a moment passes. */
type Watcher = (since: number, second: number) => void;

/** What a scene is built of. */
export interface Parts {
  readonly clock: Clock;
  /** The sound where it is known from end to end. */
  readonly control: Control | null;
  /** The sound as it is heard. */
  readonly stream: Stream | null;
  /** The decoded sound, where the page has it. */
  readonly samples: readonly Float32Array[] | null;
  readonly sampleRate: number;
  /** Reads what is heard now into the stream, once a frame. */
  readonly hear: (() => void) | null;
  /** Writes the newest of what is heard, where there is no decoded sound. */
  readonly wave?: (into: Float32Array) => void;
  readonly options: SceneOptions;
  /** Ends the scene, and takes down whatever listens to it. */
  readonly end?: AbortController;
}

/** How long after a page's own call to {@link Scene.update} the scene leaves the drawing to it, in milliseconds. */
const DRIVEN_MS = 250;
/** The longest a drawn frame may be after the one before it for what passed between to be told, in seconds. */
const SKIP_SEC = 0.5;
/** How near a second has to be to a film's frame to be that frame, in seconds: a renderer may round it. */
const FRAME_SLACK_SEC = 1e-3;
/** How far back what happened is told after a seek, or at the start, so that a hit at that very moment is, in seconds. */
const JUST_SEC = 0.001;
/** The frames a second a render is taken to have where it does not say. */
const RENDER_FPS = 30;

/**
 * Finds an element by its selector.
 *
 * @param selector The selector.
 * @returns The first that fits.
 * @throws {Error} Where none does.
 */
function found(selector: string): Element {
  const element = document.querySelector(selector);
  if (element === null) {
    throw new Error(`Nothing on the page fits ${selector}.`);
  }
  return element;
}

/** A sound and a picture on one clock. */
export class Scene {
  /** The moment everything is drawn from, in seconds. */
  time = 0;
  /** The moment the last frame was drawn from. */
  previous = 0;
  /** The sound where it is known from end to end. */
  control: Control | null;
  /** Whether {@link Scene.play} waits for the person's first click. */
  waiting = false;
  /** Whether what flashes is held to three flashes a second. */
  calm: boolean;
  /** Whether frames are being drawn one by one, for a render, and not with the clock. */
  still = false;
  /** The decoded sound, one list a channel, where the page has it. */
  readonly samples: readonly Float32Array[] | null;
  /** Samples a second of {@link Scene.samples}. */
  readonly sampleRate: number;
  readonly #clock: Clock;
  readonly #stream: Stream | null;
  readonly #hear: (() => void) | null;
  readonly #wave: ((into: Float32Array) => void) | null;
  readonly #options: SceneOptions;
  /** The sound as read at any second, under 0, and by the frame of a film, under its frames a second. */
  readonly #readings = new Map<number, Reading>();
  #now: Reading;
  readonly #bounds: Bound[] = [];
  readonly #watchers = new Set<Watcher>();
  readonly #listeners = new Set<FrameListener>();
  #knobs: Readonly<Record<string, Knob>> = {};
  #bindings: Record<string, Mapping> = {};
  readonly #resting: Record<string, number> = {};
  readonly #pending = new Set<Promise<unknown>>();
  readonly #end: AbortController;
  #request: number | null = null;
  #ownLoop = true;
  #driven = -Infinity;
  #told = 0;
  #host: { readonly window: MessageEventSource; at: number; playing: boolean; heardAt: number; metered: number; told: string } | null = null;

  /**
   * Builds a scene. A page asks `SoundMap.open` (`open.ts`).
   *
   * @param parts What it is built of.
   */
  constructor(parts: Parts) {
    this.#clock = parts.clock;
    this.control = parts.control;
    this.#stream = parts.stream;
    this.samples = parts.samples;
    this.sampleRate = parts.sampleRate;
    this.#hear = parts.hear;
    this.#wave = parts.wave ?? null;
    this.#options = parts.options;
    this.calm = parts.options.calm ?? true;
    this.#end = parts.end ?? new AbortController();
    this.#now = this.#reading(0);
  }

  /**
   * The sound as mappings read it: the track where there is one, else what is heard.
   *
   * @param fps Frames a second of the film that is drawn, or 0 for a picture at any moment.
   * @returns It, the same while the track is.
   */
  #reading(fps: number): Reading {
    const rate = this.control === null ? 0 : fps;
    const held = this.#readings.get(rate);
    if (held !== undefined) {
      return held;
    }
    const film = this.control !== null && rate > 0 ? filmOf(this.control, rate) : null;
    const reader = film?.reader ?? (this.control === null ? (this.#stream ?? new Stream()) : readerOf(this.control));
    const made: Reading = { reader, mapper: new Mapper(reader), calm: null, cues: film?.shown ?? null };
    this.#readings.set(rate, made);
    return made;
  }

  /** The beat number at a second, or `null` without a pulse; whole on the frame of a film that is nearest to the beat. */
  #beatAt(second: number): number | null {
    const { reader } = this.#now;
    return reader.beat(second) === null ? null : countOn((at) => reader.beat(at) ?? 0, second, reader.frame);
  }

  /**
   * Puts a track in place of what is heard, or takes it away.
   *
   * @param control The track, or `null`.
   */
  #useControl(control: Control | null): void {
    this.control = control;
    this.#readings.clear();
    this.#now = this.#reading(0);
  }

  /** How long the piece is, in seconds; `Infinity` where nobody knows. */
  get seconds(): number {
    return this.control?.track.seconds ?? Infinity;
  }

  /** The pulse, or `null` without one. */
  get tempo(): Tempo | null {
    return this.control === null ? (this.#stream?.tempo ?? null) : this.control.track.tempo;
  }

  /** The named moments. */
  get cues(): readonly Cue[] {
    return this.control?.track.cues ?? this.#stream?.named ?? [];
  }

  /** The beat now, with its fraction; 0 where there is no pulse. */
  get beat(): number {
    return this.#beatAt(this.time) ?? 0;
  }

  /** The bar now, with its fraction. */
  get bar(): number {
    return this.beat / this.#now.reader.meter;
  }

  /** Whether the sound runs. */
  get playing(): boolean {
    return !this.#end.signal.aborted && (this.#host?.playing ?? this.#clock.playing);
  }

  /** The exposed knobs' values now. */
  get values(): Readonly<Record<string, number>> {
    return Object.fromEntries(
      Object.entries(this.#knobs).map(([name, knob]) => {
        const mapping = this.#bindings[name];
        const base = this.#resting[name] ?? knob.value;
        const value = mapping === undefined ? base : this.#now.mapper.value(mapping, this.time, base);
        return [name, Math.min(knob.max, Math.max(knob.min, value))];
      }),
    );
  }

  /**
   * Reads a channel, or how far an event still rings.
   *
   * @param address `level`, `drums.bass`, `kick`.
   * @param second The moment: now where left out. Of a live sound, the last two seconds are known.
   * @returns From 0 to 1; 0 where the sound has no such thing.
   */
  get(address: string, second: number = this.time): number {
    return this.#now.reader.channel(address, second) ?? this.#now.mapper.value({ from: address }, second);
  }

  /**
   * Reads the largest value of a channel since the last frame, so that a short hit between two
   * pictures is seen.
   *
   * @param address The channel.
   * @returns From 0 to 1.
   */
  peak(address: string): number {
    return this.control === null ? this.get(address) : this.control.peak(address, this.previous, this.time);
  }

  /**
   * Evaluates a mapping now.
   *
   * @param mapping The mapping, or a source's name alone.
   * @param base What `add` and `multiply` start from.
   * @returns The value.
   * @throws {Error} Where it is not a mapping.
   */
  value(mapping: Mapping | string, base = 0): number {
    return this.#now.mapper.value(typeof mapping === 'string' ? { from: mapping } : mapping, this.time, base);
  }

  /**
   * A number from 0 to 1 by chance that stays for a beat and is the same every time the piece plays:
   * for a cut, a color, or a place that changes with the beat.
   *
   * @param every The beats it stays for; seconds where there is no pulse.
   * @param seed Another number gives another run of chances.
   * @returns The number.
   */
  dice(every = 1, seed = 0): number {
    let state = (Math.floor((this.#beatAt(this.time) ?? this.time) / every + 1e-9) * 0x9e3779b1 + seed * 0x85ebca6b) | 0;
    state = Math.imul(state ^ (state >>> 15), 0x2c1b3c6d);
    state = Math.imul(state ^ (state >>> 12), 0x297a2d39);
    return ((state ^ (state >>> 15)) >>> 0) / 2 ** 32;
  }

  /**
   * Reads the spectrum.
   *
   * @param second The moment: now where left out.
   * @param into Where the bands go: a fresh list where left out.
   * @returns The bands from 0 to 1, low to high, of equal ratio ({@link Scene.spectrumRange}): 32 from 40 Hz to
   *   16 kHz where the kit measured them.
   */
  spectrum(second: number = this.time, into = new Float32Array(this.control?.track.spectrum?.bands ?? SPECTRUM_BANDS)): Float32Array {
    if (this.control === null) {
      this.#stream?.spectrum(second, into);
    } else if (this.control.track.spectrum !== undefined) {
      this.control.spectrum(second, into);
    }
    return into;
  }

  /** The lowest and the highest frequency of {@link Scene.spectrum}, in hertz. */
  get spectrumRange(): { readonly low: number; readonly high: number } {
    return this.control?.track.spectrum ?? { low: SPECTRUM_LOW, high: SPECTRUM_HIGH };
  }

  /**
   * Writes the waveform around now: both channels averaged, from -1 to 1. It is silence where the
   * page has only a control track (`open.ts`, `wave`).
   *
   * @param into Where it goes, a sample a place.
   * @returns It.
   */
  wave(into: Float32Array): Float32Array {
    into.fill(0);
    if (this.samples === null) {
      this.#wave?.(into);
      return into;
    }
    const start = Math.round(this.time * this.sampleRate) - (into.length >> 1);
    for (const channel of this.samples) {
      for (let index = 0; index < into.length; index += 1) {
        into[index] = (into[index] ?? 0) + (channel[start + index] ?? 0) / this.samples.length;
      }
    }
    return into;
  }

  /**
   * Binds a number of the picture to the sound, written on every frame from now on.
   *
   * Binding the same number twice runs both mappings in turn, the second's `blend` meeting what the
   * first gave; the first meets what the target held.
   *
   * @param named The object, an element's selector, or a function called with the value.
   * @param property The path of the number in it (`bind.ts`); `''` for a function.
   * @param mapping The mapping.
   * @param options How it is written.
   * @returns Takes the mapping off again.
   * @throws {Error} Where the path or the mapping is wrong, or nothing fits the selector.
   */
  bind(named: object | string | ((value: number) => unknown), property: string, mapping: Mapping | string, options: BindOptions = {}): () => void {
    const target = typeof named === 'string' ? found(named) : named;
    const lane: Lane = { mapping: this.#checked(mapping), flash: options.flash ?? false };
    const held = this.#bounds.find((bound) => bound.target === target && bound.property === property);
    if (held === undefined) {
      const slot = slotOf(target, property);
      this.#bounds.push({ target, property, slot, base: options.base ?? slot.read() ?? 0, lanes: [lane], options });
    } else {
      held.lanes.push(lane);
    }
    this.#recalm(lane);
    this.#wake();
    return () => {
      this.#recalm(lane);
      for (const [index, bound] of this.#bounds.entries()) {
        if (bound.lanes.includes(lane)) {
          bound.lanes.splice(bound.lanes.indexOf(lane), 1);
          if (bound.lanes.length === 0) {
            this.#bounds.splice(index, 1);
          }
          return;
        }
      }
    };
  }

  /**
   * Has what flashes be thought over, since a lane comes or goes.
   *
   * @param lane The lane.
   */
  #recalm({ flash }: Lane): void {
    for (const reading of flash === false ? [] : this.#readings.values()) {
      reading.calm &&= { ...reading.calm, fresh: false };
    }
  }

  /**
   * Binds a ready-made look (`presets.json`, or `SoundMap.looks` of `soundmap-maps.js`) to parts of
   * the picture.
   *
   * @param look The look, of which the lanes alone are read.
   * @param parts Where each lane goes, by what the lane drives: `{scale: [mesh, 'scale']}`, or a
   *   function. Lanes left out are not bound.
   * @returns Takes the look off again.
   * @throws {Error} Where no lane of it has a place.
   */
  look({ lanes }: { readonly lanes: readonly LookLane[] }, parts: Readonly<Record<string, readonly [object | string, string, BindOptions?] | ((value: number) => unknown)>>): () => void {
    const undo = lanes.flatMap((lane) => {
      const part = parts[lane.drives];
      if (part === undefined) {
        return [];
      }
      const options: BindOptions = { flash: lane.flash === true && (lane.drives === 'invert' ? 'invert' : true) };
      return [typeof part === 'function' ? this.bind(part, '', lane.map, options) : this.bind(part[0], part[1], lane.map, { ...part[2], ...options })];
    });
    if (undo.length === 0) {
      throw new Error(`The look drives ${lanes.map((lane) => lane.drives).join(', ')}: say where one of them goes.`);
    }
    return () => {
      for (const one of undo) {
        one();
      }
    };
  }

  /**
   * Names the numbers of the picture a person, or a host around the page, may turn.
   *
   * @param knobs Each knob's range and resting value.
   * @param bindings What moves each, where something does.
   */
  expose(knobs: Readonly<Record<string, Knob>>, bindings: Readonly<Record<string, Mapping | string>> = {}): void {
    this.#knobs = { ...this.#knobs, ...knobs };
    for (const [name, mapping] of Object.entries(bindings)) {
      this.#bindings[name] = this.#checked(mapping);
    }
    const kept = embedded('soundmap-bindings');
    if (isRecord(kept)) {
      this.#turn({ kind: 'map', bindings: Object.fromEntries(Object.entries(kept).map(([name, one]) => [name, one === null ? null : readMapping(one)])) });
    }
    const values = embedded('soundmap-values');
    if (isRecord(values)) {
      this.#turn({ kind: 'set', values: Object.fromEntries(Object.entries(values).filter((pair): pair is [string, number] => isNumber(pair[1]))) });
    }
    this.#answer();
    this.#wake();
  }

  /**
   * Checks a mapping, and says once where the sound has nothing of its source's name.
   *
   * @param mapping The mapping.
   * @returns It, checked.
   * @throws {Error} Where it is not one.
   */
  #checked(mapping: unknown): Mapping {
    const read = readMapping(mapping);
    if (this.control !== null && !this.#now.mapper.knows(read)) {
      const events = [this.control.track, ...Object.values(this.control.track.stems ?? {})].flatMap((sound) => Object.keys(sound.events));
      console.warn(`SoundMap: this sound has no ${read.from}, which reads 0. It has ${[...this.control.channels, ...new Set(events), ...new Set(this.cues.map((cue) => `cue:${cue.name}`))].join(', ')}.`);
    }
    return read;
  }

  /**
   * Calls back at each hit of an event.
   *
   * @param address The event: `kick`, `drums.snare`.
   * @param run Called with its strength and its second.
   * @returns Stops it.
   */
  onEvent(address: string, run: (strength: number, second: number) => void): () => void {
    return this.#watch((since, second) => {
      const hits: readonly Hit[] = this.#now.reader.hits(address) ?? [];
      const at = (index: number): number => hits[index]?.[0] ?? 0;
      for (let index = countUntil(hits.length, at, since); index < countUntil(hits.length, at, second); index += 1) {
        run(hits[index]?.[1] ?? 0, at(index));
      }
    });
  }

  /**
   * Calls back at each beat.
   *
   * @param run Called with the beat's number.
   * @param every The beats between two calls.
   * @returns Stops it.
   */
  onBeat(run: (beat: number) => void, every = 1): () => void {
    return this.#watch((since, second) => {
      const now = this.#beatAt(second);
      const then = this.#beatAt(since);
      if (now !== null && then !== null && Math.floor(now / every) > Math.floor(then / every)) {
        run(Math.floor(now / every) * every);
      }
    });
  }

  /**
   * Calls back at a cue.
   *
   * @param name The cue, or `'*'` for every one.
   * @param run Called with it.
   * @returns Stops it.
   */
  onCue(name: string, run: (cue: Cue) => void): () => void {
    return this.#watch((since, second) => {
      for (const [index, cue] of this.cues.entries()) {
        const at = this.#now.cues?.[index] ?? cue.at;
        if (at > since && at <= second && (name === '*' || cue.name === name)) {
          run(cue);
        }
      }
    });
  }

  /**
   * Keeps something to be called as moments pass.
   *
   * @param watcher What to call.
   * @returns Stops it.
   */
  #watch(watcher: Watcher): () => void {
    this.#watchers.add(watcher);
    this.#wake();
    return () => {
      this.#watchers.delete(watcher);
    };
  }

  /**
   * Draws with the sound: called on every frame, after everything bound has been written.
   *
   * @param draw Called with the second, the exposed knobs' values, and the scene.
   * @returns Stops it.
   */
  onFrame(draw: FrameListener): () => void {
    this.#listeners.add(draw);
    this.#wake();
    return () => {
      this.#listeners.delete(draw);
    };
  }

  /** Starts the scene's own loop, unless the scene is being rendered. A turn is left to a page that has just drawn for itself, and so is every one while the sound is stopped. */
  #wake(): void {
    if (!this.#ownLoop || this.#end.signal.aborted || this.#request !== null || typeof requestAnimationFrame !== 'function') {
      return;
    }
    const turn = (): void => {
      this.#request = requestAnimationFrame(turn);
      const alone = performance.now() - this.#driven;
      if (alone === Infinity || (alone > DRIVEN_MS && this.playing)) {
        this.#advance();
      }
    };
    this.#request = requestAnimationFrame(turn);
  }

  /** Follows the sound again, after a picture was drawn by hand. */
  #follow(): void {
    this.#ownLoop = true;
    this.still = false;
    this.#driven = -Infinity;
    this.#wake();
  }

  /** Stops the scene's own loop, until it is to follow the sound again. */
  #rest(): void {
    this.#ownLoop = false;
    if (this.#request !== null) {
      cancelAnimationFrame(this.#request);
      this.#request = null;
    }
  }

  /**
   * Brings the scene to what is heard now, for a page with a loop of its own: while it calls this
   * frame after frame, the scene's own loop draws nothing. Once the page stops calling it, that loop
   * goes on by itself only as long as the sound plays.
   *
   * @returns The scene.
   */
  update(): this {
    this.#driven = performance.now();
    this.still = false;
    this.#advance();
    return this;
  }

  /** Reads the clock, and draws from where it stands. */
  #advance(): void {
    this.#now = this.#reading(0);
    this.#hear?.();
    const host = this.#host;
    const run = host === null ? this.#clock.now() : host.at + (host.playing ? Math.min(0.05, (performance.now() - host.heardAt) / 1000) : 0);
    const second = Math.max(0, run - (this.#options.latency ?? 0));
    const round = host === null ? (this.#clock.round ?? Infinity) : Infinity;
    if (this.playing && second < this.#told && round + second - this.#told <= SKIP_SEC) {
      // The sound started over: what is left of the last round is told first, up to its end, which is the next one's start.
      this.#pass(this.#told, round - HAIR);
      this.#told = -JUST_SEC;
    }
    const gap = second - this.#told;
    const since = gap < 0 || gap > SKIP_SEC || !this.playing ? second - JUST_SEC : this.#told;
    this.#told = this.playing ? second : since;
    this.#show(since, second, this.playing);
  }

  /**
   * Tells what passed.
   *
   * @param since The moment after which it is told.
   * @param second The moment until which it is.
   */
  #pass(since: number, second: number): void {
    for (const watcher of this.#watchers) {
      watcher(since, second);
    }
  }

  /**
   * Puts the scene at a moment and draws it at once: for a render, with no sound. The scene's own
   * loop rests from then on, until {@link Scene.play}.
   *
   * @param second The moment.
   * @param fps Frames a second of the film the moment is a frame of, where it is one: hits, cues, and
   *   beats are then on the frames nearest to them (`film.ts`), as {@link Scene.frame} has them, and
   *   {@link Scene.peak} and the events look back by one.
   * @returns The scene.
   */
  draw(second: number, fps = 0): this {
    this.#rest();
    this.still = true;
    this.#now = this.#reading(fps);
    const n = Math.round(second * fps);
    if (fps > 0 && Math.abs(n / fps - second) < FRAME_SLACK_SEC) {
      this.#show((n - 1) / fps, n / fps, true);
    } else {
      this.#show(second - 1 / (fps || RENDER_FPS), second, true);
    }
    return this;
  }

  /**
   * Draws frame `n` of a film.
   *
   * @param n The frame, from 0.
   * @param fps Frames a second.
   * @returns The scene.
   */
  frame(n: number, fps = RENDER_FPS): this {
    return this.draw(n / fps, fps);
  }

  /**
   * Waits for what the last frame started and did not finish: a video that is still being sought.
   *
   * @returns When the picture is whole.
   */
  async settled(): Promise<void> {
    await Promise.all(this.#pending);
  }

  /**
   * Has {@link Scene.settled} wait for something too.
   *
   * @param work What to wait for.
   */
  wait(work: Promise<unknown>): void {
    const done = work.catch(() => undefined).finally(() => this.#pending.delete(done));
    this.#pending.add(done);
  }

  /**
   * Writes everything bound, tells what passed, and draws.
   *
   * @param since The moment after which what happened is told.
   * @param second The moment.
   * @param passes Whether time passes: what happened at a moment the sound stands at is not told again.
   */
  #show(since: number, second: number, passes: boolean): void {
    this.previous = since;
    this.time = second;
    const calm = this.#calmed();
    for (const { slot, base, lanes, options } of this.#bounds) {
      const value = lanes.reduce((held, lane) => this.#laneValue(lane, held, calm), base);
      slot.write(options.format === undefined ? (options.unit === undefined ? value : `${value}${options.unit}`) : options.format(value));
    }
    if (passes) {
      this.#pass(since, second);
    }
    const { values } = this;
    for (const draw of this.#listeners) {
      draw(second, values, this);
    }
    this.#tell(values);
  }

  /**
   * What reads the lanes that flash, all of them together, at the moment that is drawn.
   *
   * @returns It, or `null` where none does, or none is to be calmed.
   */
  #calmed(): Calm | null {
    const flashing = this.calm ? this.#bounds.flatMap(({ lanes }) => lanes.filter((lane) => lane.flash !== false)) : [];
    if (flashing.length === 0) {
      return null;
    }
    const now = this.#now;
    if (now.calm?.fresh !== true) {
      const options = { beatSec: () => 60 / (this.tempo?.bpm ?? 60), inverts: flashing.some((lane) => lane.flash === 'invert'), before: now.calm?.reads ?? null };
      now.calm = { fresh: true, reads: new Calm(now.reader, flashing.map((lane) => lane.mapping), options) };
    }
    if (this.control === null) {
      now.calm.reads.heed(this.time);
    }
    return now.calm.reads;
  }

  /**
   * Evaluates one mapping of a bound number, calmed where it flashes.
   *
   * @param lane The mapping.
   * @param base What it meets.
   * @param calm What reads the lanes that flash.
   * @returns The value.
   */
  #laneValue({ mapping, flash }: Lane, base: number, calm: Calm | null): number {
    if (flash === false || calm === null) {
      return this.#now.mapper.value(mapping, this.time, base);
    }
    // Where less motion is asked for, the lane reads a source that is not there: its value for no sound.
    return wantsLessMotion() ? this.#now.mapper.value({ ...mapping, from: '-' }, this.time, base) : calm.value(mapping, this.time, base);
  }

  /**
   * Starts the sound, and has the picture follow it, where one was drawn by hand before.
   *
   * @returns Whether it started; `false` where the browser waits for the person's first click, tap,
   *   or key, on which it then starts, and in a scene that is closed.
   */
  async play(): Promise<boolean> {
    if (this.#end.signal.aborted) {
      return false;
    }
    this.#follow();
    if (this.#host !== null) {
      return true;
    }
    const started = await this.#clock.play();
    if (started) {
      this.waiting = false;
    } else if (!this.waiting) {
      this.waiting = true;
      onGesture(async () => !this.waiting || (await this.play()), this.#end.signal);
    }
    return started;
  }

  /**
   * Ends the scene: stops its sound and its loop, lets go of the microphone and of every listener,
   * and takes down what was made for it (`open.ts`). What is bound keeps the value it has, and what
   * the page gave, its audio context among it, runs on. A page calls it before it opens another scene
   * on the same picture, over which this one would go on drawing, or when the picture goes.
   */
  close(): void {
    if (this.#clock.shared !== true) {
      this.#clock.pause();
    }
    this.#rest();
    this.#end.abort();
    this.waiting = false;
    this.#host = null;
    this.#bounds.length = 0;
    this.#watchers.clear();
    this.#listeners.clear();
  }

  /** Stops the sound where it is. */
  pause(): void {
    this.#clock.pause();
  }

  /**
   * Moves the sound.
   *
   * @param second The moment.
   */
  seek(second: number): void {
    this.#clock.seek(second);
  }

  /**
   * Starts answering the page around this one, once it has said hello.
   *
   * @returns When it has, or after a short wait where nobody does; a later hello is still answered.
   */
  async meetHost(): Promise<void> {
    const around = new Set<MessageEventSource>();
    for (let at: Window = window; at.parent !== at; at = at.parent) {
      around.add(at.parent);
    }
    if (around.size === 0) {
      return;
    }
    await new Promise<void>((resolve) => {
      setTimeout(resolve, HOST_WAIT_MS);
      const hear = (event: MessageEvent): void => {
        const { source } = event;
        if (source === null || !around.has(source) || (this.#host !== null && this.#host.window !== source)) {
          return;
        }
        const message = readHostMessage(event.data);
        if (message !== null) {
          this.#take(message, source);
          resolve();
        }
      };
      addEventListener('message', hear, { signal: this.#end.signal });
    });
  }

  /**
   * Does what the host says.
   *
   * @param message What it says.
   * @param source Its window.
   */
  #take(message: HostMessage, source: MessageEventSource): void {
    if (message.kind === 'hello') {
      if (this.#host === null) {
        this.#clock.pause();
        this.#host = { window: source, at: 0, playing: false, heardAt: 0, metered: 0, told: '' };
        this.#useControl(null);
      }
      if (this.#stream !== null) {
        this.#stream.tempo = message.tempo;
        this.#stream.named = message.cues;
      }
      this.#answer();
      this.#follow();
      return;
    }
    const [host, stream] = [this.#host, this.#stream];
    if (host === null) {
      return;
    }
    switch (message.kind) {
      case 'track':
        this.#useControl(message.track === null ? null : new Control(message.track));
        break;
      case 'frame': {
        const events = message.events.map(([stem, name, second, strength]) => ({ address: stem === null ? name : `${stem}.${name}`, hit: [second, strength] as const }));
        stream?.push({ at: message.at, channels: message.channels, stems: message.stems, events, ...(message.spectrum === undefined ? {} : { spectrum: Float32Array.from(message.spectrum) }) });
        Object.assign(host, { at: message.at, playing: message.playing, heardAt: performance.now() });
        if (message.playing && !this.#ownLoop) {
          this.#follow();
        }
        break;
      }
      case 'bye':
        host.playing = false;
        break;
      default:
        this.#turn(message);
    }
  }

  /**
   * Replaces what moves the knobs, or where they rest.
   *
   * @param message Which, and how.
   */
  #turn(message: Extract<HostMessage, { kind: 'map' | 'set' }>): void {
    if (message.kind === 'set') {
      Object.assign(this.#resting, message.values);
      return;
    }
    const kept = Object.entries({ ...this.#bindings, ...message.bindings }).filter((pair): pair is [string, Mapping] => pair[1] !== null);
    this.#bindings = Object.fromEntries(kept);
  }

  /** Tells the host what may be turned. */
  #answer(): void {
    this.#post({ kind: 'ready', title: this.#options.title ?? document.title, knobs: this.#knobs, bindings: this.#bindings });
  }

  /**
   * Tells the host where the knobs stand, a few times a second and only when they moved.
   *
   * @param values Their values.
   */
  #tell(values: Readonly<Record<string, number>>): void {
    const host = this.#host;
    if (host === null || performance.now() - host.metered < METER_MS) {
      return;
    }
    const told = JSON.stringify(values);
    if (told !== host.told) {
      host.metered = performance.now();
      host.told = told;
      this.#post({ kind: 'meter', values });
    }
  }

  /**
   * Posts a message to the host, whose origin the page does not know.
   *
   * @param message The message, which holds nothing but the knobs.
   */
  #post(message: PageMessage): void {
    this.#host?.window.postMessage(posted(message), { targetOrigin: '*' });
  }
}

/** How long a page that may have a host waits for it to speak before it goes on alone, in milliseconds. */
const HOST_WAIT_MS = 600;

/**
 * Reads JSON the page carries in a `<script type="application/json">`, which is how a page taken out
 * of the Score Room keeps its track and what its knobs were set to.
 *
 * @param id The script's `id`.
 * @returns What it holds, or `null` where there is none.
 */
export function embedded(id: string): unknown {
  const text = typeof document === 'undefined' ? null : (document.getElementById(id)?.textContent ?? null);
  const value: unknown = text === null ? null : JSON.parse(text);
  return value;
}
