/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A Three.js game on a project's Screen: the game the site ships, played in the person's tab from
 * the moment the project exists, with no machine and nothing to start.
 *
 * {@link GameEngine} is everything about one project's game that is not drawing. The Screen draws
 * the frame (`GameScreen.tsx`) and hands it here; nothing here touches React.
 *
 * **The frame.** The game runs in a document the control plane serves (`GET /v1/game-frame`,
 * `lib/env.ts`), sandboxed to an opaque origin with no network, so nothing it runs reaches the
 * studio or the person's session (`games/bridge.ts`). The two sides share `postMessage` alone: the
 * frame's page says `shell` once it has loaded, this answers with `boot` carrying the game's
 * program as text (`games/program.ts`, fetched once from the site), and the program says `ready`
 * after its first drawn frame. Only messages whose `source` is the frame's own window are read,
 * and every message is posted with the target origin `*`, the only one an opaque origin answers
 * to. A frame that loads anew (its document reloaded) says `shell` again and is booted again, and
 * the game is given what it showed. A frame that has not said `shell` within `SHELL_LIMIT_MS` of
 * being drawn is taken for one the control plane could not serve, and the game fails with a way to
 * try again (a new frame); one that says it later is booted all the same. A program the site no
 * longer has (a deploy replaced its hashed file under an open page) fails as `stale`, which a new
 * frame cannot help and a reload of the page does.
 *
 * **The manifest.** What the game shows (its character and tuning) is the project's manifest,
 * which the control plane keeps. It is read from the game's route as the engine starts and taken
 * from the project's `game` events after; whichever has the highest `rev` is the one applied, so
 * an event the log replays never takes the place of a newer read. The character's files are
 * fetched here from their signed links and handed over as bytes (transferred copies, so the bytes
 * kept here outlive the hand-over). Each is kept by its link's address without the signature,
 * which names the stored file whatever the reading that signed it, and a download under way is
 * shared, so a file is fetched once however many revisions name it; a file the newest manifest no
 * longer names is let go. A link that fails is taken for one that expired: the route is read again
 * for a fresh one, once, before the file is given up on. A revision whose file could not be
 * fetched is still handed over with what there is, but not counted as handed over: the Screen says
 * so and offers to try again ({@link GameEngine.retry}), as does any later boot of the frame. What
 * the game answers each `apply` with (the tier it shows, its clips, why it could not show more) is
 * kept for the Screen.
 *
 * **The build's clock.** While a character's model is being made (`stage` `image`, nothing
 * `finished`), the Screen counts the time since the build began. A build already under way when
 * the route was read counts from its own start by the control plane's clock (`now` against
 * `started`), so a page opened mid-build shows the time it has run; one the page learns of later,
 * from an event, counts from when the page learned of it, since the event arrives with the build.
 * The time a finished build took is the server's own (`finished` less `started`). A build whose
 * worker died never says it finished, so when the project's turn ends while the manifest still
 * shows one running, the route is read again: it answers such a build as stopped under the same
 * revision, so the route's answer replaces a manifest of its own revision, where an event needs a
 * higher one.
 *
 * **Paused while unseen.** The Screen says whether the game is shown; the tab's visibility is
 * read here. A game that is not both shown and in a tab in front is paused, so it draws nothing
 * nobody watches.
 *
 * **The agent's eyes.** The agent looks at the game through the tab apps' path (`browserEngine.ts`):
 * a request arrives as a `browser_request` event, is claimed so that one page of any number answers
 * it, and is answered through the control plane. The game answers `open` (it is always open),
 * `screenshot` (the frame's picture, stored with the project as a tab app's is), and `call` with
 * `game.state`; anything else is refused with what to use instead. The control plane is told the
 * game is open once it is ready and closed when the page leaves it, as a tab app's page tells it,
 * so the agent's tools route to it.
 * @module
 */
import {
  BROWSER_TIER,
  browserEngineId,
  type BrowserRequest,
  type BrowserResult,
  type ControlPlane,
  type GameFileLink,
  type GameManifest,
  type GameRead,
  type Session,
  type StudioEvent,
} from '../lib/api';
import type { CatalogApp } from '../lib/catalog';
import {
  BOOT,
  SHELL,
  toGameMessage,
  type AppliedMessage,
  type GameCharacter,
  type GameFile,
  type GameState,
  type StudioMessage,
} from '../games/bridge';
import { loadProgram } from '../games/program';
import { isRecord } from '../lib/narrow';
import { OP_LIMIT_MS, reply, within, wordsOf } from './browserEngine';

/** Where the game is: its program loading into the frame, playing, or broken. */
export type GamePhase = 'loading' | 'ready' | 'failed';

