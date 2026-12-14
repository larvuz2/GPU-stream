/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The parts the timelines on the Screen share (`VersionsScreen.tsx`, `MovieScreen.tsx`): the ruler
 * that moves the player, and the file's sound drawn as a waveform.
 *
 * Both sit in the `.tracks` grid of the stylesheet, a column of lane names and a column of time.
 * The ruler is a slider: a press or a drag on it moves the player there, a touch as well as a
 * pointer, and the keys it answers to are its caller's, since a version steps by the second and
 * a movie by the shot.
 * @module
 */
import type { KeyboardEvent, PointerEvent } from 'react';
import { stamp } from './playerClock';

/** The steps a ruler may count in, in seconds, the smallest that leaves it readable winning. */
const TICK_STEPS = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600];

/** How far along the ruler a tick's label is written before its line rather than after, so the ruler's end does not cut it. */
const LABEL_BEFORE = 0.9;

/** Props of {@link Ruler}. */
interface RulerProps {
  /** How long the piece runs, in seconds; more than 0. */
  seconds: number;
  /** Where the player is, in seconds. */
  time: number;
  /** What the slider is called for assistive technology. */
  label: string;
  /** The most labels it carries. */
  ticks?: number;
  /** Moves the player to a time, in seconds. */
  onSeek: (time: number) => void;
  /** Answers the keys pressed on it. */
  onKeyDown: (event: KeyboardEvent<HTMLDivElement>) => void;
}

/**
 * Renders the ruler: the time in even steps, as a slider that moves the player where it is
 * pressed and follows a drag.
 *
 * @param props The component's props.
 * @returns The ruler's cell of the timeline's grid.
 */
export function Ruler({ seconds, time, label, ticks = 6, onSeek, onKeyDown }: RulerProps) {
  const step = TICK_STEPS.find((size) => seconds / size <= ticks) ?? seconds;
  // A tick at the very end has no room for its label, so the ruler counts up to the step before it.
  const marks = Array.from({ length: Math.ceil(seconds / step) }, (_, index) => index * step);

  /** Moves the player to where the pointer is on the ruler. */
  const point = (event: PointerEvent<HTMLDivElement>): void => {
    const box = event.currentTarget.getBoundingClientRect();
    if (box.width > 0) {
      onSeek(Math.min(1, Math.max(0, (event.clientX - box.left) / box.width)) * seconds);
    }
  };

  return (
    <div
      className="tracks-ruler"
      role="slider"
      tabIndex={0}
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={Math.round(seconds)}
      aria-valuenow={Math.round(time)}
      aria-valuetext={`${stamp(time)} of ${stamp(seconds)}`}
      onPointerDown={(event) => {
        event.currentTarget.setPointerCapture(event.pointerId);
        point(event);
      }}
      onPointerMove={(event) => {
        if (event.currentTarget.hasPointerCapture(event.pointerId)) {
          point(event);
        }
      }}
      onKeyDown={onKeyDown}
    >
      {marks.map((tick) => (
        <span
          key={tick}
          className="tracks-tick"
          data-before={tick / seconds > LABEL_BEFORE}
          style={{ left: `${(tick / seconds) * 100}%` }}
        >
          {stamp(tick)}
        </span>
      ))}
    </div>
  );
}

/** Props of {@link Waveform}. */
interface WaveformProps {
  /** The bars of the whole file's sound, from 0 to 100. */
  bars: readonly number[];
  /** Where the part to draw starts, as a share of the file from 0 to 1. */
  from: number;
  /** Where it ends. */
  to: number;
}

/**
 * Renders a part of the file's sound as a waveform that fills its box.
 *
 * @param props The component's props.
 * @returns The drawing, or nothing for a part too short to hold a bar.
 */
export function Waveform({ bars, from, to }: WaveformProps) {
  const first = Math.floor(from * bars.length);
  const part = bars.slice(first, Math.max(first + 1, Math.ceil(to * bars.length)));
  if (part.length === 0) {
    return null;
  }
  // Each bar is a line through the middle, as tall as its level; a silent one keeps a hair so the track reads as one.
  const path = part
    .map((level, index) => {
      const half = Math.max(1, level / 2);
      return `M${index + 0.5} ${50 - half}V${50 + half}`;
    })
    .join('');
  return (
    <svg
      className="tracks-wave"
      viewBox={`0 0 ${part.length} 100`}
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <path d={path} vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
