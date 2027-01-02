/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A Three.js game on a project's Screen: the game the site ships, played in the person's tab from
 * the moment the project exists, with no machine and nothing to start.
 *
 * {@link GameEngine} is everything about one project's game that only the studio does. The Screen
 * draws the frame (`GameScreen.tsx`) and hands it here; the frame, the program, the files, the
 * pause, and the bound on a script that never answers are the game's host (`games/host.ts`), the
 * same one the play page a share link opens uses. Nothing here touches React.
 *
 * **The manifest.** What the game shows (its character, tuning, world, and scripts) is the
 * project's manifest, which the control plane keeps. It is read from the game's route as the
 * engine starts and taken from the project's `game` events after; whichever has the highest `rev`
 * is the one played, so an event the log replays never takes the place of a newer read. A change
 * is applied in the running game, never by reloading it, so the character keeps its place. A
 * route's answer of the same revision as the one held takes its place too, since it says a build
 * whose worker died has stopped. A file whose link failed is read again through the route, which
 * signs it anew.
 *
 * **The builds' clocks.** While a model is being made, of the character (`stage` `image`, nothing
 * `finished`) or of a thing of the world (`started`, nothing `finished` or `failed`), the Screen
 * counts the time since the build began. A build already under way when the route was read counts
 * from its own start by the control plane's clock (`now` against `started`), so a page opened
 * mid-build shows the time it has run; one the page learns of later, from an event, counts from
 * when the page learned of it, since the event arrives with the build. The time a finished build
 * took is the server's own (`finished` less `started`), shown only for a build this page watched.
 * A build whose worker died never says it finished, so when the project's turn ends while the
 * manifest still shows one running, the route is read again: it answers such a build as stopped
 * under the same revision.
 *
 * **Sharing.** The route says whether the game has a share link (`share`), and the Screen's Share
 * makes one or stops it ({@link GameEngine.share}, {@link GameEngine.stopSharing}). A route that
 * says nothing of it, as the demo's does, offers no sharing.
 *
 * **The agent's eyes.** The agent looks at the game through the tab apps' path (`browserEngine.ts`):
 * a request arrives as a `browser_request` event, is claimed so that one page of any number answers
 * it, and is answered through the control plane. The game answers `open` (it is always open),
 * `screenshot` (the frame's picture, stored with the project as a tab app's is), and `call` with
 * `game.state` (what the game reports, with the scripts held out here among its problems) or
 * `game.play` (the game plays itself through `{ steps }`, whether or not it is paused or its tab
 * is in front, and starts over; the answer is what it found, with a picture stored like a
 * screenshot's), or
 * `game.settled` (once the game has applied the revision asked for, or after
 * {@link SETTLE_LIMIT_MS} with what it has: `{ rev, tier, problems, position, facing }`, `facing`
 * the level unit vector the player faces along, read with `position` and `null` where it is);
 * anything else is refused with what to use instead. The control plane is told the game is open
 * once it is ready and closed when the page leaves it, as a tab app's page tells it, so the
 * agent's tools route to it.
 * @module
 */
import {
  BROWSER_TIER,
  browserEngineId,
  type BrowserRequest,
  type BrowserResult,
  type ControlPlane,
  type GameManifest,
  type GameRead,
  type Session,
  type StudioEvent,
} from '../lib/api';
import type { CatalogApp } from '../lib/catalog';
import { isPlayStep, type GameProblem, type GameState } from '../games/bridge';
import { GameHost, type HostSnapshot } from '../games/host';
import { isNumber, isString } from '../lib/narrow';
import { OP_LIMIT_MS, reply } from './browserEngine';
import { within, wordsOf } from './waiting';

/** Whether the game can be shared from here, and its link's identifier while it is. */
export interface GameSharing {
  /** Whether the control plane offers sharing at all. */
  offered: boolean;
  /** The link's identifier, or `null` while the game is not shared. */
  id: string | null;
}

/** A model of a thing of the world being made, or made, as the Screen counts it. */
export interface ThingBuild {
  /** What tells this build from any other: the thing's id and when its build started. */
  key: string;
  /** When, in this page's milliseconds, the build began, for one this page watched; else `null`. */
  from: number | null;
  /** How long it took by the control plane's clock, in milliseconds, once it finished; else `null`. */
  took: number | null;
  /** Why it failed, in a sentence, or `null`. */
  failed: string | null;
}

/** What the page shows of a game now. */
export interface GameSnapshot extends HostSnapshot {
  /** The newest manifest known, or `null` before one is. */
  manifest: GameManifest | null;
  /**
   * When, in this page's milliseconds, the character's build under way began, which the Screen's
   * clock counts from; `null` while none is under way.
   */
  buildFrom: number | null;
  /** Whether this page saw the character's build under way, which a finished one says how long it took for. */
  watched: boolean;
  /** The builds of the world's things this page watched, under way or ended, in the world's order. */
  things: ThingBuild[];
  /** Whether the game is shared. */
  sharing: GameSharing;
}

/** The game's method the agent's `call` reads its state with. */
const STATE_METHOD = 'game.state';

/** The game's method the agent's `call` waits for a revision to be applied with. */
const SETTLED_METHOD = 'game.settled';

/** The game's method the agent's `call` has the game play itself with. */
const PLAY_METHOD = 'game.play';

/** How long a playtest may take, within the call's own bound. */
const PLAY_LIMIT_MS = 90_000;

/** How long the game may take to answer a screenshot or a state, once asked. */
const ANSWER_LIMIT_MS = 20_000;

/**
 * How long `game.settled` waits for its revision before it answers with what there is: long enough
 * for the page to learn of the revision, fetch a new model, and restart a game a script stopped.
 */
export const SETTLE_LIMIT_MS = 30_000;

/** How long `game.settled` waits for where the player stands, once the revision is in or the time above ran out. */
const SETTLED_STATE_MS = 2000;

/** How long a page whose tab is in the background lets a page in front take a request first. */
const BACKGROUND_DEFER_MS = 2000;

/** What a request is told when the game could not be asked because its tab is in the background. */
const HIDDEN_GAME =
  'The person’s Moody tab is in the background, where the browser gives the game no frames. ' +
  'Ask them to bring the tab to the front.';

/** One project's game. */
export class GameEngine {
  /** The app the project's kind names. */
  readonly app: CatalogApp;

  private readonly projectId: string;
  private readonly client: ControlPlane;
  private readonly host: GameHost;
  /** What tells this page's claims from another page's. */
  private readonly clientId = crypto.randomUUID();
  private readonly listeners = new Set<() => void>();
  private readonly since = new Date().toISOString();
  private state: GameSnapshot;
  /** Whether the route was read, after which events are taken as they come. */
  private routeRead = false;
  /** Manifests from events that arrived before the route answered, taken once it has. */
  private early: GameManifest[] = [];
  /** The highest event identifier taken in, so the log's events are each looked at once. */
  private seenEvent = 0;
  /** When, in this page's milliseconds, each build seen under way began, by what tells it apart. */
  private readonly anchors = new Map<string, number>();
  /** The requests still to answer, the oldest first, and whether one is being answered. */
  private readonly queue: BrowserRequest[] = [];
  private working = false;
  private disposed = false;
  private stopHost: (() => void) | null = null;

  /**
   * Makes the game, listening to nothing until {@link connect}.
   *
   * @param app The app the project's kind names.
   * @param projectId The project.
   * @param client The control plane.
   */
  constructor(app: CatalogApp, projectId: string, client: ControlPlane) {
    this.app = app;
    this.projectId = projectId;
    this.client = client;
    this.host = new GameHost({
      refresh: async () => (await this.readRoute(false))?.game ?? null,
      memory: `moody.game.${projectId}`,
      onlyFrame: false,
      onReady: () => {
        void this.client.browserState(this.projectId, this.app.id, 'ready').catch(() => {
          // The agent finds out when it next asks.
        });
      },
    });
    this.state = {
      ...this.host.snapshot(),
      manifest: null,
      buildFrom: null,
      watched: false,
      things: [],
      sharing: { offered: false, id: null },
    };
  }

  /** The game's identifier as one of the project's engines, the same the agent names it by. */
  get id(): string {
    return browserEngineId(this.app.id);
  }

  /** Starts listening to the frame and the tab, and reads the game's manifest. */
  connect(): void {
    this.disposed = false;
    this.host.connect();
    this.stopHost ??= this.host.subscribe(() => {
      this.set(this.host.snapshot());
    });
    void this.readRoute(true);
  }

  /** Lets everything go, when the page leaves the project. */
  dispose(): void {
    this.disposed = true;
    if (this.state.phase === 'ready') {
      void this.client.browserState(this.projectId, this.app.id, 'closed').catch(() => {
        // The agent finds out when it next asks: a request no page takes says the same.
      });
    }
    this.stopHost?.();
    this.stopHost = null;
    this.host.dispose(`${this.app.name} was closed.`);
  }

  /**
   * Follows the game.
   *
   * @param listener Called whenever what {@link snapshot} gives changed.
   * @returns What stops following.
   */
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  /**
   * What the page shows of the game now.
   *
   * @returns The same object until something changes.
   */
  snapshot = (): GameSnapshot => this.state;

  /**
   * The game as one of the project's engines, for the Screen's choice of what it shows.
   *
   * @returns A session in the browser's tier, running once the game is ready.
   */
  session(): Session {
    const { phase, error } = this.state;
    return {
      id: this.id,
      app: this.app.id,
      tier: BROWSER_TIER,
      region: 'auto',
      status: phase === 'ready' ? 'running' : phase === 'loading' ? 'starting' : 'failed',
      created_at: this.since,
      started_at: phase === 'ready' ? this.since : null,
      ended_at: null,
      end_reason: error,
      credits_used: 0,
      queue_position: null,
      project_id: this.projectId,
    };
  }

  /**
   * Takes the frame the Screen drew for the game, or learns that it is gone.
   *
   * @param frame The frame, or `null`.
   */
  attach = (frame: HTMLIFrameElement | null): void => {
    this.host.attach(frame);
  };

  /** Fetches the game's files again and hands it the newest manifest, after a file could not be fetched. */
  retry(): void {
    this.host.retry();
  }

  /** Draws a new frame for the game, after one that did not load. */
  reload(): void {
    this.host.reload();
  }

  /** Gives the frame the keyboard, so the keys the person presses next move the game. */
  focus(): void {
    this.host.focus();
  }

  /**
   * Says whether the Screen shows the game, which pauses it while it does not.
   *
   * @param shown Whether it is on screen and in view.
   */
  setShown(shown: boolean): void {
    this.host.setShown(shown);
  }

  /**
   * Makes the game's share link, or reads the one there is.
   *
   * @returns The link's identifier.
   * @throws ApiError Where the control plane would not make one.
   */
  async share(): Promise<string> {
    const { share } = await this.client.shareGame(this.projectId);
    this.set({ sharing: { offered: true, id: share } });
    return share;
  }

  /**
   * Stops the game's share link.
   *
   * @throws ApiError Where the control plane would not stop it.
   */
  async stopSharing(): Promise<void> {
    await this.client.stopSharingGame(this.projectId);
    this.set({ sharing: { offered: true, id: null } });
  }

  /**
   * Takes the project's events in, playing a `game` event newer than what the game has.
   *
   * @param events The project's log as the page holds it, in order.
   */
  takeEvents(events: readonly StudioEvent[]): void {
    let ended = false;
    for (const event of events) {
      if (event.id <= this.seenEvent) {
        continue;
      }
      this.seenEvent = event.id;
      if (event.kind === 'turn_end') {
        ended = true;
      }
      if (event.kind !== 'game') {
        continue;
      }
      if (this.routeRead) {
        this.offer(event.data, null, false);
      } else {
        this.early.push(event.data);
      }
    }
    // A build still running once its turn ended may have lost its worker: the route says it stopped.
    const manifest = this.state.manifest;
    if (ended && this.routeRead && (characterBuilding(manifest) || thingBuilds(manifest).some(isRunning))) {
      void this.readRoute(false);
    }
  }

  /**
   * Takes in a request of the agent's for the game.
   *
   * @param request The request.
   */
  handle(request: BrowserRequest): void {
    if (request.app !== this.app.id || this.disposed) {
      return;
    }
    this.queue.push(request);
    void this.work();
  }

  /**
   * Changes what the page shows and tells those following.
   *
   * @param changes What changed.
   */
  private set(changes: Partial<GameSnapshot>): void {
    this.state = { ...this.state, ...changes };
    for (const listener of this.listeners) {
      listener();
    }
  }

  /**
   * Reads the game's route and offers what it holds.
   *
   * @param first Whether this is the read as the game starts, whose clock anchors a build under
   *   way; a later read is for fresh links or a build's end.
   * @returns The read, or `null` where the route could not be read.
   */
  private async readRoute(first: boolean): Promise<GameRead | null> {
    let read: GameRead | null = null;
    try {
      read = await this.client.getGame(this.projectId);
    } catch {
      // A control plane without the route, or one out of reach: the events alone say what changes.
    }
    if (this.disposed) {
      return null;
    }
    if (read !== null && read.game !== null) {
      this.offer(read.game, first ? read.now : null, true);
    }
    if (read !== null) {
      this.set({ sharing: { offered: read.share !== undefined, id: read.share ?? null } });
    }
    if (first) {
      this.routeRead = true;
      const early = this.early;
      this.early = [];
      for (const manifest of early) {
        this.offer(manifest, null, false);
      }
    }
    return read;
  }

  /**
   * Takes a manifest where it is newer than the one the game has, and plays it.
   *
   * @param manifest The manifest.
   * @param serverNow The control plane's time when it was read, in epoch seconds, for one read
   *   from the route as the game starts; `null` for one learned of as it changed.
   * @param fromRoute Whether it was read from the route, whose answer replaces a manifest of the
   *   same revision; an event's needs a higher one.
   */
  private offer(manifest: GameManifest, serverNow: number | null, fromRoute: boolean): void {
    const current = this.state.manifest;
    // The route's answer of the same revision wins: it says a build whose worker died has stopped.
    const restated = fromRoute && current !== null && manifest.rev === current.rev;
    if (current !== null && manifest.rev <= current.rev && !restated) {
      return;
    }
    const anchor = (key: string, started: number): void => {
      if (!this.anchors.has(key)) {
        this.anchors.set(
          key,
          serverNow === null ? Date.now() : Date.now() - Math.max(0, serverNow - started) * 1000,
        );
      }
    };
    const character = manifest.character;
    const running = characterBuilding(manifest) && character !== null;
    const characterKey = character === null ? '' : `character:${String(character.started)}`;
    if (running) {
      anchor(characterKey, character.started);
    }
    const things = thingBuilds(manifest);
    for (const build of things) {
      if (isRunning(build)) {
        anchor(build.key, build.started);
      }
    }
    this.set({
      manifest,
      buildFrom: running ? (this.anchors.get(characterKey) ?? null) : null,
      watched: character !== null && this.anchors.has(characterKey),
      things: things.flatMap((build) => {
        const from = this.anchors.get(build.key);
        return from === undefined
          ? []
          : [
              {
                key: build.key,
                from: isRunning(build) ? from : null,
                took: build.finished === null ? null : (build.finished - build.started) * 1000,
                failed: build.failed,
              },
            ];
      }),
    });
    this.host.show(manifest);
  }

  /** Answers the agent's requests waiting, one after another. */
  private async work(): Promise<void> {
    if (this.working) {
      return;
    }
    this.working = true;
    try {
      for (let request = this.queue.shift(); request !== undefined; request = this.queue.shift()) {
        await this.answer(request);
      }
    } finally {
      this.working = false;
    }
  }

  /**
   * Takes one request and answers it.
   *
   * @param request The request.
   */
  private async answer(request: BrowserRequest): Promise<void> {
    // A page in front sees the game and answers better, so one in the background lets it take the request first.
    if (document.visibilityState === 'hidden') {
      await new Promise((resolve) => window.setTimeout(resolve, BACKGROUND_DEFER_MS));
    }
    try {
      if (this.disposed || !(await this.client.browserClaim(this.projectId, request.request, this.clientId))) {
        return;
      }
    } catch {
      // Not taken: the agent hears that no page answered, which is what happened.
      return;
    }
    let result: BrowserResult;
    try {
      result = await inTime(this.carryOut(request), OP_LIMIT_MS[request.op], `${this.app.name} did not answer in time.`);
    } catch (failure) {
      result = { ok: false, error: wordsOf(failure).slice(0, 500) };
    }
    await reply(this.client, this.projectId, request.request, this.clientId, result);
  }

  /**
   * Asks the game for its state, with the scripts held out here among its problems.
   *
   * @returns The state.
   * @throws Error where the game did not say it in time.
   */
  private async gameState(): Promise<GameState> {
    const state = await inTime(this.host.ask('state'), ANSWER_LIMIT_MS, `${this.app.name} did not say its state in time.`);
    if (state === null || state instanceof ArrayBuffer) {
      const noted = this.host.noted().map((problem) => `${problem.where}: ${problem.message}`);
      throw new Error([`${this.app.name} did not say its state.`, ...noted].join(' '));
    }
    return { ...state, problems: this.host.merged(state.problems) };
  }

  /**
   * Waits for the game to apply a revision, and says what it made of it.
   *
   * The whole answer comes within {@link SETTLE_LIMIT_MS} and {@link SETTLED_STATE_MS}, the
   * game's readiness included, so the control plane's wait for it (a little longer) always gets
   * one: a `rev` that is `null` or lower than asked means the revision is saved but not shown yet,
   * and the problems say why where this page knows (a game that stopped answering among them).
   *
   * @param rev The revision.
   * @returns The revision the game applied last (the one asked for, a later one, or, where the
   *   time ran out first, an earlier one or `null`), what the character is shown as, what the game
   *   could not do, where the player stands, and the level unit vector `[x, y, z]` it faces along,
   *   read in the same answer (both `null` where the game did not say).
   */
  private async settled(rev: number): Promise<{
    rev: number | null;
    tier: GameState['tier'] | null;
    problems: GameProblem[];
    position: GameState['position'] | null;
    facing: GameState['facing'] | null;
  }> {
    const until = Date.now() + SETTLE_LIMIT_MS;
    await inTime(this.host.whenReady(`${this.app.name} could not start.`), SETTLE_LIMIT_MS, '').catch(() => null);
    const applied = await this.host.whenApplied(rev, Math.max(0, until - Date.now()));
    const state = this.host.ready
      ? await inTime(this.host.ask('state'), SETTLED_STATE_MS, '').catch(() => null)
      : null;
    const known = state === null || state instanceof ArrayBuffer ? null : state;
    return {
      rev: applied?.rev ?? null,
      tier: applied?.tier ?? known?.tier ?? null,
      problems: this.host.problems(),
      position: known?.position ?? null,
      facing: known === null ? null : known.facing,
    };
  }

  /**
   * Has the game play itself and stores its picture.
   *
   * @param request The `game.play` call, whose `params.steps` are the steps.
   * @returns What the game found, and the picture's file.
   * @throws Error Where the steps are not steps or the game cannot play.
   */
  private async playtest(request: BrowserRequest): Promise<BrowserResult> {
    const name = this.app.name;
    await this.host.whenReady(`${name} could not start.`);
    const given: unknown = request.params?.steps;
    if (!Array.isArray(given) || !given.every(isPlayStep)) {
      throw new Error(`${PLAY_METHOD} takes the steps to play, as { "steps": [{ "seconds": 10, "aim": "nearest", "fire": true }] }.`);
    }
    const played = await inTime(this.host.play(given), PLAY_LIMIT_MS, `${name} did not finish playing in time.`);
    if (!played?.facts) {
      throw new Error(`${name} could not play the game here.`);
    }
    const files: string[] = [];
    if (played.png !== null) {
      const file = `result-${request.request}-play.png`;
      await this.client.browserPutFile(this.projectId, this.app.id, file, new Blob([played.png], { type: 'image/png' }));
      files.push(file);
    }
    return { ok: true, result: { result: played.facts }, files };
  }

  /**
   * Does what one request asks.
   *
   * @param request The request.
   * @returns The answer.
   * @throws Error Where it cannot be done, in words for the agent.
   */
  private async carryOut(request: BrowserRequest): Promise<BrowserResult> {
    const name = this.app.name;
    const failed = `${name} could not start.`;
    switch (request.op) {
      case 'open':
        await this.host.whenReady(failed);
        return { ok: true, result: { state: 'ready' } };
      case 'screenshot': {
        await this.host.whenReady(failed);
        const png = await inTime(this.host.ask('screenshot'), ANSWER_LIMIT_MS, `${name} did not give a picture in time.`);
        if (!(png instanceof ArrayBuffer)) {
          const last = this.host.lastFailure;
          throw new Error(`${name} could not draw a picture of the game.${last === null ? '' : ` ${last}`}`);
        }
        const file = `result-${request.request}-screen.png`;
        await this.client.browserPutFile(this.projectId, this.app.id, file, new Blob([png], { type: 'image/png' }));
        return { ok: true, result: {}, files: [file] };
      }
      case 'call': {
        if (request.method === STATE_METHOD) {
          await this.host.whenReady(failed);
          return { ok: true, result: { result: await this.gameState() } };
        }
        if (request.method === PLAY_METHOD) {
          return this.playtest(request);
        }
        if (request.method === SETTLED_METHOD) {
          const rev = request.params?.rev;
          if (!isNumber(rev)) {
            throw new Error(`${SETTLED_METHOD} takes the revision to wait for, as { "rev": number }.`);
          }
          return { ok: true, result: { result: await this.settled(rev) } };
        }
        throw new Error(
          `${name} answers only the methods ${STATE_METHOD}, ${SETTLED_METHOD}, and ${PLAY_METHOD}. Change the world with game_world, ` +
            'the rules with game_script, the character with game_character, and the tuning with game_set.',
        );
      }
      case 'close':
        throw new Error(`${name} is part of this project and stays open; it is paused while it is not on screen.`);
      case 'read':
      case 'import':
        throw new Error(
          `${name} has no files of its own to read or import. Change it with the game tools, and look with a screenshot.`,
        );
    }
  }
}

/**
 * Waits for work for a while, saying why it ran late as things stand when it does.
 *
 * A game in a tab in the background is given no frames, so work that ran late there did so for
 * that reason, whenever the tab went there; the sentence is chosen when the time runs out, not
 * when the work began.
 *
 * @param work The work.
 * @param milliseconds How long it may take.
 * @param late What it is told where it took too long with the tab in front.
 * @returns What the work gave.
 * @throws Error with `late`, or with {@link HIDDEN_GAME} in a tab in the background, when it did
 *   not finish in time; the work's own error otherwise.
 */
async function inTime<T>(work: Promise<T>, milliseconds: number, late: string): Promise<T> {
  try {
    return await within(work, milliseconds, late);
  } catch (failure) {
    throw wordsOf(failure) === late && document.visibilityState === 'hidden' ? new Error(HIDDEN_GAME) : failure;
  }
}

/**
 * Whether a manifest shows its character's model being made.
 *
 * @param manifest The manifest, or `null`.
 * @returns `true` while the build runs: the picture alone, nothing finished, nothing failed.
 */
function characterBuilding(manifest: GameManifest | null): boolean {
  const character = manifest?.character ?? null;
  return character !== null && character.stage === 'image' && character.finished === null && character.failed === null;
}

/** A thing of the world whose model was asked for, as its manifest says. */
interface ThingRecord {
  /** The thing's id with when its build started. */
  key: string;
  /** When its build started, in the control plane's epoch seconds. */
  started: number;
  /** When it ended, or `null` while it runs. */
  finished: number | null;
  /** Why it failed, or `null`. */
  failed: string | null;
}

/**
 * Reads the builds of a manifest's things: every thing that carries when its build `started`.
 *
 * A thing is the world's, unchecked here, so a field of another type reads as absent.
 *
 * @param manifest The manifest, or `null`.
 * @returns The builds, in the world's order.
 */
function thingBuilds(manifest: GameManifest | null): ThingRecord[] {
  return (manifest?.world?.things ?? []).flatMap((thing) => {
    const { id, started, finished, failed } = thing;
    if (!isString(id) || !isNumber(started)) {
      return [];
    }
    return [
      {
        key: `thing:${id}:${String(started)}`,
        started,
        finished: isNumber(finished) ? finished : null,
        failed: isString(failed) ? failed : null,
      },
    ];
  });
}

/**
 * Whether a thing's build runs.
 *
 * @param build The build.
 * @returns `true` while nothing finished and nothing failed.
 */
function isRunning(build: ThingRecord): boolean {
  return build.finished === null && build.failed === null;
}

