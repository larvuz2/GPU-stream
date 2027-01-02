/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The last seconds of a sound heard as it comes, kept so that mappings read them as they read a
 * track, and a little in the past where the sound itself is heard later than it was measured.
 * @module
 */
import { beatAt, countUntil, cuesNamed, EVENT_NAMES, splitAddress, type Cue, type Hit, type Tempo } from './control';
import type { Reader } from './mapper';

/** Channels by name. */
type Values = Readonly<Record<string, number>>;

/** What is heard at one moment. */
export interface StreamFrame {
  readonly at: number;
  /** The mix's channels. */
  readonly channels: Values;
  /** Each stem's. */
  readonly stems: Readonly<Record<string, Values>>;
  /** What was struck, each by its address (`kick`, `drums.kick`). */
  readonly events: readonly { readonly address: string; readonly hit: Hit }[];
  /** The mix's spectrum, where it is read. */
  readonly spectrum?: Float32Array;
}

/** How many frames are kept: two seconds at 120 a second. */
const KEPT_FRAMES = 240;
/** How many hits of a kind are kept. */
const KEPT_HITS = 256;
/** What a kind of event reads as before the first is heard. */
const NO_HITS: readonly Hit[] = [];
/** A jump forward this long, in seconds, is a seek. */
const SEEK_SEC = 1;

/** A sound as it is heard, which mappings read. */
export class Stream implements Reader {
  /** Its control frames are not known ahead, so a mapping's lag steps with the reading. */
  readonly rate = null;
  readonly count = 0;
  /** Its pulse, as far as it is known. */
  tempo: Tempo | null = null;
  /** Its named moments. */
  named: readonly Cue[] = [];
  readonly #frames: StreamFrame[] = [];
  readonly #struck = new Map<string, Hit[]>();

  /** Beats in a bar. */
  get meter(): number {
    return this.tempo?.meter ?? 4;
  }

  /** The newest moment heard. */
  get newest(): StreamFrame | null {
    return this.#frames.at(-1) ?? null;
  }

  /**
   * Adds what is heard now. A frame at the moment of the last replaces it, and one before it, or
   * long after it, starts over.
   *
   * @param frame What is heard.
   */
  push(frame: StreamFrame): void {
    const last = this.newest;
    if (last !== null && (frame.at < last.at || frame.at - last.at > SEEK_SEC)) {
      this.clear();
    } else if (last?.at === frame.at) {
      this.#frames.pop();
    }
    this.#frames.push(frame);
    if (this.#frames.length > KEPT_FRAMES) {
      this.#frames.shift();
    }
    for (const { address, hit } of frame.events) {
      const hits = this.#struck.get(address) ?? [];
      this.#struck.set(address, hits);
      hits.splice(countUntil(hits.length, (index) => hits[index]?.[0] ?? 0, hit[0]), 0, hit);
      if (hits.length > KEPT_HITS) {
        hits.shift();
      }
    }
  }

  /** Forgets everything heard, as after a seek. */
  clear(): void {
    this.#frames.length = 0;
    this.#struck.clear();
  }

  /**
   * Finds the frames around a moment.
   *
   * @param second The moment.
   * @returns The one at or before it, the next, and how far between them it is; `null` before any.
   */
  #around(second: number): { here: StreamFrame; next: StreamFrame; share: number } | null {
    const index = Math.max(0, countUntil(this.#frames.length, (at) => this.#frames[at]?.at ?? 0, second) - 1);
    const here = this.#frames[index];
    if (here === undefined) {
      return null;
    }
    const next = this.#frames[index + 1] ?? here;
    return { here, next, share: next.at > here.at ? Math.min(1, Math.max(0, (second - here.at) / (next.at - here.at))) : 0 };
  }

  /** @inheritdoc */
  channel(address: string, second: number): number | null {
    const near = this.#around(second);
    if (near === null) {
      return null;
    }
    const { stem, name } = splitAddress(address);
    const read = (frame: StreamFrame): number | null => {
      const values = stem === '' ? frame.channels : frame.stems[stem];
      const level = name === 'rms' ? values?.level : undefined;
      return values?.[name] ?? (level === undefined ? null : level <= 0 ? 0 : 10 ** (3 * (level - 1)));
    };
    const here = read(near.here);
    return here === null ? null : here + ((read(near.next) ?? here) - here) * near.share;
  }

  /** @inheritdoc */
  hits(address: string): readonly Hit[] | null {
    if (address.startsWith('hit:')) {
      return this.cues(address.slice(4));
    }
    const { name } = splitAddress(address);
    return this.#struck.get(address) ?? (EVENT_NAMES.some((kind) => kind === name) ? NO_HITS : null);
  }

  /** @inheritdoc */
  beat(second: number): number | null {
    return beatAt(this.tempo, [], second);
  }

  /** @inheritdoc */
  cues(name: string): readonly Hit[] | null {
    return cuesNamed(this.named, name);
  }

  /**
   * The spectrum at a moment.
   *
   * @param second The moment.
   * @param into Where it goes, one value a band.
   */
  spectrum(second: number, into: Float32Array): void {
    const spectrum = this.#around(second)?.here.spectrum;
    into.fill(0);
    if (spectrum !== undefined) {
      into.set(spectrum.subarray(0, into.length));
    }
  }
}
