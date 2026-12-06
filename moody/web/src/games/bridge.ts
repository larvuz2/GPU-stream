/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The messages the studio and a Three.js game exchange.
 *
 * A game runs in a frame of its own on the control plane's origin (`GET /v1/game-frame`), sandboxed
 * to an opaque origin with no network, so nothing the game runs can reach the studio or the
 * person's session. The two sides therefore share nothing but `postMessage`, and this module is
 * the whole of what they say: every message is an object whose `moodyGame` field names it, and
 * each side reads what arrives as `unknown` through the guard here for its direction.
 *
 * The frame's page says {@link SHELL} once it has loaded. The studio answers with `boot`, which
 * carries the game's program as text for the page to run, since the frame can fetch nothing
 * itself; that one message is the page's own and is not part of {@link StudioMessage}. From then
 * on the program speaks: `ready` after its first drawn frame, `applied` after each `apply` has
 * settled, `screenshot` and `state` in answer to the studio's, and `error` for a failure nobody
 * asked about.
 *
 * Files cross as bytes. The studio fetches a character's picture and model from their signed
 * links and hands the `ArrayBuffer`s over, transferred, not copied, so the links never enter the
 * frame.
 * @module
 */

import { isBoolean, isNumber, isRecord, isString, nullable } from '../lib/narrow';

/** The `moodyGame` value the frame's page posts when it has loaded and waits for its program. */
export const SHELL = 'shell';

/** The `moodyGame` value of the studio's answer to {@link SHELL}, whose `script` is the program's text. */
export const BOOT = 'boot';

/** How much of a character a game is showing, from the figure every game starts with to a rigged model. */
export type CharacterTier = 'stand-in' | 'picture' | 'toy' | 'rigged';

/** A file handed to the game as bytes. */
export interface GameFile {
  /** The file's name, whose extension says what it is. */
  name: string;
  /** Its content. */
  bytes: ArrayBuffer;
}

/** The character a game should show: its picture, and its model once there is one. */
export interface GameCharacter {
  /** The character's name, for the game to label it with. */
  name: string;
  /** The character's picture, shown as a standing cutout until a model arrives. */
  image: GameFile | null;
  /** The character's model (`.glb`), with a skeleton and clips where the build made them. */
  model: GameFile | null;
  /** Degrees to turn the model about its upright axis so that it faces forward, as its service delivers it. */
  facing: number;
}

/** Sets what the game shows: its character and the tuning knobs that differ from their defaults. */
export interface ApplyMessage {
  moodyGame: 'apply';
  /** The revision of the game this is, echoed by the `applied` that answers it. */
  rev: number;
  /** The character, or `null` for the stand-in figure. */
  character: GameCharacter | null;
  /** Tuning knobs by name (`moody/game.json`, `tuning`); a knob left out keeps its default. */
  tuning: Record<string, number>;
}

/** Asks for a picture of the game as it is drawn now. */
export interface ScreenshotRequest {
  moodyGame: 'screenshot';
  /** Echoed by the answer. */
  id: string;
}

/** Asks what the game is doing now. */
export interface StateRequest {
  moodyGame: 'state';
  /** Echoed by the answer. */
  id: string;
}

/** Stops or resumes the game's clock and drawing, for a Screen that is not shown. */
export interface PauseMessage {
  moodyGame: 'pause';
  /** Whether the game should stand still. */
  paused: boolean;
}

/** What the studio sends a running game. */
export type StudioMessage = ApplyMessage | ScreenshotRequest | StateRequest | PauseMessage;

/** The game drew its first frame and takes messages. */
export interface ReadyMessage {
  moodyGame: 'ready';
  /** Milliseconds from the program's start to that frame. */
  ms: number;
}

/** An `apply` settled: the game shows what it asked for, or kept what it had. */
export interface AppliedMessage {
  moodyGame: 'applied';
  /** The `rev` of the `apply` this answers. */
  rev: number;
  /** What the character is shown as now. */
  tier: CharacterTier;
  /** The names of the clips the character plays, empty below `rigged`. */
  clips: string[];
  /** Why the character could not be shown as asked, in a sentence, or `null`. */
  error: string | null;
}

/** A picture of the game, in answer to a {@link ScreenshotRequest}. */
export interface ScreenshotAnswer {
  moodyGame: 'screenshot';
  /** The request's `id`. */
  id: string;
  /** The picture as PNG, or `null` where the game could not draw one. */
  png: ArrayBuffer | null;
}

/** What a game reports of itself. */
export interface GameState {
  /** What the character is shown as. */
  tier: CharacterTier;
  /** The names of the clips the character plays. */
  clips: string[];
  /** Where the player stands, in meters, y up. */
  position: [number, number, number];
  /** The player's ground speed in meters per second. */
  speed: number;
  /** Whether the player stands on something. */
  grounded: boolean;
  /** Frames drawn in the last second. */
  fps: number;
  /** Whether the game stands still. */
  paused: boolean;
}

