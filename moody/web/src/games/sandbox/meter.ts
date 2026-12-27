/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one gauge skill moments are made of, in three ways, with no drawing of its own.
 *
 * `charge`: holding fills it (and, held past full, lets it fall again), letting go takes the value
 * (a cast, a throw, a jump, a swing). `sweep`: a marker runs back and forth by itself and a press
 * stops it (timing, a golf swing, a forge strike). `tug`: a tension bar that holding raises and
 * letting go lowers, while what is on the line pulls on its own; keeping it in the zone fills the
 * catch, straining it to the top breaks it (reeling, arm wrestling, a lock). Every kind has a
 * `zone`, the sweet spot, and says whether the value it ended on lay within it. `ui.ts` draws one,
 * scripts make their own (`game.meter`), and the fishing action is two of them (`angler.ts`).
 * @module
 */

/** How a gauge moves. */
export type MeterKind = 'charge' | 'sweep' | 'tug';

/** What makes one gauge. */
export interface MeterSettings {
  kind: MeterKind;
  /** The sweet spot, `[from, to]` within 0 to 1. */
  zone: readonly [number, number];
  /** Fills or sweeps a second; how hard a `tug` pulls. */
  speed: number;
  /** Seconds in the zone that land a `tug`. */
  seconds: number;
}

/** How a gauge ended. */
export interface MeterResult {
  /** Where the marker stood, 0 to 1; a `tug`'s share of the catch. */
  value: number;
  /** Whether it ended in the sweet spot, or a `tug` was landed. */
  good: boolean;
}

/** A gauge under way. */
export class Meter {
  /** Where the marker or the tension stands, 0 to 1. */
  value: number;
  /** A `tug`'s share of the catch, 0 to 1. */
  progress = 0;
  /** How it ended, or `null` while it runs. */
  result: MeterResult | null = null;
  readonly settings: MeterSettings;
  private rising = true;
  private charging = false;
  private age = 0;

  /**
   * Starts a gauge.
   *
   * @param settings Its kind, zone, and pace.
   */
  constructor(settings: MeterSettings) {
    this.settings = settings;
    this.value = settings.kind === 'tug' ? (settings.zone[0] + settings.zone[1]) / 2 : 0;
  }

  /** Whether the marker is in the sweet spot. */
  get sweet(): boolean {
    return this.value >= this.settings.zone[0] && this.value <= this.settings.zone[1];
  }

  /**
   * Moves the gauge.
   *
   * @param dt Seconds.
   * @param held Whether the button is down.
   * @param pressed Whether it was pressed since the last step.
   * @returns The result the step it ends, else `null`.
   */
  step(dt: number, held: boolean, pressed: boolean): MeterResult | null {
    if (this.result !== null) {
      return null;
    }
    const { kind, speed, seconds } = this.settings;
    this.age += dt;
    switch (kind) {
      case 'charge':
        if (held) {
          this.charging = true;
          this.bounce(dt * speed);
        } else if (this.charging) {
          this.result = { value: this.value, good: this.sweet };
        }
        break;
      case 'sweep':
        this.bounce(dt * speed);
        // A press in the first instant is the one that started it.
        if (pressed && this.age > 0.15) {
          this.result = { value: this.value, good: this.sweet };
        }
        break;
      case 'tug': {
        // The pull on the line comes in surges, so holding steady is never enough.
        const surge = 0.22 * speed * Math.sin(this.age * 3.1) * Math.sin(this.age * 1.3 + 1);
        this.value = Math.max(0, this.value + ((held ? 0.55 : -0.5) * speed + surge) * dt);
        this.progress = Math.max(0, this.progress + (this.sweet ? dt : -dt * 0.35) / seconds);
        if (this.value >= 1) {
          this.value = 1;
          this.result = { value: this.progress, good: false };
        } else if (this.progress >= 1) {
          this.progress = 1;
          this.result = { value: 1, good: true };
        }
        break;
      }
    }
    return this.result;
  }

  /**
   * What a good player does with the button now, which a playtest holds and presses.
   *
   * @returns Whether to hold, and whether to press.
   */
  ideal(): { held: boolean; pressed: boolean } {
    const [low, high] = this.settings.zone;
    const aim = (low + high) / 2;
    switch (this.settings.kind) {
      case 'charge':
        return { held: !this.charging || this.value < aim, pressed: !this.charging };
      case 'sweep':
        return { held: false, pressed: this.age > 0.15 && Math.abs(this.value - aim) < (high - low) / 3 };
      case 'tug':
        return { held: this.value < aim, pressed: false };
    }
  }

  /** Runs the marker to the end and back. */
  private bounce(by: number): void {
    this.value += this.rising ? by : -by;
    if (this.value >= 1) {
      this.value = 1;
      this.rising = false;
    } else if (this.value <= 0) {
      this.value = 0;
      this.rising = true;
    }
  }
}
