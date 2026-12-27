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
 * Files cross as bytes. The studio fetches a character's picture and model, and every file the
 * world and the scripts name, from their signed links and hands the `ArrayBuffer`s over,
 * transferred, not copied, so the links never enter the frame. Scripts cross as text.
 *
 * What a script keeps with `game.save` crosses as a `save` message, which the studio keeps in its
 * own storage and hands back in every `apply`: the frame's opaque origin has no storage of its own.
 *
 * An `apply` carries the whole game each time (character, tuning, world, scripts, and files), and
 * the program applies the difference: unchanged things and scripts are left as they run, and what
 * it could not do as asked comes back in `applied.problems` rather than failing the `apply`.
 * @module
 */

import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable } from '../lib/narrow';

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

/**
 * The game's world as its manifest holds it: the look settings that differ from their defaults
 * and the whole list of things.
 *
 * It crosses unchecked beyond its two keys: the program checks every setting and thing against
 * the tables of `moody/game.json` (`world.look`, `world.thing`), keeps what passes, and names
 * what does not in `applied.problems`, so a field the program does not know never stops a game.
 */
export interface GameWorld {
  /** Look settings by name (`world.look`); a setting left out keeps its default. */
  look: Record<string, unknown>;
  /** Every thing in the world, each with an `id` and a `shape` (`world.thing`), base pieces included. */
  things: Record<string, unknown>[];
  /** The play settings the game sets (`world.play`): its action, view, goal, and sound. Left out sets none. */
  play?: Record<string, unknown>;
}

/** A script the game runs, with its code as text. */
export interface GameScript {
  /** The script's name, unique in the game, which its problems are reported under. */
  name: string;
  /** The script's code. */
  code: string;
}

/** Something the game could not do as asked, and why. */
export interface GameProblem {
  /** Where: a thing's id, a script's name, or a look setting's name. */
  where: string;
  /** Why, in a sentence. */
  message: string;
}

/** Sets what the game shows: its character, the tuning knobs that differ from their defaults, its world, and its scripts. */
export interface ApplyMessage {
  moodyGame: 'apply';
  /** The revision of the game this is, echoed by the `applied` that answers it. */
  rev: number;
  /** The character, or `null` for the stand-in figure. */
  character: GameCharacter | null;
  /** Tuning knobs by name (`moody/game.json`, `tuning`); a knob left out keeps its default. */
  tuning: Record<string, number>;
  /** The world, or `null` for the base world with the default look. Missing from a message reads as `null`. */
  world: GameWorld | null;
  /** The scripts to run, in manifest order; one missing from the last `apply` is stopped. Missing reads as none. */
  scripts: GameScript[];
  /** Every other file the manifest names (things' models and pictures, scripts' files), by name. Missing reads as none. */
  files: GameFile[];
  /** What the game's scripts kept on earlier visits in this browser. Missing reads as nothing. */
  saved?: Record<string, unknown>;
}

