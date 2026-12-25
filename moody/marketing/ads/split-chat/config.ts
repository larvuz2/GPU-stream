/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The shape of one ad: everything that differs between two of them, as data.
 *
 * An ad is a module under `ads/` that exports an {@link AdConfig}. Every time is in seconds from
 * the first frame, every picture position is in the page's CSS pixels (the frame is
 * {@link FRAME}), and nothing else in the renderer knows what a particular ad says or shows.
 * The modules under `ads/` import types from here and nothing that needs a bundler, since
 * `render.ts` loads them in Node as well.
 * @module
 */
import type { Timings } from './script.ts';

/** The frame: CSS pixels, the device pixel ratio that makes it 1080x1920, and the frame rate. */
export const FRAME = { width: 432, height: 768, scale: 2.5, fps: 30 } as const;

/** How one shot takes over from the one before it. */
export interface Transition {
  /**
   * `radial` and `wipe` reveal the new shot behind a lime edge; `fade` crossfades; `flash` cuts under
   * a warm light; `blast` is the flash of an explosion, near white for two frames.
   */
  kind: 'radial' | 'wipe' | 'fade' | 'flash' | 'blast';
  /** How long it takes, in seconds. */
  duration: number;
  /** Where a radial reveal starts, in CSS pixels; the hero's place when left out. */
  from?: readonly [number, number];
}

/** A clip on screen from `at` until the next shot's `at`. */
export interface Shot {
  /** When it starts. */
  at: number;
  /** The clip's name: a video file without its extension in the clip folder. */
  clip: string;
  /** Where in the clip it starts, in seconds. */
  in?: number;
  /** How fast the clip plays; 1 when left out. */
  speed?: number;
  /** The frame rate the clip steps at, for a stop-motion feel; the ad's when left out. */
  fps?: number;
  /** How large the source is drawn, 1 being the whole frame. The camera eases here from the shot before. */
  zoom?: number;
  /** How much zoom the camera creeps in over the shot's time on screen. */
  push?: number;
  /** The point of the source the camera centers, as shares of it, kept from showing past its edges. */
  focus?: { x: number; y: number };
  /**
   * Still pictures of the keys folder shown while the clip is not made yet, each for its seconds;
   * the last one holds.
   */
  stills?: readonly (readonly [name: string, seconds: number])[];
  /** How long the camera takes to move to this shot's framing, in seconds. */
  settle?: number;
  /** How it takes over; a cut when left out. */
  transition?: Transition;
}

/** The chat panel's height from `at` on, which it springs to. */
export interface PanelState {
  /** When it starts to move. */
  at: number;
  /** Its height as a share of the frame. */
  height: number;
  /** Whether the composer shows. */
  composer: boolean;
}

/** One tile of a picture pick. */
export interface Tile {
  /** What the card's answer carries. */
  value: string;
  /** The words under the picture. */
  label: string;
  /** The picture's file name without extension, in the keys folder. */
  image: string;
}

/** An interactive card of the conversation. */
export type CardSpec =
  | {
      kind: 'pick';
      title: string;
      input: string;
      tiles: readonly Tile[];
      button: string;
      /** The square cut out of each picture: its center as shares, and its side as a share of the width. */
      crop: { x: number; y: number; width: number };
    }
  | {
      kind: 'slider';
      title: string;
      input: string;
      label: string;
      /** The words at the two ends of the range. */
      ends: readonly [string, string];
      start: number;
      button: string;
    };

/** A change of a card's value. */
export interface CardChange {
  /** When the value is reached. */
  at: number;
  /** The new value. */
  value: string | number;
  /** For a number, how long it takes to drag there, ending at `at`. */
  over?: number;
}

/** An entry of the conversation, which appears at `at`. */
export type ChatItem =
  | {
      kind: 'user';
      at: number;
      text: string;
      /** When the composer types it; left out, the bubble simply appears. */
      typing?: readonly [from: number, to: number];
    }
  | {
      kind: 'agent';
      at: number;
      text: string;
      /** The expression the agent's eyes hold; they blink where left out. */
      face?: 'angry' | 'surprised';
      /**
       * Makes the entry a moment of its own: what came before scrolls away from `clearFrom`, and the
       * entry lands alone and large at the top of the panel, with what follows it below.
       */
      alone?: { clearFrom: number };
    }
  | { kind: 'card'; at: number; id: string; card: CardSpec; changes: readonly CardChange[]; lockAt?: number }
  | { kind: 'lock'; at: number; text: string };

/** A spoken word of the ad. */
export interface Word {
  /** The word as the script spells it. */
  text: string;
  /** When it starts, in seconds of the ad. */
  start: number;
  /** When it ends. */
  end: number;
  /** Which spoken line it belongs to; a caption never spans two. */
  line: number;
}

/** A sound of the mix. Its file is relative to the media folder, its gain in decibels. */
export interface Sound {
  /** When it starts. */
  at: number;
  /** The file. */
  file: string;
  /** Its level change; 0 when left out. */
  gain?: number;
  /** Where in the file it starts, in seconds. */
  in?: number;
  /** When it is cut off, where the file runs longer. */
  until?: number;
  /** How long it takes to come in, in seconds. */
  fadeIn?: number;
  /** How long its fade to silence at `until` lasts, in seconds. */
  fadeOut?: number;
}

