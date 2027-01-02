/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Score Room's state and everything done to it: the film, the files, the piece's markers,
 * saving, delivering, and the commands the studio drives, with no drawing.
 *
 * The page hands {@link Room} the program ({@link ScoreRoomApp}), the film's player
 * ({@link Screening}), and the way out ({@link Outside}); `page.ts` draws what it says
 * ({@link Room.view}) and carries its clicks to it, and `studioApi` of `bridge.ts` puts its
 * commands on `window.scoreroom`.
 *
 * **The film is the page's, the piece is the program's.** The program keeps the timeline and the
 * scene markers in its own project file; which film the piece is for, and the level of the film's
 * own sound, go in that file's archive comment (`stamp.ts`). The film itself is a file of the
 * library: the studio notes it in its manifest and hands it back before the project (`<id>:open`),
 * so a film that left the library leaves the piece opening without it. A film chosen from the
 * person's computer is offered to the studio to keep (`<id>:add`), since the tab keeps nothing.
 *
 * **The scenes** are found when a film comes on (`cuts.ts`) and marked where the piece has no markers,
 * or only those a search put there for another film; markers that appear while it looks are left as
 * they are. A mood pressed meanwhile waits 2 s, then paints on its own turns; when the scenes are
 * found its strokes are moved to them at once if the piece is untouched and nothing plays, and
 * otherwise only on a press ({@link Room.fitScenes}). The agent's `mood.paint` waits up to 20 s
 * instead.
 *
 * **A mood** (`moods.ts`) paints a whole piece: the piece is fitted to the film, the mood's sounds
 * are made (side by side, which is most of the wait), and its strokes are moved to the film's
 * times. The piece as it stood is kept as a project file, so one Undo brings it back whatever the
 * mood touched; a mood that fails part way is taken back the same way. The sounds a mood made are
 * remembered with their recipes, and those no longer painted and not changed since are forgotten, so
 * one mood's sounds do not pile up under the next.
 *
 * **What a saved piece uses** goes with the save: the film, and the files of the sounds painted.
 * The studio forgets the other files it was keeping for the app (`lib/engineHost.ts`).
 *
 * **What a save keeps.** What the saved piece names and could not be shown or read, a film or a page that
 * is gone from the library for now, or a part this page does not know, is written again as it was: a
 * save takes nothing from a piece that only failed to open.
 *
 * **Unsaved** is what the program's revision, the markers, the film, and its level are since the
 * last save or open; each new state is told to the studio (`<id>:dirty`), which saves a few
 * seconds later (`file.save`).
 *
 * **Parts** with commands of their own (the control track, the stage, the film sounds, the
 * silences, the loudness of the moments, the program's visuals) are added to the room
 * ({@link Room.add}) and reach the piece through what it lends them (`part.ts`). One may change the
 * finished sound after its render ({@link Part.finishing}), and notes what it changes by itself in the
 * piece's one history (`history.ts`), which `undo` and `redo` step through.
 *
 * **How loud the finished sound may get.** A piece begun here is held to {@link PEAK_MOST_DB}, which its
 * note says (`stamp.ts`). One saved without that sounds as it did when it was saved, and
 * `score.render` holds it where asked.
 *
 * Work that changes what is open (opening, importing, saving, fitting, marking) runs one at a
 * time, in the order it was asked.
 * @module
 */
import type { Choice, StudioMessage } from '../../lib/engineHost';
import { arrayOf, isBoolean, isNumber, isRecord, isString, type Guard } from '../../lib/narrow';
import { PAGE_COMMANDS, PAGE_GUIDE } from './commands';
import type { ScoreRoomApp, ScoreRoomFile, ScoreRoomTool } from './contract';
import { History } from './history';
import { Keeps, type NotKept } from './keeps';
import { late } from './late';
import { allMoods, landings, readSteps, refitted, retimed, runSteps, StepError, timeMap, type Mood, type Step } from './moods';
import type { Finished, Finishing, Hands, Part } from './part';
import { stamped, stampOf } from './stamp';
import { cutWav, shaped } from './wav';

/** The app's identifier. */
export const APP = 'scoreroom';

/** How long the film's sound is under the music until the person says otherwise. */
export const FILM_LEVEL = 0.6;

/** What a film is. */
export interface FilmInfo {
  /** How long it runs. */
  seconds: number;
  /** Its picture's width. */
  width: number;
  /** Its picture's height. */
  height: number;
}

/** The film on screen. */
export interface LoadedFilm extends FilmInfo {
  /** Its name in `/files/`. */
  name: string;
}

/** The element that plays the film. */
export interface Screening {
  /** Puts a film on; rejects where the browser cannot play the file as one. */
  load(file: Blob): Promise<FilmInfo>;
  /** Takes the film off. */
  clear(): void;
  /** Sets how loud its own sound is, 0 to 1. */
  setLevel(level: number): void;
  /** A PNG of the picture at a time, without moving what is on screen. */
  frame(atSec: number): Promise<{ png: Uint8Array<ArrayBuffer>; width: number; height: number }>;
  /**
   * Finds where the film on screen cuts (`cuts.ts`).
   *
   * @param durationSec The film's length.
   * @param signal Gives up.
   * @returns The times the new shots start.
   */
  cuts(durationSec: number, signal: AbortSignal): Promise<number[]>;
}

/** What the page does outside itself. */
export interface Outside {
  /** Whether a studio page hosts this one. */
  hosted: boolean;
  /** Posts a message to the studio page. */
  post(message: Record<string, unknown>, transfer?: Transferable[]): void;
  /** Hands the person a file, where no studio does. */
  download(name: string, bytes: Uint8Array<ArrayBuffer>): void;
  /** A picture of the page. */
  picture(): Promise<{ pngBase64: string; width: number; height: number }>;
  /** What the page keeps in this browser from one visit to the next. */
  memory: { read(): string | null; write(text: string): void };
}

/** A scene marker. */
export interface Marker {
  /** Where it stands. */
  atSec: number;
  /** Its name. */
  name: string;
}

/** Where "Add to film" stands. */
export interface Delivery {
  /** What is happening. */
  state: 'idle' | 'adding' | 'added' | 'failed';
  /** What to say of it. */
  words: string;
}

/** What the page draws. */
export interface RoomView {
  /** The film, or `null`. */
  film: LoadedFilm | null;
  /** The film's own sound, 0 to 1. */
  level: number;
  /** The scene markers. */
  markers: Marker[];
  /** How long the piece is. */
  pieceSec: number;
  /** Whether the piece comes round at its end. */
  loop: boolean;
  /** How "Add to film" stands. */
  delivery: Delivery;
  /** What is being brought in, in words, or `null`. */
  bringing: string | null;
  /** The last thing to tell the person, or `null`. */
  notice: string | null;
  /** Whether the piece has changes not saved. */
  dirty: boolean;
  /** Whether anything is painted. */
  painted: boolean;
  /** How far painting a mood is, in words, or `null` while none is being painted. */
  painting: string | null;
  /** Whether the piece is as a mood left it, so {@link Room.undo} brings back what was there. */
  undo: boolean;
  /** What the search for the film's scenes has to say, or `null`. */
  finding: string | null;
  /** Whether {@link Room.fitScenes} is offered: a mood was painted before the scenes were found. */
  offer: boolean;
}

/** A mood painted before the film's scenes were found, so it follows its own turns. */
interface Loose {
  film: LoadedFilm;
  mood: Mood;
  /** The times of the mood that stand for its turns. */
  turns: readonly number[];
  /** Where the mood's times were put in the piece. */
  map: (atSec: number) => number;
  /** The scenes, once found. */
  scenes: Marker[];
}

/** A piece as it stood, with what the parts had for it. */
interface Before {
  bytes: Uint8Array<ArrayBuffer>;
  truePeak: number | null;
  /** What each part that begins anew with a piece had saved, by its name. */
  parts: ReadonlyMap<string, unknown>;
}

/** What the program's state says that the page needs. */
interface Told {
  markers: Marker[];
  pieceSec: number;
  loop: boolean;
  bpm: number;
  barBeats: number;
  mostBars: number;
  strokes: number;
  sounds: number;
  /** The names of the sounds painted with. */
  soundNames: string[];
}

/** A file of the app's table. */
interface Held {
  blob: Blob;
}

/** The slowest and fastest tempo the program has. */
const BPM_LOW = 40;
const BPM_HIGH = 240;

/** How long a change of the program's is left to settle before its state is read. */
const SETTLE_MS = 80;
/** How long sound is given to start before it is taken to be held by the browser. */
const AUDIO_MS = 4000;
/** How long the studio is given to answer a choice of film, and to take a delivery. */
const PICK_MS = 30_000;
const BRING_MS = 300_000;
const DELIVER_MS = 300_000;
/** How long a save waits for the library to say it has the piece's files before it answers without. */
const KEEP_MS = 3000;

const HELD_SOUND = 'The browser holds sound until someone presses a button on this page. Press Play once, then try again.';

/** Why there is nothing to add or download yet. */
export const NOTHING_PAINTED = 'Paint some music first';

/** The most steps one `engine.run` takes. */
const RUN_STEPS = 60;

/**
 * How long a mood waits for the search for the film's scenes before it paints on its own turns:
 * the person who pressed it wants to hear music, the agent wants an answer that already fits.
 */
const SCENES_WAIT_MS = 2000;
const AGENT_SCENES_WAIT_MS = 20_000;
/** How long what the search found stays on screen. */
const FOUND_MS = 4000;

/**
 * The markers for a film's cuts: its start, and each new shot, numbered.
 *
 * @param cuts The times the new shots start.
 * @returns The scenes.
 */
function scenesOf(cuts: readonly number[]): Marker[] {
  return [0, ...cuts].map((atSec, index) => ({ atSec: Math.round(atSec * 1000) / 1000, name: `Scene ${index + 1}` }));
}

const VIDEO_NAME = /\.(mp4|m4v|mov|webm|ogv|mkv)$/i;
const SOUND_NAME = /\.(wav|mp3|ogg|oga|flac|m4a|aac)$/i;
const PROJECT_NAME = /\.ambient$/i;
/** What a page on the stage is, and the pictures it may show. */
const PAGE_NAME = /\.html?$/i;
const PICTURE_NAME = /\.(png|jpe?g|webp|gif|avif|svg)$/i;

/** The highest true peak a finished sound has, in dB: the formats a film is posted in raise peaks, which then clip over 0. */
export const PEAK_MOST_DB = -1.5;
/** The lowest a render may be asked to be held to. */
const PEAK_LEAST_DB = -20;

/** Checks a value into a marker of the program's state. */
const isProgramMarker: Guard<{ positionSec: number; name: string }> = (value): value is { positionSec: number; name: string } =>
  isRecord(value) && isNumber(value.positionSec) && isString(value.name);

/**
 * Reads what the page needs from the program's `get_state`.
 *
 * The state tells the piece's length to four decimals, up as often as down, and the program refuses
 * a stroke or a marker a hair past the real one, so the length is its clock's.
 *
 * @param state The tool's result.
 * @param pieceSec How long the piece is, as the program's clock has it.
 * @returns It, with what the program left out at its usual value.
 * @throws Error where it is no state.
 */
export function toldOf(state: unknown, pieceSec: number): Told {
  if (!isRecord(state) || !isRecord(state.transport) || !isRecord(state.timeline)) {
    throw new Error('The program did not say what is open.');
  }
  const { transport, timeline } = state;
  const time = isRecord(transport.time) ? transport.time : {};
  const number = (value: unknown, usual: number): number => (isNumber(value) ? value : usual);
  return {
    markers: arrayOf(isProgramMarker)(transport.markers)
      ? transport.markers.map((marker) => ({ atSec: marker.positionSec, name: marker.name }))
      : [],
    pieceSec,
    loop: isBoolean(transport.loop) ? transport.loop : true,
    bpm: number(transport.bpm, 120),
    barBeats: number(time.barBeats, 4),
    mostBars: number(time.mostBars, 256),
    strokes: number(timeline.strokes, 0),
    sounds: Array.isArray(timeline.sounds) ? timeline.sounds.length : 0,
    soundNames: Array.isArray(timeline.sounds)
      ? timeline.sounds.flatMap((sound: unknown) => (isRecord(sound) && isString(sound.name) ? [sound.name] : []))
      : [],
  };
}

/**
 * Chooses the bars and tempo that make the piece as long as a film.
 *
 * Of every whole number of bars that gives a tempo the program has, the one whose tempo is
 * nearest the present one (by ratio); the program keeps tempos to hundredths.
 *
 * @param seconds The film's length.
 * @param bpm The present tempo.
 * @param barBeats Beats in a bar.
 * @param mostBars The most bars the piece can have.
 * @returns The bars and tempo, and the length they give; the nearest the program allows where it allows none.
 */
export function fitFor(seconds: number, bpm: number, barBeats: number, mostBars: number): { bars: number; bpm: number; lengthSec: number } {
  const beat = barBeats * 60;
  const length = (bars: number, tempo: number): number => (bars * beat) / tempo;
  let best: { bars: number; bpm: number; off: number } | null = null;
  for (let bars = 1; bars <= mostBars; bars += 1) {
    const tempo = Math.round(((bars * beat) / seconds) * 100) / 100;
    if (tempo >= BPM_LOW && tempo <= BPM_HIGH) {
      const off = Math.abs(Math.log(tempo / bpm));
      if (best === null || off < best.off) {
        best = { bars, bpm: tempo, off };
      }
    }
  }
  if (best === null) {
    const bars = length(1, BPM_HIGH) > seconds ? 1 : mostBars;
    const tempo = bars === 1 ? BPM_HIGH : BPM_LOW;
    return { bars, bpm: tempo, lengthSec: length(bars, tempo) };
  }
  return { bars: best.bars, bpm: best.bpm, lengthSec: length(best.bars, best.bpm) };
}

/**
 * A file's name without its ending.
 *
 * @param name The name.
 * @returns It without what follows its last dot.
 */
export function stem(name: string): string {
  return name.replace(/\.[^.]*$/, '') || name;
}

/** The last part of a path. */
function baseName(path: string): string {
  return path.slice(path.lastIndexOf('/') + 1);
}

/** The name a file brought in is given: its own, without what a path is taken apart by. */
function plainName(name: string): string {
  return baseName(name).replace(/[\\\p{Cc}]/gu, ' ').trim() || 'file';
}

/** What an import says where another file had the name already, so that the old path is not taken for this one. */
function renamed(name: string, path: string): { renamed?: string } {
  return baseName(path) === plainName(name) ? {} : { renamed: `There is another ${plainName(name)} already, which stays as it is; this file is ${path}.` };
}

/**
 * Says with an answer of the program's that the effect just turned is off: every strip's own EQ and
 * compressor are there bypassed until they are switched on, and turning one changes nothing heard.
 */
function noted(method: string, params: Record<string, unknown>, answer: unknown): unknown {
  const effects: unknown[] = isRecord(answer) && Array.isArray(answer.effects) ? answer.effects : [];
  const effect = effects.find((one) => isRecord(one) && one.index === params.index);
  if (method !== 'update_effect' || params.bypass !== undefined || !isRecord(answer) || !isRecord(effect) || effect.bypass !== true) {
    return answer;
  }
  return { ...answer, note: `${String(effect.name)} is off, so nothing of this is heard yet: the same call with "bypass": false switches it on.` };
}

/**
 * Words what went wrong: the program's errors are of its own window, so they are read by their
 * message rather than by what they are an instance of.
 *
 * @param failure What was thrown.
 * @returns Its message.
 */
export function wordsOf(failure: unknown): string {
  return isRecord(failure) && isString(failure.message) ? failure.message : String(failure);
}

/** Waits for a promise no longer than a limit. */
async function within<T>(work: Promise<T>, milliseconds: number, slow: string): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const limit = new Promise<never>((_, reject) => {
    timer = setTimeout(() => {
      reject(new Error(slow));
    }, milliseconds);
  });
  try {
    return await Promise.race([work, limit]);
  } finally {
    clearTimeout(timer);
  }
}