/** What the scripts keep for the next visit, whole each time it changes. */
export interface SaveMessage {
  moodyGame: 'save';
  /** Values by name. */
  saved: Record<string, unknown>;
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

/** What a step taps or drags: a thing's id, a screen place `[x, y]` as fractions, or a world place `[x, y, z]`. */
export type Target3 = string | [number, number] | [number, number, number];

/** One step of a playtest: what is held for some seconds. */
export interface PlayStep {
  /** How long it lasts, in seconds of game time. */
  seconds: number;
  /** The stick, `[right, forward]`, each from -1 to 1. */
  move?: [number, number];
  /** Degrees the view turns over the step; positive turns right. */
  turn?: number;
  /** What the crosshair is kept on: a thing's id, or `nearest` for the nearest thing still standing. */
  aim?: string;
  /** Whether the Fire button is held, pressed again as soon as the action is ready. */
  fire?: boolean;
  /** Whether jump is pressed at the step's start. */
  jump?: boolean;
  /** Whether zoom is held. */
  zoom?: boolean;
  /** A thing tapped, by id, or a place on screen or in the world, at the step's start. */
  tap?: Target3;
  /** A thing or screen place dragged onto another, at the step's start. */
  drag?: [Target3, Target3];
  /** A keyboard key's `code`, held for the step. */
  key?: string;
  /** A button's or choice's label pressed at the step's start. */
  button?: string;
  /** Things to move to, by the game's own way of moving: an id, or several in turn. */
  to?: string | string[];
  /** Whether the script's own solver (`game.solve`) plays the step. */
  solve?: boolean;
  /** An id prefix: the step's tap, key, or button happens each time such a thing reaches `at`. */
  when?: string;
  /** Where `when` watches for them: a thing's id. */
  at?: string;
}

/**
 * Asks the game to start over, play itself through steps at once, without waiting for frames or
 * for the tab to be in front, and start over again.
 */
export interface PlayRequest {
  moodyGame: 'play';
  /** Echoed by the answer. */
  id: string;
  /** The steps, in order. */
  steps: PlayStep[];
}

/** What a playtest found. */
export interface PlayFacts {
  /** Seconds of game time played. */
  seconds: number;
  /** Times the action was fired. */
  shots: number;
  /** Shots that reached something with health. */
  hits: number;
  /** Things that fell or burst. */
  down: number;
  /** Things with health still standing at the end. */
  left: number;
  /** Shots left before a reload, or `null` for an action that never runs out or a game with none. */
  ammo: number | null;
  /** Whether the goal was reached. */
  won: boolean;
  /** Where the player ended. */
  position: [number, number, number];
  /** The lines the scripts showed, and any banner. */
  hud: string[];
  /** What could not be done and what scripts ran into. */
  problems: GameProblem[];
  /** Milliseconds a frame took to simulate and draw here, on average. */
  frameMs: number;
  /** Whether the round was lost. */
  lost?: boolean;
  /** The won or lost screen up as the run ended: its title, the words under it, and its button's label. */
  end?: { title: string; text: string; button: string } | null;
}

/** What the studio sends a running game. */
export type StudioMessage = ApplyMessage | ScreenshotRequest | StateRequest | PauseMessage | PlayRequest;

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
  /** What of the world and the scripts could not be done as asked: things, settings, and scripts left out or turned off. */
  problems: GameProblem[];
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
  /**
   * Where the player looks, as a level unit vector `[x, 0, z]`: `[0, 0, 1]` is +z, the way it
   * faces at the start. A point `d` meters in front of it is `position + facing × d`.
   */
  facing: [number, number, number];
  /** The player's ground speed in meters per second. */
  speed: number;
  /** Whether the player stands on something. */
  grounded: boolean;
  /** Frames drawn in the last second. */
  fps: number;
  /** Whether the game stands still. */
  paused: boolean;
  /** How many things the world holds. */
  things: number;
  /** The names of the scripts running. */
  scripts: string[];
  /** What of the world and the scripts could not be done as asked, as of the last `apply`. */
  problems: GameProblem[];
  /** The lines the scripts show on the game's screen (`game.hud`), in order. */
  hud: string[];
}

/** The game's state, in answer to a {@link StateRequest}. */
export interface StateAnswer {
  moodyGame: 'state';
  /** The request's `id`. */
  id: string;
  /** The state. */
  state: GameState;
}

/** The answer to a {@link PlayRequest}. */
export interface PlayedAnswer {
  moodyGame: 'played';
  /** The request's `id`. */
  id: string;
  /** What happened, or `null` where the game could not play. */
  facts: PlayFacts | null;
  /** A picture of the last hit, or of the end, as PNG, or `null`. */
  png: ArrayBuffer | null;
}

/** Something failed in the game that no request was waiting on. */
export interface ErrorMessage {
  moodyGame: 'error';
  /** What failed, in a sentence. */
  message: string;
}

/** What a running game sends the studio. */
export type GameMessage = ReadyMessage | AppliedMessage | ScreenshotAnswer | StateAnswer | PlayedAnswer | ErrorMessage | SaveMessage;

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
 * Whether a value is a game's world as its manifest holds it.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameWorld}.
 */
function isGameWorld(value: unknown): value is GameWorld {
  return isRecord(value) && isRecord(value.look) && arrayOf(isRecord)(value.things) && (value.play === undefined || isRecord(value.play));
}

/**
 * Whether a value is a script with its code.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameScript}.
 */
function isGameScript(value: unknown): value is GameScript {
  return isRecord(value) && isString(value.name) && isString(value.code);
}

/**
 * Whether a value is a problem the game reports.
 *
 * @param value The value to check.
 * @returns `true` for a {@link GameProblem}.
 */
function isGameProblem(value: unknown): value is GameProblem {
  return isRecord(value) && isString(value.where) && isString(value.message);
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
    isPosition(value.facing) &&
    isNumber(value.speed) &&
    isBoolean(value.grounded) &&
    isNumber(value.fps) &&
    isBoolean(value.paused) &&
    isNumber(value.things) &&
    isStrings(value.scripts) &&
    arrayOf(isGameProblem)(value.problems) &&
    isStrings(value.hud)
  );
}

/**
 * Reads an `apply`, a round-1 one included: a missing `world`, `scripts`, or `files` reads as the
 * base world, no scripts, and no files, so a manifest saved before they existed still plays.
 *
 * @param data The message, its `moodyGame` already `apply`.
 * @returns The message, or `null` where a field it carries is not of its type.
 */
