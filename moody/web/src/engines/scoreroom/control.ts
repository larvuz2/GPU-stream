/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The piece's control track (`control.export`): what a picture needs to follow the music, as
 * numbers over time (`soundmap/control.ts`).
 *
 * It is made of two kinds of knowledge, kept apart by name:
 *
 * - **Known.** The program holds the piece as strokes, sounds, and markers, so the tempo and its
 *   beats, the scene markers (as cues), each stroke's `start` and `end`, and the `note`s of a made
 *   sound are written from there, to the millisecond, and nothing listens for them.
 * - **Heard.** The channels (`level`, `bass`, `flux`, ...), the spectrum, and the events `onset`,
 *   `kick`, `snare`, and `hat` are read from the finished sound by the analyzer.
 *
 * Every sound of the piece is a stem under its own name, and has its known events always. Its
 * channels are there where `stems` asks: the program then renders each sound through its own
 * channel, a few at a time, which takes about as long as rendering the piece. That is the sound as
 * it goes into the mix, its own effects, level, and pan with it; the room and the limiter of the
 * master, which every sound shares, are in the mix alone. Sounds may be grouped (`{drums: ["Kick",
 * "Hat"]}`); a group is the sum of its sounds, as it is in the mix before the master.
 *
 * **Where a note is not known.** A note is at its stroke's start, plus its place in the sound, once
 * for each time the sound comes round. A stroke that plays its sound backwards, at another speed,
 * with notes resting, or later than its start gives no notes, and the count of such strokes is
 * told. An arpeggio an effect makes of a held chord is not in the sound's notes: what is heard of
 * it is in `onset`.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import type { AnalyzeOptions } from '../../soundmap/analyzer';
import { CONTROL_RATE, type ControlTrack, type Cue, type Hit, type StemTrack, type Tempo } from '../../soundmap/control';
import { command, object } from './commands';
import type { ScoreRoomStem, ScoreRoomTool } from './contract';
import type { Hands, Part } from './part';
import { readSample, wavShape } from './wav';

/** One stroke, as far as its times go. */
export interface StrokeFacts {
  soundId: number;
  startSec: number;
  endSec: number;
  /** Where in its sound it starts, and where it comes round to. */
  offsetSec: number;
  /** How far into its first round it starts. */
  phaseSec: number;
  /** Whether its notes stand where its sound has them. */
  plain: boolean;
}

/** One sound of the piece. */
export interface SoundFacts {
  soundId: number;
  /** Its name, as a stem's. */
  name: string;
  /** How long it runs before it comes round, or `null` where the program does not know yet. */
  seconds: number | null;
  /** The notes it was made of, each with its second and its strength, or `null` for a recording. */
  notes: readonly Hit[] | null;
}

/** What the program knows of the piece. */
export interface PieceFacts {
  tempo: Tempo;
  /** The seconds the bars start at. */
  bars: number[];
  cues: Cue[];
  /** The sounds painted, by their names, each with its known events. */
  sounds: { soundId: number; name: string; strokes: number; unknown: number; events: Record<string, Hit[]> }[];
}

/** Times are written to the millisecond. */
function milli(seconds: number): number {
  return Math.round(seconds * 1000) / 1000;
}

/**
 * Reads the program's list of strokes.
 *
 * @param listed What `list_strokes` answered.
 * @returns The strokes that sound.
 */
export function readStrokes(listed: unknown): StrokeFacts[] {
  const strokes: unknown[] = isRecord(listed) && Array.isArray(listed.strokes) ? listed.strokes : [];
  return strokes.flatMap((stroke): StrokeFacts[] => {
    if (!isRecord(stroke) || !isNumber(stroke.soundId) || !isNumber(stroke.startSec) || !isNumber(stroke.endSec) || stroke.muted === true) {
      return [];
    }
    const plays = isRecord(stroke.variant) && isRecord(stroke.variant.plays) ? stroke.variant.plays : {};
    return [
      {
        soundId: stroke.soundId,
        startSec: stroke.startSec,
        endSec: stroke.endSec,
        offsetSec: isNumber(stroke.offsetSec) ? stroke.offsetSec : 0,
        phaseSec: isNumber(stroke.phaseSec) ? stroke.phaseSec : 0,
        plain: stroke.reversed !== true && plays.speed === undefined && plays.rests === undefined && plays.takenUpLaterSec === undefined,
      },
    ];
  });
}

/**
 * Reads what the program says of a sound.
 *
 * @param sound What `get_sound` answered.
 * @returns The sound, or `null` where that is none.
 */
