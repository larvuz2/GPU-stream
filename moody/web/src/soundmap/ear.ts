/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The live ear: a sound read as it comes, into the same channels, events, and ranges as a control
 * track (`analyzer.ts`).
 *
 * It listens to any audio node: a playing element ({@link elementNode}), the microphone
 * ({@link microphone}), or a node of the page's own graph. Two `AnalyserNode`s, one a channel, are
 * asked only for the newest samples; the measuring is the analyzer's own ({@link Meter}), so a level
 * heard live is the level a track would say of the same samples.
 *
 * What differs from a finished analysis, since nothing ahead is known:
 *
 * - **Lateness.** A window cannot reach past the newest sample, so `level` reads 10 ms ago, `mid`,
 *   `high`, and `air` 11 ms, and `sub`, `bass`, and `low` 43 ms where a track has them 21 ms late.
 *   The sound itself leaves the speakers later than it passes here, by the context's output latency,
 *   which the scene waits out ({@link outputLatency}).
 * - **`flux`** and the strengths of hits are measured against the loudest of the last while (it is
 *   forgotten by half every 20 s) in place of the whole piece, so the first hits read strong.
 * - **Hits** are told when a curve passes its threshold, without the look ahead that places a hit
 *   within a few milliseconds: a kick or an onset 10 to 30 ms after it is struck, a snare or a hat
 *   one reading later, which telling them apart takes. Their thresholds are the analyzer's, but a
 *   snare whose body comes up after its rattle is then told as a hat, or not at all; waiting for the
 *   body finds no more of them and tells them all later.
 * - **The pulse** is looked for in the last 12 s, from 6 s in and every 2 s, and may settle on
 *   another tempo on the way. A tempo that is known should be given to the scene.
 * - A page that stalls for over 170 ms misses what was louder in between.
 * @module
 */
import { AUDIBLE, COMPRESSION, LEAST_FLUX, LEAST_STRENGTH, RISES, RUNS, isSnare, SNARE_BODY, SPECTRUM_BANDS, SPECTRUM_HIGH, SPECTRUM_LOW, STRENGTH_DB } from './analyzer';
import { clamp01, type ChannelName, type EventName, type Hit, type Tempo } from './control';
import { Meter, ONSET_BANDS } from './meter';
import { findPulse } from './pulse';

/** One event heard: its kind, the second it was told at, and its strength. */
export type HeardHit = readonly [name: EventName, atSec: number, strength: number];

/** What is heard at a moment. */
export interface Heard {
  /** The moment, in the seconds the reading was asked at. */
  readonly at: number;
  /** Every channel, on the scale of a control track. */
  readonly channels: Record<ChannelName, number>;
  /** What was struck since the last reading. */
  readonly events: readonly HeardHit[];
  /** The spectrum, in the bands of a track's; empty where none was asked for. */
  readonly spectrum: Float32Array;
}

/** How an ear listens. */
export interface EarOptions {
  /** Bands of the spectrum, 32 where left out, or 0 for none. */
  readonly spectrum?: number;
  /** Whether the low bands are told apart only roughly, for less work: for many stems at once. */
  readonly light?: boolean;
  /** Whether the pulse is looked for, which it is where left out. */
  readonly pulse?: boolean;
}

/** Samples kept to read from: 170 ms at 48 kHz. */
export const KEPT = 8192;
/** The least seconds between two spectra that are compared for a rise. */
const LAG_SEC = 0.015;
/** The seconds after which what was loudest counts for half. */
const FORGET_SEC = 20;
/** The least seconds between two hits of one kind. */
const HIT_GAP_SEC = 0.08;
/**
 * The share of what a hit adds that has to be low for it to be a kick. It is more than a finished
 * analysis asks, because in its first 10 ms a snare is a click, which has low parts too.
 */
const EARLY_KICK_SHARE = 0.55;
/** The readings whose median a curve must rise above. */
const MEDIAN_READINGS = 15;
/** The pulse's curve: its points a second, its length in seconds, when it is first read, and how often. */
const PULSE = { rate: 100, seconds: 12, first: 6, every: 2 } as const;

/** The curves of a reading, as the analyzer names them. */
type Curves = Record<keyof typeof RUNS, number>;

/** One reading of the onset bands. */
interface Moment {
  readonly at: number;
  readonly bands: Float64Array;
  readonly curves: Curves;
}

/** Reads the newest samples of a sound, over and over, into what is heard of it. */
export class Listener {
  /** The pulse heard, or `null` while there is none. */
  tempo: Tempo | null = null;
  readonly #sampleRate: number;
  readonly #meter: Meter;
  readonly #bands: number;
  readonly #wantsPulse: boolean;
  readonly #held = { bright: 0, noise: 0, width: 0 };
  readonly #past: Moment[] = [];
  readonly #lastHit: Partial<Record<EventName, number>> = {};
  readonly #loudest: Record<'bands' | 'flux' | EventName, number> = { bands: 0, flux: 0, onset: 0, kick: 0, snare: 0, hat: 0 };
  readonly #curve: { at: number; value: number }[] = [];
  readonly #onsets: Hit[] = [];
  readonly #kicks: Hit[] = [];
  #lastAt = -Infinity;
  #lastPulse = 0;