/** The Score Room. */
export class Room {
  private readonly files = new Map<string, Held>();
  private film: LoadedFilm | null = null;
  /** The film the saved piece names, kept while it cannot be shown so a save does not forget it. */
  private wantedFilm: string | null = null;
  private level = FILM_LEVEL;
  private told: Told = { markers: [], pieceSec: 0, loop: true, bpm: 120, barBeats: 4, mostBars: 256, strokes: 0, sounds: 0, soundNames: [] };
  private delivery: Delivery = { state: 'idle', words: '' };
  private bringing: string | null = null;
  private notice: string | null = null;
  private document: { name: string; path: string | null } = { name: 'Untitled.ambient', path: null };
  private savedKey = '';
  private lastKey = '';
  private revision = 0;
  private dirty = false;
  /** While above zero, what changes is the work of opening, not the person's. */
  private opening = 0;
  private queue: Promise<unknown> = Promise.resolve();
  private settle: ReturnType<typeof setTimeout> | undefined;
  private readonly listeners = new Set<() => void>();
  private choosing: ((answer: Extract<StudioMessage, { kind: 'choices' }>) => void) | null = null;
  private brought: ((answer: { name: string | null; error: string | null }) => void) | null = null;
  private delivered: ((error: string | null) => void) | null = null;
  private painting: string | null = null;
  /** The search for the scenes of the film last put on; `cuts` is `null` where it could not be read. */
  private search: { film: LoadedFilm; cuts: Promise<number[] | null>; stop: AbortController } | null = null;
  private finding: string | null = null;
  private findingTimer: ReturnType<typeof setTimeout> | undefined;
  /** The markers as a search last put them, so another film's search may replace them. */
  private searched: string | null = null;
  /** The sounds moods made, each with what it was made as. */
  private readonly made = new Map<number, string>();
  /** The piece as it stood before the last mood, and the program's revision once that was painted. */
  private before: (Before & { revision: string }) | null = null;
  /** Which piece is on the field ({@link ScoreRoomApp.piece}), and what its finished sound is held to, or `null`. */
  private piece = 0;
  private truePeak: number | null = PEAK_MOST_DB;
  /** What the saved piece keeps for parts this page does not have. */
  private strange: Record<string, unknown> = {};
  private loose: Loose | null = null;
  private offered = false;
  private readonly parts: Part[] = [];
  /** Those made when they are first asked for ({@link addLate}). */
  private readonly later: { begins: readonly string[]; part: () => Promise<Pick<Part, 'name' | 'commands' | 'answer'>> }[] = [];
  /** The last render of the finished sound, what the piece was then, and what it was held to. */
  private rendered: (Finished & { revision: string; name: string; most: number | null }) | null = null;
  /** Where a part asked to be played ends, or `null`. */
  stopAt: number | null = null;