/** What the page shows of a game now. */
export interface GameSnapshot {
  /** Where the game is. */
  phase: GamePhase;
  /** Why it broke, for one that did; else `null`. */
  error: string | null;
  /** Whether it broke because the site was updated under the page, which only a reload mends. */
  stale: boolean;
  /** Which of the character's files could not be fetched for the newest manifest, or `null`. */
  missing: 'image' | 'model' | null;
  /** The newest manifest known, or `null` before one is. */
  manifest: GameManifest | null;
  /** What the game answered the last `apply` with, or `null` before it answered one. */
  applied: AppliedMessage | null;
  /**
   * When, in this page's milliseconds, the build under way began, which the Screen's clock counts
   * from; `null` while none is under way.
   */
  buildFrom: number | null;
  /** Whether this page saw the manifest's build under way, which a finished one says how long it took for. */
  watched: boolean;
}

/** The game's method the agent's `call` reads its state with. */
const STATE_METHOD = 'game.state';

/** How long the game may take to answer a screenshot or a state, once asked. */
const ANSWER_LIMIT_MS = 20_000;

/** How long a frame may take to say `shell` once drawn before the game is taken for one that could not load. */
const SHELL_LIMIT_MS = 15_000;

/** The status a fetch of the program answers with once a deploy replaced its hashed file. */
const GONE_STATUS = 404;

/** How long a page whose tab is in the background lets a page in front take a request first. */
const BACKGROUND_DEFER_MS = 2000;

/** What a request is told when the game could not be asked because its tab is in the background. */
const HIDDEN_GAME =
  'The person’s Moody tab is in the background, where the browser gives the game no frames. ' +
  'Ask them to bring the tab to the front.';

/** Answers waited for from the frame, by the id the request carried. */
type Waiter = (answer: GameState | ArrayBuffer | null) => void;

/** One project's game. */
export class GameEngine {
  /** The app the project's kind names. */
  readonly app: CatalogApp;