export function readSound(sound: unknown): SoundFacts | null {
  if (!isRecord(sound) || !isNumber(sound.soundId)) {
    return null;
  }
  const recipe = isRecord(sound.recipe) ? sound.recipe : {};
  const skip = isNumber(recipe.skipSec) ? recipe.skipSec : 0;
  const written: unknown[] = Array.isArray(recipe.notes) ? recipe.notes : [];
  const notes = written
    .flatMap((note): Hit[] => (isRecord(note) && isNumber(note.atSec) ? [[note.atSec - skip, isNumber(note.gain) ? Math.min(1, Math.max(0, note.gain)) : 1]] : []))
    .filter(([at]) => at >= 0)
    .sort((one, other) => one[0] - other[0]);
  return {
    soundId: sound.soundId,
    name: isString(sound.name) ? sound.name : `Sound ${sound.soundId}`,
    seconds: isNumber(sound.durationSec) && sound.durationSec > 0 ? sound.durationSec : null,
    notes: notes.length === 0 ? null : notes,
  };
}

/**
 * Finds when a stroke plays each note of its sound.
 *
 * @param stroke The stroke.
 * @param sound Its sound.
 * @returns The notes, or `null` where the program does not say when they sound.
 */
export function notesOf(stroke: StrokeFacts, sound: SoundFacts): Hit[] | null {
  const { notes, seconds } = sound;
  if (notes === null || seconds === null || !stroke.plain) {
    return null;
  }
  const round = seconds - stroke.offsetSec;
  if (round <= 0.01) {
    return null;
  }
  const heard: Hit[] = [];
  for (let top = stroke.startSec - stroke.phaseSec; top < stroke.endSec; top += round) {
    for (const [at, strength] of notes) {
      const second = top + at - stroke.offsetSec;
      if (at >= stroke.offsetSec && at < seconds && second >= stroke.startSec - 1e-6 && second < stroke.endSec) {
        heard.push([milli(second), strength]);
      }
    }
  }
  return heard;
}

/**
 * Names the stems: a sound's own name, without what an address is taken apart by, and numbered
 * where two are alike.
 *
 * @param names The names.
 * @returns A name for each.
 */
export function stemNames(names: readonly string[]): string[] {
  const taken = new Set<string>();
  return names.map((name) => {
    const plain = name.replace(/[.:]+/g, ' ').replace(/\s+/g, ' ').trim() || 'Sound';
    let free = plain;
    for (let number = 2; taken.has(free); number += 1) {
      free = `${plain} ${number}`;
    }
    taken.add(free);
    return free;
  });
}

/**
 * Puts together what the program knows of the piece.
 *
 * @param piece The tempo, the beats in a bar, and the markers.
 * @param strokes The strokes.
 * @param sounds The sounds they play.
 * @param seconds How long the finished sound runs; what is after it is left out.
 * @returns It.
 */
export function factsOf(
  piece: { bpm: number; barBeats: number; markers: readonly { atSec: number; name: string }[] },
  strokes: readonly StrokeFacts[],
  sounds: readonly SoundFacts[],
  seconds: number,
): PieceFacts {
  const painted = sounds.filter((sound) => strokes.some((stroke) => stroke.soundId === sound.soundId));
  const names = stemNames(painted.map((sound) => sound.name));
  const sorted = (hits: Hit[]): Hit[] => hits.filter(([at]) => at <= seconds).sort((one, other) => one[0] - other[0]);
  const bar = (piece.barBeats * 60) / piece.bpm;
  return {
    tempo: { bpm: piece.bpm, offset: 0, meter: piece.barBeats, confidence: 1 },
    bars: Array.from({ length: Math.ceil(seconds / bar - 1e-6) }, (_, index) => milli(index * bar)),
    cues: piece.markers.filter((marker) => marker.atSec <= seconds).map((marker) => ({ at: milli(marker.atSec), name: marker.name })),
    sounds: painted.map((sound, index) => {
      const own = strokes.filter((stroke) => stroke.soundId === sound.soundId);
      const played = own.map((stroke) => notesOf(stroke, sound));
      const notes = played.flatMap((hits) => hits ?? []);
      return {
        soundId: sound.soundId,
        name: names[index] ?? sound.name,
        strokes: own.length,
        unknown: sound.notes === null ? 0 : played.filter((hits) => hits === null).length,
        events: {
          start: sorted(own.map((stroke) => [milli(stroke.startSec), 1])),
          end: sorted(own.map((stroke) => [milli(stroke.endSec), 1])),
          ...(notes.length > 0 ? { note: sorted(notes) } : {}),
        },
      };
    }),
  };
}

