/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a page that plays music and a page it drives say to each other, as window messages.
 *
 * The **host** plays the music (the Score Room's stage); the **page** is any creation opened with
 * `SoundMap.open({live: 'parent'})`. They share no origin: the page runs in a sandboxed frame, so
 * each side takes the other for a stranger and reads every message with the guards here
 * ({@link readHostMessage}, {@link readPageMessage}), which give a checked value or `null`.
 * A message is an object marked `moodySound: 1` with a `kind`.
 *
 * **Meeting.** The host says `hello` every {@link HELLO_MS} until the page answers `ready`. The
 * page may sit in a shell of its own, more than one frame below the host, so it takes for its host
 * the window the first `hello` came from, where that window is one of those around it, answers it
 * there, and hears no other from then on. The host hears only the page's own window.
 *
 * **Driving.** `frame` says where the music stands, once for each frame the host draws and again
 * after a seek while stopped, with what is heard at that moment as the same channels, by the same
 * names and on the same scale, as a control track (`control.ts`), and the events since the last
 * frame. Where the host holds a finished control track that matches the music as it stands, it sends
 * it once (`track`), and the page reads its channels from that by the frame's `at`: the picture is
 * then the one the finished film gets, and the frames carry the time alone.
 *
 * **Mapping.** The page names the knobs it has (`ready`); the host moves them without a reload by
 * replacing a knob's mapping (`map`) or its resting value (`set`), and the page tells it where the
 * knobs stand (`meter`).
 *
 * Kinds neither side knows are ignored, so either may add one.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, recordOf, type Guard } from '../lib/narrow';
import { readControl, type ControlTrack, type Cue, type Tempo } from './control';
import { readMapping, type Mapping } from './mapper';

/** How often a host that had no answer says hello again, in milliseconds. */
export const HELLO_MS = 250;
/** The fewest milliseconds between two of the page's meters. */
export const METER_MS = 66;

/** The most knobs, events, stems, or channels one message may carry. */
const MOST = 128;
/** The longest a name or a label is read. */
const NAME_LENGTH = 80;

/** One event of the music: the stem it is of (`null` for the mix), its name, its second, and its strength, 0 to 1. */
export type LinkEvent = [stem: string | null, name: string, atSec: number, strength: number];

/** What a page lets be moved. */
export interface Knob {
  /** Its least value. */
  min: number;
  /** Its greatest value. */
  max: number;
  /** Where it rests while nothing moves it. */
  value: number;
  /** What a person would call it; its name where left out. */
  label?: string;
}

/** What the host tells the page. */
export type HostMessage =
  | {
      kind: 'hello';
      /** The music's name. */
      title: string;
      /** How long it runs. */
      seconds: number;
      /** Its tempo, or `null` where it has none. */
      tempo: Tempo | null;
      /** Its named moments. */
      cues: Cue[];
      /** The names of the sounds heard apart from the mix. */
      stems: string[];
      /** The names of the channels a frame carries. */
      channels: string[];
    }
  | { kind: 'track'; track: ControlTrack | null }
  | {
      kind: 'frame';
      /** Where the music stands, in seconds. */
      at: number;
      /** Whether it runs. */
      playing: boolean;
      /** What is heard of the mix; empty where the page has a track. */
      channels: Record<string, number>;
      /** What is heard of each sound. */
      stems: Record<string, Record<string, number>>;
      /** What happened since the last frame. */
      events: LinkEvent[];
      /** The mix's spectrum, in the bands of a control track's, where it is heard. */
      spectrum?: number[];
    }
  | { kind: 'map'; bindings: Record<string, Mapping | null> }
  | { kind: 'set'; values: Record<string, number> }
  | { kind: 'bye' };

/** What the page tells the host. */
export type PageMessage =
  | { kind: 'ready'; title: string; knobs: Record<string, Knob>; bindings: Record<string, Mapping> }
  | { kind: 'meter'; values: Record<string, number> };

/** A message as it is posted. */
export type Posted<Message> = Message & { moodySound: 1 };

/**
 * Marks a message as one of these.
 *
 * @param message What to say.
 * @returns It, as it is posted.
 */
export function posted<Message extends HostMessage | PageMessage>(message: Message): Posted<Message> {
  return { ...message, moodySound: 1 };
}

const isTempo: Guard<Tempo> = (value): value is Tempo =>
  isRecord(value) && isNumber(value.bpm) && value.bpm > 0 && isNumber(value.offset) && isNumber(value.meter) && isNumber(value.confidence);

const isCue: Guard<Cue> = (value): value is Cue => isRecord(value) && isNumber(value.at) && isString(value.name);

const isEvent: Guard<LinkEvent> = (value): value is LinkEvent =>
  Array.isArray(value) && value.length === 4 && nullable(isString)(value[0]) && isString(value[1]) && isNumber(value[2]) && isNumber(value[3]);