  private readonly app: ScoreRoomApp;
  private readonly screening: Screening;
  private readonly outside: Outside;
  /** What was done to the piece, in order. */
  private readonly history: History;
  /** The files the studio is to keep. */
  private readonly keeps = new Keeps((name) => {
    this.outside.post({ type: `${APP}:add`, name });
  });

  /**
   * @param app The program.
   * @param screening The film's player.
   * @param outside The way out.
   */
  constructor(app: ScoreRoomApp, screening: Screening, outside: Outside) {
    this.app = app;
    this.screening = screening;
    this.outside = outside;
    this.history = new History(
      () => app.edit(),
      async (way) => {
        const answer = await this.tool(way);
        return isRecord(answer) ? answer : {};
      },
    );
    screening.setLevel(this.level);
    try {
      const kept: unknown = JSON.parse(outside.memory.read() ?? '[]');
      for (const entry of Array.isArray(kept) ? kept : []) {
        if (Array.isArray(entry) && isNumber(entry[0]) && isString(entry[1])) {
          this.made.set(entry[0], entry[1]);
        }
      }
    } catch {
      // Nothing to forget is known.
    }
  }

  /** What the room lends its parts. */
  private readonly hands: Hands = {
    tool: (name, args) => this.tool(name, args),
    sound: (file) => this.app.addSound(file),
    serial: (work) => this.serial(work),
    refresh: () => this.refresh(),
    piece: () => this.told,
    film: () => this.film,
    still: async (atSec) => {
      const { film } = this;
      return film === null ? null : new Blob([(await this.screening.frame(Math.min(Math.max(atSec, 0), film.seconds))).png], { type: 'image/png' });
    },
    revision: () => this.soundRevision(),
    edit: () => this.app.edit(),
    note: (change, from) => {
      this.history.note(change, from);
    },
    read: (path) => this.readFile(path),
    put: (path, file) => {
      this.put(path, file);
    },
    place: async (name, file) => {
      const path = await this.place(name, file);
      const fresh = !this.files.has(path);
      if (fresh) {
        this.put(path, file);
      }
      return { path, fresh };
    },
    finished: (name) => this.sound(name),
    scoreName: () => this.scoreName(),
    bring: async (tag) => {
      const { name, error } = await this.fetched(tag);
      if (error !== null || name === null) {
        throw new Error(error ?? `The library has no file under ${tag}.`);
      }
      return `/files/${name}`;
    },
    offer: (name) => {
      this.offerFile(name);
    },
    changed: () => {
      this.mark();
    },
  };

  /** Has the studio keep a file, once a saved piece uses it; a page opened by itself has no library. */
  private offerFile(name: string): void {
    if (this.outside.hosted) {
      this.keeps.want(name);
    }
  }

  /**
   * Adds a part.
   *
   * @param make Makes it of what the room lends it.
   * @returns The part.
   */
  add<P extends Part>(make: (hands: Hands) => P): P {
    const part = make(this.hands);
    this.parts.push(part);
    return part;
  }

  /**
   * Adds a part of commands alone, which keeps nothing with the piece and does nothing to its sound:
   * it is made the first time one of them is asked for, or all the commands are listed.
   *
   * @param begins What its commands' names begin with.
   * @param make Loads and makes it of what the room lends it.
   */
  addLate(begins: readonly string[], make: (hands: Hands) => Promise<Pick<Part, 'name' | 'commands' | 'answer'>>): void {
    this.later.push({ begins, part: late(() => make(this.hands)) });
  }

  /** What the parts do to the finished sound. */
  private finishings(): Finishing[] {
    return this.parts.flatMap((part) => part.finishing?.() ?? []);
  }

  /** What tells one state of the finished sound from another. */
  private soundRevision(): string {
    return JSON.stringify([this.app.revision(), this.told.markers, this.film?.seconds ?? null, this.finishings().map(({ key }) => key)]);
  }

  /** Empties the field and starts following the program. */
  async start(): Promise<void> {
    await this.app.newSession();
    this.onField();
    this.app.onFiles((files) => {
      for (const file of files) {
        this.takeFile(file);
      }
    });
    this.app.onChange(() => {
      this.history.look();
      this.changed();
    });
    await this.refresh();
    this.savedKey = this.key();
    this.lastKey = this.savedKey;
  }

  /**
   * Follows the room.
   *
   * @param listener Called whenever what {@link view} gives changed.
   * @returns What stops following.
   */
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /** What the page draws now. */
  view(): RoomView {
    return {
      film: this.film,
      level: this.level,
      markers: this.told.markers,
      pieceSec: this.told.pieceSec,
      loop: this.told.loop,
      delivery: this.delivery,
      bringing: this.bringing,
      notice: this.notice,
      dirty: this.dirty,
      painted: this.told.strokes > 0,
      painting: this.painting,
      undo: this.untouched(),
      finding: this.finding,
      offer: this.offered && this.told.strokes > 0,
    };
  }

  /** Where the music stands. */
  clock(): ReturnType<ScoreRoomApp['clock']> {
    return this.app.clock();
  }

  /**
   * Says something to the person.
   *
   * @param words What, or `null` to say nothing.
   */
  say(words: string | null): void {
    this.notice = words;
    this.emit();
  }

  private emit(): void {
    for (const listener of this.listeners) {
      listener();
    }
  }

  /** Runs one piece of work after those asked before it. */
  private serial<T>(work: () => Promise<T>): Promise<T> {
    const next = this.queue.then(work, work);
    this.queue = next.catch(() => undefined);
    return next;
  }

  /**
   * Runs one of the program's tools.
   *
   * @param name The tool.
   * @param args Its arguments.
   * @returns Its result.
   * @throws Error with the program's words where it refuses.
   */
  private async tool(name: string, args: unknown = {}): Promise<unknown> {
    const reply = await this.app.call(name, args);
    this.follow();
    this.history.look();
    if (!reply.ok) {
      throw new Error(reply.error);
    }
    return reply.result;
  }

  /**
   * Sees to a piece that took the field's place without this page's doing, as the program's own New and
   * its `new_session` put one there: it begins without what belonged to the one before.
   */
  private follow(): void {
    const piece = this.app.piece();
    if (piece !== this.piece) {
      this.onField();
      this.begin();
    }
  }

  /** Takes note of the piece now on the field, whose history is its own. */
  private onField(): void {
    this.piece = this.app.piece();
    this.history.clear();
  }

  /** Forgets what belonged to the piece before, where an empty one takes its place. */
  private begin(): void {
    this.truePeak = PEAK_MOST_DB;
    this.history.clear();
    for (const part of this.parts) {
      part.begin?.();
    }
  }

  /** The piece as it stands, to open again. */
  private async asIs(): Promise<Before> {
    const parts = this.parts.filter((part) => part.begin !== undefined).map((part): [string, unknown] => [part.name, part.saved?.()]);
    return { bytes: (await this.app.saveSession(this.document.name)).bytes, truePeak: this.truePeak, parts: new Map(parts) };
  }

  /** Opens the piece as it stood. */
  private async backTo({ bytes, truePeak, parts }: Before): Promise<void> {
    await this.app.openSession({ name: this.document.name, bytes });
    this.onField();
    this.truePeak = truePeak;
    for (const part of this.parts) {
      if (parts.has(part.name)) {
        await part.restore?.(parts.get(part.name));
      }
    }
  }

  /** What tells one state of the piece and its film from another. */
  private key(): string {
    return JSON.stringify([this.app.revision(), this.told.markers, this.film?.name ?? this.wantedFilm, this.level, this.truePeak, this.keeping()]);
  }

  /** What the parts want saved with the piece, by part, or `undefined` for nothing. */
  private keeping(): Record<string, unknown> | undefined {
    const kept = this.parts.flatMap((part): [string, unknown][] => {
      const value = part.saved?.();
      return value === undefined ? [] : [[part.name, value]];
    });
    const all = [...Object.entries(this.strange), ...kept];
    return all.length === 0 ? undefined : Object.fromEntries(all);
  }

  /** Reads the program's state anew, and tells the studio of a change of what is saved. */
  async refresh(): Promise<void> {
    const state = await this.tool('get_state');
    this.told = toldOf(state, this.app.clock().lengthSec);
    this.mark();
  }

  private mark(): void {
    const key = this.key();
    const changed = key !== this.lastKey;
    if (changed) {
      this.lastKey = key;
      this.revision += 1;
    }
    if (this.opening === 0 && this.savedKey !== '') {
      const dirty = key !== this.savedKey;
      if (dirty !== this.dirty || (dirty && changed)) {
        this.dirty = dirty;
        this.outside.post({ type: `${APP}:dirty`, dirty });
      }
    }
    this.emit();
  }