/** A stem that is asked for: its name, and the sounds in it. */
export interface Wanted {
  name: string;
  soundIds: number[];
}

/**
 * Reads which stems are asked for.
 *
 * @param stems `true` for every sound by itself, groups of sounds by name or `soundId`, or nothing.
 * @param facts The piece.
 * @returns The stems, none where none are asked for.
 * @throws Error naming a sound the piece has not.
 */
export function wantedStems(stems: unknown, facts: PieceFacts): Wanted[] {
  if (stems === undefined || stems === null || stems === false) {
    return [];
  }
  if (stems === true) {
    return facts.sounds.map((sound) => ({ name: sound.name, soundIds: [sound.soundId] }));
  }
  if (!isRecord(stems)) {
    throw new Error('stems is true for every sound, or groups such as {"drums": ["Kick", "Hat"]}.');
  }
  const groups = Object.entries(stems);
  const names = stemNames(groups.map(([name]) => name));
  return groups.map(([group, members], index) => ({
    name: names[index] ?? group,
    soundIds: (Array.isArray(members) ? members : [members]).map((member: unknown) => {
      const found = facts.sounds.find((sound) => sound.soundId === member || (isString(member) && sound.name.toLowerCase() === member.toLowerCase()));
      if (found === undefined) {
        throw new Error(`${group} names ${String(member)}, which nothing painted plays. There are: ${facts.sounds.map((sound) => sound.name).join(', ')}.`);
      }
      return found.soundId;
    }),
  }));
}

/**
 * Reads a WAV's samples as the analyzer takes them.
 *
 * @param bytes The file, integer PCM.
 * @returns Its rate and its channels, each on -1 to 1.
 */
export function samplesOf(bytes: Uint8Array): { rate: number; channels: Float32Array<ArrayBuffer>[] } {
  const shape = wavShape(bytes);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = shape.bits / 8;
  const whole = 2 ** (shape.bits - 1);
  return {
    rate: shape.rate,
    channels: Array.from({ length: shape.channels }, (_, channel) =>
      Float32Array.from({ length: shape.frames }, (_unused, frame) => readSample(view, shape.dataAt + (frame * shape.channels + channel) * width, width) / whole),
    ),
  };
}

/**
 * Adds sounds together, each from the start of the piece, over the length of the finished sound.
 *
 * @param stems The sounds.
 * @param frames How many samples the sum has.
 * @returns Left and right.
 */
export function summed(stems: readonly ScoreRoomStem[], frames: number): Float32Array<ArrayBuffer>[] {
  return [0, 1].map((side) => {
    const sum = new Float32Array(frames);
    for (const stem of stems) {
      const samples = stem.channels[side] ?? stem.channels[0];
      for (let index = Math.min(frames, samples?.length ?? 0) - 1; index >= 0; index -= 1) {
        sum[index] = (sum[index] ?? 0) + (samples?.[index] ?? 0);
      }
    }
    return sum;
  });
}

/** What the analyzer is reached by: in the page a worker, so that it holds up no picture. */
export type Analyzing = (channels: Float32Array<ArrayBuffer>[], rate: number, options: AnalyzeOptions) => Promise<ControlTrack>;

/** What a track is made from. */
export interface Making {
  title: string;
  /** The finished sound, as long as the film. */
  wav: Uint8Array;
  facts: PieceFacts;
  /** The stems to have channels. */
  wanted: readonly Wanted[];
  /** Control frames a second. */
  rate?: number | undefined;
  /** Renders sounds of the piece by themselves. */
  render(soundIds: readonly number[]): Promise<ScoreRoomStem[]>;
  analyze: Analyzing;
  /** Told how far it is, in words. */
  say?: (words: string) => void;
}

/** How many sounds are rendered at once: what runs side by side on a small computer without filling its memory. */
const AT_ONCE = 3;

/**
 * Makes the piece's control track.
 *
 * @param making What from.
 * @returns The track.
 * @throws Error where the program cannot render, or the sound cannot be read.
 */