  /**
   * Starts with nothing heard.
   *
   * @param sampleRate Samples a second.
   * @param options How to listen.
   */
  constructor(sampleRate: number, options: EarOptions = {}) {
    this.#sampleRate = sampleRate;
    this.#bands = options.spectrum ?? SPECTRUM_BANDS;
    this.#wantsPulse = options.pulse ?? true;
    this.#meter = new Meter(sampleRate, options.light ?? false);
    this.#meter.setSpectrum(this.#bands, SPECTRUM_LOW, SPECTRUM_HIGH);
  }

  /**
   * Reads what is heard now.
   *
   * @param left The newest {@link KEPT} samples of the left channel, the last the newest.
   * @param right The right channel's.
   * @param at The moment of the newest.
   * @returns The channels, and the events since the last reading.
   */
  read(left: Float32Array, right: Float32Array, at: number): Heard {
    if (at < this.#lastAt || at - this.#lastAt > 1) {
      for (const list of [this.#past, this.#curve, this.#onsets, this.#kicks]) {
        list.length = 0;
      }
      this.#lastPulse = at;
    }
    const gap = Math.max(0, Math.min(1, at - this.#lastAt));
    this.#lastAt = at;
    const fresh = Math.min(KEPT, Math.round(gap * this.#sampleRate));
    const center = KEPT - Math.ceil(this.#meter.levelSize / 2);
    const reading = this.#meter.read(left, right, center, KEPT - 1 - Math.max(128, fresh), KEPT - 1, KEPT);
    const spectrum = new Float32Array(this.#bands);
    this.#meter.spectrum(spectrum);
    const bright = (this.#held.bright = reading.bright ?? this.#held.bright);
    const noise = (this.#held.noise = reading.noise ?? this.#held.noise);
    const width = (this.#held.width = reading.width ?? this.#held.width);
    const bands = new Float64Array(ONSET_BANDS);
    this.#meter.onsetBands(left, right, KEPT - this.#meter.onsetSize / 2, bands, 0);
    const { flux, events } = this.#listen(at, gap, bands);
    return { at, channels: { ...reading, bright, noise, width, flux }, events, spectrum };
  }

  /**
   * Compares the onset bands with those of a moment before.
   *
   * @param at The moment.
   * @param gap The seconds since the last reading.
   * @param bands The onset bands now.
   * @returns The flux and the hits.
   */
  #listen(at: number, gap: number, bands: Float64Array): { flux: number; events: HeardHit[] } {
    const fade = 0.5 ** (gap / FORGET_SEC);
    for (const name of ['bands', 'flux', 'onset', 'kick', 'snare', 'hat'] as const) {
      this.#loudest[name] *= fade;
    }
    this.#loudest.bands = Math.max(this.#loudest.bands, ...bands);
    const before = this.#past.findLast((moment) => at - moment.at >= LAG_SEC);
    const curves: Curves = { all: 0, low: 0, body: 0, crack: 0, top: 0 };
    if (before !== undefined && this.#loudest.bands > AUDIBLE) {
      const scaled = (value: number): number => Math.log1p((COMPRESSION * value) / this.#loudest.bands) / Math.log1p(COMPRESSION);
      for (const name of ['all', 'low', 'body', 'crack', 'top'] as const) {
        const [from, to] = RUNS[name];
        for (let band = from; band < to; band += 1) {
          curves[name] += Math.max(0, scaled(bands[band] ?? 0) - scaled(before.bands[band] ?? 0)) / (to - from);
        }
      }
    }
    const last = this.#past.at(-1);
    this.#past.push({ at, bands, curves });
    if (this.#past.length > MEDIAN_READINGS + 1) {
      this.#past.shift();
    }
    this.#loudest.flux = Math.max(this.#loudest.flux, curves.all);
    const events = before === undefined ? [] : this.#strike(at, bands, before, curves, last?.curves ?? curves);
    if (this.#wantsPulse) {
      this.#follow(at, curves.all + curves.low, events);
    }
    return { flux: clamp01(curves.all / Math.max(LEAST_FLUX, this.#loudest.flux)), events };
  }

  /**
   * Tells what was struck.
   *
   * @param at The moment.
   * @param bands The onset bands now.
   * @param before The moment they are compared with.
   * @param now The curves now.
   * @param last The curves of the last reading.
   * @returns The hits.
   */
  #strike(at: number, bands: Float64Array, before: Moment, now: Curves, last: Curves): HeardHit[] {
    const jumps = (name: keyof typeof RUNS, rise: number, value: number): boolean => {
      const sorted = this.#past.map((moment) => moment.curves[name]).sort((one, other) => one - other);
      return value >= (sorted[sorted.length >> 1] ?? 0) + rise;
    };
    const gain = (name: keyof typeof RUNS): number => {
      const [from, to] = RUNS[name];
      let sum = 0;
      for (let band = from; band < to; band += 1) {
        sum += Math.max(0, (bands[band] ?? 0) ** 2 - (before.bands[band] ?? 0) ** 2);
      }
      return Math.sqrt(sum);
    };
    const since = (name: EventName): number => {
      const gap = at - (this.#lastHit[name] ?? -Infinity);
      return gap < 0 ? Infinity : gap;
    };
    const events: HeardHit[] = [];
    const tell = (name: EventName, run: keyof typeof RUNS): void => {
      if (since(name) >= HIT_GAP_SEC) {
        const amount = Math.max(1e-9, gain(run));
        this.#loudest[name] = Math.max(this.#loudest[name], amount);
        this.#lastHit[name] = at;
        events.push([name, at, Math.max(LEAST_STRENGTH, 1 + (20 * Math.log10(amount / this.#loudest[name])) / STRENGTH_DB)]);
      }
    };
    if (jumps('all', RISES.onset, now.all)) {
      tell('onset', 'all');
    }
    if (jumps('low', RISES.kick, now.low) && gain('low') >= EARLY_KICK_SHARE * gain('all')) {
      tell('kick', 'low');
    }
    const snare = Math.max(now.crack, last.crack) >= RISES.snare && Math.max(now.body, last.body) >= SNARE_BODY && isSnare(gain);
    if (snare && jumps('crack', RISES.snare, last.crack)) {
      tell('snare', 'crack');
    } else if (!snare && jumps('top', RISES.hat, last.top) && since('snare') >= HIT_GAP_SEC) {
      tell('hat', 'top');
    }
    return events;
  }

  /**
   * Keeps the last seconds of the onset curve, and looks for the pulse in them every so often.
   *
   * @param at The moment.
   * @param value The curve there.
   * @param events What was struck.
   */
  #follow(at: number, value: number, events: readonly HeardHit[]): void {
    this.#curve.push({ at, value });
    for (const [name, second, strength] of events) {
      if (name === 'onset' || name === 'kick') {
        (name === 'kick' ? this.#kicks : this.#onsets).push([second, strength]);
      }
    }
    const from = at - PULSE.seconds;
    for (const list of [this.#onsets, this.#kicks]) {
      while ((list[0]?.[0] ?? at) < from) {
        list.shift();
      }
    }
    while ((this.#curve[0]?.at ?? at) < from) {
      this.#curve.shift();
    }
    const start = this.#curve[0]?.at ?? at;
    if (at - start < PULSE.first || at - this.#lastPulse < PULSE.every) {
      return;
    }
    this.#lastPulse = at;
    const points = new Float64Array(Math.floor((at - start) * PULSE.rate));
    let index = 0;
    for (const point of points.keys()) {
      const second = start + point / PULSE.rate;
      while ((this.#curve[index + 1]?.at ?? Infinity) <= second) {
        index += 1;
      }
      points[point] = this.#curve[index]?.value ?? 0;
    }
    const moved = (hits: readonly Hit[]): Hit[] => hits.map(([second, strength]) => [second - start, strength]);
    const { tempo } = findPulse(points, 1 / PULSE.rate, moved(this.#onsets), moved(this.#kicks), at - start);
    // A passage without a clear pulse does not stop the one already found.
    this.tempo = tempo === null ? this.tempo : { ...tempo, offset: tempo.offset + start };
  }
}

/**
 * Has something taken down with the scene it was made for.
 *
 * @param end Ends the scene.
 * @param run What to do then.
 */
export function atEnd(end: AbortSignal | undefined, run: () => void): void {
  end?.addEventListener('abort', run);
}

/** Listens to one audio node. */
export class Ear {
  /** The newest samples of the left channel, as the last reading had them. */
  readonly left = new Float32Array(KEPT);
  /** The newest samples of the right channel. */
  readonly right = new Float32Array(KEPT);
  readonly #context: BaseAudioContext;
  readonly #entry: GainNode;
  readonly #analysers: readonly [AnalyserNode, AnalyserNode];
  readonly #source: AudioNode;
  readonly #listener: Listener;

  /**
   * Starts listening. The node goes on to wherever else it is connected.
   *
   * @param context The node's context.
   * @param node The node.
   * @param options How to listen.
   */
  constructor(context: BaseAudioContext, node: AudioNode, options: EarOptions = {}) {
    this.#context = context;
    this.#source = node;
    this.#listener = new Listener(context.sampleRate, options);
    // Two channels always, so that a mono sound is heard on both sides and not on the left alone.
    this.#entry = new GainNode(context, { channelCount: 2, channelCountMode: 'explicit', channelInterpretation: 'speakers' });
    const splitter = new ChannelSplitterNode(context, { numberOfOutputs: 2 });
    this.#analysers = [new AnalyserNode(context, { fftSize: KEPT }), new AnalyserNode(context, { fftSize: KEPT })];
    node.connect(this.#entry).connect(splitter);
    splitter.connect(this.#analysers[0], 0);
    splitter.connect(this.#analysers[1], 1);
  }

  /** The pulse heard, or `null` while there is none. */
  get tempo(): Tempo | null {
    return this.#listener.tempo;
  }

  /**
   * Reads what is heard now.
   *
   * @param at The moment to name it by: the context's clock where left out.
   * @returns The channels, and the events since the last reading.
   */
  read(at: number = this.#context.currentTime): Heard {
    this.#analysers[0].getFloatTimeDomainData(this.left);
    this.#analysers[1].getFloatTimeDomainData(this.right);
    return this.#listener.read(this.left, this.right, at);
  }

  /** Stops listening, and leaves the node's other connections as they are. */
  close(): void {
    this.#source.disconnect(this.#entry);
    this.#entry.disconnect();
  }
}

/** The one source node a browser allows each element, and where it goes, by the element. */
const elementNodes = new WeakMap<HTMLMediaElement, { readonly node: MediaElementAudioSourceNode; output: AudioNode | null }>();

/**
 * The context an element already plays through, which it cannot leave.
 *
 * @param source What may be an element.
 * @returns Its context, or `undefined` where it has none.
 */
export function contextOfElement(source: unknown): AudioContext | undefined {
  const context = source instanceof HTMLMediaElement ? elementNodes.get(source)?.node.context : undefined;
  return context instanceof AudioContext ? context : undefined;
}

/**
 * Taps the sound of an element, which plays on as before through the context.
 *
 * A browser hands over no sound from another origin unless the element was given `crossorigin`
 * before its address and that origin answers with permission; otherwise the element plays and reads
 * as silence. The one case that can be told ahead is refused here with what to do about it.
 *
 * @param context The context it is to play through. An element belongs to the first it was given.
 * @param element The element.
 * @param output Where its sound goes from now on: the speakers where left out, and `null` for nowhere.
 * @returns Its node, the same each time.
 * @throws {Error} Where it already plays through another context, or its sound is another origin's
 *   and it was not marked `crossorigin`.
 */
export function elementNode(context: AudioContext, element: HTMLMediaElement, output: AudioNode | null = context.destination): MediaElementAudioSourceNode {
  const held = elementNodes.get(element);
  if (held !== undefined) {
    if (held.node.context !== context) {
      throw new Error('This element plays through another audio context, and can have one alone: give that one as context.');
    }
    if (held.output !== output) {
      if (held.output !== null) {
        held.node.disconnect(held.output);
      }
      held.output = output;
      if (output !== null) {
        held.node.connect(output);
      }
    }
    return held.node;
  }
  const source = element.currentSrc === '' ? element.src : element.currentSrc;
  const url = URL.canParse(source, document.baseURI) ? new URL(source, document.baseURI) : null;
  if (url !== null && /^https?:$/.test(url.protocol) && url.origin !== location.origin && element.crossOrigin === null) {
    throw new Error(`The sound comes from ${url.origin}: set crossorigin="anonymous" on the element before its src, or serve the file beside the page.`);
  }
  const node = new MediaElementAudioSourceNode(context, { mediaElement: element });
  if (output !== null) {
    node.connect(output);
  }
  elementNodes.set(element, { node, output });
  return node;
}

/**
 * Opens the microphone, which the person is asked for.
 *
 * The browser's echo canceling, noise removal, and leveling are turned off, since they flatten what
 * a picture would follow. It is not played back.
 *
 * @param context The context.
 * @param end Lets go of the microphone, and with it of the light beside it.
 * @returns Its node.
 * @throws {DOMException} Where the person or the browser refuses.
 */
export async function microphone(context: AudioContext, end?: AbortSignal): Promise<MediaStreamAudioSourceNode> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } });
  atEnd(end, () => {
    for (const track of stream.getTracks()) {
      track.stop();
    }
  });
  return new MediaStreamAudioSourceNode(context, { mediaStream: stream });
}

/**
 * How long after it passes through the context a sound leaves the speakers.
 *
 * @param context The context.
 * @returns The seconds, 0 where the browser does not say.
 */
export function outputLatency(context: AudioContext): number {
  const told: unknown = Reflect.get(context, 'outputLatency');
  return typeof told === 'number' && Number.isFinite(told) ? told : 0;
}