  /** Takes in that the program changed, started, stopped, or was moved. */
  private changed(): void {
    clearTimeout(this.settle);
    this.settle = setTimeout(() => {
      this.refresh().catch(() => {
        // Read again at the next change; a program that stopped says so to the page itself.
      });
    }, SETTLE_MS);
  }

  /** The names and sizes of the files, as the studio lists them. */
  listFiles(): { path: string; size: number }[] {
    return [...this.files].map(([path, held]) => ({ path, size: held.blob.size }));
  }

  /**
   * Reads a file of the table.
   *
   * @param path Its path, or its name.
   * @returns The file.
   * @throws Error where there is none, naming what there is.
   */
  async readFile(path: string): Promise<Uint8Array<ArrayBuffer>> {
    const held = this.files.get(path) ?? [...this.files].find(([known]) => baseName(known) === path)?.[1];
    if (held === undefined) {
      throw new Error(`There is no file at ${path}. There is: ${[...this.files.keys()].join(', ') || 'nothing yet'}.`);
    }
    return new Uint8Array(await held.blob.arrayBuffer());
  }

  private put(path: string, blob: Blob): void {
    this.files.set(path, { blob });
  }

  /**
   * A name in `/files/` for a sound, a film, or a picture brought in: its own, or numbered where another file has it.
   *
   * @param name The file's name.
   * @param blob The file.
   * @returns The path; that of the same file where it is already there.
   */
  private async place(name: string, blob: Blob): Promise<string> {
    const plain = plainName(name);
    const dot = plain.lastIndexOf('.');
    const [head, ending] = dot > 0 ? [plain.slice(0, dot), plain.slice(dot)] : [plain, ''];
    const bytes = new Uint8Array(await blob.arrayBuffer());
    for (let number = 1; ; number += 1) {
      const path = `/files/${number === 1 ? plain : `${head}-${number}${ending}`}`;
      const there = this.files.get(path)?.blob;
      if (there === undefined) {
        return path;
      }
      if (there.size === blob.size) {
        const other = new Uint8Array(await there.arrayBuffer());
        if (other.every((byte, index) => byte === bytes[index])) {
          return path;
        }
      }
    }
  }

  /**
   * Takes a file in: a video becomes the film, a sound is added to paint with, a project opens, and
   * a web page or a picture waits in the file table for the stage.
   *
   * @param name The file's name.
   * @param blob The file.
   * @param chosen Whether someone chose it now, which fits an empty piece to a film.
   * @returns What it became.
   * @throws Error where the file is none of these, or cannot be read.
   */
  private async take(name: string, blob: Blob, chosen: boolean): Promise<{ path: string; item: Record<string, unknown> }> {
    if (PROJECT_NAME.test(name)) {
      await this.openProject(name, new Uint8Array(await blob.arrayBuffer()));
      return { path: `/projects/${baseName(name)}`, item: { kind: 'project', name: baseName(name) } };
    }
    if (PAGE_NAME.test(name)) {
      // A page brought in again is the same page, worked on: its path stays, and shows it as it is now.
      const path = `/files/${plainName(name)}`;
      const replaced = this.files.has(path);
      this.put(path, blob);
      return { path, item: { kind: 'page', name: baseName(path), ...(replaced ? { replaced: true, next: `stage.open {"path": "${path}"} shows it as it is now.` } : {}) } };
    }
    if (PICTURE_NAME.test(name)) {
      const path = await this.place(name, blob);
      this.put(path, blob);
      return { path, item: { kind: 'image', name: baseName(path), ...renamed(name, path) } };
    }
    const video = blob.type.startsWith('video/') || (VIDEO_NAME.test(name) && !blob.type.startsWith('audio/'));
    const sound = blob.type.startsWith('audio/') || SOUND_NAME.test(name);
    if (!video && !sound) {
      throw new Error(`${name} is not a video, a sound, a web page, a picture, or a Score Room project.`);
    }
    const path = await this.place(name, blob);
    const file = baseName(path);
    if (video) {
      const info = await this.screening.load(blob);
      // Listed once it is on screen, which is when the studio takes it as given.
      this.put(path, blob);
      this.film = { name: file, ...info };
      this.wantedFilm = file;
      this.stopAt = null;
      this.delivery = { state: 'idle', words: '' };
      if (chosen) {
        await this.refresh();
        if (this.told.strokes === 0) {
          await this.fitNow();
        }
      }
      this.mark();
      this.look();
      return { path, item: { kind: 'video', name: file, ...info, ...renamed(name, path) } };
    }
    const added = await this.app.addSound({ name: file, bytes: new Uint8Array(await blob.arrayBuffer()) });
    this.put(path, blob);
    await this.refresh();
    return { path, item: { kind: 'sound', ...added, ...renamed(name, path) } };
  }

  /**
   * Imports a file by its address, as `engine_import` hands one.
   *
   * @param url The address.
   * @param name The file's name.
   * @returns The paths it took, what each became, and what went wrong.
   */
  importUrl(url: string, name: string): Promise<{ paths: string[]; items: Record<string, unknown>[]; errors: string[] }> {
    return this.serial(async () => {
      try {
        this.bringing = name;
        this.emit();
        const response = await fetch(url);
        if (!response.ok) {
          throw new Error(`The library answered ${response.status}.`);
        }
        const taken = await this.take(name, await response.blob(), true);
        this.keeps.has(baseName(taken.path));
        return { paths: [taken.path], items: [taken.item], errors: [] };
      } catch (failure) {
        this.say(`${name} could not be brought in: ${wordsOf(failure)}`);
        return { paths: [], items: [], errors: [wordsOf(failure)] };
      } finally {
        this.bringing = null;
        this.emit();
      }
    });
  }

  /**
   * Takes a film from the person's own computer, and offers it to the studio to keep.
   *
   * @param file The file.
   */
  addFromDevice(file: File): Promise<void> {
    return this.serial(async () => {
      try {
        this.bringing = file.name;
        this.emit();
        const taken = await this.take(file.name, file, true);
        this.say(null);
        const kept = baseName(taken.path);
        this.offerFile(kept);
        this.keeps.ask([kept]);
      } catch (failure) {
        this.say(`That file could not be opened as a film: ${wordsOf(failure)}`);
      } finally {
        this.bringing = null;
        this.emit();
      }
    });
  }

  /**
   * Opens a file the studio hands the page (`<id>:open`): a project, or media restored or given.
   *
   * @param name The file's name.
   * @param bytes The file.
   */
  open(name: string, bytes: ArrayBuffer | Uint8Array<ArrayBuffer>): Promise<void> {
    return this.serial(async () => {
      try {
        const data = new Uint8Array(bytes);
        if (PROJECT_NAME.test(name)) {
          await this.openProject(name, data);
        } else {
          this.opening += 1;
          try {
            await this.take(name, new Blob([data]), false);
          } finally {
            this.opening -= 1;
          }
        }
      } catch (failure) {
        this.say(`${name} could not be opened: ${wordsOf(failure)}`);
        // Listed all the same, so the studio does not wait for it and go on to fail the whole room.
        this.put(`/files/${baseName(name)}`, new Blob([new Uint8Array(bytes)]));
      }
    });
  }

  private async openProject(name: string, bytes: Uint8Array<ArrayBuffer>): Promise<void> {
    const file = baseName(name);
    this.opening += 1;
    try {
      await this.app.openSession({ name: file, bytes });
      this.onField();
      const stamp = stampOf(bytes);
      this.truePeak = stamp?.truePeak ?? null;
      this.strange = Object.fromEntries(Object.entries(stamp?.parts ?? {}).filter(([name]) => !this.parts.some((part) => part.name === name)));
      if (stamp !== null) {
        this.level = stamp.level;
        this.screening.setLevel(stamp.level);
        this.wantedFilm = stamp.film;
        if (stamp.film === null) {
          this.unload();
        } else if (this.film?.name !== stamp.film) {
          const held = this.files.get(`/files/${stamp.film}`);
          if (held === undefined) {
            this.unload();
            this.wantedFilm = stamp.film;
            this.notice = 'The film for this piece is no longer in the library. Choose a film to go on.';
          } else {
            this.film = { name: stamp.film, ...(await this.screening.load(held.blob)) };
            this.look();
          }
        }
      }
      this.before = null;
      for (const part of this.parts) {
        await part.restore?.(stamp?.parts?.[part.name]).catch((failure: unknown) => {
          this.notice = `The picture for this piece could not be shown: ${wordsOf(failure)}`;
        });
      }
      await this.refresh();
      this.document = { name: file, path: null };
      this.put(`/projects/${file}`, new Blob([bytes]));
      this.savedKey = this.key();
      this.lastKey = this.savedKey;
      if (this.dirty) {
        this.dirty = false;
        this.outside.post({ type: `${APP}:dirty`, dirty: false });
      }
    } finally {
      this.opening -= 1;
      this.emit();
    }
  }