export async function makeTrack(making: Making): Promise<ControlTrack> {
  const { facts, wanted, say = (): void => undefined } = making;
  const finished = samplesOf(making.wav);
  const frames = finished.channels[0]?.length ?? 0;
  const options = { ...(making.rate === undefined ? {} : { rate: making.rate }), tempo: facts.tempo };
  say('listening to the piece');
  const mix = await making.analyze(finished.channels, finished.rate, { ...options, title: making.title, cues: facts.cues });
  const known = (soundIds: readonly number[]): Record<string, Hit[]> => {
    const events: Record<string, Hit[]> = {};
    for (const sound of facts.sounds.filter((one) => soundIds.includes(one.soundId))) {
      for (const [name, hits] of Object.entries(sound.events)) {
        events[name] = [...(events[name] ?? []), ...hits].sort((one, other) => one[0] - other[0]);
      }
    }
    return events;
  };
  const stems: Record<string, StemTrack> = {};
  for (const sound of facts.sounds) {
    stems[sound.name] = { channels: {}, events: known([sound.soundId]) };
  }
  // By the sound that is rendered, so that each is let go of once every stem it is in has it.
  const held = new Map<number, ScoreRoomStem>();
  const left = [...wanted];
  const ids = [...new Set(wanted.flatMap((one) => one.soundIds))];
  for (let from = 0; from < ids.length; from += AT_ONCE) {
    say(`sound ${Math.min(ids.length, from + AT_ONCE)} of ${ids.length}`);
    const some = ids.slice(from, from + AT_ONCE);
    for (const stem of await making.render(some)) {
      held.set(stem.soundId, stem);
    }
    const done = new Set(ids.slice(0, from + AT_ONCE));
    for (const stem of left.filter((one) => one.soundIds.every((id) => done.has(id)))) {
      left.splice(left.indexOf(stem), 1);
      const parts = stem.soundIds.flatMap((id) => held.get(id) ?? []);
      const rate = parts[0]?.rate ?? finished.rate;
      const heard = await making.analyze(summed(parts, Math.round((frames * rate) / finished.rate)), rate, { ...options, spectrum: 0 });
      stems[stem.name] = { channels: heard.channels, events: { ...heard.events, ...known(stem.soundIds) } };
    }
    for (const id of held.keys()) {
      if (!left.some((one) => one.soundIds.includes(id))) {
        held.delete(id);
      }
    }
  }
  return { ...mix, events: { ...mix.events, ...known(facts.sounds.map((sound) => sound.soundId)) }, stems };
}

/** The control frames a second a track may be asked for. */
const RATE_LEAST = 10;
const RATE_MOST = 240;

/** What of a track is known, and what is heard, in words for who asked for it. */
const SOURCES = {
  known: 'tempo, beats, cues (the scene markers), and the events start, end, and note: from the piece itself, to the millisecond',
  heard: 'every channel, the spectrum, and the events onset, kick, snare, and hat: measured from the finished sound (a stem’s from that sound before the master’s room and limiter)',
};

/** A track, and what it was made from. */
interface Kept {
  revision: string;
  rate: number;
  path: string;
  facts: PieceFacts;
  track: ControlTrack;
}

/** The commands of this part. */
const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'control.export',
    'Export the control track',
    'Writes the piece as numbers over time, for any picture to follow: /exports/<name>.control.json (moody.control/1), as long as the finished sound to the sample, and the WAV it was read from beside it (/exports/<name>.wav, rendered only where the piece changed since the last render). Tempo, beats, scene markers (cues), and every sound’s start, end, and note events are exact, from the piece; channels such as level, bass, and bright, and the events onset, kick, snare, and hat, are measured. Every painted sound is a stem under its own name with its exact events; stems: true gives each its channels too, and stems: {"drums": ["Kick", "Hat"]} groups them, which takes about as long again as the render.',
    false,
    object({
      name: { type: 'string' },
      stems: { description: 'true for every sound, or groups of sounds by name.', anyOf: [{ type: 'boolean' }, { type: 'object', additionalProperties: { type: 'array', items: {} } }] },
      rate: { type: 'number', minimum: RATE_LEAST, maximum: RATE_MOST, description: 'Control frames a second, 60 where not given.' },
    }),
  ),
];

/** The part that makes control tracks, and keeps the last one while it still matches the piece. */
export class Tracks implements Part {
  readonly name = 'control';
  readonly commands = COMMANDS;
  private kept: Kept | null = null;
  private known: { revision: string; facts: Promise<PieceFacts> } | null = null;
  private readonly hands: Hands;
  private readonly render: Making['render'];
  private readonly analyze: Analyzing;

  /**
   * @param hands What the room lends it.
   * @param render Renders sounds of the piece by themselves.
   * @param analyze The analyzer.
   */
  constructor(hands: Hands, render: Making['render'], analyze: Analyzing) {
    this.hands = hands;
    this.render = render;
    this.analyze = analyze;
  }