/** The game's state, in answer to a {@link StateRequest}. */
export interface StateAnswer {
  moodyGame: 'state';
  /** The request's `id`. */
  id: string;
  /** The state. */
  state: GameState;
}

/** Something failed in the game that no request was waiting on. */
export interface ErrorMessage {
  moodyGame: 'error';
  /** What failed, in a sentence. */
  message: string;
}

/** What a running game sends the studio. */
export type GameMessage = ReadyMessage | AppliedMessage | ScreenshotAnswer | StateAnswer | ErrorMessage;

const TIERS: readonly CharacterTier[] = ['stand-in', 'picture', 'toy', 'rigged'];

/**
 * Whether a value is one of the character tiers.
 *
 * @param value The value to check.
 * @returns `true` for a {@link CharacterTier}.
 */
function isTier(value: unknown): value is CharacterTier {
  return TIERS.some((tier) => tier === value);
}

/**
 * Whether a value is a list of strings.
 *
 * @param value The value to check.
 * @returns `true` for an array holding only strings.
 */
function isStrings(value: unknown): value is string[] {
  return Array.isArray(value) && value.every(isString);
}

/**
 * Whether a value is a file handed over as bytes.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameFile}.
 */
function isGameFile(value: unknown): value is GameFile {
  return isRecord(value) && isString(value.name) && value.bytes instanceof ArrayBuffer;
}

/**
 * Whether a value is a character to show.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameCharacter}.
 */
function isCharacter(value: unknown): value is GameCharacter {
  return (
    isRecord(value) &&
    isString(value.name) &&
    nullable(isGameFile)(value.image) &&
    nullable(isGameFile)(value.model) &&
    isNumber(value.facing)
  );
}

/**
 * Whether a value maps names to finite numbers.
 *
 * @param value The value to check.
 * @returns `true` for a record whose every value is a finite number.
 */
function isTuning(value: unknown): value is Record<string, number> {
  return isRecord(value) && Object.values(value).every(isNumber);
}

/**
 * Whether a value is a position in space.
 *
 * @param value The value to check.
 * @returns `true` for three finite numbers.
 */
function isPosition(value: unknown): value is [number, number, number] {
  return Array.isArray(value) && value.length === 3 && value.every(isNumber);
}

/**
 * Whether a value is a game's report of itself.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameState}.
 */
function isGameState(value: unknown): value is GameState {
  return (
    isRecord(value) &&
    isTier(value.tier) &&
    isStrings(value.clips) &&
    isPosition(value.position) &&
    isNumber(value.speed) &&
    isBoolean(value.grounded) &&
    isNumber(value.fps) &&
    isBoolean(value.paused)
  );
}

/**
 * Reads what the studio posted to a running game.
 *
 * @param data The message's data, as it arrived.
 * @returns The message, or `null` for anything that is not one of the studio's.
 */
export function toStudioMessage(data: unknown): StudioMessage | null {
  if (!isRecord(data)) {
    return null;
  }
  switch (data.moodyGame) {
    case 'apply':
      return isNumber(data.rev) && nullable(isCharacter)(data.character) && isTuning(data.tuning)
        ? { moodyGame: 'apply', rev: data.rev, character: data.character, tuning: data.tuning }
        : null;
    case 'screenshot':
      return isString(data.id) ? { moodyGame: 'screenshot', id: data.id } : null;
    case 'state':
      return isString(data.id) ? { moodyGame: 'state', id: data.id } : null;
    case 'pause':
      return isBoolean(data.paused) ? { moodyGame: 'pause', paused: data.paused } : null;
    default:
      return null;
  }
}

/**
 * Reads what a running game posted to the studio.
 *
 * @param data The message's data, as it arrived.
 * @returns The message, or `null` for anything that is not one of the game's.
 */
export function toGameMessage(data: unknown): GameMessage | null {
  if (!isRecord(data)) {
    return null;
  }
  switch (data.moodyGame) {
    case 'ready':
      return isNumber(data.ms) ? { moodyGame: 'ready', ms: data.ms } : null;
    case 'applied':
      return isNumber(data.rev) && isTier(data.tier) && isStrings(data.clips) && nullable(isString)(data.error)
        ? { moodyGame: 'applied', rev: data.rev, tier: data.tier, clips: data.clips, error: data.error }
        : null;
    case 'screenshot':
      return isString(data.id) && (data.png === null || data.png instanceof ArrayBuffer)
        ? { moodyGame: 'screenshot', id: data.id, png: data.png }
        : null;
    case 'state':
      return isString(data.id) && isGameState(data.state) ? { moodyGame: 'state', id: data.id, state: data.state } : null;
    case 'error':
      return isString(data.message) ? { moodyGame: 'error', message: data.message } : null;
    default:
      return null;
  }
}
