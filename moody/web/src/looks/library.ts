/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The look library as the page reads it: film-like frames that each show a kind of light or a
 * color palette, on a person or in a place.
 *
 * `frames.json` is written by the control plane's build (`moody/control/looks_build.py`), which
 * holds the same frames for the agent (`looks.py`). It is read here alone, so only the chunk of the
 * card that shows frames carries it, never the page's first load.
 * @module
 */
import data from './frames.json';

/** What a frame shows: a kind of light, or a palette. */
export type Aspect = 'light' | 'color';

/** What a frame is a picture of. */
export type LookScene = 'person' | 'place';

/** One color of a frame's palette, and how much of the picture it covers, 0 to 1. */
export interface Swatch {
  hex: string;
  share: number;
}

/** How wide the small copy of a frame is, in pixels, which `looks_build.py` writes beside the whole one. */
export const SMALL_WIDTH: Readonly<Record<LookScene, number>> = { place: 640, person: 480 };

/** One frame of the library. */
export interface LookFrame {
  /** Its identifier, `lt-<light>-<scene>` or `cl-<color>-<scene>`. */
  id: string;
  /** The kind of light or color it shows, its identifier without the scene. */
  kind: string;
  /** The kind's name. */
  name: string;
  /** One plain line on the kind. */
  line: string;
  scene: LookScene;
  /** The address of its picture. */
  picture: string;
  /** The address of its small copy ({@link SMALL_WIDTH}), for a card or a thumbnail too small to need the whole one. */
  small: string;
  width: number;
  height: number;
  /** Its colors, as measured. */
  palette: readonly Swatch[];
  /** Words a person might look for it by, besides those of its name and line. */
  words: readonly string[];
}

/** A frame as the file holds it. */
type Stored = Omit<LookFrame, 'scene' | 'small'> & { scene: string };

/**
 * Reads one frame of the file.
 *
 * @param frame The frame as stored.
 * @returns The frame, its scene one of the two, with the address of its small copy.
 */
function read(frame: Stored): LookFrame {
  return {
    ...frame,
    scene: frame.scene === 'person' ? 'person' : 'place',
    small: frame.picture.replace(/[^/]+$/, 'small/$&'),
  };
}

/** Every frame, by what it shows, in the library's order. */
export const LOOKS: Readonly<Record<Aspect, readonly LookFrame[]>> = {
  light: data.light.map(read),
  color: data.color.map(read),
};

/**
 * Finds frames by their identifiers.
 *
 * @param aspect What they show.
 * @param ids The identifiers, in the order wanted.
 * @returns The frames the library has, in that order, each once.
 */
export function framesOf(aspect: Aspect, ids: readonly unknown[]): LookFrame[] {
  const found = ids.flatMap((id) => LOOKS[aspect].find((frame) => frame.id === id) ?? []);
  return [...new Set(found)];
}

/**
 * The frames of a library that a card does not offer: those of its scene first, then the others.
 *
 * @param aspect What they show.
 * @param offered The frames the card offers.
 * @param scene The card's scene.
 * @returns Every other frame.
 */
export function restOf(aspect: Aspect, offered: readonly LookFrame[], scene: LookScene): LookFrame[] {
  const rest = LOOKS[aspect].filter((frame) => !offered.includes(frame));
  return [...rest.filter((frame) => frame.scene === scene), ...rest.filter((frame) => frame.scene !== scene)];
}

/**
 * The frames a search leaves: those whose name, line, or words hold every word of it.
 *
 * @param frames The frames searched.
 * @param query What the person typed.
 * @returns The matching frames, in their order; all of them for an empty search.
 */
export function searchFrames(frames: readonly LookFrame[], query: string): LookFrame[] {
  const sought = query.toLowerCase().split(/\s+/).filter((word) => word !== '');
  return frames.filter((frame) => {
    const text = [frame.name, frame.line, ...frame.words].join(' ').toLowerCase();
    return sought.every((word) => text.includes(word));
  });
}