  /** Starts looking for the scenes of the film on screen, once for each film put on. */
  private look(): void {
    const film = this.film;
    if (film === null || this.search?.film === film) {
      return;
    }
    this.search?.stop.abort();
    const stop = new AbortController();
    const cuts = this.screening.cuts(film.seconds, stop.signal).catch(() => null);
    this.search = { film, cuts, stop };
    clearTimeout(this.findingTimer);
    this.dropFit();
    this.finding = 'Finding the scenes…';
    this.emit();
    // What was marked for the film before says nothing of this one.
    void this.serial(async () => {
      await this.refresh();
      if (this.told.markers.length > 0 && JSON.stringify(this.told.markers) === this.searched) {
        await this.setMarkers([]);
        await this.refresh();
      }
    }).catch(() => {
      // The search replaces them when it is done.
    });
    void cuts
      .then((times) => (this.film === film ? this.serial(() => this.putScenes(film, times)) : undefined))
      .catch((failure: unknown) => {
        this.finding = null;
        this.say(`The scenes could not be marked: ${wordsOf(failure)}`);
      });
  }

  /**
   * Marks what a search found, unless someone marked the piece meanwhile, and sees to a mood that
   * was painted without it: fitted at once where the piece is still as the mood left it and nothing
   * plays, else only offered, so nothing changes under someone listening or working.
   */
  private async putScenes(film: LoadedFilm, cuts: number[] | null): Promise<void> {
    if (this.film !== film) {
      return;
    }
    this.finding = null;
    await this.refresh();
    const loose = this.loose?.film === film && cuts !== null && cuts.length > 0 ? this.loose : null;
    this.loose = loose;
    const there = JSON.stringify(this.told.markers);
    if (cuts === null || (this.told.markers.length > 0 && there !== this.searched)) {
      if (loose !== null && cuts !== null) {
        loose.scenes = scenesOf(cuts).filter((scene) => scene.atSec <= this.told.pieceSec);
        this.offer(loose.scenes.length);
      }
      this.emit();
      return;
    }
    const undoable = this.untouched();
    let scenes = cuts.length === 0 ? [] : scenesOf(cuts);
    if (scenes.length > 0 && this.told.strokes === 0 && film.seconds > this.told.pieceSec + 0.05) {
      await this.fitNow();
    }
    scenes = scenes.filter((scene) => scene.atSec <= this.told.pieceSec);
    if (scenes.length > 0 || this.told.markers.length > 0) {
      await this.setMarkers(scenes);
      await this.refresh();
      this.searched = JSON.stringify(this.told.markers);
      if (undoable && this.before !== null) {
        this.before.revision = this.app.revision();
      }
    }
    if (loose !== null) {
      loose.scenes = scenes;
      if (!undoable || this.app.clock().playing) {
        this.offer(scenes.length);
        this.emit();
        return;
      }
      await this.refit(loose);
    }
    this.found(scenes.length);
    this.emit();
  }

  /** Whether the piece is as the last mood left it. */
  private untouched(): boolean {
    return this.before !== null && this.before.revision === this.app.revision();
  }

  /** Says for a moment how many scenes were found. */
  private found(scenes: number): void {
    this.finding = scenes > 0 ? `Found ${scenes} scenes` : null;
    this.findingTimer = setTimeout(() => {
      this.finding = null;
      this.emit();
    }, FOUND_MS);
  }

  /** Offers to fit the music, for as long as it takes someone to answer. */
  private offer(scenes: number): void {
    this.finding = `Found ${scenes} scenes`;
    this.offered = true;
  }

  /** Forgets a mood that waits to be fitted, and the offer to. */
  private dropFit(): void {
    if (this.offered) {
      this.finding = null;
    }
    this.loose = null;
    this.offered = false;
  }

  /**
   * Moves the strokes from a mood's own turns to the film's scenes, in one step of the program's.
   * Undo still goes to the piece before the mood where nobody had touched it.
   */
  private async refit(loose: Loose): Promise<void> {
    const untouched = this.untouched();
    if (JSON.stringify(this.told.markers) !== this.searched) {
      await this.setMarkers(loose.scenes);
      await this.refresh();
      this.searched = JSON.stringify(this.told.markers);
    }
    const map = timeMap(
      loose.turns,
      loose.scenes.map((scene) => scene.atSec),
      loose.mood.seconds,
      Math.min(loose.film.seconds, this.told.pieceSec),
    );
    const listed = await this.tool('list_strokes');
    const strokes: unknown[] = isRecord(listed) && Array.isArray(listed.strokes) ? listed.strokes : [];
    const updates = refitted(strokes, loose.turns, loose.map, map, loose.mood.seconds, landings(loose.mood));
    if (updates.length > 0) {
      await this.tool('update_strokes', { updates, snap: false });
    }
    await this.refresh();
    if (untouched && this.before !== null) {
      this.before.revision = this.app.revision();
    }
    this.dropFit();
  }

  /** Fits the last mood to the film's scenes, as offered. */
  fitScenes(): Promise<void> {
    return this.serial(async () => {
      if (this.loose === null || !this.offered) {
        return;
      }
      await this.refresh();
      await this.refit(this.loose);
      this.emit();
    });
  }

  /**
   * The film's scenes, found from its picture (`film.scenes.find`).
   *
   * @param mark Whether to put them on, in place of the markers there are.
   * @returns The scenes, and the markers where they were put on.
   * @throws Error where there is no film, or it cannot be read.
   */
  private async findScenes(mark: boolean): Promise<{ scenes: Marker[]; markers?: Marker[] }> {
    this.needFilm();
    this.look();
    const cuts = await this.search?.cuts;
    if (cuts === null || cuts === undefined) {
      throw new Error('The scenes could not be read from this film.');
    }
    const scenes = scenesOf(cuts);
    if (!mark) {
      return { scenes };
    }
    const { markers } = await this.scenes(scenes);
    this.searched = JSON.stringify(markers);
    return { scenes, markers };
  }

  private unload(): void {
    this.search?.stop.abort();
    this.search = null;
    this.dropFit();
    this.finding = null;
    this.screening.clear();
    this.film = null;
    this.stopAt = null;
  }

  /** Takes the film off the page; the piece stays. */
  clearFilm(): Promise<void> {
    return this.serial(() => {
      this.unload();
      this.wantedFilm = null;
      this.mark();
      return Promise.resolve();
    });
  }

  /**
   * Sets how loud the film's own sound is.
   *
   * @param level 0 to 1.
   */
  setLevel(level: number): void {
    this.level = Math.min(1, Math.max(0, level));
    this.screening.setLevel(this.level);
    this.mark();
  }

  /** Makes the piece as long as the film. */
  fit(): Promise<{ bars: number; bpm: number; lengthSec: number; filmSec: number }> {
    return this.serial(() => this.fitNow());
  }

  private async fitNow(): Promise<{ bars: number; bpm: number; lengthSec: number; filmSec: number }> {
    const film = this.needFilm();
    return { ...(await this.lengthen(film.seconds)), filmSec: film.seconds };
  }

  /** Makes the piece a length, to play once. */
  private async lengthen(seconds: number): Promise<{ bars: number; bpm: number; lengthSec: number }> {
    await this.refresh();
    const found = fitFor(seconds, this.told.bpm, this.told.barBeats, this.told.mostBars);
    await this.tool('set_tempo', { bpm: found.bpm });
    await this.tool('set_length', { bars: found.bars });
    await this.tool('set_loop', { enabled: false });
    await this.refresh();
    return found;
  }

  private needFilm(): LoadedFilm {
    if (this.film === null) {
      throw new Error('There is no film on screen. Bring one in first.');
    }
    return this.film;
  }

  /**
   * Replaces the scene markers.
   *
   * @param scenes The scenes.
   * @returns The markers as they stand, and the scenes that did not fit in the piece.
   */
  scenes(scenes: readonly Marker[]): Promise<{ markers: Marker[]; skipped: Marker[] }> {
    return this.serial(async () => {
      await this.refresh();
      const skipped = scenes.filter((scene) => scene.atSec > this.told.pieceSec);
      await this.setMarkers(scenes.filter((scene) => scene.atSec <= this.told.pieceSec));
      await this.refresh();
      return { markers: this.told.markers, skipped };
    });
  }

  /** Puts these scene markers in place of those there are. */
  private async setMarkers(scenes: readonly Marker[]): Promise<void> {
    await this.refresh();
    if (this.told.markers.length > 0) {
      await this.tool('remove_marker', { all: true });
    }
    for (const scene of [...scenes].sort((one, other) => one.atSec - other.atSec)) {
      await this.tool('set_marker', { positionSec: scene.atSec, name: scene.name.slice(0, 24) });
    }
  }

  /** Adds a scene marker where the playhead stands. */
  addMarker(): Promise<void> {
    return this.serial(async () => {
      const atSec = this.app.clock().positionSec;
      await this.tool('set_marker', { positionSec: atSec, name: `Scene ${this.told.markers.length + 1}` });
      await this.refresh();
    });
  }

