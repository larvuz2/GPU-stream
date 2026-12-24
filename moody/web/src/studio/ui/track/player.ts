/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What plays a track: its mix from a media element, or its parts from one clock (`parts.ts`).
 *
 * A track opens as its mix, which streams as any sound does. The parts are fetched and decoded the
 * first time the person opens them. Until they are ready the mix goes on; then the parts take over
 * where it is, with no press needed, and closing them hands the piece back to the mix at the same
 * place. A part that cannot be opened leaves the mix playing and is named.
 *
 * Decoded parts are large, so one track of the page holds its own at a time: opening a second
 * track's parts closes the first's. How they were set is kept, and so they come back as they were.
 *
 * The player lives outside React, since what it holds is a clock and an element rather than
 * something drawn. The view reads {@link TrackState}, a new object at every change, and asks
 * {@link TrackPlayer.position} as often as it draws.
 * @module
 */
import { silenceOthers, type Playing } from '../oneSound';
import { peaksOf } from '../wave';
import { gainsOf, isOpened, OPENED, rateFor, type Level } from './mix';
import { LEAD, loadParts, PartError, Parts, type Stem } from './parts';

/** How many slices a part's waveform is read in. */
const PART_BARS = 160;

/** How close to the end a play counts as over, in seconds, so that the next one starts again. */
const OVER = 0.05;

/** Where a track's parts stand. */
export type PartsState =
  | { phase: 'idle' }
  | { phase: 'loading'; done: number }
  | { phase: 'ready'; peaks: readonly (readonly number[])[] }
  | { phase: 'failed'; part: string };

/** What a track's view draws. */
export interface TrackState {
  /** Whether the track plays. */
  playing: boolean;
  /** Where it was when it was last told, in seconds. */
  time: number;
  /** Whether its parts are open. */
  open: boolean;
  /** Where its parts stand. */
  parts: PartsState;
  /** How each part is set. */
  levels: readonly Level[];
}

/** The track whose parts are in memory, or `null` where none's are. */
let holder: TrackPlayer | null = null;

/**
 * Makes a track the one whose parts are in memory, letting go of another's.
 *
 * @param player The track.
 */
function holdParts(player: TrackPlayer): void {
  if (holder !== player) {
    holder?.release();
  }
  holder = player;
}

/** A track's player. */
export class TrackPlayer implements Playing {
  private mix: HTMLAudioElement | null = null;
  private parts: Parts | null = null;
  /** Whether the parts are what plays, or would on the next press, rather than the mix. */
  private onParts = false;
  private loading: AbortController | null = null;
  private state: TrackState;
  private readonly listeners = new Set<() => void>();

  /**
   * Makes a player that stands at the start of the mix.
   *
   * @param count How many parts the track has.
   */
  constructor(count: number) {
    this.state = {
      playing: false,
      time: 0,
      open: false,
      parts: { phase: 'idle' },
      levels: Array.from({ length: count }, () => OPENED),
    };
  }

  /** Reads what the view draws. */
  readonly read = (): TrackState => this.state;

  /** Calls a listener at every change, until the function it returns is called. */
  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /**
   * Takes the element the mix plays from.
   *
   * @param element The element, or `null` as the track leaves the page.
   */
  attach(element: HTMLAudioElement | null): void {
    this.mix = element;
  }

  /**
   * Says where the track is.
   *
   * @returns The place in the piece, in seconds.
   */
  position(): number {
    return this.onParts && this.parts !== null ? this.parts.position() : (this.mix?.currentTime ?? 0);
  }

  /** Tells the view where the track is now. */
  tell(): void {
    this.set({ time: this.position() });
  }

  /** Plays from where the track is, or from the start where it is over. */
  play(): void {
    const parts = this.state.open ? this.parts : null;
    if (parts === null) {
      this.mix?.play().catch(() => {
        this.set({ playing: false });
      });
      return;
    }
    if (!this.onParts) {
      parts.seek(this.position());
      this.onParts = true;
      this.mix?.pause();
    }
    if (parts.position() >= parts.length - OVER) {
      parts.seek(0);
    }
    silenceOthers(this, this.mix);
    this.set({ playing: true });
    void parts.play();
  }

  /** Stops where the track is. */
  pause(): void {
    this.mix?.pause();
    this.parts?.pause();
    this.set({ playing: false, time: this.position() });
  }

  /** Plays, or stops. */
  toggle(): void {
    if (this.state.playing) {
      this.pause();
    } else {
      this.play();
    }
  }

  /**
   * Moves to a place in the piece, playing on where it plays.
   *
   * @param to The place, in seconds.
   */
  seek(to: number): void {
    const place = Math.max(0, to);
    if (this.onParts && this.parts !== null) {
      this.parts.seek(place);
    } else if (this.mix !== null) {
      this.mix.currentTime = place;
    }
    this.set({ time: place });
  }

