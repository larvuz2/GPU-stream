/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A track's parts, playing together in exact time.
 *
 * Separate media elements each keep a clock of their own and drift apart, so the parts are decoded
 * whole and played from one `AudioContext`: every part's source is told to start at the same moment
 * of that context's clock and from the same place in its sound, which holds them together to the
 * sample for as long as they play. Pausing and seeking end those sources and, to go on, start new
 * ones, again all at one moment.
 *
 * A change of level is a short ramp ({@link FADE}) and so is the start and the end of a play that is
 * not at the piece's own beginning, because a sound cut in the middle of a wave clicks. A ramp ends
 * on the very value it was given, so a muted part adds nothing at all to what is heard.
 *
 * The context runs only while something plays: it is suspended a moment after a pause, so a card
 * that stands in the conversation holds no audio device.
 * @module
 */

/** How far ahead a play is scheduled, in seconds: enough for every source to be ready at the moment they start. */
export const LEAD = 0.03;

/** How long a level takes to change, in seconds: too short to hear as a fade, long enough not to click. */
const FADE = 0.012;

/** How long after a pause the context is suspended, in milliseconds: past the end of the fade. */
const SETTLE_MS = 80;

/** One play of the parts, from a start to a pause, a seek, or the end. */
interface Run {
  /** What fades the whole play in and out. */
  master: GainNode;
  /** The level of each part. */
  gains: GainNode[];
  /** What plays each part. */
  sources: AudioBufferSourceNode[];
  /** The moment of the context's clock the parts start at. */
  when: number;
  /** Where in the piece they start, in seconds. */
  offset: number;
}

/**
 * Asks a phone to play as music is played, or takes that back.
 *
 * iOS silences Web Audio while the ringer is off, though not a media element, so the parts would
 * fall silent where the mix was heard. The type is set back as they stop, since a page that only
 * plays may not record.
 *
 * @param playing Whether the parts play.
 */
function claimSpeaker(playing: boolean): void {
  if (navigator.audioSession !== undefined) {
    navigator.audioSession.type = playing ? 'playback' : 'auto';
  }
}

/** A track's decoded parts and the clock they play on. */
export class Parts {
  /** How long the longest part is, in seconds. */
  readonly length: number;
  private readonly context: AudioContext;
  private readonly buffers: readonly AudioBuffer[];
  private readonly stopped: () => void;
  private levels: readonly number[];
  private run: Run | null = null;
  /** Where the parts stand while they do not play, in seconds. */
  private rest = 0;
  /** Counts what was asked, so that a play the context was slow to allow does not start after a later pause. */
  private asked = 0;

  /**
   * Takes decoded parts to play.
   *
   * @param context The clock and the output, which this then owns.
   * @param buffers The parts, all starting where the piece does.
   * @param levels The gain of each part, 0 to 1.
   * @param stopped Called when the play ends other than by {@link pause}: at the end of the piece,
   *   or because the system took the audio away, as a phone call does.
   */
  constructor(context: AudioContext, buffers: readonly AudioBuffer[], levels: readonly number[], stopped: () => void) {
    this.context = context;
    this.buffers = buffers;
    this.levels = levels;
    this.stopped = stopped;
    this.length = Math.max(...buffers.map((buffer) => buffer.duration));
    context.onstatechange = () => {
      if (this.run !== null && context.state !== 'running') {
        this.pause();
        this.stopped();
      }
    };
  }

  /**
   * Says where the parts are.
   *
   * @returns The place in the piece, in seconds.
   */
  position(): number {
    if (this.run === null) {
      return this.rest;
    }
    const since = Math.max(0, this.context.currentTime - this.run.when);
    return Math.min(this.length, this.run.offset + since);
  }

  /**
   * Plays the parts together.
   *
   * @param from Where to play from, asked at the moment the context runs, so that what goes on
   *   from a sound still playing takes up where that sound then is.
   * @returns Whether they play: not where they were paused, or played anew, before the context ran.
   */
  async play(from: () => number = () => this.rest): Promise<boolean> {
    this.asked += 1;
    const mine = this.asked;
    claimSpeaker(true);
    await this.context.resume();
    if (mine !== this.asked) {
      return false;
    }
    this.halt();
    this.start(from());
    return true;
  }

  /** Stops the parts where they are. */
  pause(): void {
    this.asked += 1;
    const mine = this.asked;
    this.rest = this.position();
    this.halt();
    claimSpeaker(false);
    window.setTimeout(() => {
      if (mine === this.asked && this.context.state === 'running') {
        void this.context.suspend();
      }
    }, SETTLE_MS);
  }