  /**
   * Paints a mood over the whole film, or over the mood's own length where there is no film.
   *
   * @param id The mood.
   * @param scenes The film's scenes to mark and follow, or `null` to follow the marks there are.
   * @param replace Whether to paint over what is painted.
   * @returns The sounds made, the strokes painted, and the piece's length.
   * @throws Error where there is no such mood, something is painted and `replace` is not set, or a step fails.
   */
  paint(
    id: string,
    scenes: readonly Marker[] | null,
    replace: boolean,
    waitMs: number = SCENES_WAIT_MS,
  ): Promise<{ mood: string; sounds: { soundId: unknown; name: string }[]; strokes: number; seconds: number }> {
    return this.serial(async () => {
      const moods = await allMoods();
      const mood = moods.find((one) => one.id === id);
      if (mood === undefined) {
        throw new Error(`There is no mood ${id}. There are: ${moods.map((one) => one.id).join(', ')}.`);
      }
      await this.refresh();
      const over = this.told.strokes > 0;
      if (over && !replace) {
        throw new Error('Something is painted already: give replace: true to paint over it.');
      }
      const film = this.film;
      const say = (words: string): void => {
        this.painting = `Painting your music… ${words}`;
        this.emit();
      };
      this.dropFit();
      let found: Marker[] | null = null;
      let early = false;
      if (scenes === null && film !== null && this.search?.film === film && (this.told.markers.length === 0 || JSON.stringify(this.told.markers) === this.searched)) {
        say('finding the scenes');
        const waited = await within(this.search.cuts, waitMs, 'Still looking.').then(
          (times) => ({ times }),
          () => null,
        );
        early = waited === null;
        const cuts = waited?.times ?? null;
        await this.refresh();
        found = cuts !== null && cuts.length > 0 && (this.told.markers.length === 0 || JSON.stringify(this.told.markers) === this.searched) ? scenesOf(cuts) : null;
      }
      const before = await this.asIs();
      const marks = [...(scenes ?? found ?? this.told.markers)];
      const sounds: { soundId: unknown; name: string }[] = [];
      this.truePeak = PEAK_MOST_DB;
      try {
        say('getting ready');
        if (over) {
          await this.app.newSession();
          this.onField();
        }
        if (over || replace) {
          this.begin();
        }
        const names = new Map<string, unknown>();
        const first = mood.steps.findIndex((step) => step.call === 'add_strokes');
        const making = mood.steps.filter((step) => step.call === 'create_sound').length;
        const run = (steps: readonly Step[]): Promise<unknown[]> =>
          runSteps(
            steps,
            async (name, args) => {
              const result = await this.tool(name, args);
              if (name === 'create_sound' && isRecord(result)) {
                sounds.push({ soundId: result.soundId, name: String(args.name) });
                if (isNumber(result.soundId)) {
                  await this.remember(result.soundId);
                }
                say(`made ${sounds.length} of ${making} sounds`);
              }
              return result;
            },
            names,
            (step) => step.call === 'create_sound',
          );
        const cut = first === -1 ? mood.steps.length : first;
        await run(mood.steps.slice(0, cut));
        say('painting');
        await this.lengthen(film?.seconds ?? mood.seconds);
        const length = this.told.pieceSec;
        if (scenes !== null || found !== null || over) {
          await this.setMarkers(marks.filter((mark) => mark.atSec <= length));
          if (found !== null) {
            await this.refresh();
            this.searched = JSON.stringify(this.told.markers);
          }
        }
        const map = timeMap(
          mood.scenes.map((scene) => scene.atSec),
          marks.map((mark) => mark.atSec),
          mood.seconds,
          // The fitted piece can be a hair short of the film, the tempo being kept to hundredths.
          Math.min(film?.seconds ?? length, length),
        );
        await run(mood.steps.slice(cut).map((step) => (step.call === 'add_strokes' ? { ...step, args: retimed(step.args, map) } : step)));
        if (early && film !== null) {
          this.loose = { film, mood, turns: mood.scenes.map((scene) => scene.atSec), map, scenes: [] };
        }
      } catch (failure) {
        await this.backTo(before);
        await this.forget(new Set());
        await this.refresh();
        throw failure;
      } finally {
        this.painting = null;
        this.emit();
      }
      await this.forget(new Set(sounds.map((sound) => sound.soundId)));
      await this.refresh();
      this.before = { ...before, revision: this.app.revision() };
      this.delivery = { state: 'idle', words: '' };
      this.emit();
      return { mood: mood.id, sounds, strokes: this.told.strokes, seconds: this.told.pieceSec };
    });
  }

  /** Brings back the piece as it stood before the last mood, or before what the page did to it since. */
  undo(): Promise<void> {
    return this.serial(async () => {
      if (this.before === null || (await this.history.undoOwn()) !== null) {
        return;
      }
      await this.backTo(this.before);
      this.before = null;
      this.dropFit();
      await this.forget(new Set());
      await this.refresh();
    });
  }

  /**
   * Takes back the last changes of the piece, or does them again, in the order they were made, the
   * program's and the page's ({@link History}).
   *
   * @param way Which.
   * @param steps How many.
   * @returns How many were, and what the program and the parts say of it.
   * @throws Error with the program's words where there was nothing to take back.
   */
  private step(way: 'undo' | 'redo', steps: number): Promise<Record<string, unknown>> {
    return this.serial(async () => {
      let said: Record<string, unknown> = {};
      let count = 0;
      while (count < steps) {
        try {
          said = { ...said, ...(await this.history[way]()) };
        } catch (failure) {
          if (count === 0) {
            throw failure;
          }
          break;
        }
        count += 1;
      }
      await this.refresh();
      return { ...said, [way === 'undo' ? 'undone' : 'redone']: count, strokes: this.told.strokes };
    });
  }

  /** What a made sound is, to tell whether anyone has changed it since. */
  private async recipe(soundId: number): Promise<{ print: string; strokes: number }> {
    const sound = await this.tool('get_sound', { soundId });
    if (!isRecord(sound)) {
      throw new Error('The program did not say what that sound is.');
    }
    return { print: JSON.stringify([sound.name, sound.description, sound.recipe]), strokes: isNumber(sound.strokes) ? sound.strokes : 1 };
  }

  private async remember(soundId: number): Promise<void> {
    const sound = await this.recipe(soundId).catch(() => null);
    if (sound !== null) {
      this.made.set(soundId, sound.print);
      this.outside.memory.write(JSON.stringify([...this.made]));
    }
  }

  /**
   * Takes out of "Made" the sounds moods made that nothing painted uses and nobody changed.
   *
   * @param keep The sounds not to look at.
   */
  private async forget(keep: ReadonlySet<unknown>): Promise<void> {
    for (const [soundId, print] of [...this.made]) {
      if (keep.has(soundId)) {
        continue;
      }
      try {
        const sound = await this.recipe(soundId);
        if (sound.print !== print || sound.strokes > 0) {
          continue;
        }
        await this.tool('delete_sound', { soundId });
      } catch {
        // Gone already.
      }
      this.made.delete(soundId);
    }
    this.outside.memory.write(JSON.stringify([...this.made]));
  }

  /**
   * Has the browser allow sound, which it does only while a press is fresh: painting outlasts that.
   */
  async wake(): Promise<void> {
    await this.audio().catch(() => {
      // Play says what holds the sound, if it still does when the painting is done.
    });
  }

  /**
   * Has the sound of the program and the film allowed to play.
   *
   * @throws Error where the browser holds it until a press.
   */
  private async audio(): Promise<void> {
    if (this.app.audio() !== 'live') {
      await within(this.tool('start_audio'), AUDIO_MS, HELD_SOUND);
    }
    if (this.app.audio() === 'held') {
      throw new Error(HELD_SOUND);
    }
  }

  /** Where film and music end together: the film's end, else the piece's. */
  endSec(): number {
    return Math.min(this.film?.seconds ?? Infinity, this.app.clock().lengthSec || Infinity);
  }

  /** Plays from where the playhead stands, or from the start where it stands at the end. */
  async play(): Promise<void> {
    await this.audio();
    this.stopAt = null;
    if (this.app.clock().positionSec >= this.endSec() - 0.05) {
      await this.tool('seek', { positionSec: 0 });
    }
    await this.tool('set_transport', { state: 'playing', from: 'here' });
    this.emit();
  }

  /** Stops, keeping the place. */
  async pause(): Promise<void> {
    this.stopAt = null;
    await this.tool('set_transport', { state: 'paused' });
    this.emit();
  }

  /** Plays where stopped, stops where playing. */
  toggle(): Promise<void> {
    return this.app.clock().playing ? this.pause() : this.play();
  }

  /**
   * Moves the playhead.
   *
   * @param atSec Where to.
   */
  async seek(atSec: number): Promise<void> {
    await this.audio();
    const length = this.app.clock().lengthSec;
    await this.tool('seek', { positionSec: Math.min(Math.max(atSec, 0), Math.max(0, length - 0.001)) });
    this.emit();
  }

  /**
   * Plays a part with the film.
   *
   * @param fromSec Where from.
   * @param toSec Where to stop, or `null` for the end.
   */
  async playRange(fromSec: number, toSec: number | null): Promise<void> {
    await this.audio();
    await this.seek(fromSec);
    await this.tool('set_transport', { state: 'playing', from: 'here' });
    this.stopAt = toSec;
    this.emit();
  }

