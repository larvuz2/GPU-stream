/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Hosting a Three.js game in a page: the frame, its program, and the manifest it plays, for the
 * studio's Screen (`studio/gameEngine.ts`) and the play page a share link opens (`play/main.ts`)
 * alike.
 *
 * {@link GameHost} is everything between a page and the frame its game runs in; nothing here
 * touches React, and nothing here knows where the manifest came from. The page draws the frame
 * while {@link HostSnapshot.drawn} says so and hands it over ({@link GameHost.attach}), gives the
 * manifest to play ({@link GameHost.show}), and says whether the game is seen
 * ({@link GameHost.setShown}).
 *
 * **The frame.** The game runs in a document the control plane serves (`GET /v1/game-frame`),
 * sandboxed to an opaque origin with no network, so nothing it runs reaches the page or the
 * person's session (`bridge.ts`). The two sides share `postMessage` alone: the frame's page says
 * `shell` once it has loaded, this answers with `boot` carrying the game's program as text
 * (`program.ts`, fetched once from the site), and the program says `ready` after its first drawn
 * frame. Only messages whose `source` is the frame's own window are read, and every message is
 * posted with the target origin `*`, the only one an opaque origin answers to. A frame that has
 * not said `shell` within {@link SHELL_LIMIT_MS} of being drawn is taken for one the control
 * plane could not serve, and the game fails; one that says it later is booted all the same. A
 * program the site no longer has (a deploy replaced its hashed file under an open page) fails as
 * `stale`, which a new frame cannot help and a reload of the page does.
 *
 * **A game that leaves its page.** A script can navigate the frame it runs in, which no policy of
 * the frame's own forbids. The frame's document says `shell` once, as it loads, so every `load`
 * of the frame after its first must come with a `shell` of its own (before it or within
 * {@link LEFT_LIMIT_MS}); from such a `load` on, nothing is posted to the frame until that
 * `shell` comes, and where none does the game has left its page: the frame is dropped, the
 * scripts it ran are held out as below, and a new frame plays the game without them. The page's
 * own policy is the other half: the play page frames the control plane's origin alone
 * (`play/index.html`), so there a navigation away is refused outright and only this half
 * restarts the game. What a page navigated in does between taking the frame and its `load` cannot
 * be told from here: a message posted in that moment reaches it.
 *
 * **The files.** The manifest names files by signed links: the character's picture and model, and
 * the `files` its world and scripts name. They are fetched here and handed over as bytes
 * (transferred copies, so the bytes kept here outlive the hand-over), scripts as text. Each is kept
 * by its link's address without the signature, which names the stored file whatever reading signed
 * it, and a download under way is shared, so a file is fetched once however many revisions name
 * it; a file the newest manifest no longer names is let go. A link that fails is taken for one
 * that expired: the manifest is read anew through the page's `refresh` for a fresh link, once,
 * before the file is given up on. A file the control plane says is gone (`url: null`) is not
 * fetched at all. A revision whose file could not be had is still handed over with what there
 * is, but not counted as handed over, so {@link GameHost.retry} and any later boot of the frame
 * hand it over again (the same revision shown again does not, or a file that is gone for good
 * would be fetched over and over); each such file is a problem under the script or thing that names it
 * ({@link HostSnapshot.lacking}).
 *
 * **A game that stops answering.** A script runs inside the frame, and one that never returns (a
 * loop that does not end, at its start or later in a timer or a per-frame hook) stops the frame's
 * page with it. So every `apply`, and every question asked of the game, is given
 * {@link START_LIMIT_MS} to be answered; then the frame is asked for its state, and one that does
 * not answer that within {@link PROBE_LIMIT_MS} has stopped. Which scripts stopped it is read from
 * a question posted just before the `apply`: one answered says the frame ran until the `apply`,
 * which blames the scripts it started or changed; one not answered says a script already running
 * stopped it, which blames those. The blamed scripts are held out, the frame is taken away, and
 * after {@link REPLACE_DELAYS_MS} (a frame drawn at once can land in the stopped page's process,
 * which takes that long to go) a new one is booted with the same revision without them; a
 * replacement that does not say `shell` within {@link REPLACE_SHELL_MS} is drawn again, later,
 * before the game fails. A held-out script stays out while its code is the same, and is named in
 * {@link HostSnapshot.dropped}; new code under its name is tried again. A new frame takes the
 * keyboard where the one it replaces had it. The bound waits while the game is paused or its tab
 * is in the background, where an answer may lag for reasons of its own, and a frame that still
 * answers is waited on however long its `apply` takes.
 *
 * **Once per browser.** A browser that keeps the frame in the page's own process (Safari, every
 * browser on an iPhone, and much of Android) stops the whole page with the frame, and the bound
 * above never runs there. So before an `apply` that starts or changes scripts is posted, which
 * scripts it starts (by name and a hash of their code) is written to the page's storage under
 * {@link HostOptions.memory}, and cleared once the game answers. A page that opens to find such a
 * record holds those scripts out, says so, and keeps them out across later visits while their
 * code is the same, so a script that freezes the page does so once in that browser, not on every
 * visit. A page that is left while an `apply` is unanswered clears the record as it goes, since
 * one that still runs its scripts could not have been frozen by them. Which of several scripts
 * started at once stopped the game cannot be told from outside it, so the storage also keeps the
 * scripts the game has answered with in this browser, and those are not suspects: where the agent
 * adds one script to a game that ran, that one is held. Where none ran here before (a first visit
 * starts them all at once), all those started are held, each saying so.
 *
 * **Paused while unseen.** The page says whether the game is shown; the tab's visibility is read
 * here. A game that is not both shown and in a tab in front is paused, so it draws nothing nobody
 * watches.
 * @module
 */
import type { GameFileEntry, GameFileLink, GameManifest } from '../lib/api';
import { isRecord } from '../lib/narrow';
import {
  BOOT,
  SHELL,
  toGameMessage,
  type AppliedMessage,
  type GameCharacter,
  type GameFile,
  type GameProblem,
  type GameScript,
  type GameState,
  type StudioMessage,
  type PlayedAnswer,
  type PlayStep,
} from './bridge';
import { loadProgram } from './program';

