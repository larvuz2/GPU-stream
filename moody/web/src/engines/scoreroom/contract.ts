/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Score Room's program gives the page around it.
 *
 * The Score Room is two pages: the site's own (`moody/web/engines/scoreroom/index.html`), which
 * shows the film and speaks with the studio, and the music program in a frame inside it, built
 * from a pinned revision of an open-source project (`moody/scoreroom`). The program's page puts a
 * {@link ScoreRoomApp} on its window as `scoreRoomApp`, and this file is the one description both
 * sides are checked against: the program's build copies it in.
 * @module
 */

/** Where the music stands, cheap enough to ask for on every frame drawn. */
export interface ScoreRoomClock {
  /** Whether the timeline runs. */
  playing: boolean;
  /** The playhead, in seconds from the start of the piece. */
  positionSec: number;
  /** How long the piece is, in seconds. */
  lengthSec: number;
}

/** What a command answered. */
export type ScoreRoomReply = { ok: true; result: unknown } | { ok: false; error: string };

/** One command of the program's. */
export interface ScoreRoomTool {
  /** The name it is called by. */
  name: string;
  /** What a person would call it. */
  title: string;
  /** What it does, in the program's own words. */
  description: string;
  /** What part of the program it belongs to. */
  area: string;
  /** Whether it changes nothing. */
  readOnly: boolean;
  /** The JSON Schema of its arguments. */
  input: unknown;
}

/** A file the program made or was given. */
export interface ScoreRoomFile {
  /** The file's name, with its ending. */
  name: string;
  /** The file. */
  bytes: Uint8Array<ArrayBuffer>;
  /** How the piece lies in it, for an export of the piece; no other file has one. */
  piece?: ScoreRoomPasses;
}

/** How the piece lies in an export of it. */
export interface ScoreRoomPasses {
  /** How many times it is played through, from the file's start. */
  passes: number;
  /** What follows the last time: what rings on, nothing (the file goes round), or the piece once more, faded out. */
  shape: 'one-shot' | 'loop' | 'fade-out';
}

/** The piece rendered to sound. */
export interface ScoreRoomRender extends ScoreRoomFile {
  /** How long the sound runs. */
  seconds: number;
  /** How loud it is, integrated, in LUFS, or `null` for silence. */
  loudnessLufs: number | null;
  /** Its highest true peak, in dB, or `null` for silence. */
  truePeakDb: number | null;
}

/** One sound of the piece by itself, as it reaches the mix. */
export interface ScoreRoomStem {
  /** The sound. */
  soundId: number;
  /** Frames a second. */
  rate: number;
  /** Its samples from the piece's start, left then right; it ends where the sound does. */
  channels: Float32Array[];
}

/**
 * The gain everything passes last on its way to the loudspeakers, after the master's effects and every
 * tap; no render passes it. It is the page's to set, and at 1 until then.
 */
export interface ScoreRoomGate {
  node: GainNode;
  /**
   * When, on the clock of the gain's own context, the piece's start passes or passed it, had it
   * played through to where it is now: read off the sound's clock, and counting what the
   * master's effects hold the sound back by, where {@link ScoreRoomApp.clock} is as exact as the page's frames.
   *
   * @returns The time in seconds, or `null` while nothing plays.
   */
  beganAt(): number | null;
}

/** The program, as the page around it reaches it. */
export interface ScoreRoomApp {
  /** The build's version, the catalog's `browser.version`. */
  readonly version: string;
  /**
   * Runs one of the program's commands; never rejects.
   *
   * @param name The command.
   * @param args Its arguments.
   */
  call(name: string, args?: unknown): Promise<ScoreRoomReply>;
  /** The commands the Score Room offers, without those that need an account, a server, or a desktop app. */
  tools(): ScoreRoomTool[];
  /** The program's guide for an agent, in its own words, naming the Score Room as the program. */
  guide(): string;
  /** Where the music stands. */
  clock(): ScoreRoomClock;
  /** Whether sound comes out: `held` until the person has pressed something on the page once. */
  audio(): 'starting' | 'live' | 'held' | 'failed';
  /** What tells one state of the piece from another; the same as long as nothing in it changed. */
  revision(): string;
  /** Names the piece on the field: another number for each one begun or opened. */
  piece(): number;
  /**
   * Names the edit that the program's undo takes back next, 0 for none. A later edit has a higher number, and
   * once it is undone the number is what it was before it.
   */
  edit(): number;
  /**
   * Follows the piece and the timeline: called when the piece changed, and when it starts, stops, or is moved.
   *
   * @returns What stops following.
   */
  onChange(listener: () => void): () => void;
  /** Takes everything off the field: an empty piece with a plain start. */
  newSession(): Promise<void>;
  /** Puts a saved piece on the field in place of what is there. */
  openSession(file: ScoreRoomFile): Promise<void>;
  /** Writes the piece as the file {@link openSession} reads. */
  saveSession(name: string): Promise<ScoreRoomFile>;
  /** Takes a sound file in, to paint with: WAV, MP3, OGG, FLAC, or M4A, as the browser decodes them. */
  addSound(file: ScoreRoomFile): Promise<{ soundId: number; name: string; seconds: number }>;
  /** Renders one pass of the piece as a 24-bit WAV, the timeline left where it stands. */
  render(name: string): Promise<ScoreRoomRender>;
  /**
   * Renders sounds of the piece one by one, each through its own channel (its effects, level, and
   * pan) and without the master's effects.
   *
   * @param soundIds The sounds; one that nothing painted uses is left out of the answer.
   */
  renderSounds(soundIds: readonly number[]): Promise<ScoreRoomStem[]>;
  /** The engine the sound runs on, to make listeners for {@link tap} with, or `null` where it did not start. */
  audioContext(): AudioContext | null;
  /**
   * Lets a node hear what the whole piece (`null`) or one sound's channel puts out. The node is a
   * listener beside the sound's way out and changes nothing of it.
   *
   * @returns What takes the node off again, or `null` where the sound has no channel.
   */
  tap(soundId: number | null, node: AudioNode): (() => void) | null;
  /**
   * The gain everything passes last on its way to the loudspeakers.
   *
   * @returns It, or `null` where the engine did not start.
   */
  gate(): ScoreRoomGate | null;
  /**
   * Takes the files the program would otherwise download, those asked for together as one list.
   *
   * @param handler Handed each list; the last handler set is the one called.
   */
  onFiles(handler: (files: ScoreRoomFile[]) => void): void;
}

declare global {
  interface Window {
    /** The program, in its own frame, once it is on screen. */
    scoreRoomApp?: ScoreRoomApp;
  }
}