  /**
   * Moves to a place in the piece, and goes on playing from it where they play.
   *
   * @param to The place, in seconds.
   */
  seek(to: number): void {
    const place = Math.min(this.length, Math.max(0, to));
    if (this.run === null) {
      this.rest = place;
      return;
    }
    this.halt();
    this.start(place);
  }

  /**
   * Sets how loud each part is.
   *
   * @param levels The gain of each part, 0 to 1.
   */
  setLevels(levels: readonly number[]): void {
    this.levels = levels;
    const now = this.context.currentTime;
    this.run?.gains.forEach(({ gain }, part) => {
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(gain.value, now);
      gain.linearRampToValueAtTime(levels[part] ?? 1, now + FADE);
    });
  }

  /** Stops the parts and gives back the audio device and the memory they were decoded into. */
  dispose(): void {
    this.asked += 1;
    this.halt();
    claimSpeaker(false);
    void this.context.close();
  }

  /**
   * Starts every part at one moment of the context's clock.
   *
   * @param offset Where in the piece, in seconds.
   */
  private start(offset: number): void {
    const { context } = this;
    const when = context.currentTime + LEAD;
    const master = context.createGain();
    if (offset > 0) {
      master.gain.setValueAtTime(0, when);
      master.gain.linearRampToValueAtTime(1, when + FADE);
    }
    master.connect(context.destination);
    const run: Run = { master, gains: [], sources: [], when, offset };
    for (const [part, buffer] of this.buffers.entries()) {
      const level = context.createGain();
      level.gain.value = this.levels[part] ?? 1;
      level.connect(master);
      const source = context.createBufferSource();
      source.buffer = buffer;
      source.connect(level);
      source.start(when, offset);
      if (buffer.duration === this.length) {
        source.onended = () => {
          if (this.run === run) {
            this.run = null;
            this.rest = this.length;
            this.pause();
            this.stopped();
          }
        };
      }
      run.gains.push(level);
      run.sources.push(source);
    }
    this.run = run;
  }

  /** Fades the play that is running out and lets its sources go. */
  private halt(): void {
    const { run } = this;
    if (run === null) {
      return;
    }
    this.run = null;
    const now = this.context.currentTime;
    const { gain } = run.master;
    gain.cancelScheduledValues(now);
    gain.setValueAtTime(now > run.when ? 1 : 0, now);
    gain.linearRampToValueAtTime(0, now + FADE);
    for (const source of run.sources) {
      source.stop(now + FADE);
    }
  }
}

/** One part to load. */
export interface Stem {
  /** What the person knows it by. */
  name: string;
  /** Where it is read from, or `null` where the card does not carry its file. */
  url: string | null;
}

/** A part that could not be read or decoded. */
export class PartError extends Error {
  /** The part's name. */
  readonly part: string;

  /**
   * Names the part that failed.
   *
   * @param part The part's name.
   * @param cause What went wrong with it.
   */
  constructor(part: string, cause: unknown) {
    super(`The part ${part} could not be opened.`, { cause });
    this.name = 'PartError';
    this.part = part;
  }
}

/**
 * Fetches and decodes a track's parts.
 *
 * @param stems The parts.
 * @param context The context they will play in, whose rate they are decoded to.
 * @param sign Signs a file's address afresh, since a card's may have lapsed since it was read.
 * @param signal Gives up when aborted.
 * @param onDone Told how many are done, as each is.
 * @returns The parts, in the order given.
 * @throws {@link PartError} for the first part that cannot be read or decoded.
 */
export async function loadParts(
  stems: readonly Stem[],
  context: AudioContext,
  sign: (url: string) => Promise<string>,
  signal: AbortSignal,
  onDone: (done: number) => void,
): Promise<AudioBuffer[]> {
  let done = 0;
  return Promise.all(
    stems.map(async ({ name, url }) => {
      try {
        if (url === null) {
          throw new Error('The card does not carry its file.');
        }
        const answer = await fetch(await sign(url), { signal });
        if (!answer.ok) {
          throw new Error(`Its file answered ${answer.status}.`);
        }
        const buffer = await context.decodeAudioData(await answer.arrayBuffer());
        done += 1;
        onDone(done);
        return buffer;
      } catch (error) {
        throw new PartError(name, error);
      }
    }),
  );
}