/** Where the game is: its program loading into the frame, playing, or broken. */
export type HostPhase = 'loading' | 'ready' | 'failed';

/** Which of the manifest's files could not be fetched: the character's picture or model, or another. */
export type MissingFile = 'image' | 'model' | 'file';

/** What the page shows of the hosted game now. */
export interface HostSnapshot {
  /** Where the game is. */
  phase: HostPhase;
  /** Why it broke, for one that did; else `null`. */
  error: string | null;
  /** Whether it broke because the site was updated under the page, which only a reload mends. */
  stale: boolean;
  /** Which file of the newest manifest could not be fetched, or `null`. */
  missing: MissingFile | null;
  /** What the game answered the last `apply` with, or `null` before it answered one. */
  applied: AppliedMessage | null;
  /** Which frame the page draws: a new number asks for a new frame element in place of the old. */
  frame: number;
  /** Whether the page draws a frame now: none for the moment between a stopped frame and its replacement. */
  drawn: boolean;
  /** The scripts held out because they stopped the game or took it elsewhere, with why. */
  dropped: GameProblem[];
  /** The scripts and things of the newest manifest whose file could not be had, with which. */
  lacking: GameProblem[];
}

/** What a page tells the host. */
export interface HostOptions {
  /**
   * Reads the manifest anew, for links signed afresh after one failed.
   *
   * @returns The manifest, or `null` where it could not be read.
   */
  refresh: () => Promise<GameManifest | null>;
  /** Called each time the game says it is ready, after a boot. */
  onReady?: () => void;
  /**
   * The key in the page's storage under which the scripts being started and those held out are
   * kept for this game (one per project, or per share link), or `null` to keep them in memory alone.
   */
  memory: string | null;
  /**
   * Whether the game's frame is the page's only frame, so that a frame the page's policy refuses
   * is the game leaving its page (the play page); a page with other frames (the studio) learns of
   * it from the frame's `load` alone.
   */
  onlyFrame: boolean;
}

/** How long a frame may take to say `shell` once drawn before the game is taken for one that could not load. */
export const SHELL_LIMIT_MS = 15_000;

/** Added to {@link HostOptions.memory} for the key what the scripts keep is stored under. */
const SAVE_SUFFIX = ':save';
/** The most the scripts of one game keep, in characters of JSON. */
const SAVE_LIMIT = 32_000;
/** How long an `apply` or a question may go unanswered before the frame is asked whether it still answers at all. */
export const START_LIMIT_MS = 10_000;

/** How long the frame has to answer that before it is taken for one a script stopped. */
export const PROBE_LIMIT_MS = 4000;

/** How long after a `load` of the frame, its first aside, its document may take to say `shell` before the game is taken to have left its page. */
export const LEFT_LIMIT_MS = 2000;

/** How long a frame drawn in place of a stopped one may take to say `shell` before it is drawn again. */
export const REPLACE_SHELL_MS = 5000;

/** How long the page draws no frame before each replacement of a stopped one: the first, then each later try. */
export const REPLACE_DELAYS_MS: readonly number[] = [1000, 3000, 8000];

/** The status a fetch of the program answers with once a deploy replaced its hashed file. */
const GONE_STATUS = 404;

/** What a script held out for stopping the game here is reported with. */
const FROZE = 'It kept the game from answering, so the game was restarted without it.';

/** What a script held out for stopping the game on an earlier visit is reported with. */
const FROZE_BEFORE = 'It kept the game from answering when it last started, so it was left out.';

/** What scripts held out for stopping the game on an earlier visit are reported with, where several could have. */
const FROZE_BEFORE_SOME = 'It or a script started with it kept the game from answering when they last started, so they were left out.';

/** What a script held out for taking the game to another page is reported with. */
const LEFT = 'It took the game to another page, so the game was restarted without it.';

/** What scripts held out for taking the game to another page are reported with, where several could have. */
const LEFT_SOME = 'It or a script started with it took the game to another page, so the game was restarted without them.';

/** What scripts held out for stopping the game are reported with, where several could have. */
const FROZE_SOME = 'It or a script started with it kept the game from answering, so the game was restarted without them.';

/** What the game is reported with while it does not answer, until a new frame answers. */
const STOPPED = 'The game stopped answering.';

/** What the id of a question asked only to learn whether the frame answers starts with. */
const PROBE = 'probe-';

/** Where the problem of the game as a whole is reported, beside scripts' names and things' ids. */
const WHOLE_GAME = 'game';

/**
 * What a script whose code the manifest names but could not be downloaded is reported with.
 *
 * @param file The name of its file.
 * @returns The sentence.
 */
function noCode(file: string): string {
  return `Its file “${file}” could not be downloaded, so it did not run.`;
}

/** A script as this host knows it: its name and a hash of its code. */
interface Marked {
  /** The script's name. */
  name: string;
  /** A hash of its code ({@link markOf}). */
  mark: string;
}

/** A script held out, and why. */
interface Hold {
  /** A hash of the code held out; other code under its name is tried again. */
  mark: string;
  /** Why, in a sentence. */
  why: string;
}

/** What the page's storage keeps for a game. */
interface Memory {
  /** The scripts an `apply` not answered yet started, as `[name, mark]`. */
  starting: [string, string][];
  /** The scripts held out, as `[name, mark, why]`. */
  held: [string, string, string][];
  /** The scripts the game has answered with in this browser, as `[name, mark]`: not suspects of a later stop. */
  good: [string, string][];
}

/** How many scripts that ran are kept in the storage, the newest. */
const GOOD_KEPT = 200;

/** Answers waited for from the frame, by the id the request carried. */
type Waiter = (answer: GameState | ArrayBuffer | null) => void;