  /**
   * Saves the piece with the project.
   *
   * The files it uses are asked for first, and their answers waited for a moment: what the library
   * does not have by then is said, and asked for again at the next save where it was refused.
   *
   * @param path The path to save as, or `null` to save where it was.
   * @returns Where it was saved, and what of it the library does not have.
   */
  async save(path: string | null = null): Promise<{ path: string; notKept?: NotKept[]; next?: string }> {
    const { saved, uses } = await this.saveNow(path);
    await this.keeps.answered(uses, KEEP_MS);
    const notKept = this.keeps.missing(uses);
    return notKept.length === 0
      ? { path: saved }
      : { path: saved, notKept, next: 'The piece is saved, but opens without these files until the library has them. file.save again asks for each that failed.' };
  }

  private saveNow(path: string | null): Promise<{ saved: string; uses: string[] }> {
    return this.serial(async () => {
      const name = path === null ? this.document.name : baseName(path);
      await this.refresh();
      const key = this.key();
      const file = await this.app.saveSession(name);
      const uses = this.inUse();
      const bytes = stamped(file.bytes, { film: this.film?.name ?? this.wantedFilm, level: this.level, truePeak: this.truePeak ?? undefined, parts: this.keeping() });
      this.document = { name, path: `/projects/${name}` };
      this.put(this.document.path ?? name, new Blob([bytes]));
      if (this.outside.hosted) {
        this.keeps.ask(uses);
        const sent = bytes.slice().buffer;
        // A saved piece is the document from then on, whatever it was called before.
        this.outside.post({ type: `${APP}:save`, name, saveAs: true, bytes: sent, uses }, [sent]);
      } else {
        this.outside.download(name, bytes);
      }
      this.savedKey = key;
      this.dirty = false;
      this.outside.post({ type: `${APP}:dirty`, dirty: false });
      this.mark();
      return { saved: `/projects/${name}`, uses };
    });
  }

  /** The names of the files the piece still needs: its film's, those of the sounds painted, and its parts'. */
  private inUse(): string[] {
    const film = this.film?.name ?? this.wantedFilm;
    const sounds = [...this.files.keys()]
      .filter((path) => path.startsWith('/files/'))
      .map(baseName)
      .filter((name) => this.told.soundNames.includes(name));
    return [...(film === null ? [] : [film]), ...sounds, ...this.parts.flatMap((part) => part.uses?.() ?? [])];
  }

  /** Takes a file the program would otherwise have the browser download: an export of the piece is finished as a render is, and no other file. */
  private takeFile({ name, bytes, piece }: ScoreRoomFile): void {
    if (PROJECT_NAME.test(name)) {
      void this.save().catch((failure: unknown) => {
        this.say(`The piece could not be saved: ${wordsOf(failure)}`);
      });
      return;
    }
    const made = piece === undefined ? bytes : this.finishings().reduce((wav, { over }) => over(wav, piece), bytes);
    this.put(`/exports/${name}`, new Blob([made]));
    if (this.outside.hosted) {
      const sent = made.slice().buffer;
      this.outside.post({ type: `${APP}:save`, name, saveAs: false, bytes: sent }, [sent]);
    } else {
      this.outside.download(name, made);
    }
  }

  /**
   * The finished sound: the piece rendered, cut to the film where there is one, with what the parts
   * do to it, and turned down where its true peak is then over the most it may be.
   *
   * A whole file turned down keeps its dynamics, where a limiter would change them, and a piece with
   * no master of its own is the one that needs it. The peak and the loudness are read of what comes out.
   *
   * @param name What to call it.
   * @param most The most its true peak may be, in dB, or `null` to leave it as it is mixed.
   */
  private async finished(name: string, most: number | null): Promise<Omit<Finished, 'path'>> {
    const film = this.film;
    const { loudnessOf, truePeakOf } = await import('./levels');
    const render = await this.app.render(name);
    const whole = this.finishings().reduce((wav, { over }) => over(wav), film === null ? render.bytes : cutWav(render.bytes, film.seconds));
    const peak = truePeakOf(whole);
    const down = most === null || peak === null ? 0 : Math.min(0, most - peak);
    const bytes = down === 0 ? whole : shaped(whole, () => 10 ** (down / 20));
    const tenths = (value: number): number => Math.round(value * 10) / 10;
    return {
      bytes,
      seconds: film === null ? render.seconds : film.seconds,
      loudnessLufs: loudnessOf(bytes),
      truePeakDb: peak === null ? null : tenths(peak + down),
      turnedDownDb: tenths(Math.abs(down)),
    };
  }

  /**
   * The finished sound in the file table: the last render of it where nothing changed since.
   *
   * @param name What to call it, or `null` for any name.
   * @param most What to hold its true peak to; what the piece says where not given.
   */
  private async sound(name: string | null, most: number | null = this.truePeak): Promise<NonNullable<Room['rendered']>> {
    const revision = this.soundRevision();
    const last = this.rendered?.revision === revision && this.rendered.most === most ? this.rendered : null;
    if (last !== null && (name === null || name === last.name)) {
      return last;
    }
    const plain = name ?? this.scoreName();
    const { bytes, ...facts } = last ?? (await this.finished(plain, most));
    const path = `/exports/${plain}.wav`;
    this.put(path, new Blob([bytes], { type: 'audio/wav' }));
    this.rendered = { ...facts, bytes, path, revision, name: plain, most };
    return this.rendered;
  }

  /** The name a score is given where none is asked. */
  private scoreName(): string {
    return this.film === null ? 'Score' : `Score for ${stem(this.film.name)}`;
  }

  /**
   * Renders the finished sound into `/exports/`.
   *
   * @param name Its name, without an ending.
   * @param most What to hold its true peak to; what the piece says where not given.
   * @returns Its path, length, and loudness, and how far it was turned down.
   */
  render(name: string | null, most?: number): Promise<Omit<Finished, 'bytes'>> {
    return this.serial(async () => {
      const plain = stem(baseName(name ?? this.scoreName()).replace(/\.wav$/i, '')).trim() || 'Score';
      const { path, seconds, loudnessLufs, truePeakDb, turnedDownDb } = await this.sound(plain, most);
      return { path, seconds, loudnessLufs, truePeakDb, turnedDownDb };
    });
  }

  /** Renders the score and has the studio add it to the film (`<id>:deliver`). */
  async deliver(): Promise<void> {
    if (this.delivery.state === 'adding') {
      return;
    }
    this.delivery = { state: 'adding', words: 'Adding…' };
    this.emit();
    try {
      await this.refresh();
      if (this.told.strokes === 0) {
        throw new Error(`${NOTHING_PAINTED}.`);
      }
      const film = this.film;
      const name = `${this.scoreName()}.wav`;
      const sound = await this.serial(() => this.finished(stem(name), this.truePeak));
      if (!this.outside.hosted) {
        this.outside.download(name, sound.bytes);
        this.delivery = { state: 'added', words: 'Saved to your computer.' };
      } else {
        const bytes = sound.bytes.slice().buffer;
        const answered = new Promise<string | null>((resolve) => {
          this.delivered = resolve;
        });
        this.outside.post(
          { type: `${APP}:deliver`, name, bytes, under: film?.name ?? null, seconds: sound.seconds },
          [bytes],
        );
        const error = await within(answered, DELIVER_MS, 'Moody did not answer. Check your library before trying again.');
        if (error !== null) {
          throw new Error(error);
        }
        this.delivery = {
          state: 'added',
          words: film === null ? 'Added to your project.' : 'Added. Moody is laying it under your film.',
        };
      }
    } catch (failure) {
      this.delivery = { state: 'failed', words: `It was not added: ${wordsOf(failure)}` };
    }
    this.emit();
  }

  /**
   * Asks the studio for the library's files of some kinds.
   *
   * @returns Them.
   * @throws Error where the studio cannot say.
   */
  async choices(): Promise<Choice[]> {
    if (!this.outside.hosted) {
      return [];
    }
    const answered = new Promise<Extract<StudioMessage, { kind: 'choices' }>>((resolve) => {
      this.choosing = resolve;
    });
    this.outside.post({ type: `${APP}:pick`, kinds: ['video'] });
    const answer = await within(answered, PICK_MS, 'The library did not answer.');
    if (answer.error !== null) {
      throw new Error(answer.error);
    }
    return answer.entries;
  }

  /** Has the studio import a library file, and gives what it is called here, or why it is not. */
  private async fetched(tag: string): Promise<{ name: string | null; error: string | null }> {
    if (!this.outside.hosted) {
      throw new Error('There is no library here: this page was opened by itself.');
    }
    const answered = new Promise<{ name: string | null; error: string | null }>((resolve) => {
      this.brought = resolve;
    });
    this.outside.post({ type: `${APP}:bring`, tag });
    return within(answered, BRING_MS, 'Moody did not answer.');
  }

  /**
   * Has the studio import a library file as the film.
   *
   * @param choice The file.
   */
  async bring(choice: Choice): Promise<void> {
    this.bringing = choice.title;
    this.emit();
    try {
      const { error } = await this.fetched(choice.tag);
      this.say(error === null ? null : `${choice.title} could not be brought in: ${error}`);
    } catch (failure) {
      this.say(`${choice.title} could not be brought in: ${wordsOf(failure)}`);
    } finally {
      this.bringing = null;
      this.emit();
    }
  }

