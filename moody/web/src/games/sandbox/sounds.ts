/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The game's own sounds, made with Web Audio from oscillators and noise, so an action is heard with
 * no file: each shot, a hit, a fall, a reload, an empty click, and the ambient sound a game's play
 * names (`world.play.ambience`).
 *
 * A browser starts audio only after the player's input, so {@link Sounds.unlock} is called at
 * each one, and the ambience begins at the first. {@link Sounds.muted} silences everything while
 * the game plays itself (a playtest).
 * @module
 */
import type { Action, Play } from './things';

/** A sound the game can play. */
export type Effect = Exclude<Action, 'none'> | 'hit' | 'down' | 'reload' | 'empty' | 'win' | 'bite';

/** A burst of filtered noise: how long, the filter's kind and sweep, and how loud. */
interface Hiss {
  seconds: number;
  filter: BiquadFilterType;
  from: number;
  to: number;
  volume: number;
  delay?: number;
}

/** A swept tone: its wave, pitch from and to, how long, and how loud. */
interface Tone {
  wave: OscillatorType;
  from: number;
  to: number;
  seconds: number;
  volume: number;
  delay?: number;
}

/**
 * The inputs a browser may let audio start on. iOS does not count a touch's `pointerdown`, so the
 * ends of a touch are among them.
 */
export const UNLOCK_EVENTS = ['pointerdown', 'pointerup', 'touchend', 'keydown'] as const;

/** Every effect's level on the way out: the loudest sounds together (a shot, a hit, and a fall) stay under full scale. */
const MASTER = 0.45;

/** What each effect is made of. */
const EFFECTS: Readonly<Record<Effect, { noise?: readonly Hiss[]; tones?: readonly Tone[] }>> = {
  rifle: {
    noise: [
      { seconds: 0.45, filter: 'lowpass', from: 6000, to: 200, volume: 0.9 },
      { seconds: 0.9, filter: 'lowpass', from: 900, to: 120, volume: 0.22, delay: 0.12 },
    ],
    tones: [{ wave: 'triangle', from: 170, to: 40, seconds: 0.22, volume: 0.8 }],
  },
  shotgun: {
    noise: [
      { seconds: 0.6, filter: 'lowpass', from: 4200, to: 140, volume: 1 },
      { seconds: 1, filter: 'lowpass', from: 700, to: 100, volume: 0.25, delay: 0.14 },
    ],
    tones: [{ wave: 'sine', from: 120, to: 30, seconds: 0.35, volume: 0.9 }],
  },
  pistol: {
    noise: [{ seconds: 0.22, filter: 'lowpass', from: 7000, to: 500, volume: 0.7 }],
    tones: [{ wave: 'triangle', from: 260, to: 70, seconds: 0.12, volume: 0.55 }],
  },
  bow: {
    noise: [{ seconds: 0.25, filter: 'bandpass', from: 2600, to: 700, volume: 0.35 }],
    tones: [{ wave: 'triangle', from: 190, to: 110, seconds: 0.18, volume: 0.45 }],
  },
  blaster: { tones: [{ wave: 'sawtooth', from: 1500, to: 180, seconds: 0.18, volume: 0.55 }] },
  water: { noise: [{ seconds: 0.12, filter: 'bandpass', from: 1500, to: 900, volume: 0.8 }] },
  wand: {
    tones: [
      { wave: 'sine', from: 520, to: 1400, seconds: 0.35, volume: 0.3 },
      { wave: 'sine', from: 780, to: 2100, seconds: 0.35, volume: 0.2, delay: 0.04 },
    ],
  },
  camera: {
    noise: [
      { seconds: 0.03, filter: 'highpass', from: 3000, to: 3000, volume: 0.5 },
      { seconds: 0.05, filter: 'highpass', from: 2000, to: 2000, volume: 0.4, delay: 0.09 },
    ],
  },
  ball: { noise: [{ seconds: 0.22, filter: 'bandpass', from: 500, to: 1400, volume: 0.9 }] },
  hit: {
    noise: [{ seconds: 0.14, filter: 'lowpass', from: 1400, to: 250, volume: 0.6 }],
    tones: [{ wave: 'sine', from: 160, to: 60, seconds: 0.12, volume: 0.5 }],
  },
  down: {
    noise: [{ seconds: 0.3, filter: 'lowpass', from: 500, to: 80, volume: 1, delay: 0.25 }],
    tones: [{ wave: 'sawtooth', from: 300, to: 90, seconds: 0.45, volume: 0.5 }],
  },
  reload: {
    noise: [
      { seconds: 0.05, filter: 'highpass', from: 1800, to: 1800, volume: 0.35 },
      { seconds: 0.07, filter: 'highpass', from: 1200, to: 1200, volume: 0.4, delay: 0.35 },
    ],
  },
  empty: { noise: [{ seconds: 0.03, filter: 'highpass', from: 2400, to: 2400, volume: 0.3 }] },
  win: {
    tones: [523, 659, 784, 1047].map((pitch, i) => ({ wave: 'triangle' as const, from: pitch, to: pitch, seconds: 0.35, volume: 0.6, delay: i * 0.13 })),
  },
  bite: { tones: [{ wave: 'sawtooth', from: 110, to: 55, seconds: 0.3, volume: 0.5 }] },
};

