/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a part of the Score Room that has commands of its own (the control track, the stage, the
 * program's visuals) is to the room, and what the room lends it.
 *
 * The room (`room.ts`) keeps the film, the files, the piece, and saving. A part is added to it
 * ({@link Part}) and is asked for its commands and for what it wants kept with the piece; it
 * reaches the piece through {@link Hands} alone, and knows nothing of the other parts but what it
 * is made with.
 * @module
 */
import type { ScoreRoomFile, ScoreRoomTool } from './contract';
import type { LoadedFilm, Marker } from './room';

/** What the room knows of the piece as it stands. */
export interface PieceNow {
  bpm: number;
  /** Beats in a bar. */
  barBeats: number;
  markers: Marker[];
  pieceSec: number;
  /** How many strokes are painted. */
  strokes: number;
}

/** The finished sound, as the last render of this state of the piece made it. */
export interface Finished {
  /** Where it is in the file table. */
  path: string;
  bytes: Uint8Array<ArrayBuffer>;
  seconds: number;
  /** How loud it is, and its true peak; `null` for silence. */
  loudnessLufs: number | null;
  truePeakDb: number | null;
}

/** What the room lends a part. */
export interface Hands {
  /** Runs one of the program's commands; rejects with its words. */
  tool(name: string, args?: unknown): Promise<unknown>;
  /** Takes a sound file into the program, to paint with. */
  sound(file: ScoreRoomFile): Promise<{ soundId: number }>;
  /** Runs work that changes or renders the piece after what was asked before it. */
  serial<T>(work: () => Promise<T>): Promise<T>;
  /** Reads the piece anew. */
  refresh(): Promise<void>;
  piece(): PieceNow;
  film(): LoadedFilm | null;
  /** A PNG of the film's frame at a second, or of its last where it is over; `null` with no film. */
  still(atSec: number): Promise<Blob | null>;
  /** What tells one state of the finished sound from another. */
  revision(): string;
  /** A file of the table, by its path or its name. */
  read(path: string): Promise<Uint8Array<ArrayBuffer>>;
  put(path: string, file: Blob): void;
  /** Renders the finished sound, or gives the last render where nothing changed since; asked within {@link serial}. */
  finished(name: string | null): Promise<Finished>;
  /** The name the finished sound has where none is asked. */
  scoreName(): string;
  /** Has the studio import an entry of the library by its tag, and gives its path. */
  bring(tag: string): Promise<string>;
  /** Has the studio keep a file of the table in the library. */
  offer(name: string): void;
  /** Says that something kept with the piece, or drawn on the page, changed. */
  changed(): void;
}

/** What a part does to the finished sound after it is rendered. */
export interface Finishing {
  /** What tells one state of it from another. */
  key: string;
  /** Does it to a WAV. */
  over: (wav: Uint8Array<ArrayBuffer>) => Uint8Array<ArrayBuffer>;
}

/** A part of the Score Room. */
export interface Part {
  /** What its note is kept under in the saved piece. */
  readonly name: string;
  /** Its commands. */
  readonly commands: readonly ScoreRoomTool[];
  /** Carries one out. */
  answer(method: string, params: Record<string, unknown>): Promise<unknown>;
  /** What it does to the finished sound, or `null` for nothing. */
  finishing?(): Finishing | null;
  /** What is saved with the piece, or `undefined` for nothing. */
  saved?(): unknown;
  /** Takes back what was saved, or nothing of it where another piece opened. */
  restore?(saved: unknown): Promise<void>;
  /** The names of the files it still needs; asked as the piece is saved. */
  uses?(): string[];
}