  /** Hears that the mix's element started. */
  mixPlays(): void {
    if (this.onParts) {
      // An element given a fresh address goes on by itself, though the parts took over meanwhile.
      this.mix?.pause();
      return;
    }
    silenceOthers(this, this.mix);
    this.set({ playing: true });
  }

  /** Hears that the mix's element stopped. */
  mixRests(): void {
    if (!this.onParts) {
      this.set({ playing: false, time: this.position() });
    }
  }

  /**
   * Opens the parts, loading them where they are not yet.
   *
   * It is called from the person's press, which is what lets the audio context it makes run.
   *
   * @param stems The parts, at the addresses the card holds now.
   * @param sign Signs an address afresh.
   */
  open(stems: readonly Stem[], sign: (url: string) => Promise<string>): void {
    this.set({ open: true });
    if (this.parts !== null) {
      this.enter(this.parts);
    } else {
      void this.load(stems, sign);
    }
  }

  /** Closes the parts and goes on with the mix. */
  close(): void {
    this.loading?.abort();
    this.loading = null;
    this.set({ open: false, ...(this.parts === null ? { parts: { phase: 'idle' } } : {}) });
    if (this.onParts && this.parts !== null) {
      const at = this.parts.position();
      const { playing } = this.state;
      this.parts.pause();
      this.onParts = false;
      if (this.mix !== null) {
        this.mix.currentTime = at;
        if (playing) {
          this.play();
        }
      }
    } else {
      this.parts?.pause();
    }
  }

  /**
   * Sets one part.
   *
   * @param part Its place among the parts.
   * @param change What changes of how it is set.
   */
  setLevel(part: number, change: Partial<Level>): void {
    this.setLevels(this.state.levels.map((level, index) => (index === part ? { ...level, ...change } : level)));
  }

  /** Puts every part back as it opened. */
  reset(): void {
    this.setLevels(this.state.levels.map(() => OPENED));
  }

  /** Whether any part is set other than as it opened. */
  changed(): boolean {
    return !this.state.levels.every(isOpened);
  }

  /** Closes the parts and lets them go from memory. */
  release(): void {
    this.close();
    this.parts?.dispose();
    this.parts = null;
    this.set({ parts: { phase: 'idle' } });
    if (holder === this) {
      holder = null;
    }
  }

  /**
   * Loads the parts and, once they are all there, has them take over.
   *
   * @param stems The parts.
   * @param sign Signs an address afresh.
   */
  private async load(stems: readonly Stem[], sign: (url: string) => Promise<string>): Promise<void> {
    holdParts(this);
    const loading = new AbortController();
    this.loading = loading;
    this.set({ parts: { phase: 'loading', done: 0 } });
    const length = this.mix?.duration ?? 0;
    const context = new AudioContext({ sampleRate: rateFor(Number.isFinite(length) ? length : 0, stems.length) });
    // Asked for within the press, which is the only time a phone's browser grants it.
    void context.resume();
    try {
      const buffers = await loadParts(stems, context, sign, loading.signal, (done) => {
        if (!loading.signal.aborted) {
          this.set({ parts: { phase: 'loading', done } });
        }
      });
      loading.signal.throwIfAborted();
      const parts = new Parts(context, buffers, gainsOf(this.state.levels), () => {
        this.set({ playing: false, time: this.position() });
      });
      this.parts = parts;
      this.set({ parts: { phase: 'ready', peaks: buffers.map((buffer) => peaksOf(buffer, PART_BARS)) } });
      this.enter(parts);
    } catch (error) {
      void context.close();
      if (!loading.signal.aborted) {
        loading.abort();
        this.set({ parts: { phase: 'failed', part: error instanceof PartError ? error.part : 'A part' } });
      }
    }
  }

  /**
   * Has the parts take over from the mix, at the place it is.
   *
   * @param parts The parts.
   */
  private enter(parts: Parts): void {
    const { mix } = this;
    if (mix === null || mix.paused) {
      parts.pause();
      parts.seek(mix?.currentTime ?? 0);
      this.onParts = true;
      return;
    }
    void parts.play(() => mix.currentTime + LEAD).then((started) => {
      if (started) {
        this.onParts = true;
        window.setTimeout(() => {
          if (this.onParts) {
            mix.pause();
          }
        }, LEAD * 1000);
      }
    });
  }

  /**
   * Sets every part.
   *
   * @param levels How each is set.
   */
  private setLevels(levels: readonly Level[]): void {
    this.parts?.setLevels(gainsOf(levels));
    this.set({ levels });
  }

  /**
   * Changes what the view draws.
   *
   * @param change What of it changes.
   */
  private set(change: Partial<TrackState>): void {
    this.state = { ...this.state, ...change };
    for (const listener of this.listeners) {
      listener();
    }
  }
}