/** The game's sound. */
export class Sounds {
  /** Whether everything is silenced. */
  muted = false;
  private context: AudioContext | null = null;
  private master: GainNode | null = null;
  /** A second of white noise, made once. */
  private noise: AudioBuffer | null = null;
  /** The ambience wanted, and the one playing with what stops it. */
  private ambience: Play['ambience'] = 'none';
  private playing: { name: Play['ambience']; stop: () => void } | null = null;

  /** Starts audio after the player's input, which a browser asks for. */
  unlock(): void {
    if (this.context === null && !this.muted) {
      const context = new AudioContext();
      this.context = context;
      this.master = context.createGain();
      this.master.gain.value = MASTER;
      this.master.connect(context.destination);
      this.noise = context.createBuffer(1, context.sampleRate, context.sampleRate);
      const data = this.noise.getChannelData(0);
      for (let i = 0; i < data.length; i += 1) {
        data[i] = Math.random() * 2 - 1;
      }
    }
    void this.context?.resume().catch(() => undefined);
    this.follow();
  }

  /**
   * Sets the background sound.
   *
   * @param name Which, or `none`.
   */
  setAmbience(name: Play['ambience']): void {
    this.ambience = name;
    this.follow();
  }

  /** Stops the sound while the game stands still, and takes it up again. */
  hold(still: boolean): void {
    void (still ? this.context?.suspend() : this.context?.resume())?.catch(() => undefined);
  }

  /**
   * Plays an effect.
   *
   * @param name Which.
   */
  play(name: Effect): void {
    const { context, master } = this;
    if (context === null || master === null || this.muted) {
      return;
    }
    const effect = EFFECTS[name];
    for (const hiss of effect.noise ?? []) {
      this.hiss(context, master, hiss);
    }
    for (const tone of effect.tones ?? []) {
      this.tone(context, master, tone);
    }
  }

  /** Plays a burst of filtered noise. */
  private hiss(context: AudioContext, out: AudioNode, { seconds, filter, from, to, volume, delay = 0 }: Hiss): void {
    const at = context.currentTime + delay;
    const source = context.createBufferSource();
    source.buffer = this.noise;
    source.loop = true;
    const shape = context.createBiquadFilter();
    shape.type = filter;
    shape.frequency.setValueAtTime(from, at);
    shape.frequency.exponentialRampToValueAtTime(to, at + seconds);
    const gain = context.createGain();
    gain.gain.setValueAtTime(volume, at);
    gain.gain.exponentialRampToValueAtTime(0.001, at + seconds);
    source.connect(shape).connect(gain).connect(out);
    source.start(at, Math.random());
    source.stop(at + seconds);
  }

  /** Plays a swept tone. */
  private tone(context: AudioContext, out: AudioNode, { wave, from, to, seconds, volume, delay = 0 }: Tone): void {
    const at = context.currentTime + delay;
    const oscillator = context.createOscillator();
    oscillator.type = wave;
    oscillator.frequency.setValueAtTime(from, at);
    oscillator.frequency.exponentialRampToValueAtTime(to, at + seconds);
    const gain = context.createGain();
    gain.gain.setValueAtTime(volume, at);
    gain.gain.exponentialRampToValueAtTime(0.001, at + seconds);
    oscillator.connect(gain).connect(out);
    oscillator.start(at);
    oscillator.stop(at + seconds);
  }

  /** Starts or stops the ambience to match the one wanted. */
  private follow(): void {
    const { context, master } = this;
    if (context === null || master === null || this.playing?.name === this.ambience) {
      return;
    }
    this.playing?.stop();
    this.playing = null;
    const name = this.ambience;
    if (name === 'none') {
      return;
    }
    const source = context.createBufferSource();
    source.buffer = this.noise;
    source.loop = true;
    const filter = context.createBiquadFilter();
    filter.type = name === 'rain' ? 'highpass' : 'lowpass';
    filter.frequency.value = name === 'rain' ? 1800 : name === 'wind' ? 450 : 260;
    const gain = context.createGain();
    gain.gain.value = name === 'rain' ? 0.08 : name === 'wind' ? 0.16 : 0.07;
    source.connect(filter).connect(gain).connect(master);
    source.start();
    // Birds over a forest and crickets over a night, at random times.
    const chirp = name === 'forest' || name === 'night';
    const timer = chirp
      ? window.setInterval(
          () => {
            if (this.muted || context.state !== 'running' || Math.random() < 0.45) {
              return;
            }
            const pitch = name === 'night' ? 4200 : 2200 + Math.random() * 1400;
            for (let i = 0; i < 3; i += 1) {
              const rise = name === 'night' ? pitch : pitch * (1.25 - i * 0.12);
              this.tone(context, master, { wave: 'sine', from: pitch, to: rise, seconds: name === 'night' ? 0.05 : 0.11, volume: 0.035, delay: i * 0.13 });
            }
          },
          name === 'night' ? 700 : 1600,
        )
      : 0;
    this.playing = {
      name,
      stop: () => {
        source.stop();
        window.clearInterval(timer);
      },
    };
  }
}