  /** How long the finished sound is: the film, else the piece. */
  seconds(): number {
    return this.hands.film()?.seconds ?? this.hands.piece().pieceSec;
  }

  /** What the program knows of the piece as it stands, read once for each state of it. */
  facts(): Promise<PieceFacts> {
    const revision = this.hands.revision();
    if (this.known?.revision !== revision) {
      const facts = this.readFacts(this.seconds());
      this.known = { revision, facts };
      facts.catch(() => {
        this.known = null;
      });
    }
    return this.known.facts;
  }

  private async readFacts(seconds: number): Promise<PieceFacts> {
    const strokes = readStrokes(await this.hands.tool('list_strokes'));
    const sounds: SoundFacts[] = [];
    for (const soundId of new Set(strokes.map((stroke) => stroke.soundId))) {
      const sound = readSound(await this.hands.tool('get_sound', { soundId }));
      if (sound !== null) {
        sounds.push(sound);
      }
    }
    return factsOf(this.hands.piece(), strokes, sounds, seconds);
  }

  /** The last track made, where the piece has not changed since. */
  current(): ControlTrack | null {
    return this.kept !== null && this.kept.revision === this.hands.revision() ? this.kept.track : null;
  }

  /**
   * The track of the piece as it stands, made where the last one does not serve; asked within the
   * room's own turn ({@link Hands.serial}).
   *
   * @param stems Which stems need channels ({@link wantedStems}).
   * @param rate Control frames a second.
   * @param name What the sound is called, where it has to be rendered.
   * @returns The track, the sound it is of, and whether it was made now.
   * @throws Error where nothing is painted.
   */
  async track(stems: unknown, rate: number = CONTROL_RATE, name: string | null = null): Promise<Kept & { made: boolean; wanted: Wanted[] }> {
    await this.hands.refresh();
    if (this.hands.piece().strokes === 0) {
      throw new Error('Nothing is painted yet, so there is no music to follow.');
    }
    const facts = await this.facts();
    const wanted = wantedStems(stems, facts);
    const { kept } = this;
    const revision = this.hands.revision();
    const serves = kept !== null && kept.revision === revision && kept.rate === rate;
    const finished = await this.hands.finished(name);
    const title = (finished.path.split('/').pop() ?? '').replace(/\.wav$/i, '');
    if (serves && wanted.every((stem) => Object.keys(kept.track.stems?.[stem.name]?.channels ?? {}).length > 0)) {
      return { ...kept, path: finished.path, track: { ...kept.track, title }, made: false, wanted };
    }
    const track = await makeTrack({ title, wav: finished.bytes, facts, wanted, rate, render: this.render, analyze: this.analyze });
    this.kept = { revision, rate, path: finished.path, facts, track };
    return { ...this.kept, made: true, wanted };
  }

  answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    if (method !== 'control.export') {
      throw new Error(`There is no command ${method}.`);
    }
    const rate = isNumber(params.rate) ? params.rate : CONTROL_RATE;
    if (rate < RATE_LEAST || rate > RATE_MOST) {
      throw new Error(`control.export takes a rate from ${RATE_LEAST} to ${RATE_MOST}.`);
    }
    return this.hands.serial(async () => {
      const name = (isString(params.name) ? params.name : this.hands.scoreName()).replace(/^.*\//, '').replace(/(\.control)?\.json$|\.wav$/i, '').trim() || 'Score';
      const { facts, track, path: sound, wanted } = await this.track(params.stems, rate, name);
      const path = `/exports/${name}.control.json`;
      const file = new Blob([JSON.stringify(track)], { type: 'application/json' });
      this.hands.put(path, file);
      const count = (events: Readonly<Record<string, readonly Hit[]>>): Record<string, number> => Object.fromEntries(Object.entries(events).map(([kind, hits]) => [kind, hits.length]));
      const named = new Set(wanted.map((one) => one.name));
      return {
        path,
        sound,
        bytes: file.size,
        seconds: track.seconds,
        rate: track.rate,
        tempo: track.tempo,
        bars: facts.bars.length,
        cues: track.cues,
        channels: Object.keys(track.channels),
        events: count(track.events),
        stems: Object.entries(track.stems ?? {}).map(([stem, one]) => ({
          name: stem,
          channels: named.has(stem),
          strokes: one.events.start?.length ?? 0,
          events: count(one.events),
          ...(facts.sounds.some((sound) => sound.name === stem && sound.unknown > 0)
            ? { strokesWithoutNotes: facts.sounds.find((sound) => sound.name === stem)?.unknown }
            : {}),
        })),
        ...SOURCES,
      };
    });
  }
}
