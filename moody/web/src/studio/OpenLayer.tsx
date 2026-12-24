/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The two ways the work on the Screen is opened in its full view: a layer over the whole picture
 * ({@link OpenLayer}), as the one over a small engine's stream, and a button at its corner
 * ({@link OpenCorner}) where the picture has controls of its own, such as a video's.
 * @module
 */
import { Maximize2 } from 'lucide-react';

/** Props of {@link OpenLayer} and {@link OpenCorner}. */
interface OpenProps {
  /** What the work is called. */
  name: string;
  /** Opens its full view. */
  onOpen: () => void;
}

/**
 * Renders the layer that opens the work.
 *
 * @param props The component's props.
 * @returns The layer, which says what it does while the pointer or the keyboard is on it.
 */
export function OpenLayer({ name, onOpen }: OpenProps) {
  return (
    <button type="button" className="stream-focus-layer work-open" onClick={onOpen}>
      <span className="flex max-w-full items-center gap-2 rounded-full border border-white/20 bg-ink-950/70 px-3.5 py-1.5 text-xs font-semibold backdrop-blur">
        <Maximize2 className="size-3.5 flex-none" aria-hidden="true" />
        <span className="truncate">Open {name}</span>
      </span>
    </button>
  );
}

/**
 * Renders the corner button that opens the work.
 *
 * It sits in a `group`, and shows while the pointer or the keyboard is in it.
 *
 * @param props The component's props.
 * @returns The button.
 */
export function OpenCorner({ name, onOpen }: OpenProps) {
  const said = `Open ${name}`;
  return (
    <button type="button" className="viewer-expand top-2 right-2" aria-label={said} title={said} onClick={onOpen}>
      <Maximize2 aria-hidden="true" />
    </button>
  );
}