  /**
   * Takes in a message of the studio's.
   *
   * @param message It.
   */
  hear(message: StudioMessage): void {
    switch (message.kind) {
      case 'open':
        void this.open(message.name, message.bytes);
        break;
      case 'choices':
        this.choosing?.(message);
        this.choosing = null;
        break;
      case 'brought':
        if (!message.added) {
          this.brought?.(message);
          this.brought = null;
        } else if (message.name !== null) {
          this.keeps.heard(message.name, message.error);
          if (message.error !== null) {
            this.say(`${message.name} could not be kept in your library: ${message.error.replace(/\.$/, '')}. The next save tries again.`);
          }
        }
        break;
      case 'delivered':
        this.delivered?.(message.error);
        this.delivered = null;
        break;
    }
  }

  /**
   * The commands there are, the program's and the page's, and the parts of the page that did not load
   * just now, each by what its commands begin with: one that does not takes none of the others away.
   */
  private async commands(): Promise<{ all: ScoreRoomTool[]; missing: { begins: string; why: string }[] }> {
    const later = await Promise.allSettled(this.later.map(({ part }) => part()));
    const loaded = later.flatMap((one) => (one.status === 'fulfilled' ? [one.value] : []));
    const missing = later.flatMap((one, index) =>
      one.status === 'rejected'
        ? (this.later[index]?.begins ?? []).map((begins) => ({ begins, why: `It could not be loaded: ${wordsOf(one.reason).replace(/\.$/, '')}. Ask again to try again.` }))
        : [],
    );
    return { all: [...PAGE_COMMANDS, ...[...this.parts, ...loaded].flatMap((part) => part.commands), ...this.app.tools()], missing };
  }

  /**
   * What the program says it is, open, with the last change in it: the program tells of one a moment after it
   * is made, and the studio asks here whether it may close.
   *
   * @returns The document, as the studio asks of every app.
   */
  async inspectDocument(): Promise<{ title: string; path: string | null; dirty: boolean; revision: number }> {
    if (this.opening === 0) {
      await this.refresh();
    }
    return { title: stem(this.document.name), path: this.document.path, dirty: this.dirty, revision: this.revision };
  }

  private readScenes(method: string, value: unknown): Marker[] {
    const isScene: Guard<Marker> = (scene): scene is Marker => isRecord(scene) && isNumber(scene.atSec) && scene.atSec >= 0 && isString(scene.name);
    if (!arrayOf(isScene)(value)) {
      throw new Error(`${method} needs scenes: each with atSec and a name.`);
    }
    return value;
  }

  /**
   * Runs commands one after another, as one call (`engine.run`).
   *
   * @param value The steps.
   * @returns How many were done, and what each answered.
   * @throws Error naming the step that failed and why; those before it stay done.
   */
  private async run(value: unknown): Promise<{ done: number; results: unknown[] }> {
    const steps = readSteps(value);
    if (steps.length === 0 || steps.length > RUN_STEPS) {
      throw new Error(`engine.run takes from 1 to ${RUN_STEPS} steps.`);
    }
    try {
      const results = await runSteps(
        steps,
        (name, args) => {
          if (name === 'engine.run') {
            throw new Error('A step cannot be engine.run.');
          }
          return this.answer(name, args);
        },
        new Map(),
      );
      return { done: results.length, results };
    } catch (failure) {
      if (failure instanceof StepError && failure.index > 0) {
        throw new Error(`${failure.message} The ${failure.index} before it ${failure.index === 1 ? 'was' : 'were'} done.`, { cause: failure });
      }
      throw failure;
    }
  }

  /**
   * Carries out a command of the studio's.
   *
   * @param method The method.
   * @param params Its parameters.
   * @returns What it gives.
   * @throws Error with a plain message where it cannot.
   */
  async request(method: string, params: unknown = {}): Promise<unknown> {
    try {
      return await this.answer(method, isRecord(params) ? params : {});
    } catch (failure) {
      // An error of the program's own window is not one of this window's, which the studio reads.
      throw new Error(wordsOf(failure), { cause: failure });
    }
  }

  private async answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    const number = (key: string): number => {
      const value = params[key];
      if (!isNumber(value)) {
        throw new Error(`${method} needs a number called ${key}.`);
      }
      return value;
    };
    switch (method) {
      case 'engine.commands': {
        const query = isString(params.query) ? params.query.toLowerCase() : '';
        const area = isString(params.area) ? params.area : null;
        const { all, missing } = await this.commands();
        return {
          commands: all
            .filter((one) => (area === null || one.area === area) && `${one.name} ${one.title}`.toLowerCase().includes(query))
            .map((one) => ({ id: one.name, title: one.title, area: one.area })),
          ...(missing.length === 0 ? {} : { notLoaded: missing.map(({ begins, why }) => ({ id: `${begins}*`, why })) }),
        };
      }
      case 'engine.describe': {
        const names = arrayOf(isString)(params.names) ? params.names : [];
        if (names.length === 0 || names.length > 12) {
          throw new Error('engine.describe takes names: from 1 to 12 command names.');
        }
        const { all, missing } = await this.commands();
        const notLoaded: { id: string; why: string }[] = [];
        const commands = names.flatMap((name) => {
          const found = all.find((one) => one.name === name);
          const why = missing.find(({ begins }) => name.startsWith(begins))?.why;
          if (found === undefined && why === undefined) {
            throw new Error(`There is no command ${name}.`);
          }
          if (found === undefined) {
            notLoaded.push({ id: name, why: why ?? '' });
            return [];
          }
          return [{ id: found.name, title: found.title, area: found.area, description: found.description, input: found.input }];
        });
        return { commands, ...(notLoaded.length === 0 ? {} : { notLoaded }) };
      }
      case 'engine.guide':
        return `${PAGE_GUIDE}\n${this.app.guide()}`;
      case 'engine.run':
        return this.run(params.steps);
      case 'mood.list':
        return { moods: (await allMoods()).map(({ id, name, line }) => ({ id, name, line })) };
      case 'mood.paint': {
        if (!isString(params.mood)) {
          throw new Error('mood.paint needs a mood; mood.list names them.');
        }
        const scenes = params.scenes === undefined ? null : this.readScenes('mood.paint', params.scenes);
        return this.paint(params.mood, scenes, params.replace === true, AGENT_SCENES_WAIT_MS);
      }
      case 'engine.execute': {
        if (!isString(params.command)) {
          throw new Error('engine.execute needs a command.');
        }
        if (params.command.startsWith('engine.')) {
          throw new Error('engine.execute runs a command, not another engine method.');
        }
        return this.answer(params.command, isRecord(params.params) ? params.params : {});
      }
      case 'film.info': {
        await this.refresh();
        const film = this.film;
        return {
          film: film === null ? null : { name: film.name, seconds: film.seconds, width: film.width, height: film.height },
          positionSec: this.app.clock().positionSec,
          markers: this.told.markers,
          pieceSec: this.told.pieceSec,
        };
      }
      case 'film.fit':
        return this.fit();
      case 'film.scenes.find':
        return this.findScenes(params.mark === true);
      case 'film.scenes':
        return this.scenes(this.readScenes('film.scenes', params.scenes));
      case 'film.sound':
        this.setLevel(number('level'));
        return { level: this.level };
      case 'film.frame': {
        const film = this.needFilm();
        const atSec = Math.min(Math.max(number('atSec'), 0), film.seconds);
        const frame = await this.screening.frame(atSec);
        const path = `/frames/${atSec.toFixed(2)}.png`;
        this.put(path, new Blob([frame.png], { type: 'image/png' }));
        return { path, width: frame.width, height: frame.height };
      }
      case 'film.play':
        this.needFilm();
        await this.playRange(number('fromSec'), isNumber(params.toSec) ? params.toSec : null);
        return { playing: true };
      case 'film.stop':
        await this.pause();
        return { playing: false };
      case 'film.clear':
        await this.clearFilm();
        return { film: null };
      case 'score.render': {
        const { truePeakDb } = params;
        if (truePeakDb !== undefined && (!isNumber(truePeakDb) || truePeakDb > 0 || truePeakDb < PEAK_LEAST_DB)) {
          throw new Error(`score.render takes truePeakDb from ${PEAK_LEAST_DB} to 0.`);
        }
        return this.render(isString(params.name) ? params.name : null, truePeakDb);
      }
      case 'undo':
      case 'redo':
        return this.step(method, isNumber(params.steps) ? params.steps : 1);
      case 'ui.inspect': {
        await this.refresh();
        const clock = this.app.clock();
        return {
          film: this.film === null ? null : { name: this.film.name, seconds: this.film.seconds },
          pieceSec: this.told.pieceSec,
          playing: clock.playing,
          positionSec: clock.positionSec,
          sounds: this.told.sounds,
          strokes: this.told.strokes,
          markers: this.told.markers,
          saved: !this.dirty,
        };
      }
      case 'ui.screenshot':
        return this.outside.picture();
      case 'file.save':
        return this.save();
      case 'file.saveAs':
        if (!isString(params.path)) {
          throw new Error('file.saveAs needs a path.');
        }
        return this.save(params.path);
      default: {
        const part =
          this.parts.find((one) => one.commands.some((command) => command.name === method)) ??
          (await this.later.find(({ begins }) => begins.some((start) => method.startsWith(start)))?.part());
        return part === undefined ? noted(method, params, await this.tool(method, params)) : part.answer(method, params);
      }
    }
  }
}
