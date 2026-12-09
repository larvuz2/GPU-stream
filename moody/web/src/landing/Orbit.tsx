/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The hero's picture: Moody's mark in the middle, and the studios it opens circling it on two rings.
 *
 * Everything is placed by CSS (`.orbit` in `landing.css`) from two numbers each chip carries, its
 * ring and its angle, so the prerendered markup is already the finished picture. Each ring turns
 * slowly and each chip turns back by the same amount, so the labels stay upright; the rings turn in
 * opposite directions at different speeds, far enough apart that a label on one never meets a
 * label on the other. Under reduced motion nothing turns. The chips are a
 * picture of what the agent can open, listed for assistive technology once as the figure's name.
 * @module
 */
import { AudioLines, Box, Clapperboard, Cuboid, Gamepad2, Globe, Image, Scissors, type LucideIcon } from 'lucide-react';
import { BrandMark } from '../components/Brand';
import { brand } from '../lib/catalog';
import { listFormat } from './studio';

/** A studio on a ring. */
interface Satellite {
  /** What the chip says. */
  label: string;
  /** Its icon. */
  icon: LucideIcon;
  /** The ring: 0 the inner, 1 the outer. */
  ring: 0 | 1;
  /** Where on the ring it starts, in degrees from the right, clockwise. */
  angle: number;
  /** Its pastel, as a color the CSS mixes into the chip. */
  tint: string;
}

/**
 * The studios: the five most asked for on the outer ring, evenly spaced, and three on the inner
 * ring, which shows its icons alone on a phone, where a label would run into the outer ring's.
 */
const SATELLITES: readonly Satellite[] = [
  { label: 'Images', icon: Image, ring: 0, angle: 30, tint: '#88c2f8' },
  { label: '3D', icon: Cuboid, ring: 0, angle: 150, tint: '#d6fa72' },
  { label: 'Games', icon: Gamepad2, ring: 0, angle: 270, tint: '#9fe3c4' },
  { label: 'Blender', icon: Box, ring: 1, angle: 198, tint: '#f7c59f' },
  { label: 'Unreal Engine', icon: Globe, ring: 1, angle: 270, tint: '#c6c0f5' },
  { label: 'AI video', icon: Clapperboard, ring: 1, angle: 342, tint: '#f4a0bc' },
  { label: 'Edit room', icon: Scissors, ring: 1, angle: 54, tint: '#9fe3c4' },
  { label: 'Audio', icon: AudioLines, ring: 1, angle: 126, tint: '#f3e29a' },
];

/**
 * Renders the orbit.
 *
 * @returns The figure.
 */
export function Orbit() {
  return (
    <div
      className="orbit"
      role="img"
      aria-label={`${brand} in the middle of the studios it opens: ${listFormat.format(SATELLITES.map((satellite) => satellite.label))}`}
    >
      <div className="orbit-glow" aria-hidden="true" />
      {[0, 1].map((ring) => (
        <div key={ring} className={`orbit-ring orbit-ring-${String(ring)}`} aria-hidden="true">
          {SATELLITES.filter((satellite) => satellite.ring === ring).map(({ label, icon: Icon, angle, tint }) => (
            <span key={label} className="orbit-slot" style={{ '--angle': `${String(angle)}deg`, '--tint': tint }}>
              <span className="orbit-chip">
                <span className="orbit-chip-icon">
                  <Icon className="size-3.5" aria-hidden="true" />
                </span>
                <span className="orbit-chip-label">{label}</span>
              </span>
            </span>
          ))}
        </div>
      ))}
      <div className="orbit-core" aria-hidden="true">
        <BrandMark className="w-[58%]" />
      </div>
    </div>
  );
}
