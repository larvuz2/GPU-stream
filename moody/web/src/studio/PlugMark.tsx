/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The mark over the connect dialog while nothing is connected (`Connections.tsx`): two blocks about to
 * be put together, a lavender one whose two pins point at a dark one with a lime light, in the
 * site's colors and flat shading.
 *
 * Both are one cube in isometric projection, drawn about its near upper corner and moved into
 * place. The pins leave the first cube's right-hand face along the axis the second stands on.
 * @module
 */

/** The three faces of the cube that are seen, about its near upper corner. */
const FACES = {
  top: 'M0 0L-27.7 -16L0 -32L27.7 -16Z',
  left: 'M0 0L-27.7 -16L-27.7 16L0 32Z',
  right: 'M0 0L27.7 -16L27.7 16L0 32Z',
} as const;

/** The two pins, by which way each side faces. */
const PINS = {
  top: 'M17.2 1.6L22.2 -1.3L36 6.7L31 9.6ZM5.5 8.3L10.5 5.4L24.4 13.4L19.4 16.3Z',
  left: 'M17.2 1.6L17.2 9.9L31 17.9L31 9.6ZM5.5 8.3L5.5 16.6L19.4 24.6L19.4 16.3Z',
  right: 'M31 9.6L36 6.7L36 15L31 17.9ZM19.4 16.3L24.4 13.4L24.4 21.7L19.4 24.6Z',
} as const;

/** Props of {@link PlugMark}. */
interface PlugMarkProps {
  /** Classes that size the mark. */
  className?: string;
}

/**
 * Renders the mark.
 *
 * @param props The component's props.
 * @returns The picture, hidden from assistive technology: the headline under it says what it stands for.
 */
export function PlugMark({ className }: PlugMarkProps) {
  return (
    <svg viewBox="0 0 130 112" className={className} aria-hidden="true">
      <g transform="translate(32 36)">
        <path d={FACES.top} fill="#e6e3fc" />
        <path d={FACES.left} fill="#8a82c4" />
        <path d={FACES.right} fill="#c6c0f5" />
        <path d={PINS.top} fill="#ffffff" />
        <path d={PINS.left} fill="#999999" />
        <path d={PINS.right} fill="#d8d8d8" />
      </g>
      <g transform="translate(98 76)">
        <path d={FACES.top} fill="#4a4a4a" />
        <path d={FACES.left} fill="#252525" />
        <path d={FACES.right} fill="#333333" />
        <path d="M0 -11.5L-7.8 -16L0 -20.5L7.8 -16Z" fill="#d6fa72" />
      </g>
    </svg>
  );
}