/** A sound effect. */
export interface SoundEffect extends Sound {
  /** Its playback rate, which moves its pitch with it; 1 when left out. */
  rate?: number;
  /** Where it sits, from -1 (left) to 1 (right). */
  pan?: number;
}

/** A stretch of music, which says where it stops. */
export interface Music extends Sound {
  until: number;
}

/** Everything heard. */
export interface Soundtrack {
  /** The voice, in the pieces of the take. */
  voice: readonly Sound[];
  /** The effects. */
  effects: readonly SoundEffect[];
  /** The music, ducked under the voice. */
  music: readonly Music[];
}

/** What the cursor goes to: an element of the conversation, or a point of the frame. */
export type Target =
  | { card: string; tile: string }
  | { card: string; button: true }
  | { card: string; thumb: true }
  | { send: true }
  | { x: number; y: number };

/** One place the cursor arrives at. */
export interface CursorKey {
  /** When it arrives. */
  at: number;
  /** Where. */
  to: Target;
  /** How long the way there takes; a human half second at most when left out. */
  move?: number;
  /** How long the button is held from the arrival: a short value clicks, a long one drags. */
  press?: number;
}

/** A stretch of the ad that shakes the camera or fills it with embers. */
export interface Effect {
  /** When it starts. */
  at: number;
  /** How long it lasts. */
  duration: number;
  /** Its strength: pixels of shake, or a number of embers. */
  amount: number;
  /** For embers, the point they are drawn into as dust, spiraling; they rise where it is left out. */
  toward?: readonly [number, number];
}

/** How the panel leaves: burned away from its top, or drawn whole into a point of the film. */
export type Exit =
  | { kind: 'burn'; at: number; duration: number }
  | { kind: 'swallow'; at: number; duration: number; into: readonly [number, number] };

/**
 * A short fact set over the film, centered at `x` with its top at `y`. Its lines are drawn on:
 * a leader from under the words to a point, or a dimension line between two points.
 */
export interface Label {
  /** When it comes in. */
  from: number;
  /** When it has gone. */
  until: number;
  /** The words. */
  text: string;
  /** A smaller second line. */
  sub?: string;
  x: number;
  y: number;
  /** Whether it is a quiet credit, small and dim. */
  quiet?: boolean;
  /** The point a leader line runs to. */
  leader?: readonly [number, number];
  /** The two ends of a dimension line. */
  span?: readonly [from: readonly [number, number], to: readonly [number, number]];
}

/** An ad. */
export interface AdConfig {
  /** Its name, which names its output files. */
  name: string;
  /** Its length in seconds. */
  duration: number;
  /** Where its media is, relative to the media folder `render.ts` is given; the command line overrides each. */
  media: { clips: string; keys: string };
  /** The spoken words at their times in the ad, spelled as the script has them. */
  captions: readonly Word[];
  /** The sound, which the captions are placed by. */
  sound: Soundtrack;
  /** The line that names the video, and until when it shows. */
  hook: { text: string; until: number };
  /** The quiet note on the panel. */
  note: string;
  /** The shots, in order; the first starts at 0. */
  shots: readonly Shot[];
  /** The panel's moves, in order; the first is at 0. */
  panel: readonly PanelState[];
  /** The composer's placeholder. */
  placeholder: string;
  /** The conversation, in the order it appears. */
  chat: readonly ChatItem[];
  /** The cursor's way, in order. It shows from the first key until the panel leaves. */
  cursor: readonly CursorKey[];
  /** When the panel leaves, how, and how long that takes. */
  exit: Exit | null;
  /** The facts set over the film. */
  labels?: readonly Label[];
  /** The camera's shakes. */
  shakes: readonly Effect[];
  /** The ember layers. */
  embers: readonly Effect[];
  /** Spoken stretches that are shouted: their captions are larger and shake. */
  shouts: readonly (readonly [from: number, to: number])[];
  /** The end card. */
  end: {
    at: number;
    above: string;
    address: string;
    below: string;
    /** When the address and the line over it come in. */
    addressAt: number;
    /** When the line under the address comes in. */
    belowAt: number;
    /** A shot played behind the card, which then lays out in the lower half; a bare ground when left out. */
    film?: Omit<Shot, 'at' | 'stills'>;
    /** When the address is pressed, which it dips under. */
    pressAt?: number;
    /** How many embers rise over the card; 70 when left out. */
    embers?: number;
  };
}

/** What a file under `ads/` exports. */
export interface AdModule {
  /** The word times' file, relative to the media folder. */
  words: string;
  /** The ad, timed to the voice's recording. */
  default: (timings: Timings) => AdConfig;
}

/** Every shot of an ad in order, the end card's film last. */
export function shotsOf(ad: AdConfig): readonly Shot[] {
  return ad.end.film === undefined ? ad.shots : [...ad.shots, { ...ad.end.film, at: ad.end.at }];
}