  private readonly projectId: string;
  private readonly client: ControlPlane;
  /** What tells this page's claims from another page's. */
  private readonly clientId = crypto.randomUUID();
  private readonly listeners = new Set<() => void>();
  private readonly since = new Date().toISOString();
  private state: GameSnapshot = {
    phase: 'loading',
    error: null,
    stale: false,
    missing: null,
    manifest: null,
    applied: null,
    buildFrom: null,
    watched: false,
  };
  private frame: HTMLIFrameElement | null = null;
  /** Whether the frame's program said `ready` since it was last booted. */
  private booted = false;
  /** The character's files, fetched or being fetched, by {@link fileKey}; `null` for one that failed. */
  private readonly files = new Map<string, Promise<ArrayBuffer | null>>();
  /** What stops the downloads under way when the page leaves the project. */
  private downloads = new AbortController();
  /** The timer that fails a frame which never says `shell`, or `0` for none. */
  private shellTimer = 0;
  /** What the game last said failed without being asked, for the answer to a request it cannot serve. */
  private lastError: string | null = null;
  /** The revision last posted to the game, so one is not applied twice. */
  private posted = -1;
  /** Whether the Screen shows the game, which with the tab's visibility decides whether it plays. */
  private shown = false;
  /** The pause last posted, or `null` before one was. */
  private pausedPosted: boolean | null = null;
  /** The answers the frame owes, by request id. */
  private readonly waiters = new Map<string, Waiter>();
  /** Those waiting for the game to be ready, told `null` once it is or why it never will be. */
  private readyWaiters: ((failure: string | null) => void)[] = [];
  /** Whether the route was read, after which events are taken as they come. */
  private routeRead = false;
  /** Manifests from events that arrived before the route answered, taken once it has. */
  private early: GameManifest[] = [];
  /** The highest event identifier taken in, so the log's events are each looked at once. */
  private seenEvent = 0;
  /** When, in this page's milliseconds, each build seen under way began, by its `started`. */
  private readonly anchors = new Map<number, number>();
  /** The requests still to answer, the oldest first, and whether one is being answered. */
  private readonly queue: BrowserRequest[] = [];
  private working = false;
  private disposed = false;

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
  }

  /** The game's identifier as one of the project's engines, the same the agent names it by. */
  get id(): string {
    return browserEngineId(this.app.id);
  }

  /** Starts listening to the frame and the tab, and reads the game's manifest. */
  connect(): void {
    this.disposed = false;
    if (this.downloads.signal.aborted) {
      this.downloads = new AbortController();
    }
    window.addEventListener('message', this.onMessage);
    document.addEventListener('visibilitychange', this.onVisibility);
    void this.readRoute(true);
  }

  /** Lets everything go, when the page leaves the project. */
  dispose(): void {
    this.disposed = true;
    window.removeEventListener('message', this.onMessage);
    document.removeEventListener('visibilitychange', this.onVisibility);
    this.downloads.abort();
    this.files.clear();
    if (this.state.phase === 'ready') {
      void this.client.browserState(this.projectId, this.app.id, 'closed').catch(() => {
        // The agent finds out when it next asks: a request no page takes says the same.
      });
    }
    this.settleReady(`${this.app.name} was closed.`);
    for (const waiter of this.waiters.values()) {
      waiter(null);
    }
    this.waiters.clear();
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
    if (frame === this.frame) {
      return;
    }
    this.frame = frame;
    this.booted = false;
    this.posted = -1;
    this.pausedPosted = null;
    window.clearTimeout(this.shellTimer);
    this.shellTimer =
      frame === null
        ? 0
        : window.setTimeout(() => {
            if (!this.disposed && frame === this.frame) {
              this.fail('The game could not be reached.', false);
            }
          }, SHELL_LIMIT_MS);
  };

  /** Fetches the character's files again and hands the game the newest manifest, after a file could not be fetched. */
  retry(): void {
    this.set({ missing: null });
    void this.apply();
  }

  /** Gives the frame the keyboard, so the keys the person presses next move the game. */
  focus(): void {
    this.frame?.focus();
    this.frame?.contentWindow?.focus();
  }

  /**
   * Says whether the Screen shows the game, which pauses it while it does not.
   *
   * @param shown Whether it is on screen and in view.
   */
  setShown(shown: boolean): void {
    this.shown = shown;
    this.postPause();
  }

  /**
   * Takes the project's events in, applying a `game` event newer than what the game has.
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
    if (ended && this.routeRead && building(this.state.manifest)) {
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
   *   way; a later read is only for fresh links.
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
   * Takes a manifest where it is newer than the one the game has, and applies it.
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
    const character = manifest.character;
    const running = building(manifest) && character !== null;
    const named = new Set([character?.image, character?.model].flatMap((link) => (link ? [fileKey(link)] : [])));
    for (const key of this.files.keys()) {
      if (!named.has(key)) {
        this.files.delete(key);
      }
    }
    if (running && !this.anchors.has(character.started)) {
      this.anchors.set(
        character.started,
        serverNow === null ? Date.now() : Date.now() - Math.max(0, serverNow - character.started) * 1000,
      );
    }
    this.set({
      manifest,
      missing: null,
      buildFrom: running ? (this.anchors.get(character.started) ?? null) : null,
      watched: character !== null && this.anchors.has(character.started),
    });
    void this.apply();
  }

  /** Fetches the newest manifest's files and hands it to the game, once the game is ready. */
  private async apply(): Promise<void> {
    const manifest = this.state.manifest;
    if (manifest === null || !this.booted || manifest.rev === this.posted) {
      return;
    }
    const wanted = manifest.rev;
    const { character } = manifest;
    let given: GameCharacter | null = null;
    let missing: GameSnapshot['missing'] = null;
    const transfer: ArrayBuffer[] = [];
    if (character !== null) {
      const [image, model] = await Promise.all([this.file(character.image), this.file(character.model)]);
      const handed = (file: GameFile | null): GameFile | null => {
        if (file === null) {
          return null;
        }
        // The game takes its own copy, so the one kept here is still whole for the next revision.
        const bytes = file.bytes.slice(0);
        transfer.push(bytes);
        return { name: file.name, bytes };
      };
      given = { name: character.name, image: handed(image), model: handed(model), facing: character.facing };
      if (character.model !== null && model === null) {
        missing = 'model';
      } else if (character.image !== null && image === null) {
        missing = 'image';
      }
    }
    // A newer revision arrived while the files were fetched, or the frame was booted anew: that one is applied.
    if (!this.awaits(wanted)) {
      return;
    }
    // A revision a file of which is missing is handed over with what there is, and again once that file is fetched.
    if (missing === null) {
      this.posted = wanted;
    }
    this.post({ moodyGame: 'apply', rev: wanted, character: given, tuning: manifest.tuning }, transfer);
    if (missing !== this.state.missing) {
      this.set({ missing });
    }
  }

  /**
   * Whether a revision is still the one to hand the game: the newest, not handed over yet, to a
   * game that runs.
   *
   * @param rev The revision.
   * @returns Whether it is.
   */
  private awaits(rev: number): boolean {
    return this.state.manifest?.rev === rev && this.booted && this.posted < rev;
  }

  /**
   * Fetches a file of the character, once however many revisions ask for it.
   *
   * @param link The file as the manifest links it, or `null` for none.
   * @returns The file, or `null` for none or one that could not be fetched.
   */
  private async file(link: GameFileLink | null): Promise<GameFile | null> {
    if (link === null) {
      return null;
    }
    const key = fileKey(link);
    let download = this.files.get(key);
    if (download === undefined) {
      download = this.download(link);
      this.files.set(key, download);
    }
    const bytes = await download;
    if (bytes === null) {
      // Not kept, so the next attempt fetches it anew.
      if (this.files.get(key) === download) {
        this.files.delete(key);
      }
      return null;
    }
    return { name: link.name, bytes };
  }

  /**
   * Downloads a file of the character: by its link, and where that fails, by a link read anew.
   *
   * @param link The file as the manifest links it.
   * @returns The bytes, or `null` where they could not be fetched.
   */
  private async download(link: GameFileLink): Promise<ArrayBuffer | null> {
    const { signal } = this.downloads;
    const bytes = await fetchBytes(link.url, signal);
    if (bytes !== null || signal.aborted) {
      return bytes;
    }
    // Taken for a link that expired: the route signs it anew.
    const read = await this.readRoute(false);
    const character = read?.game?.character;
    const fresh = [character?.image, character?.model].find((candidate) => candidate && fileKey(candidate) === fileKey(link));
    return fresh ? fetchBytes(fresh.url, signal) : null;
  }

  /**
   * Posts a message to the game.
   *
   * @param message The message.
   * @param transfer The buffers it hands over rather than copies.
   */
  private post(message: StudioMessage | { moodyGame: typeof BOOT; script: string }, transfer: ArrayBuffer[] = []): void {
    // The frame's origin is opaque, which no target origin but `*` matches.
    this.frame?.contentWindow?.postMessage(message, '*', transfer);
  }

  /** Posts whether the game should stand still, where that changed. */
  private postPause(): void {
    const paused = !this.shown || document.visibilityState === 'hidden';
    if (!this.booted || paused === this.pausedPosted) {
      return;
    }
    this.pausedPosted = paused;
    this.post({ moodyGame: 'pause', paused });
  }

  /** Follows the tab going to the background and coming back. */
  private readonly onVisibility = (): void => {
    this.postPause();
  };

  /**
   * Reads what the frame said.
   *
   * @param event The message.
   */
  private readonly onMessage = (event: MessageEvent): void => {
    if (event.source === null || event.source !== this.frame?.contentWindow) {
      return;
    }
    const data: unknown = event.data;
    if (isShell(data)) {
      void this.boot();
      return;
    }
    const message = toGameMessage(data);
    if (message === null) {
      return;
    }
    switch (message.moodyGame) {
      case 'ready':
        this.booted = true;
        this.postPause();
        this.set({ phase: 'ready', error: null });
        void this.client.browserState(this.projectId, this.app.id, 'ready').catch(() => {
          // The agent finds out when it next asks.
        });
        this.settleReady(null);
        void this.apply();
        return;
      case 'applied':
        this.set({ applied: message });
        return;
      case 'screenshot':
        this.answered(message.id, message.png);
        return;
      case 'state':
        this.answered(message.id, message.state);
        return;
      case 'error':
        // The game keeps playing what it had; a failure of what was asked is in `applied`.
        this.lastError = message.message;
        return;
    }
  };

  /** Hands the frame the game's program, once its page says it waits for one. */
  private async boot(): Promise<void> {
    window.clearTimeout(this.shellTimer);
    this.lastError = null;
    this.booted = false;
    this.posted = -1;
    this.pausedPosted = null;
    if (this.state.phase !== 'loading') {
      this.set({ phase: 'loading', error: null, stale: false });
    }
    const frame = this.frame;
    try {
      const script = await loadProgram();
      if (frame === this.frame) {
        this.post({ moodyGame: BOOT, script });
      }
    } catch (failure) {
      const stale = isRecord(failure) && failure.status === GONE_STATUS;
      this.fail(stale ? 'Moody was updated. Reload the page to play.' : wordsOf(failure), stale);
    }
  }

  /**
   * Gives the game up, telling those waiting for it why.
   *
   * @param error Why, in a sentence for the person and the agent.
   * @param stale Whether the site was updated under the page.
   */
  private fail(error: string, stale: boolean): void {
    this.set({ phase: 'failed', error, stale });
    this.settleReady(error);
  }

  /**
   * Tells those waiting for the game to be ready.
   *
   * @param failure `null` once it is, else why it never will be.
   */
  private settleReady(failure: string | null): void {
    const waiting = this.readyWaiters;
    this.readyWaiters = [];
    for (const waiter of waiting) {
      waiter(failure);
    }
  }

  /**
   * Waits until the game is ready.
   *
   * @throws Error where it broke or the page left it.
   */
  private async ready(): Promise<void> {
    if (this.booted) {
      return;
    }
    if (this.state.phase === 'failed') {
      throw new Error(this.state.error ?? `${this.app.name} could not start.`);
    }
    const failure = await new Promise<string | null>((resolve) => {
      this.readyWaiters.push(resolve);
    });
    if (failure !== null) {
      throw new Error(failure);
    }
  }

  /**
   * Hands an answer of the frame to whoever asked for it.
   *
   * @param id The request's id.
   * @param answer The answer.
   */
  private answered(id: string, answer: GameState | ArrayBuffer | null): void {
    const waiter = this.waiters.get(id);
    this.waiters.delete(id);
    waiter?.(answer);
  }

  /**
   * Asks the game for its picture or its state.
   *
   * @param kind What to ask for.
   * @returns What it answered.
   */
  private ask(kind: 'screenshot' | 'state'): Promise<GameState | ArrayBuffer | null> {
    const id = crypto.randomUUID();
    const answer = new Promise<GameState | ArrayBuffer | null>((resolve) => {
      this.waiters.set(id, resolve);
    });
    this.post({ moodyGame: kind, id });
    return answer;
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
   * Does what a request asks.
   *
   * @param request The request.
   * @returns The answer.
   * @throws Error with why not, in words for the agent.
   */
  private async carryOut(request: BrowserRequest): Promise<BrowserResult> {
    const name = this.app.name;
    switch (request.op) {
      case 'open':
        await this.ready();
        return { ok: true, result: { state: 'ready' } };
      case 'screenshot': {
        await this.ready();
        const png = await inTime(this.ask('screenshot'), ANSWER_LIMIT_MS, `${name} did not give a picture in time.`);
        if (!(png instanceof ArrayBuffer)) {
          const why = this.lastError === null ? '' : ` ${this.lastError}`;
          throw new Error(`${name} could not draw a picture of the game.${why}`);
        }
        const file = `result-${request.request}-screen.png`;
        await this.client.browserPutFile(this.projectId, this.app.id, file, new Blob([png], { type: 'image/png' }));
        return { ok: true, result: {}, files: [file] };
      }
      case 'call': {
        if (request.method !== STATE_METHOD) {
          throw new Error(
            `${name} answers only the method ${STATE_METHOD}. Change the character with game_character and the tuning with game_set.`,
          );
        }
        await this.ready();
        const state = await inTime(this.ask('state'), ANSWER_LIMIT_MS, `${name} did not say its state in time.`);
        if (state === null || state instanceof ArrayBuffer) {
          throw new Error(`${name} did not say its state.`);
        }
        return { ok: true, result: { result: state } };
      }
      case 'close':
        throw new Error(`${name} is part of this project and stays open; it is paused while it is not on screen.`);
      case 'read':
      case 'import':
        throw new Error(
          `${name} has no files of its own to read or import. Change the character with game_character, and look with a screenshot.`,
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
 * Whether a message is the frame's page saying it waits for the program.
 *
 * @param data The message's data.
 * @returns Whether it is.
 */
function isShell(data: unknown): boolean {
  return isRecord(data) && data.moodyGame === SHELL;
}

/**
 * Fetches a file's bytes.
 *
 * @param url Its address.
 * @param signal What stops the download.
 * @returns The bytes, or `null` where it could not be fetched or was stopped.
 */
async function fetchBytes(url: string, signal: AbortSignal): Promise<ArrayBuffer | null> {
  try {
    const response = await fetch(url, { signal });
    return response.ok ? await response.arrayBuffer() : null;
  } catch {
    return null;
  }
}

/**
 * What a file of the character is kept by: its link's address without the query, which carries the
 * signature, so the same stored file has the same key whatever reading signed it.
 *
 * @param link The file as a manifest links it.
 * @returns The key.
 */
function fileKey(link: GameFileLink): string {
  const { origin, pathname } = new URL(link.url);
  return `${origin}${pathname}`;
}

/**
 * Whether a manifest shows its character's model being made.
 *
 * @param manifest The manifest, or `null`.
 * @returns `true` while the build runs: the picture alone, nothing finished, nothing failed.
 */
function building(manifest: GameManifest | null): boolean {
  const character = manifest?.character ?? null;
  return character !== null && character.stage === 'image' && character.finished === null && character.failed === null;
}