/** One game in one frame of a page. */
export class GameHost {
  private readonly options: HostOptions;
  /** What the game's scripts keep between visits, once read. */
  private saved: Record<string, unknown> | null = null;
  private readonly listeners = new Set<() => void>();
  private state: HostSnapshot = {
    phase: 'loading',
    error: null,
    stale: false,
    missing: null,
    applied: null,
    frame: 0,
    drawn: true,
    dropped: [],
    lacking: [],
  };
  private frame: HTMLIFrameElement | null = null;
  /** How often the frame drawn now has loaded a document, and how often one said `shell`. */
  private loads = 0;
  private shells = 0;
  /** The manifest to play, or `null` before one is known. */
  private manifest: GameManifest | null = null;
  /** Whether the frame's program said `ready` since it was last booted. */
  private booted = false;
  /** The files, fetched or being fetched, by {@link fileKey}; `null` for one that failed. */
  private readonly files = new Map<string, Promise<ArrayBuffer | null>>();
  /** What stops the downloads under way when the page lets the game go. */
  private downloads = new AbortController();
  /** The timer that fails a frame which never says `shell`, or `0` for none. */
  private shellTimer = 0;
  /** The timer that draws a replacement frame, or `0` for none. */
  private replaceTimer = 0;
  /** How many replacements of a stopped frame were drawn since one last said `ready`; `0` for a frame that replaced none. */
  private replacing = 0;
  /** The revision last handed over in full, so one is not applied twice. */
  private posted = -1;
  /**
   * The revision last handed over at all, in full or without a file that could not be had: the
   * same revision shown again (as the route read anew for a fresh link shows it) is not handed
   * over again on its own, which would fetch the missing file again and again; {@link retry} does.
   */
  private tried = -1;
  /** Whether the page shows the game, which with the tab's visibility decides whether it plays. */
  private shown = false;
  /** The pause last posted, or `null` before one was. */
  private pausedPosted: boolean | null = null;
  /** The answers the frame owes, by request id. */
  private readonly waiters = new Map<string, Waiter>();
  /** Those waiting for a playtest's answer. */
  private readonly plays = new Map<string, (answer: PlayedAnswer | null) => void>();
  /** Those waiting for the game to be ready, told `null` once it is or why it never will be. */
  private readyWaiters: ((failure: string | null) => void)[] = [];
  /** Those waiting for a revision to be applied, told what the game answered. */
  private appliedWaiters: { rev: number; resolve: (applied: AppliedMessage) => void }[] = [];
  /** The scripts the frame runs, as of its last answer: the hash of the code by name. */
  private running = new Map<string, string>();
  /** The scripts the last `apply` answered started or changed, the suspects where the game then left its page. */
  private started: Marked[] = [];
  /** The scripts the game answered with in this browser, as `name` and `mark` on two lines, the newest last. */
  private good: string[] = [];
  /** The files of the newest manifest that could not be had, by the script or thing that names each. */
  private unhad: { where: string; name: string }[] = [];
  /** The scripts held out: by name. */
  private readonly held = new Map<string, Hold>();
  /** The `apply` posted last, while its answer is awaited: its revision and the scripts it carried. */
  private watched: { rev: number; scripts: Marked[] } | null = null;
  /** Whether the game stopped answering, until a frame drawn since answers an `apply`. */
  private stopped = false;
  /** What the game last said failed without being asked. */
  private lastError: string | null = null;
  /** Whether the frame replaced by a new one had the keyboard, which the new one is then given. */
  private refocus = false;
  /** Whether the page's storage was read for this game yet. */
  private remembered = false;
  private disposed = false;

  /**
   * Makes the host, listening to nothing until {@link connect}.
   *
   * @param options What the page tells it.
   */
  constructor(options: HostOptions) {
    this.options = options;
  }

  /** Starts listening to the frame and the tab, and reads what the page's storage kept of the game. */
  connect(): void {
    this.disposed = false;
    if (this.downloads.signal.aborted) {
      this.downloads = new AbortController();
    }
    window.addEventListener('message', this.onMessage);
    window.addEventListener('pagehide', this.onLeave);
    document.addEventListener('visibilitychange', this.onVisibility);
    document.addEventListener('securitypolicyviolation', this.onRefused);
    this.recall();
  }