function readApply(data: Record<string, unknown>): ApplyMessage | null {
  const world = data.world ?? null;
  const scripts = data.scripts ?? [];
  const files = data.files ?? [];
  const saved = data.saved ?? {};
  return isNumber(data.rev) &&
    isRecord(saved) &&
    nullable(isCharacter)(data.character) &&
    isTuning(data.tuning) &&
    nullable(isGameWorld)(world) &&
    arrayOf(isGameScript)(scripts) &&
    arrayOf(isGameFile)(files)
    ? { moodyGame: 'apply', rev: data.rev, character: data.character, tuning: data.tuning, world, scripts, files, saved }
    : null;
}

/**
 * Whether a value is something a step taps or drags: a thing's id or a place on screen.
 *
 * @param value The value to check.
 * @returns `true` for either.
 */
function isTarget(value: unknown): value is Target3 {
  return isString(value) || (Array.isArray(value) && (value.length === 2 || value.length === 3) && value.every(isNumber));
}

/**
 * Whether a value is a step of a playtest.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PlayStep}.
 */
export function isPlayStep(value: unknown): value is PlayStep {
  return (
    isRecord(value) &&
    isNumber(value.seconds) &&
    (value.move === undefined || (Array.isArray(value.move) && value.move.length === 2 && value.move.every(isNumber))) &&
    (value.turn === undefined || isNumber(value.turn)) &&
    (value.aim === undefined || isString(value.aim)) &&
    (value.fire === undefined || isBoolean(value.fire)) &&
    (value.jump === undefined || isBoolean(value.jump)) &&
    (value.zoom === undefined || isBoolean(value.zoom)) &&
    (value.tap === undefined || isTarget(value.tap)) &&
    (value.drag === undefined || (Array.isArray(value.drag) && value.drag.length === 2 && value.drag.every(isTarget))) &&
    [value.key, value.button, value.when, value.at].every((word) => word === undefined || isString(word)) &&
    (value.to === undefined || isString(value.to) || isStrings(value.to)) &&
    (value.solve === undefined || isBoolean(value.solve))
  );
}

/**
 * Whether a value is what a playtest found.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PlayFacts}.
 */
function isPlayFacts(value: unknown): value is PlayFacts {
  return (
    isRecord(value) &&
    ['seconds', 'shots', 'hits', 'down', 'left', 'frameMs'].every((name) => isNumber(value[name])) &&
    nullable(isNumber)(value.ammo) &&
    isBoolean(value.won) &&
    isPosition(value.position) &&
    isStrings(value.hud) &&
    arrayOf(isGameProblem)(value.problems) &&
    (value.end === undefined || nullable(isEnding)(value.end))
  );
}

/** Whether a value is an end screen's words. */
function isEnding(value: unknown): value is { title: string; text: string; button: string } {
  return isRecord(value) && [value.title, value.text, value.button].every(isString);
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
      return readApply(data);
    case 'screenshot':
      return isString(data.id) ? { moodyGame: 'screenshot', id: data.id } : null;
    case 'state':
      return isString(data.id) ? { moodyGame: 'state', id: data.id } : null;
    case 'play':
      return isString(data.id) && arrayOf(isPlayStep)(data.steps) ? { moodyGame: 'play', id: data.id, steps: data.steps } : null;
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
      return isNumber(data.rev) &&
        isTier(data.tier) &&
        isStrings(data.clips) &&
        nullable(isString)(data.error) &&
        arrayOf(isGameProblem)(data.problems)
        ? {
            moodyGame: 'applied',
            rev: data.rev,
            tier: data.tier,
            clips: data.clips,
            error: data.error,
            problems: data.problems,
          }
        : null;
    case 'screenshot':
      return isString(data.id) && (data.png === null || data.png instanceof ArrayBuffer)
        ? { moodyGame: 'screenshot', id: data.id, png: data.png }
        : null;
    case 'state':
      return isString(data.id) && isGameState(data.state) ? { moodyGame: 'state', id: data.id, state: data.state } : null;
    case 'played':
      return isString(data.id) && nullable(isPlayFacts)(data.facts) && (data.png === null || data.png instanceof ArrayBuffer)
        ? { moodyGame: 'played', id: data.id, facts: data.facts, png: data.png }
        : null;
    case 'save':
      return isRecord(data.saved) ? { moodyGame: 'save', saved: data.saved } : null;
    case 'error':
      return isString(data.message) ? { moodyGame: 'error', message: data.message } : null;
    default:
      return null;
  }
}