const isNumbers = recordOf(isNumber);

/** Whether a record or a list holds no more than a message may. */
function few(value: object): boolean {
  return Object.keys(value).length <= MOST;
}

/**
 * Reads a mapping, giving `null` in place of a failure.
 *
 * @param value What may be one.
 * @returns It, or `null`.
 */
function mappingOf(value: unknown): Mapping | null {
  try {
    return readMapping(value);
  } catch {
    return null;
  }
}

/**
 * Reads the mappings of a message by the knobs they are for; one that cannot be read is left out.
 *
 * @param value What the message carries.
 * @returns Them.
 */
function mappingsOf(value: unknown): Record<string, Mapping> {
  if (!isRecord(value) || !few(value)) {
    return {};
  }
  return Object.fromEntries(
    Object.entries(value).flatMap(([name, one]) => {
      const mapping = mappingOf(one);
      return mapping === null ? [] : [[name, mapping]];
    }),
  );
}

/**
 * Reads the knobs a page says it has; one whose range is none is left out, and its value is kept within its range.
 *
 * @param value What the message carries.
 * @returns Them.
 */
function knobsOf(value: unknown): Record<string, Knob> {
  if (!isRecord(value)) {
    return {};
  }
  return Object.fromEntries(
    Object.entries(value)
      .slice(0, MOST)
      .flatMap(([name, one]): [string, Knob][] => {
        if (name.length > NAME_LENGTH || !isRecord(one) || !isNumber(one.min) || !isNumber(one.max) || !(one.max > one.min)) {
          return [];
        }
        const rest = Math.min(one.max, Math.max(one.min, isNumber(one.value) ? one.value : one.min));
        const label = isString(one.label) ? { label: one.label.slice(0, NAME_LENGTH) } : {};
        return [[name, { min: one.min, max: one.max, value: rest, ...label }]];
      }),
  );
}

/**
 * Reads what a host says, in the page.
 *
 * @param data What the message carries.
 * @returns What it says, or `null` for anything else.
 */
export function readHostMessage(data: unknown): HostMessage | null {
  if (!isRecord(data) || data.moodySound !== 1) {
    return null;
  }
  switch (data.kind) {
    case 'hello':
      return isString(data.title) &&
        isNumber(data.seconds) &&
        nullable(isTempo)(data.tempo) &&
        arrayOf(isCue)(data.cues) &&
        arrayOf(isString)(data.stems) &&
        arrayOf(isString)(data.channels)
        ? { kind: 'hello', title: data.title, seconds: data.seconds, tempo: data.tempo, cues: data.cues, stems: data.stems, channels: data.channels }
        : null;
    case 'track': {
      if (data.track === null) {
        return { kind: 'track', track: null };
      }
      try {
        return { kind: 'track', track: readControl(data.track) };
      } catch {
        return null;
      }
    }
    case 'frame':
      return isNumber(data.at) &&
        isBoolean(data.playing) &&
        isNumbers(data.channels) &&
        recordOf(isNumbers)(data.stems) &&
        arrayOf(isEvent)(data.events)
        ? {
            kind: 'frame',
            at: data.at,
            playing: data.playing,
            channels: data.channels,
            stems: data.stems,
            events: data.events,
            ...(arrayOf(isNumber)(data.spectrum) && data.spectrum.length <= MOST ? { spectrum: data.spectrum } : {}),
          }
        : null;
    case 'map': {
      const given = data.bindings;
      if (!isRecord(given) || !few(given)) {
        return null;
      }
      const freed = Object.fromEntries(Object.keys(given).filter((name) => given[name] === null).map((name) => [name, null]));
      return { kind: 'map', bindings: { ...mappingsOf(given), ...freed } };
    }
    case 'set':
      return isNumbers(data.values) && few(data.values) ? { kind: 'set', values: data.values } : null;
    case 'bye':
      return { kind: 'bye' };
    default:
      return null;
  }
}

/**
 * Reads what a page says, in the host. The page may be anyone's, so what it says is words and
 * numbers of a bounded count and length, and nothing else of it is kept.
 *
 * @param data What the message carries.
 * @returns What it says, or `null` for anything else.
 */
export function readPageMessage(data: unknown): PageMessage | null {
  if (!isRecord(data) || data.moodySound !== 1) {
    return null;
  }
  switch (data.kind) {
    case 'ready':
      return {
        kind: 'ready',
        title: isString(data.title) ? data.title.slice(0, NAME_LENGTH) : '',
        knobs: knobsOf(data.knobs),
        bindings: mappingsOf(data.bindings),
      };
    case 'meter':
      return isNumbers(data.values) && few(data.values) ? { kind: 'meter', values: data.values } : null;
    default:
      return null;
  }
}