  /**
   * Lets everything go, when the page leaves the game.
   *
   * @param why What those still waiting on the game are told.
   */
  dispose(why: string): void {
    this.disposed = true;
    window.removeEventListener('message', this.onMessage);
    window.removeEventListener('pagehide', this.onLeave);
    document.removeEventListener('visibilitychange', this.onVisibility);
    document.removeEventListener('securitypolicyviolation', this.onRefused);
    this.frame?.removeEventListener('load', this.onLoad);
    this.downloads.abort();
    this.files.clear();
    window.clearTimeout(this.shellTimer);
    window.clearTimeout(this.replaceTimer);
    this.settleReady(why);
    this.dropWaiters();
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
  snapshot = (): HostSnapshot => this.state;

  /** Whether the game's program said it is ready in the frame drawn now. */
  get ready(): boolean {
    return this.booted;
  }

  /** What the game last said failed without being asked, for the answer to a request it could not serve. */
  get lastFailure(): string | null {
    return this.lastError;
  }

  /**
   * Takes the frame the page drew for the game, or learns that it is gone.
   *
   * @param frame The frame, or `null`.
   */
  attach = (frame: HTMLIFrameElement | null): void => {
    if (frame === this.frame) {
      return;
    }
    this.frame?.removeEventListener('load', this.onLoad);
    this.frame = frame;
    this.loads = 0;
    this.shells = 0;
    this.forget();
    window.clearTimeout(this.shellTimer);
    if (frame === null) {
      this.shellTimer = 0;
      return;
    }
    frame.addEventListener('load', this.onLoad);
    this.shellTimer = window.setTimeout(
      () => {
        if (this.disposed || frame !== this.frame || this.shells > 0) {
          return;
        }
        const tries = this.replacing;
        if (tries > 0 && tries < REPLACE_DELAYS_MS.length) {
          // A stopped page's process can take a while to go, and a frame drawn before it went lands in it.
          this.replace(REPLACE_DELAYS_MS[tries] ?? 0);
          this.replacing = tries + 1;
          return;
        }
        this.fail('The game could not be reached.', false);
      },
      this.replacing > 0 ? REPLACE_SHELL_MS : SHELL_LIMIT_MS,
    );
  };

  /**
   * Plays a manifest: hands it to the game once it is ready, and again on every later boot.
   *
   * The page decides which manifest is the newest; the one given last is played. One of the
   * revision already handed over (the same game read anew, its links signed again) is not handed
   * over twice.
   *
   * @param manifest The manifest.
   */
  show(manifest: GameManifest): void {
    this.manifest = manifest;
    const named = new Set(
      [manifest.character?.image, manifest.character?.model, ...manifest.files].flatMap((link) => {
        const key = link ? fileKey(link) : null;
        return key === null ? [] : [key];
      }),
    );
    for (const key of this.files.keys()) {
      if (!named.has(key)) {
        this.files.delete(key);
      }
    }
    if (manifest.rev === this.tried) {
      return;
    }
    if (this.state.missing !== null) {
      this.set({ missing: null });
    }
    void this.apply();
  }

  /** Fetches the files again and hands the game the manifest, after a file could not be fetched. */
  retry(): void {
    this.tried = -1;
    this.set({ missing: null });
    void this.apply();
  }

  /** Draws a new frame for the game, for "Try again" after a frame that did not load. */
  reload(): void {
    // Drawn after a pause, as a replacement is: the frame given up on may be one a script stopped.
    this.replacing = 1;
    this.replace(REPLACE_DELAYS_MS[0] ?? 0);
  }

  /** Gives the frame the keyboard, so the keys the person presses next move the game. */
  focus(): void {
    this.frame?.focus();
    this.frame?.contentWindow?.focus();
  }

  /**
   * Says whether the page shows the game, which pauses it while it does not.
   *
   * @param shown Whether it is on screen and in view.
   */
  setShown(shown: boolean): void {
    this.shown = shown;
    this.postPause();
  }

  /**
   * Waits until the game is ready.
   *
   * @param failed What it is told for a game that broke without a reason of its own.
   * @throws Error where it broke or the page let it go.
   */
  async whenReady(failed: string): Promise<void> {
    if (this.booted) {
      return;
    }
    if (this.state.phase === 'failed') {
      throw new Error(this.state.error ?? failed);
    }
    const failure = await new Promise<string | null>((resolve) => {
      this.readyWaiters.push(resolve);
    });
    if (failure !== null) {
      throw new Error(failure);
    }
  }

  /**
   * Waits until the game has applied a revision or a later one, or for a while.
   *
   * @param rev The revision.
   * @param milliseconds How long to wait at most.
   * @returns What the game answered that revision or a later one with, or the last answer it gave
   *   (`null` for none) when the time ran out first.
   */
  whenApplied(rev: number, milliseconds: number): Promise<AppliedMessage | null> {
    const applied = this.state.applied;
    if (applied !== null && applied.rev >= rev) {
      return Promise.resolve(applied);
    }
    return new Promise((resolve) => {
      const entry = {
        rev,
        resolve: (answer: AppliedMessage): void => {
          window.clearTimeout(timer);
          resolve(answer);
        },
      };
      const timer = window.setTimeout(() => {
        this.appliedWaiters = this.appliedWaiters.filter((one) => one !== entry);
        resolve(this.state.applied);
      }, milliseconds);
      this.appliedWaiters.push(entry);
    });
  }

  /**
   * What the game could not do as asked: what it said of its last `apply`, the scripts held out
   * here, the files that could not be had, and a game that stopped answering.
   *
   * @returns The problems, the game's first.
   */
  problems(): GameProblem[] {
    return this.merged(this.state.applied?.problems ?? []);
  }

  /**
   * The game's own problems with those this host knows of after them.
   *
   * A thing whose file could not be downloaded is handed to the game without it, so the game
   * reports the file as not among its files; that would send the agent looking for a file the
   * manifest does name. The host's own word for it, that the file could not be downloaded, takes
   * that report's place.
   *
   * @param problems What the game reports.
   * @returns Those, less any the host words better, and the host's own.
   */
  merged(problems: GameProblem[]): GameProblem[] {
    const known = problems.filter(
      (problem) => !this.unhad.some((file) => file.where === problem.where && problem.message.includes(file.name)),
    );
    return [...known, ...this.noted()];
  }

  /**
   * What this host knows of the game that the game itself cannot say: the scripts held out, the
   * files that could not be had, and a game that stopped answering.
   *
   * @returns The problems.
   */
  noted(): GameProblem[] {
    return [...this.state.dropped, ...this.state.lacking, ...(this.stopped ? [{ where: WHOLE_GAME, message: STOPPED }] : [])];
  }

  /**
   * Asks the game for its picture or its state.
   *
   * A game that does not answer within {@link START_LIMIT_MS}, nor the question whether it answers
   * at all, has stopped, and the scripts it runs are held out.
   *
   * @param kind What to ask for.
   * @returns What it answered, or `null` where the page let it go or the frame was replaced first;
   *   it waits for as long as the game takes, which the caller bounds.
   */
  ask(kind: 'screenshot' | 'state'): Promise<GameState | ArrayBuffer | null> {
    const id = crypto.randomUUID();
    const answer = new Promise<GameState | ArrayBuffer | null>((resolve) => {
      this.waiters.set(id, resolve);
    });
    this.post({ moodyGame: kind, id });
    const running = this.runningNow();
    this.bound(
      () => this.waiters.has(id),
      () => running,
    );
    return answer;
  }

  /**
   * Has the game play itself through steps (`PlayRequest`). It plays in one go, so no probe asks
   * after it meanwhile: the caller bounds the wait.
   *
   * @param steps The steps.
   * @returns What it found, or `null` where the page let it go or the frame was replaced first.
   */
  play(steps: PlayStep[]): Promise<PlayedAnswer | null> {
    const id = crypto.randomUUID();
    const answer = new Promise<PlayedAnswer | null>((resolve) => {
      this.plays.set(id, resolve);
    });
    this.post({ moodyGame: 'play', id, steps });
    return answer;
  }

  /**
   * Changes what the page shows and tells those following.
   *
   * @param changes What changed.
   */
  private set(changes: Partial<HostSnapshot>): void {
    this.state = { ...this.state, ...changes };
    for (const listener of this.listeners) {
      listener();
    }
  }

  /** Fetches the manifest's files and hands it to the game, once the game is ready. */
  private async apply(): Promise<void> {
    const manifest = this.manifest;
    if (manifest === null || !this.booted || manifest.rev === this.posted) {
      return;
    }
    const wanted = manifest.rev;
    const { character } = manifest;
    const codeFiles = new Set(manifest.scripts.map((script) => script.file));
    const transfer: ArrayBuffer[] = [];
    const handed = (file: GameFile | null): GameFile | null => {
      if (file === null) {
        return null;
      }
      // The game takes its own copy, so the one kept here is still whole for the next revision.
      const bytes = file.bytes.slice(0);
      transfer.push(bytes);
      return { name: file.name, bytes };
    };
    const otherLinks = manifest.files.filter((link) => !codeFiles.has(link.name));
    const [image, model, others, codes] = await Promise.all([
      this.file(character?.image ?? null),
      this.file(character?.model ?? null),
      Promise.all(otherLinks.map((link) => this.file(link))),
      Promise.all(
        manifest.scripts.map(async (script) => {
          const link = manifest.files.find((one) => one.name === script.file) ?? null;
          const file = await this.file(link);
          return {
            name: script.name,
            code: file === null ? null : new TextDecoder().decode(file.bytes),
            why: link === null ? `Its file “${script.file}” is not among the game's files, so it did not run.` : noCode(script.file),
          };
        }),
      ),
    ]);
    // A newer revision arrived while the files were fetched, or the frame was booted anew: that one is applied.
    if (!this.awaits(wanted)) {
      return;
    }
    const gone = otherLinks.filter((_, at) => others[at] === null).map((link) => link.name);
    const unhad = gone.flatMap((name) => lackingOf(name, manifest).map((problem) => ({ problem, name })));
    this.unhad = unhad.map(({ problem, name }) => ({ where: problem.where, name }));
    const lacking: GameProblem[] = [
      ...(character?.model && model === null
        ? [{ where: 'character', message: `Its model “${character.model.name}” could not be downloaded.` }]
        : []),
      ...(character?.image && image === null
        ? [{ where: 'character', message: `Its picture “${character.image.name}” could not be downloaded.` }]
        : []),
      ...codes.flatMap((script) => (script.code === null ? [{ where: script.name, message: script.why }] : [])),
      ...unhad.map(({ problem }) => problem),
    ];
    let missing: MissingFile | null = null;
    if (character?.model && model === null) {
      missing = 'model';
    } else if (character?.image && image === null) {
      missing = 'image';
    } else if (lacking.length > 0) {
      missing = 'file';
    }
    const given: GameCharacter | null =
      character === null
        ? null
        : { name: character.name, image: handed(image), model: handed(model), facing: character.facing };
    const scripts = this.unheld(codes);
    const files = others.flatMap((file) => {
      const one = handed(file);
      return one === null ? [] : [one];
    });
    // A revision a file of which is missing is handed over with what there is, and again once that file is fetched.
    if (missing === null) {
      this.posted = wanted;
    }
    this.tried = wanted;
    const marked = scripts.map((script) => ({ name: script.name, mark: markOf(script.code) }));
    const before = this.runningNow();
    const fresh = marked.filter((script) => this.running.get(script.name) !== script.mark);
    if (fresh.length > 0) {
      // Written before the post: a browser the frame's script freezes whole runs nothing after it.
      this.remember(fresh);
    }
    // Asked first, so its answer says whether the frame still ran when the `apply` arrived.
    let answeredBefore = false;
    void this.alive().then((alive) => {
      answeredBefore = alive;
    });
    this.post(
      {
        moodyGame: 'apply',
        rev: wanted,
        character: given,
        tuning: manifest.tuning,
        world: manifest.world,
        scripts,
        files,
        saved: this.saved ?? this.readSaved(),
      },
      transfer,
    );
    const watched = { rev: wanted, scripts: marked };
    this.watched = watched;
    this.bound(
      () => this.watched === watched,
      () => {
        if (answeredBefore) {
          return fresh.length > 0 ? fresh : before;
        }
        return before.length > 0 ? before : fresh;
      },
    );
    if (missing !== this.state.missing || !sameProblems(lacking, this.state.lacking)) {
      this.set({ missing, lacking });
    }
  }

  /**
   * Leaves out the scripts held out, and lets go of a hold whose script changed or went.
   *
   * @param scripts The manifest's scripts with their code, `null` for one whose code could not be
   *   had, whose hold is kept since its code cannot be compared.
   * @returns Those to hand over.
   */
  private unheld(scripts: { name: string; code: string | null }[]): GameScript[] {
    const kept: GameScript[] = [];
    const marks = new Map<string, string | null>();
    for (const { name, code } of scripts) {
      const mark = code === null ? null : markOf(code);
      marks.set(name, mark);
      if (code !== null && this.held.get(name)?.mark !== mark) {
        kept.push({ name, code });
      }
    }
    let released = false;
    for (const [name, hold] of [...this.held]) {
      const mark = marks.get(name);
      if (mark !== null && mark !== hold.mark) {
        this.held.delete(name);
        released = true;
      }
    }
    if (released) {
      this.keep();
    }
    this.showHeld();
    return kept;
  }

  /**
   * Bounds an answer the frame owes: past {@link START_LIMIT_MS} while the game plays, the frame
   * is asked whether it answers at all, and one that does not has stopped.
   *
   * @param waiting Whether the answer is still owed.
   * @param blame The scripts to hold out where the frame stopped.
   */
  private bound(waiting: () => boolean, blame: () => Marked[]): void {
    const frame = this.frame;
    const owed = (): boolean => !this.disposed && frame === this.frame && this.booted && waiting();
    const check = async (): Promise<void> => {
      if (!owed()) {
        return;
      }
      // A paused game, or one in a tab in the background, may answer late for reasons of its own;
      // one that answers is slow, not stopped.
      if (this.pausedPosted !== false || (await this.alive())) {
        window.setTimeout(() => void check(), START_LIMIT_MS);
        return;
      }
      if (owed()) {
        this.stall(blame());
      }
    };
    window.setTimeout(() => void check(), START_LIMIT_MS);
  }

  /**
   * Asks the frame for its state, to learn whether it answers at all.
   *
   * @returns Whether it answered within {@link PROBE_LIMIT_MS}; `true` for a frame nothing may be
   *   posted to, which is not this question's to judge.
   */
  private alive(): Promise<boolean> {
    if (!this.trusted()) {
      return Promise.resolve(true);
    }
    const id = `${PROBE}${crypto.randomUUID()}`;
    return new Promise((resolve) => {
      const timer = window.setTimeout(() => {
        this.waiters.delete(id);
        resolve(false);
      }, PROBE_LIMIT_MS);
      this.waiters.set(id, () => {
        window.clearTimeout(timer);
        resolve(true);
      });
      this.post({ moodyGame: 'state', id });
    });
  }

  /**
   * Holds out the scripts that stopped the game and plays it in a new frame without them.
   *
   * @param blame The scripts.
   */
  private stall(blamed: Marked[]): void {
    const blame = this.suspects(blamed);
    for (const script of blame) {
      this.held.set(script.name, { mark: script.mark, why: blame.length > 1 ? FROZE_SOME : FROZE });
    }
    this.keep();
    this.stopped = true;
    this.showHeld();
    this.replacing = 1;
    this.replace(REPLACE_DELAYS_MS[0] ?? 0);
  }

  /** Takes a frame whose game left its page for another: its scripts held out, a new frame without them. */
  private left(): void {
    // Which script navigated cannot be told; the scripts the newest `apply` started are the suspects.
    const pending = this.watched?.scripts.filter((script) => this.running.get(script.name) !== script.mark) ?? [];
    const started = pending.length > 0 ? pending : this.started;
    const suspects = this.suspects(started.length > 0 ? started : this.runningNow());
    for (const script of suspects) {
      this.held.set(script.name, { mark: script.mark, why: suspects.length > 1 ? LEFT_SOME : LEFT });
    }
    this.keep();
    this.showHeld();
    this.replacing = 0;
    this.replace(0);
  }

  /**
   * Takes the frame away and asks the page for a new one, in which the game is booted anew.
   *
   * @param after How long the page draws no frame first.
   */
  private replace(after: number): void {
    this.refocus ||= this.frame !== null && document.activeElement === this.frame;
    this.forget();
    window.clearTimeout(this.replaceTimer);
    const next = this.state.frame + 1;
    if (after <= 0) {
      this.set({ phase: 'loading', error: null, stale: false, drawn: true, frame: next });
      return;
    }
    this.set({ phase: 'loading', error: null, stale: false, drawn: false, frame: next });
    this.replaceTimer = window.setTimeout(() => {
      if (!this.disposed) {
        this.set({ drawn: true });
      }
    }, after);
  }

  /** Forgets what the frame drawn until now ran and owed, for one that is replaced or booted anew. */
  private forget(): void {
    this.booted = false;
    this.posted = -1;
    this.tried = -1;
    this.pausedPosted = null;
    this.running = new Map();
    this.started = [];
    this.watched = null;
    this.dropWaiters();
  }

  /** Tells those waiting on an answer of the frame that none will come from it. */
  private dropWaiters(): void {
    for (const play of this.plays.values()) {
      play(null);
    }
    this.plays.clear();
    const waiting = [...this.waiters.values()];
    this.waiters.clear();
    for (const waiter of waiting) {
      waiter(null);
    }
  }

  /**
   * The scripts the frame runs now.
   *
   * @returns Each by name and mark.
   */
  private runningNow(): Marked[] {
    return [...this.running].map(([name, mark]) => ({ name, mark }));
  }

  /** Shows the held-out scripts as problems, where they changed. */
  private showHeld(): void {
    const dropped = [...this.held].map(([where, hold]) => ({ where, message: hold.why }));
    if (!sameProblems(dropped, this.state.dropped)) {
      this.set({ dropped });
    }
  }

  /** Reads what the page's storage kept of the game, once: a script still starting there froze the page last time. */
  private recall(): void {
    if (this.remembered) {
      return;
    }
    this.remembered = true;
    const memory = this.readMemory();
    this.good = memory.good.map(([name, mark]) => `${name}\n${mark}`);
    for (const [name, mark, why] of memory.held) {
      this.held.set(name, { mark, why });
    }
    const suspects = this.suspects(memory.starting.map(([name, mark]) => ({ name, mark })));
    for (const { name, mark } of suspects) {
      this.held.set(name, { mark, why: suspects.length > 1 ? FROZE_BEFORE_SOME : FROZE_BEFORE });
    }
    if (memory.starting.length > 0) {
      this.keep();
    }
    this.showHeld();
  }

  /**
   * Notes the scripts an `apply` about to be posted starts.
   *
   * @param starting The scripts.
   */
  private remember(starting: Marked[]): void {
    this.writeMemory({ starting: starting.map((script) => [script.name, script.mark]), held: this.heldList(), good: this.goodList() });
  }

  /** Writes the held-out scripts and those that ran, with no script starting. */
  private keep(): void {
    this.writeMemory({ starting: [], held: this.heldList(), good: this.goodList() });
  }

  /**
   * The scripts that ran in this browser as the storage keeps them.
   *
   * @returns Each as `[name, mark]`, the newest last.
   */
  private goodList(): [string, string][] {
    return this.good.map((key) => {
      const [name = '', mark = ''] = key.split('\n');
      return [name, mark];
    });
  }

  /**
   * Notes scripts the game answered with, newest last.
   *
   * @param scripts The scripts.
   */
  private ran(scripts: Marked[]): void {
    const keys = scripts.map((script) => `${script.name}\n${script.mark}`);
    this.good = [...this.good.filter((key) => !keys.includes(key)), ...keys].slice(-GOOD_KEPT);
  }

  /**
   * Narrows the scripts that could have stopped the game to those never seen running in this
   * browser: where an `apply` started several, the one just written is the likely one, not those
   * that ran before. Where all of them ran before, all are suspects.
   *
   * @param scripts The scripts that could have.
   * @returns The suspects.
   */
  private suspects(scripts: Marked[]): Marked[] {
    const unseen = scripts.filter((script) => !this.good.includes(`${script.name}\n${script.mark}`));
    return unseen.length > 0 ? unseen : scripts;
  }

  /**
   * The held-out scripts as the storage keeps them.
   *
   * @returns Each as `[name, mark, why]`.
   */
  private heldList(): [string, string, string][] {
    return [...this.held].map(([name, hold]) => [name, hold.mark, hold.why]);
  }

  /**
   * Reads the storage's record of the game.
   *
   * @returns It, or an empty one where there is none or the storage cannot be read.
   */
  private readMemory(): Memory {
    const empty: Memory = { starting: [], held: [], good: [] };
    const key = this.options.memory;
    if (key === null) {
      return empty;
    }
    try {
      const value: unknown = JSON.parse(window.localStorage.getItem(key) ?? 'null');
      if (!isRecord(value)) {
        return empty;
      }
      return {
        starting: tuples(value.starting, 2).map(([name = '', mark = '']) => [name, mark]),
        held: tuples(value.held, 3).map(([name = '', mark = '', why = FROZE]) => [name, mark, why]),
        good: tuples(value.good, 2).map(([name = '', mark = '']) => [name, mark]),
      };
    } catch {
      return empty;
    }
  }

  /**
   * Writes the storage's record of the game, or removes it where it holds nothing.
   *
   * @param memory The record.
   */
  private writeMemory(memory: Memory): void {
    const key = this.options.memory;
    if (key === null) {
      return;
    }
    try {
      if (memory.starting.length === 0 && memory.held.length === 0 && memory.good.length === 0) {
        window.localStorage.removeItem(key);
      } else {
        window.localStorage.setItem(key, JSON.stringify(memory));
      }
    } catch {
      // A page without storage keeps the holds for as long as it is open, and no longer.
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
    return this.manifest?.rev === rev && this.booted && this.posted !== rev;
  }

  /**
   * Fetches a file, once however many revisions ask for it.
   *
   * @param link The file as the manifest links it, or `null` for none.
   * @returns The file, or `null` for none, one that is gone, or one that could not be fetched.
   */
  private async file(link: GameFileEntry | null): Promise<GameFile | null> {
    if (link === null) {
      return null;
    }
    const key = fileKey(link);
    if (link.url === null || key === null) {
      return null;
    }
    const linked = { name: link.name, url: link.url };
    let download = this.files.get(key);
    if (download === undefined) {
      download = this.download(linked, key);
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
   * Downloads a file: by its link, and where that fails, by a link read anew.
   *
   * @param link The file as the manifest links it.
   * @param key What it is kept by.
   * @returns The bytes, or `null` where they could not be fetched.
   */
  private async download(link: GameFileLink, key: string): Promise<ArrayBuffer | null> {
    const { signal } = this.downloads;
    const bytes = await fetchBytes(link.url, signal);
    if (bytes !== null || signal.aborted) {
      return bytes;
    }
    // Taken for a link that expired: the manifest read anew signs it again.
    const fresh = await this.options.refresh().catch(() => null);
    const again = [fresh?.character?.image, fresh?.character?.model, ...(fresh?.files ?? [])].find(
      (candidate) => candidate && fileKey(candidate) === key,
    );
    return again?.url ? fetchBytes(again.url, signal) : null;
  }

  /**
   * Whether the frame holds the document that said `shell` last: every load of it said one.
   *
   * @returns Whether messages may be posted to it.
   */
  private trusted(): boolean {
    return this.shells > 0 && this.shells >= this.loads;
  }

  /**
   * Posts a message to the game, where the frame still holds its document.
   *
   * @param message The message.
   * @param transfer The buffers it hands over rather than copies.
   */
  private post(message: StudioMessage | { moodyGame: typeof BOOT; script: string }, transfer: ArrayBuffer[] = []): void {
    if (!this.trusted()) {
      return;
    }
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

  /** Clears the record of scripts starting as the page is left: a page that runs this was not frozen by them. */
  private readonly onLeave = (): void => {
    if (this.watched !== null) {
      this.keep();
    }
  };

  /**
   * Takes the page's policy refusing to frame something for the game leaving its page: the frame
   * is then left on the browser's error page, which never says `shell` and, in Chromium, fires no
   * `load` either. Read only where the game's frame is the page's only one
   * ({@link HostOptions.onlyFrame}).
   *
   * @param event The refusal.
   */
  private readonly onRefused = (event: SecurityPolicyViolationEvent): void => {
    if (this.options.onlyFrame && event.effectiveDirective === 'frame-src' && this.frame !== null && this.shells > 0) {
      this.booted = false;
      this.loads = Math.max(this.loads, this.shells) + 1;
      this.left();
    }
  };

  /**
   * Counts a load of the frame, and takes one after its first that no `shell` comes with for the
   * game leaving its page.
   *
   * @param event The load.
   */
  private readonly onLoad = (event: Event): void => {
    const frame = this.frame;
    if (event.target !== frame || frame === null) {
      return;
    }
    this.loads += 1;
    if (this.loads < 2 || this.trusted()) {
      return;
    }
    this.booted = false;
    const loads = this.loads;
    window.setTimeout(() => {
      if (!this.disposed && frame === this.frame && this.loads === loads && this.shells < loads) {
        this.left();
      }
    }, LEFT_LIMIT_MS);
  };

  /**
   * What the game's scripts kept on earlier visits, read once from the page's storage.
   *
   * @returns The values by name, none where nothing was kept or the storage cannot be read.
   */
  private readSaved(): Record<string, unknown> {
    let saved: Record<string, unknown> = {};
    const key = this.options.memory;
    if (key !== null) {
      try {
        const value: unknown = JSON.parse(window.localStorage.getItem(`${key}${SAVE_SUFFIX}`) ?? 'null');
        saved = isRecord(value) ? value : {};
      } catch {
        saved = {};
      }
    }
    this.saved = saved;
    return saved;
  }

  /**
   * Keeps what the game's scripts asked to have kept, where it is small enough.
   *
   * @param saved The values by name.
   */
  private keepSaved(saved: Record<string, unknown>): void {
    const text = JSON.stringify(saved);
    if (text.length > SAVE_LIMIT) {
      return;
    }
    this.saved = saved;
    const key = this.options.memory;
    if (key === null) {
      return;
    }
    try {
      window.localStorage.setItem(`${key}${SAVE_SUFFIX}`, text);
    } catch {
      // A page without storage keeps them for as long as it is open.
    }
  }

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
    if (isRecord(data) && data.moodyGame === SHELL) {
      this.shells += 1;
      void this.boot();
      return;
    }
    // Any answer to a probe says the frame runs, whatever its shape: a program of another version
    // that words its state differently has not stopped.
    if (isRecord(data) && typeof data.id === 'string' && data.id.startsWith(PROBE) && this.waiters.has(data.id)) {
      this.answered(data.id, null);
      return;
    }
    const message = toGameMessage(data);
    if (message === null) {
      return;
    }
    switch (message.moodyGame) {
      case 'ready':
        this.booted = true;
        this.replacing = 0;
        this.postPause();
        this.set({ phase: 'ready', error: null });
        if (this.refocus) {
          this.refocus = false;
          this.focus();
        }
        this.options.onReady?.();
        this.settleReady(null);
        void this.apply();
        return;
      case 'applied':
        this.took(message);
        return;
      case 'screenshot':
        this.answered(message.id, message.png);
        return;
      case 'state':
        this.answered(message.id, message.state);
        return;
      case 'played':
        this.plays.get(message.id)?.(message);
        this.plays.delete(message.id);
        return;
      case 'save':
        this.keepSaved(message.saved);
        return;
      case 'error':
        // The game keeps playing what it had; a failure of what was asked is in `applied`.
        this.lastError = message.message;
        return;
    }
  };

  /**
   * Takes the game's answer to an `apply`.
   *
   * @param message The answer.
   */
  private took(message: AppliedMessage): void {
    const watched = this.watched;
    if (watched !== null && message.rev >= watched.rev) {
      this.watched = null;
      this.started = watched.scripts.filter((script) => this.running.get(script.name) !== script.mark);
      this.running = new Map(watched.scripts.map((script) => [script.name, script.mark]));
      this.ran(watched.scripts);
      this.keep();
    }
    this.stopped = false;
    this.set({ applied: message });
    const settled = this.appliedWaiters.filter((one) => one.rev <= message.rev);
    this.appliedWaiters = this.appliedWaiters.filter((one) => one.rev > message.rev);
    for (const waiter of settled) {
      waiter.resolve(message);
    }
  }

  /** Hands the frame the game's program, once its page says it waits for one. */
  private async boot(): Promise<void> {
    window.clearTimeout(this.shellTimer);
    this.lastError = null;
    this.forget();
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
}

/**
 * The words of a failure.
 *
 * @param failure What was thrown.
 * @returns Its message, or the value as text.
 */
function wordsOf(failure: unknown): string {
  return isRecord(failure) && typeof failure.message === 'string' ? failure.message : String(failure);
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
 * What a file is kept by: its link's address without the query, which carries the signature, so
 * the same stored file has the same key whatever reading signed it.
 *
 * @param link The file as a manifest links it.
 * @returns The key, or `null` for a file that is gone or whose address does not parse.
 */
function fileKey(link: GameFileEntry): string | null {
  if (link.url === null || !URL.canParse(link.url)) {
    return null;
  }
  const { origin, pathname } = new URL(link.url);
  return `${origin}${pathname}`;
}

/**
 * A hash of a script's code, which says whether two codes differ without keeping either: 53 bits
 * of two mixed 32-bit FNV-style lanes, plenty to tell one version of a script from the next.
 *
 * @param code The code.
 * @returns The hash, as text.
 */
function markOf(code: string): string {
  let first = 0xdeadbeef;
  let second = 0x41c6ce57;
  for (let at = 0; at < code.length; at += 1) {
    const unit = code.charCodeAt(at);
    first = Math.imul(first ^ unit, 2654435761);
    second = Math.imul(second ^ unit, 1597334677);
  }
  first = Math.imul(first ^ (first >>> 16), 2246822507) ^ Math.imul(second ^ (second >>> 13), 3266489909);
  second = Math.imul(second ^ (second >>> 16), 2246822507) ^ Math.imul(first ^ (first >>> 13), 3266489909);
  return (4294967296 * (2097151 & second) + (first >>> 0)).toString(36);
}

/**
 * The problems of a file that could not be had: one under each thing of the world that names it,
 * or under the file's own name where none does.
 *
 * @param name The file's name.
 * @param manifest The manifest that names it.
 * @returns The problems.
 */
function lackingOf(name: string, manifest: GameManifest): GameProblem[] {
  const message = `Its file “${name}” could not be downloaded.`;
  const things = (manifest.world?.things ?? []).filter((thing) => Object.values(thing).includes(name));
  if (things.length === 0) {
    return [{ where: name, message: `“${name}” could not be downloaded.` }];
  }
  return things.map((thing) => ({ where: typeof thing.id === 'string' ? thing.id : name, message }));
}

/**
 * Whether two lists of problems say the same.
 *
 * @param one A list.
 * @param other Another.
 * @returns Whether they hold the same problems in the same order.
 */
function sameProblems(one: GameProblem[], other: GameProblem[]): boolean {
  return (
    one.length === other.length &&
    one.every((problem, at) => {
      const that = other[at];
      return problem.where === that?.where && problem.message === that.message;
    })
  );
}

/**
 * Reads a stored list of string tuples, leaving out what is not one.
 *
 * @param value The stored value.
 * @param size How many strings each tuple holds.
 * @returns The tuples.
 */
function tuples(value: unknown, size: number): string[][] {
  if (!Array.isArray(value)) {
    return [];
  }
  return value.flatMap((entry: unknown) =>
    Array.isArray(entry) && entry.length === size && entry.every((part: unknown) => typeof part === 'string')
      ? [entry.map(String)]
      : [],
  );
}
