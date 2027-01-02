/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The stage's ears on the program's sound: one on the whole mix, and a light one on each sound
 * that something is moved by.
 *
 * An ear (`soundmap/ear.ts`) hangs on a node the program lends its signal to
 * ({@link ScoreRoomApp.tap}), beside the way to the loudspeakers and never in it, so what is heard
 * by the person is the same with and without it. The program makes a sound's channel anew when the
 * sound is changed, and has none before its engine starts, so a tap that could not be had is asked
 * for again once a second.
 * @module
 */
import { Ear } from '../../soundmap/ear';
import type { ScoreRoomApp } from './contract';
import type { Gates } from './silence';
import type { Heard, Hearing } from './stage';

/** How long a tap the program did not give is left before it is asked for again, in milliseconds. */
const AGAIN_MS = 1000;

/** One ear, and what takes it off. */
interface Listening {
  ear: Ear;
  end: () => void;
}

/** The ears. */
export class Ears implements Hearing {
  private mix: Listening | null = null;
  private readonly apart = new Map<string, Listening & { soundId: number }>();
  private wanted: readonly { soundId: number; name: string }[] | null = null;
  private askedAt = -Infinity;
  private readonly app: ScoreRoomApp;
  private readonly gates: Pick<Gates, 'follow'>;

  /**
   * @param app The program.
   * @param gates Hold the piece's silences on what is listened through, as on what is heard.
   */
  constructor(app: ScoreRoomApp, gates: Pick<Gates, 'follow'>) {
    this.app = app;
    this.gates = gates;
  }

  follow(sounds: readonly { soundId: number; name: string }[]): void {
    this.wanted = sounds;
    for (const [name, one] of this.apart) {
      if (!sounds.some((sound) => sound.name === name && sound.soundId === one.soundId)) {
        one.end();
        this.apart.delete(name);
      }
    }
    this.askedAt = -Infinity;
  }

  /** Puts an ear on the mix, or on one sound. */
  private listen(soundId: number | null): Listening | null {
    const context = this.app.audioContext();
    if (context === null) {
      return null;
    }
    const node = context.createGain();
    const untap = this.app.tap(soundId, node);
    if (untap === null) {
      return null;
    }
    const release = this.gates.follow(node);
    const ear = new Ear(context, node, soundId === null ? { pulse: false } : { light: true, spectrum: 0, pulse: false });
    return {
      ear,
      end: () => {
        ear.close();
        untap();
        release();
      },
    };
  }

  /** Puts on the ears that are wanted and not there. */
  private attend(): void {
    const now = performance.now();
    if (this.wanted === null || now - this.askedAt < AGAIN_MS) {
      return;
    }
    this.askedAt = now;
    this.mix ??= this.listen(null);
    for (const { soundId, name } of this.wanted) {
      if (!this.apart.has(name)) {
        const one = this.listen(soundId);
        if (one !== null) {
          this.apart.set(name, { ...one, soundId });
        }
      }
    }
  }

  read(atSec: number): Heard {
    this.attend();
    const heard: Heard = { channels: {}, stems: {}, events: [] };
    if (this.mix !== null) {
      const { channels, events, spectrum } = this.mix.ear.read(atSec);
      heard.channels = { ...channels };
      heard.spectrum = Array.from(spectrum, (value) => Math.round(value * 1000) / 1000);
      heard.events.push(...events.map(([kind, at, strength]): [null, string, number, number] => [null, kind, at, strength]));
    }
    for (const [name, { ear }] of this.apart) {
      const { channels, events } = ear.read(atSec);
      heard.stems[name] = { ...channels };
      heard.events.push(...events.map(([kind, at, strength]): [string, string, number, number] => [name, kind, at, strength]));
    }
    return heard;
  }

  rest(): void {
    this.wanted = null;
    this.mix?.end();
    this.mix = null;
    for (const one of this.apart.values()) {
      one.end();
    }
    this.apart.clear();
  }
}
