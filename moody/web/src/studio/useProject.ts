/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One open project's live data: the agent's event log, its engines, and its library.
 *
 * Opening a project reads the end of its log first, from where the oldest turn in it started, so
 * the conversation is drawn at once where the agent is now, and then fills in what came before in
 * the background, a page at a time toward the start, since the panels read the whole log (the
 * versions, what the agent last put on screen); the conversation keeps to its end while
 * those pages arrive above it. A log read during this page's life is kept in memory, by control
 * plane and project, so a session opened again shows at once and reads only what is new, and
 * goes on filling in where it stopped. Its library is kept the same way and drawn at once, while
 * a fresh reading brings it up to date and signs its addresses again. The end of the logs of the
 * projects open last, and their libraries, are also kept between visits (`lastKnown.ts`), which
 * puts them in memory before the studio opens, so a reloaded tab opens on them the same way.
 *
 * After that the log is read after a cursor, the highest event identifier seen, so each poll returns
 * only what is new. One poll is in flight at a time and the next is scheduled when it settles, its
 * pace counted from when the settled one began: every {@link LIVE_MS} while a turn runs in view
 * and the agent is being heard from (a message on its way to it, or an event within
 * {@link QUIET_MS}), so an answer it writes in snapshots a few times a second shows each within
 * about a quarter of a second; every {@link RUNNING_MS} while it runs quietly in view (a long
 * tool), or every second while it runs in a hidden tab; every five seconds while idle, and every
 * fifteen while the tab is hidden; and at once while the control plane says the log goes on past
 * the page it returned (`EventPage.more`). Sending a message or stopping a turn polls at once, and
 * so do the tab coming back into view and linking a repository, which starts a turn of the agent's
 * (`readNow`), and so does placing a ready-made piece in a game's world, whose `game` event then
 * reaches the game without waiting for an idle poll. The tab coming back into view does not wait on a read still in flight: one sent
 * before the tab was hidden, or before a phone froze it, can hang until the request times out, so
 * a new read takes its place, and the old one's outcome, whenever it settles, changes nothing.
 * From the moment a message is sent until the log shows its turn (the control plane takes a moment
 * to accept it, and the agent is spawned elsewhere), the page counts the turn as running and shows
 * the message as sent, so the person sees at once that the agent is on it and the composer does
 * not flicker back to idle; a message the control plane refuses leaves the conversation again. A message sent while a turn
 * runs is queued under it, and shows as queued until the log has the message itself: the turn's
 * other events say nothing of it.
 *
 * A read that fails is retried quietly: a request the browser dropped while the tab was hidden is
 * no news. The connection counts as lost ({@link ProjectData.connection}) when the browser says it
 * is offline, when the log has not been readable for {@link LOST_AFTER_MS} while the tab is in
 * view, or when a message could not be sent because no answer came at all (a refusal is the
 * sender's to show). Such a message is held, its sending still under way for whoever sent it, so
 * "Try again" ({@link ProjectData.retry}) sends it once more and reads the log at once. The first
 * read that succeeds ends the loss and hands a message still held back to its sender as not sent,
 * so its words stay where they were written rather than going out unseen; the person closing the
 * notice does the same, and the notice stays away until the next loss after a read succeeds.
 *
 * A session opened again from memory, or the tab coming back into view after it was hidden, has
 * something to catch up on: when the read that follows has not returned within
 * {@link CATCH_UP_MS}, the page says it is catching up ({@link ProjectData.catchingUp}) until that
 * read returns. Ordinary polls never say so, nor does a read that answers quickly.
 *
 * The person looks at a session while it is open and the tab is in view, so the session is marked
 * seen then ({@link ProjectCallbacks.onSeen}): as it opens, when the tab comes back into view, and
 * when an event that would ask for them arrives (a question, a card, an approval, a turn's end).
 * A turn's end then has the project list read again, once the mark is made, so the sidebar shows
 * what changed elsewhere without saying this session wants a look. It is also marked every few
 * minutes while the person is using the page (`presence.ts`), which is how the control plane knows
 * they have left; a message the agent left meanwhile (`away`) marks it only where they are using it.
 *
 * The first reading replays the log, which the conversation is folded from. It lasts until a read
 * comes back with nothing past it: a session opened again from memory or from the last visit
 * may be many pages behind, and what those pages hold happened while nobody looked. Events that
 * arrive after it are live, and also update what they describe: an `away` event with pictures
 * re-reads the library that holds them, a `library` event puts its asset in the
 * library or sets the library's sections, an `engine` event re-reads the engines, an approval
 * answered "always" re-reads the project, whose permissions it changed, and the end of a turn
 * marks the project as just changed, re-reads the balance the turn may have spent, and re-reads
 * the environment, whose connectors it may have changed. The latest `screen` event, live or replayed, is what
 * the agent last put on the screen ({@link ScreenRequest}), which the workspace shows until the
 * person picks something else, and a live one is also handed to the workspace as it arrives, so it
 * can bring the screen into view. A live `artifact` event, a page the agent just published or
 * updated, is handed to the workspace too, which opens it on a wide screen; a replayed one opens
 * nothing.
 *
 * Engines are re-read every three seconds while one is queued or starting, which is how an
 * engine the person started is seen coming up without the agent saying so, and while a running
 * Unreal engine is still cloning the project's repository, which is how its card follows the
 * clone to the project it found; the machine is busy cloning then, so reading it keeps nothing
 * awake that would otherwise stop, and the reading ends with the clone. A running engine
 * reported without stream links (by an event, since the log carries none, or by a listing that
 * could not mint them) keeps the ones it had, so a picture on screen never loses its frame.
 *
 * The media of the log (a tool's results, previews, what a card shows) are served from signed
 * addresses that expire, and the control plane signs them afresh for each reading. The page reads
 * each event once, so an address it holds can go stale while the project stays open. A link the
 * person follows to one of those files has the address signed again at the click (`FileLink.tsx`),
 * since a navigation that fails tells the page nothing. What a view shows renews itself:
 * {@link ProjectData.refreshLinks}, which a view calls when one of those files fails to load,
 * reads the log again from its start and takes the events as that reading returned them, and
 * reads the library again for the same reason. It runs at most once a minute, since a file that
 * is truly gone fails every time. A library reading that returns a file whose small picture is
 * still being made is followed by another a few seconds later, twice at most, so the pictures a
 * reading asked the control plane for appear in the session that asked.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ALWAYS,
  isMissing,
  NETWORK_ERROR,
  TURN_RUNNING,
  ApiError,
  type ArtifactData,
  type Asset,
  type ApprovalDecision,
  type ControlPlane,
  type EngineClock,
  type Environment,
  type LaunchRequest,
  type Library,
  type MessagePriority,
  type NewAsset,
  type Project,
  type BrowserRequest,
  type SentMessage,
  type Session,
  type StudioEvent,
  type TurnId,
  type ReadyMadeAdded,
  type AssetStatus,
  type ScreenPointer,
  type UiLock,
  type UnrealProject,
} from '../lib/api';
import { browserPresence, keepPresence } from './presence';
import { describeError, OUT_OF_CREDITS } from './messages';
import { connected, type Availability } from './useAccount';

/**
 * How often the log is read while a turn runs in view and the agent is being heard from: one read
 * of the events after the cursor takes a round trip and two small queries on the control plane, so
 * reads back to back at this pace bring a snapshot written between two of them on screen within
 * about a quarter of a second, without two ever being in flight.
 */
const LIVE_MS = 200;
/** How long after the agent was last heard from its turn counts as quiet, read at {@link RUNNING_MS}. */
const QUIET_MS = 10_000;
/** How often the log is read while a turn runs quietly in view, a long tool call for one. */
const RUNNING_MS = 500;
/** How often the log is read while a turn runs in a hidden tab. */
const RUNNING_HIDDEN_MS = 1000;
/** The least time between one read settling and the next starting, but for a page that is behind. */
const GAP_MS = 40;
/** How often the log is read while the project is idle and in view. */
const IDLE_MS = 5000;
/** How often the log is read while the tab is hidden. */
const HIDDEN_MS = 15_000;
/** How long to wait after a failed read before the next. */
const RETRY_MS = 5000;
/** How long the log has to be unreadable, while the tab is in view, before the connection counts as lost. */
const LOST_AFTER_MS = 20_000;
/** How long a read after a return to the session may take before the page says it is catching up. */
const CATCH_UP_MS = 250;
/** What a held message is handed back to its sender with, once it is no longer held. */
const NOT_SENT = 'Your message was not sent. Send it again when you are ready.';
/** The kinds of event that would ask for the person, which a session being looked at marks seen. */
const ASKING: ReadonlySet<StudioEvent['kind']> = new Set(['ask', 'approval', 'ui', 'turn_end']);

/**
 * A log read during this page's life, or restored from the last visit (`lastKnown.ts`), kept so
 * the session shows at once when it opens.
 */
export interface KeptLog {
  /** The events read, in log order. */
  events: StudioEvent[];
  /** The highest event identifier read. */
  cursor: number;
  /** The lowest event identifier read, where filling in goes on, or `null` once the log's start is read. */
  before: number | null;
}

/**
 * The logs read during this page's life, by control plane and project, the one open last at the
 * end of its map.
 */
const kept = new WeakMap<ControlPlane, Map<string, KeptLog>>();

/**
 * The libraries read during this page's life, by control plane and project, so a session opened
 * again draws its library at once while it is read afresh behind it.
 */
const keptLibraries = new WeakMap<ControlPlane, Map<string, Library>>();

/**
 * What the agent last put on the Screen among some events.
 *
 * @param events The events, in log order.
 * @returns The request of the newest `screen` event, or `null` where there is none.
 */
function lastScreen(events: readonly StudioEvent[]): ScreenRequest | null {
  const shown = events.findLast((event) => event.kind === 'screen');
  return shown?.kind === 'screen'
    ? { engineId: shown.data.engine_id, stream: shown.data.stream, eventId: shown.id }
    : null;
}

/**
 * The logs kept for a control plane.
 *
 * @param client The control plane.
 * @returns Its logs, by project.
 */
export function keptBy(client: ControlPlane): Map<string, KeptLog> {
  const logs = kept.get(client) ?? new Map<string, KeptLog>();
  kept.set(client, logs);
  return logs;
}

/**
 * The libraries kept for a control plane.
 *
 * @param client The control plane.
 * @returns Its libraries, by project.
 */
export function librariesOf(client: ControlPlane): Map<string, Library> {
  const libraries = keptLibraries.get(client) ?? new Map<string, Library>();
  keptLibraries.set(client, libraries);
  return libraries;
}
/** How long a sent message counts its turn as running before the log shows the turn. */
const TURN_GRACE_MS = 20_000;
/** How often the engines are re-read while one is coming up or cloning the project's repository. */
const ENGINE_POLL_MS = 3000;
/** How long after asking for the agent's worker to start the page asks again: the control plane's own minute. */
const WARM_MS = 60_000;
/** The least time between two readings of the whole log for fresh addresses. */
const LINK_REFRESH_MS = 60_000;
/** How long after a reading of the library whose pictures are still being made it is read again, and how often. */
const LIBRARY_REREAD_MS = 6000;
const LIBRARY_REREADS = 2;

/**
 * Whether a library holds a file whose small picture the control plane is still making: a
 * picture, a video, or a PDF without `thumb_url`, which a job it was asked for adds shortly.
 *
 * @param library The library as read.
 * @returns Whether any such file is there.
 */
function picturesPending(library: Library): boolean {
  return library.assets.some((asset) =>
    asset.media.some(
      (media) =>
        media.thumb_url === undefined &&
        (media.kind === 'image' || media.kind === 'video' || /\.pdf$/i.test(media.name ?? '')),
    ),
  );
}

/** A message the control plane accepted, shown as sent until the log has it. */
export interface PendingMessage {
  /** The turn it started, or the running one it was queued under; `null` while it is on its way. */
  turn: TurnId | null;
  /** Whether it was queued under a running turn. */
  queued: boolean;
  /** The message. */
  text: string;
  /** The interactive card it locks in, for a message a card's lock-in button sent. */
  ui?: UiLock;
  /** The library entries it attaches, by identifier. */
  attachments?: readonly string[];
  /** When it was sent, in milliseconds since the epoch. */
  at: number;
}

/** A lost connection, as the notice above the composer tells it. */
export interface ConnectionLost {
  /** When it began, in milliseconds since the epoch. */
  since: number;
  /** What failed, in plain words. */
  detail: string;
}

/** A message whose sending got no answer, held for "Try again" with its sender still waiting. */
interface HeldMessage {
  /** What it was sent with. */
  args: Parameters<ProjectData['send']>;
  /** Tells the sender it went out. */
  resolve: () => void;
  /** Tells the sender it did not. */
  reject: (reason: unknown) => void;
}

/**
 * Whether a request failed for want of a network rather than by a refusal.
 *
 * Only by what the request itself came to: a browser may say it is offline while requests get
 * through (a VPN, a virtual adapter), and an answer that refuses, such as no credits left, is
 * the server's word and is shown as such.
 *
 * @param failure What the request rejected with.
 * @returns `true` when no answer came.
 */
function unreachable(failure: unknown): boolean {
  return failure instanceof ApiError ? failure.status === NETWORK_ERROR : !navigator.onLine;
}

/**
 * Words what a failed read of the log came to.
 *
 * @param failure What the read rejected with.
 * @returns The sentence.
 */
function readDetail(failure: unknown): string {
  return `The conversation could not be read: ${failure instanceof Error ? failure.message : describeError(failure)}`;
}

/** What the agent last put on the screen: an engine, and which of its pictures. */
export interface ScreenRequest {
  /** The engine. */
  engineId: string;
  /** The picture's name, such as `Desktop` or `Unreal`. */
  stream: string;
  /** The event that asked for it, which tells one request from the next. */
  eventId: number;
}

/** What the open project's views render from, and the actions that change it. */
export interface ProjectData {
  /** The project's events, in log order. */
  events: StudioEvent[];
  /** Reads the log and the library again for freshly signed addresses, after a file failed to load. */
  refreshLinks: () => void;
  /** Reads what is new in the log at once, after an action elsewhere that starts a turn (linking a repository). */
  readNow: () => void;
  /**
   * Reads what is new in the log at once, and settles once that read has, so what is decided next
   * (a question answered for the person when their time runs out) goes by the log as it is now.
   */
  readFresh: () => Promise<void>;
  /** How far the log has come. */
  eventsStatus: Availability;
  /** Whether the log is held from its start, so what it does not hold never was. */
  eventsWhole: boolean;
  /** First event received live after the opening log and any catch-up pages. */
  firstLiveId: number | null;
  /** The connection, while it is lost and the person has not closed its notice; else `null`. */
  connection: ConnectionLost | null;
  /** Whether "Try again" is under way. */
  trying: boolean;
  /** Sends a held message again, then reads the log at once. */
  retry: () => void;
  /** Hides the notice of a lost connection until the next loss, handing a held message back as not sent. */
  dismissConnection: () => void;
  /** Whether a read after a return to the session is taking a moment. */
  catchingUp: boolean;
  /** Whether a turn is running, as the log says or as a message just sent implies. */
  running: boolean;
  /**
   * Whether the log has been read since the project was opened here; until then a log kept from
   * before shows, and {@link ProjectData.running} says nothing of a turn started meanwhile.
   */
  runningRead: boolean;
  /** The message just sent, until the log has it. */
  pending: PendingMessage | null;
  /**
   * Sends a message, starting a turn, or, while one runs, queued under it to be read as `priority`
   * says; with `ui`, the message locks in an interactive card, and with `attachments` it attaches
   * those entries of the library, queued or not; with `screen`, it says where in the movie on the
   * Screen the person is. Rejects with an `ApiError`, 409 for a card locked in while a turn runs.
   */
  send: (
    text: string,
    ui?: UiLock,
    priority?: MessagePriority,
    attachments?: readonly string[],
    screen?: ScreenPointer,
  ) => Promise<void>;
  /**
   * Keeps a file the person attaches to a message as an entry of the library, which the library
   * shows at once. Rejects with an `ApiError`, 413 for a file over the library's limit.
   */
  attach: (file: File, progress: (fraction: number) => void, signal: AbortSignal) => Promise<Asset>;
  /** Stops the running turn. Rejects with an `ApiError`. */
  stop: () => Promise<void>;
  /**
   * Says the person is about to write to the agent (the project opened, or they typed), so the agent's
   * worker starts ahead of their message. Asked of the control plane at most once every `WARM_MS`.
   */
  warm: () => void;
  /** Answers an approval the running turn waits on. Rejects with an `ApiError`. */
  approve: (approvalId: string, decision: ApprovalDecision) => Promise<void>;
  /** What the agent works with (connectors, subagents, skills), or `null` until it has loaded. */
  environment: Environment | null;
  /** How far the environment has come. */
  environmentStatus: Availability;
  /** The project's engines, as last read. */
  engines: Session[];
  /** How far the engines have come. */
  enginesStatus: Availability;
  /** Starts an engine. Rejects with an `ApiError`. */
  startEngine: (request: LaunchRequest) => Promise<Session>;
  /** Stops an engine. Rejects with an `ApiError`. */
  stopEngine: (id: string) => Promise<void>;
  /** Mints a link to a running engine's desktop, or to the picture named. Rejects with an `ApiError`. */
  link: (id: string, stream?: string) => Promise<string>;
  /** What the agent last put on the screen, or `null` before it has. */
  screenRequest: ScreenRequest | null;
  /** Lists the Unreal projects in a running Unreal engine's workspace. Rejects with an `ApiError`. */
  unrealProjects: (engineId: string) => Promise<UnrealProject[]>;
  /**
   * Reads when a running engine stops for want of use or restarts at its limit, which is not use of
   * it. Rejects with an `ApiError`: 409 or 404 once the engine is no longer running.
   */
  engineClock: (engineId: string) => Promise<EngineClock>;
  /** Counts as use of a running engine, so its idle stop starts over. Rejects with an `ApiError`. */
  keepEngine: (engineId: string) => Promise<EngineClock>;
  /** Lists the engines again, as after one of them ended out of the page's sight. */
  refreshEngines: () => Promise<void>;
  /** The library, or `null` until it has loaded. */
  library: Library | null;
  /** How far the library has come. */
  libraryStatus: Availability;
  /** The library's sections: the project's, then any only an asset names, in order. */
  sections: string[];
  /** Adds an asset, uploading a file to it when one is given. Rejects with an `ApiError`. */
  createAsset: (asset: NewAsset, file: File | null) => Promise<Asset>;
  /** Uploads a media file to an asset. Rejects with an `ApiError`. */
  uploadMedia: (assetId: string, file: File) => Promise<Asset>;
  /** Deletes an asset. Rejects with an `ApiError`. */
  deleteAsset: (assetId: string) => Promise<void>;
  /** Sets whether the project is built from an entry of its library. */
  setAssetStatus: (assetId: string, status: AssetStatus) => Promise<Asset>;
  /** Adds a section to the library. Rejects with an `ApiError`. */
  addSection: (name: string) => Promise<void>;
  /**
   * Adds a piece of the ready-made shelf to the library, and to a Three.js game's world where
   * `place` is set. Rejects with an `ApiError`.
   */
  addFromCatalog: (id: string, place: boolean) => Promise<ReadyMadeAdded>;
}

/** What the open project's data reports back to the studio around it. */
export interface ProjectCallbacks {
  /** Takes the project as a call returned it. */
  onProject: (project: Project) => void;
  /** Marks the project as just changed. */
  onTouched: () => void;
  /** Marks the project seen, as the person looks at it. */
  onSeen: () => Promise<void>;
  /** Reads the project list again, for what changed in other sessions. */
  onProjectsStale: () => void;
  /** Re-reads the balance. */
  onSpent: () => void;
  /** Follows the agent putting an engine on the screen, as it happens. */
  onScreen: (request: ScreenRequest) => void;
  /** Takes what the agent asks of an app in the person's tab, as it is asked. */
  onBrowserRequest: (request: BrowserRequest) => void;
  /** Takes a page the agent published or updated, as it is published, to open it beside the conversation. */
  onArtifact: (artifact: ArtifactData) => void;
  /** Called as a step of a turn is refused for want of a plan (a cloud engine, a video), to offer one. */
  onPlanNeeded: () => void;
}

/**
 * Puts a record in a list in place of the one with its identifier, or first when it is new.
 *
 * @param list The list.
 * @param record The record.
 * @returns The new list.
 */
function upsert<T extends { id: string }>(list: T[], record: T): T[] {
  return list.some((other) => other.id === record.id)
    ? list.map((other) => (other.id === record.id ? record : other))
    : [record, ...list];
}

/**
 * An engine as it was reported, with the stream links it had before where the report has none
 * while it still runs.
 *
 * @param list The engines as last listed.
 * @param engine The engine as reported.
 * @returns The engine to keep.
 */
function withStreams(list: Session[], engine: Session): Session {
  const streams = list.find((other) => other.id === engine.id)?.streams;
  return engine.streams === undefined && streams !== undefined && engine.status === 'running'
    ? { ...engine, streams }
    : engine;
}

/**
 * Loads and follows one project.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param project The project.
 * @param callbacks What the data reports back.
 * @returns The project's data and the actions over it.
 */
export function useProject(client: ControlPlane | null, project: Project, callbacks: ProjectCallbacks): ProjectData {
  const projectId = project.id;
  const [held] = useState(() => (client === null ? undefined : keptBy(client).get(projectId)));
  const [events, setEvents] = useState<StudioEvent[]>(held?.events ?? []);
  const [eventsWhole, setEventsWhole] = useState(held?.before === null);
  const [firstLiveId, setFirstLiveId] = useState<number | null>(null);
  const [eventsStatus, setEventsStatus] = useState<Availability>(
    client === null ? 'offline' : held === undefined ? 'loading' : 'ready',
  );
  const [lost, setLost] = useState<ConnectionLost | null>(null);
  const [dismissed, setDismissed] = useState(false);
  const [trying, setTrying] = useState(false);
  const [catchingUp, setCatchingUp] = useState(false);
  const heldMessage = useRef<HeldMessage | null>(null);
  /** Called once each when the next read of the log settles, for "Try again". */
  const readWaiters = useRef<(() => void)[]>([]);
  const [serverRunning, setServerRunning] = useState(false);
  const [runningRead, setRunningRead] = useState(false);
  const [pending, setPending] = useState<PendingMessage | null>(null);
  const [engines, setEngines] = useState<Session[]>([]);
  const [enginesStatus, setEnginesStatus] = useState<Availability>(client === null ? 'offline' : 'loading');
  const [library, setLibrary] = useState<Library | null>(() =>
    client === null ? null : (librariesOf(client).get(projectId) ?? null),
  );
  const [libraryStatus, setLibraryStatus] = useState<Availability>(
    client === null ? 'offline' : library === null ? 'loading' : 'ready',
  );
  const [screenRequest, setScreenRequest] = useState(() => lastScreen(held?.events ?? []));
  const [environment, setEnvironment] = useState<Environment | null>(null);
  const [environmentStatus, setEnvironmentStatus] = useState<Availability>(client === null ? 'offline' : 'loading');

  const cursor = useRef(held?.cursor ?? 0);
  const before = useRef(held === undefined ? null : held.before);
  useEffect(() => {
    if (client !== null && (events.length > 0 || cursor.current > 0)) {
      // Taken out and put back, so the map's order is the order the projects were last open in.
      const logs = keptBy(client);
      logs.delete(projectId);
      logs.set(projectId, { events, cursor: cursor.current, before: before.current });
    }
  }, [client, projectId, events]);
  useEffect(() => {
    if (client !== null && library !== null) {
      librariesOf(client).set(projectId, library);
    }
  }, [client, projectId, library]);
  const pendingRef = useRef<PendingMessage | null>(null);
  /** Whether the control plane last said a turn runs, which a message sent now is queued under. */
  const runningRef = useRef(false);
  /** When the agent was last heard from, or a message last sent to it, by `performance.now()`. */
  const heard = useRef(Number.NEGATIVE_INFINITY);
  const wake = useRef<() => void>(() => undefined);
  const latest = useRef(callbacks);
  useEffect(() => {
    latest.current = callbacks;
  });

  const refreshEngines = useCallback(async (): Promise<void> => {
    if (client === null) {
      return;
    }
    try {
      const listed = await client.listEngines(projectId);
      setEngines((previous) => listed.map((engine) => withStreams(previous, engine)));
      setEnginesStatus('ready');
    } catch (failure) {
      setEnginesStatus(isMissing(failure) ? 'missing' : 'failed');
    }
  }, [client, projectId]);

  const refreshEnvironment = useCallback(async (): Promise<void> => {
    if (client === null) {
      return;
    }
    try {
      const read = await client.environment(projectId);
      setEnvironment(read);
      setEnvironmentStatus('ready');
    } catch (failure) {
      // What was read before stays on screen; only a first read that fails says so.
      setEnvironmentStatus((previous) => (isMissing(failure) ? 'missing' : previous === 'ready' ? previous : 'failed'));
    }
  }, [client, projectId]);

  /**
   * Counts the connection as lost, keeping when the loss began if it already was.
   *
   * @param detail What failed, in plain words.
   * @param since When the failing began, where it began before now.
   */
  const noteLost = useCallback((detail: string, since = Date.now()): void => {
    setLost((previous) => ({ since: previous?.since ?? since, detail }));
  }, []);

  /** Hands a held message back to its sender as not sent, taking it out of the conversation. */
  const release = useCallback((): void => {
    const held = heldMessage.current;
    heldMessage.current = null;
    if (held !== null && pendingRef.current?.turn === null) {
      pendingRef.current = null;
      setPending(null);
    }
    held?.reject(new ApiError(NETWORK_ERROR, NOT_SENT));
  }, []);

  /** Applies what live events describe to the data they describe. */
  const applyLive = useCallback(
    (live: StudioEvent[]): void => {
      let reread = false;
      // The pictures of a message left while the person was away are named by their entries alone.
      if (client !== null && live.some((event) => event.kind === 'away' && event.data.pictures.length > 0)) {
        client
          .getLibrary(projectId)
          .then(setLibrary)
          .catch(() => {
            // The next opening of the project reads the library again.
          });
      }
      for (const event of live) {
        if (event.kind === 'library') {
          const { data } = event;
          if ('format' in data) {
            client
              ?.getProject(projectId)
              .then((fresh) => {
                latest.current.onProject(fresh);
              })
              .catch(() => {
                // The next opening of the project reads its kind.
              });
          }
          setLibrary((previous) => {
            if (previous === null) {
              return previous;
            }
            return 'asset' in data
              ? { ...previous, assets: upsert(previous.assets, data.asset) }
              : { ...previous, sections: data.sections };
          });
        } else if (event.kind === 'engine') {
          setEngines((previous) => upsert(previous, withStreams(previous, event.data.engine)));
          reread = true;
        } else if (event.kind === 'approval_result' && event.data.decision === ALWAYS) {
          client
            ?.getProject(projectId)
            .then((fresh) => {
              latest.current.onProject(fresh);
            })
            .catch(() => {
              // The Environment panel lists the permission once the project is next read.
            });
        } else if (event.kind === 'turn_end') {
          latest.current.onTouched();
          latest.current.onSpent();
          void refreshEnvironment();
        }
      }
      if (reread) {
        void refreshEngines();
      }
    },
    [client, projectId, refreshEngines, refreshEnvironment],
  );

  useEffect(() => {
    if (client === null) {
      return;
    }
    let canceled = false;
    let timer: number | undefined;
    let inFlight = false;
    // The read whose outcome counts: one a return to the session replaced settles unheard.
    let generation = 0;
    // The waiters of the read in flight, and whether it was catching up, which a read replacing it takes over.
    let inFlightWaiters: (() => void)[] = [];
    let inFlightCatching = false;
    // Whether the last read stopped short of the log's end, which has the next one read at once.
    let behind = false;
    let wanted = false;
    let first = true;
    let read = held !== undefined;
    let failingSince: number | null = null;
    // A return to the session asks the next read to say it is catching up, should it take a moment.
    let catchUpWanted = held !== undefined;
    let catchUpTimer: number | undefined;
    const readQueue = readWaiters.current;
    const looking = (): boolean => document.visibilityState === 'visible';
    const seen = (): Promise<void> => (looking() ? latest.current.onSeen() : Promise.resolve());
    // Whether the person is using the page, and the mark that says so while they do.
    const presence = keepPresence(browserPresence(), () => {
      void seen();
    });

    /** Fills in the log before what was read, a page at a time back to its start, retrying a page that fails. */
    const fill = async (): Promise<void> => {
      while (before.current !== null) {
        const upTo = before.current;
        try {
          const page = await client.listEventsBefore(projectId, upTo);
          if (canceled) {
            return;
          }
          before.current = page.first;
          const older = page.events.filter((event) => event.id < upTo);
          if (older.length > 0) {
            setEvents((previous) => [...older, ...previous]);
            const request = lastScreen(older);
            setScreenRequest((previous) => previous ?? request);
          }
        } catch {
          await new Promise((resolve) => window.setTimeout(resolve, RETRY_MS));
          if (canceled) {
            return;
          }
        }
      }
      setEventsWhole(true);
    };

    const schedule = (delay: number): void => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        void tick();
      }, delay);
    };

    /**
     * Reads the next page of the log and takes in what it holds.
     *
     * @param replaced Whether a later read has taken this one's place, after which it changes nothing.
     * @returns How long to wait before the next read.
     */
    const poll = async (replaced: () => boolean): Promise<number> => {
      try {
        const page = read
          ? await client.listEvents(projectId, cursor.current)
          : await client.listEventsBefore(projectId, null);
        if (canceled || replaced()) {
          return IDLE_MS;
        }
        if (!read) {
          read = true;
          before.current = page.first;
          void fill();
        }
        const after = cursor.current;
        if (page.cursor !== null) {
          cursor.current = Math.max(after, page.cursor);
        }
        const fresh = page.events.filter((event) => event.id > after);
        if (fresh.length > 0) {
          heard.current = performance.now();
          setEvents((previous) => [...previous, ...fresh]);
          if (!first) {
            setFirstLiveId((id) => id ?? fresh[0]?.id ?? null);
            applyLive(fresh);
            // Only what is asked while this page looks on: a request the log replays was asked of an
            // earlier page, and was answered or given up on long ago.
            for (const event of fresh) {
              if (event.kind === 'browser_request') {
                latest.current.onBrowserRequest(event.data);
              } else if (event.kind === 'artifact') {
                latest.current.onArtifact(event.data);
              } else if (event.kind === 'error' && event.data.limit === 'plan') {
                latest.current.onPlanNeeded();
              }
            }
          }
          // What is written outside a turn may be written with nobody there (a message left while the
          // person was away, and its card), so only somebody there marks it seen.
          const asks = (event: StudioEvent): boolean =>
            event.kind === 'away' || (event.kind === 'ui' && event.turn_id === null)
              ? presence.here()
              : ASKING.has(event.kind);
          if (!first && fresh.some(asks)) {
            const ended = fresh.some((event) => event.kind === 'turn_end');
            void seen().finally(() => {
              if (ended) {
                latest.current.onProjectsStale();
              }
            });
          }
          const request = lastScreen(fresh);
          if (request !== null) {
            setScreenRequest(request);
            if (!first) {
              latest.current.onScreen(request);
            }
          }
        }
        const waiting = pendingRef.current;
        if (
          waiting !== null &&
          (fresh.some(
            (event) =>
              (waiting.turn !== null && event.turn_id === waiting.turn && !waiting.queued) ||
              (event.kind === 'user_message' && event.data.scheduled === undefined && event.data.text === waiting.text),
          ) ||
            Date.now() - waiting.at > TURN_GRACE_MS)
        ) {
          pendingRef.current = null;
          setPending(null);
        }
        runningRef.current = page.running;
        setServerRunning(page.running);
        setRunningRead(true);
        setEventsStatus('ready');
        failingSince = null;
        setLost(null);
        setDismissed(false);
        release();
        // A page that moved the cursor nowhere is not read again at once, whatever it says follows.
        behind = page.more && cursor.current > after;
        first &&= behind;
        if (behind) {
          return 0;
        }
        if (page.running || pendingRef.current !== null) {
          if (!looking()) {
            return RUNNING_HIDDEN_MS;
          }
          return pendingRef.current !== null || performance.now() - heard.current < QUIET_MS ? LIVE_MS : RUNNING_MS;
        }
        return looking() ? IDLE_MS : HIDDEN_MS;
      } catch (failure) {
        if (canceled || replaced()) {
          return RETRY_MS;
        }
        behind = false;
        if (isMissing(failure)) {
          setEventsStatus('missing');
          // A control plane without the studio's routes may be upgraded while the page is open.
          return 60_000;
        }
        failingSince ??= Date.now();
        if (looking() && Date.now() - failingSince >= LOST_AFTER_MS) {
          noteLost(readDetail(failure), failingSince);
        }
        return RETRY_MS;
      }
    };

    /**
     * Reads the log, unless a read is in flight, in which case another follows it at once.
     *
     * @param replace Whether to read now all the same, in place of the read in flight, which then
     *   settles unheard: a read sent before the tab was hidden or frozen can hang until it times out.
     */
    const tick = async (replace = false): Promise<void> => {
      if (inFlight && !replace) {
        wanted = true;
        return;
      }
      const taken = inFlight ? { waiters: inFlightWaiters, catching: inFlightCatching } : null;
      inFlight = true;
      generation += 1;
      const mine = generation;
      const waiters = [...(taken?.waiters ?? []), ...readQueue.splice(0)];
      const catching = catchUpWanted || taken?.catching === true;
      inFlightWaiters = waiters;
      inFlightCatching = catching;
      catchUpWanted = false;
      if (catching) {
        window.clearTimeout(catchUpTimer);
        catchUpTimer = window.setTimeout(() => {
          setCatchingUp(true);
        }, CATCH_UP_MS);
      }
      const began = performance.now();
      const delay = await poll(() => mine !== generation);
      if (mine !== generation) {
        return;
      }
      inFlight = false;
      inFlightWaiters = [];
      if (catching && behind) {
        // Still short of the log's end: the read that follows at once goes on catching up.
        catchUpWanted = true;
      } else if (catching) {
        window.clearTimeout(catchUpTimer);
        setCatchingUp(false);
      }
      for (const settled of waiters) {
        settled();
      }
      if (!canceled) {
        // A pace counts from when this read began, so a slow read is followed sooner, never at once.
        schedule(wanted || delay === 0 ? 0 : Math.max(GAP_MS, delay - (performance.now() - began)));
        wanted = false;
      }
    };

    wake.current = () => {
      schedule(0);
    };
    void tick();
    void seen();
    if (read && before.current !== null) {
      void fill();
    }
    const onVisibility = (): void => {
      if (looking()) {
        // What failed while the tab was hidden counts for nothing: the reading starts over now.
        failingSince = null;
        catchUpWanted = true;
        if (inFlight) {
          window.clearTimeout(timer);
          void tick(true);
        } else {
          schedule(0);
        }
        void seen();
      }
    };
    const onOffline = (): void => {
      noteLost('Your browser is offline.');
    };
    const onOnline = (): void => {
      schedule(0);
    };
    if (!navigator.onLine) {
      onOffline();
    }
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('offline', onOffline);
    window.addEventListener('online', onOnline);
    return () => {
      canceled = true;
      presence.stop();
      window.clearTimeout(timer);
      window.clearTimeout(catchUpTimer);
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('offline', onOffline);
      window.removeEventListener('online', onOnline);
      wake.current = () => undefined;
      for (const settled of readQueue.splice(0)) {
        settled();
      }
      release();
    };
  }, [client, projectId, applyLive, held, noteLost, release]);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .listEngines(projectId)
      .then((listed) => {
        if (current) {
          setEngines(listed);
          setEnginesStatus('ready');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setEnginesStatus(isMissing(failure) ? 'missing' : 'failed');
        }
      });
    let reread: number | undefined;
    /**
     * Reads the library, and again a little later while its pictures are being made, at most
     * {@link LIBRARY_REREADS} times, so the pictures a reading asked for appear in this session.
     * A library already held stays on screen when a reading fails.
     *
     * @param rereads How many times it was read again already.
     */
    const readLibrary = (rereads: number): void => {
      client
        .getLibrary(projectId)
        .then((loaded) => {
          if (current) {
            setLibrary(loaded);
            setLibraryStatus('ready');
            if (rereads < LIBRARY_REREADS && picturesPending(loaded)) {
              reread = window.setTimeout(() => {
                readLibrary(rereads + 1);
              }, LIBRARY_REREAD_MS);
            }
          }
        })
        .catch((failure: unknown) => {
          if (current) {
            setLibraryStatus((previous) =>
              isMissing(failure) ? 'missing' : previous === 'ready' ? previous : 'failed',
            );
          }
        });
    };
    readLibrary(0);
    client
      .getProject(projectId)
      .then((fresh) => {
        if (current) {
          latest.current.onProject(fresh);
        }
      })
      .catch(() => {
        // The list's copy of the project stands in until the next change returns a fresh one.
      });
    client
      .environment(projectId)
      .then((read) => {
        if (current) {
          setEnvironment(read);
          setEnvironmentStatus('ready');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setEnvironmentStatus(isMissing(failure) ? 'missing' : 'failed');
        }
      });
    return () => {
      current = false;
      window.clearTimeout(reread);
    };
  }, [client, projectId]);

  // An engine still cloning the project's repository is followed too, until its machine reports the clone over
  const comingUp = engines.some(
    (engine) => engine.status === 'queued' || engine.status === 'starting' || engine.clone?.state === 'cloning',
  );
  useEffect(() => {
    if (!comingUp) {
      return;
    }
    const interval = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        void refreshEngines();
      }
    }, ENGINE_POLL_MS);
    return () => {
      window.clearInterval(interval);
    };
  }, [comingUp, refreshEngines]);

  const readNow = useCallback((): void => {
    wake.current();
  }, []);

  const readFresh = useCallback(
    (): Promise<void> =>
      new Promise<void>((resolve) => {
        readWaiters.current.push(resolve);
        wake.current();
      }),
    [],
  );

  const linksRead = useRef(0);
  const refreshLinks = useCallback((): void => {
    if (client === null || Date.now() - linksRead.current < LINK_REFRESH_MS) {
      return;
    }
    linksRead.current = Date.now();
    const upTo = cursor.current;
    void (async (): Promise<void> => {
      const fresh = new Map<number, StudioEvent>();
      try {
        for (let after = 0; after < upTo; ) {
          const page = await client.listEvents(projectId, after);
          for (const event of page.events) {
            fresh.set(event.id, event);
          }
          if (page.cursor === null || page.cursor <= after) {
            break;
          }
          after = page.cursor;
        }
      } catch {
        // The addresses held stay as they are; the next file that fails asks again.
        return;
      }
      setEvents((previous) => previous.map((event) => fresh.get(event.id) ?? event));
    })();
    client
      .getLibrary(projectId)
      .then(setLibrary)
      .catch(() => {
        // The library held stays as it is; the next file that fails asks again.
      });
  }, [client, projectId]);

  const deliver = useCallback(
    async (
      text: string,
      ui?: UiLock,
      priority?: MessagePriority,
      attachments?: readonly string[],
      screen?: ScreenPointer,
    ): Promise<void> => {
      const sending: PendingMessage = {
        turn: null,
        queued: runningRef.current,
        text,
        at: Date.now(),
        ...(ui === undefined ? {} : { ui }),
        ...(attachments === undefined || attachments.length === 0 ? {} : { attachments }),
      };
      pendingRef.current = sending;
      setPending(sending);
      heard.current = performance.now();
      let sent: SentMessage;
      try {
        sent = await connected(client).sendMessage(projectId, text, ui, priority, attachments, screen);
      } catch (failure) {
        // One that got no answer stays on screen while it is held (`hold`), and leaves with it.
        if (pendingRef.current === sending && !unreachable(failure)) {
          pendingRef.current = null;
          setPending(null);
        }
        throw failure;
      }
      // A read that came back meanwhile with the message in the log has let it go already.
      if (pendingRef.current === sending) {
        const message: PendingMessage = { ...sending, turn: sent.turn_id, queued: sent.queued, at: Date.now() };
        pendingRef.current = message;
        setPending(message);
      }
      latest.current.onTouched();
      wake.current();
    },
    [client, projectId],
  );

  /**
   * Holds a message whose sending got no answer, handing back any held before it, and counts the
   * connection as lost, showing the card again though the person closed it: a message held out of
   * sight would leave its sender waiting with no way to send it again.
   *
   * @param message The message and its sender.
   * @param failure What sending it rejected with.
   */
  const hold = useCallback(
    (message: HeldMessage, failure: unknown): void => {
      release();
      heldMessage.current = message;
      setDismissed(false);
      noteLost(`A message could not be sent: ${describeError(failure)}`);
    },
    [release, noteLost],
  );

  const send = useCallback(
    async (...args: Parameters<ProjectData['send']>): Promise<void> => {
      try {
        await deliver(...args);
      } catch (failure) {
        if (failure instanceof ApiError && failure.status === OUT_OF_CREDITS) {
          // A message refused for want of credits says the balance shown is stale.
          latest.current.onSpent();
        }
        if (!unreachable(failure)) {
          throw failure;
        }
        await new Promise<void>((resolve, reject) => {
          hold({ args, resolve, reject }, failure);
        });
      }
    },
    [deliver, hold],
  );

  const retrying = useRef(false);
  const retry = useCallback((): void => {
    if (retrying.current) {
      return;
    }
    retrying.current = true;
    setTrying(true);
    void (async (): Promise<void> => {
      const held = heldMessage.current;
      heldMessage.current = null;
      if (held !== null) {
        try {
          await deliver(...held.args);
          held.resolve();
        } catch (failure) {
          if (unreachable(failure)) {
            hold(held, failure);
          } else {
            held.reject(failure);
          }
        }
      }
      await new Promise<void>((resolve) => {
        readWaiters.current.push(resolve);
        wake.current();
      });
      retrying.current = false;
      setTrying(false);
    })();
  }, [deliver, hold]);

  const dismissConnection = useCallback((): void => {
    setDismissed(true);
    release();
  }, [release]);

  const approve = useCallback(
    async (approvalId: string, decision: ApprovalDecision): Promise<void> => {
      try {
        await connected(client).approve(projectId, approvalId, decision);
      } finally {
        // Recorded or not, the log says how the approval ended.
        wake.current();
      }
    },
    [client, projectId],
  );

  const stop = useCallback(async (): Promise<void> => {
    try {
      await connected(client).stopTurn(projectId);
    } finally {
      pendingRef.current = null;
      setPending(null);
      wake.current();
    }
  }, [client, projectId]);

  const warmed = useRef(Number.NEGATIVE_INFINITY);
  const warm = useCallback((): void => {
    if (client === null || performance.now() - warmed.current < WARM_MS) {
      return;
    }
    warmed.current = performance.now();
    // A worker that did not start ahead only makes the next message wait as it would have.
    client.warmAgent(projectId).catch(() => undefined);
  }, [client, projectId]);
  useEffect(() => {
    warmed.current = Number.NEGATIVE_INFINITY;
    warm();
  }, [warm]);

  const startEngine = useCallback(
    async (request: LaunchRequest): Promise<Session> => {
      try {
        const engine = await connected(client).startEngine(projectId, request);
        setEngines((previous) => upsert(previous, withStreams(previous, engine)));
        return engine;
      } finally {
        latest.current.onSpent();
      }
    },
    [client, projectId],
  );

  const stopEngine = useCallback(
    async (id: string): Promise<void> => {
      const engine = await connected(client).stopSession(id);
      setEngines((previous) => upsert(previous, engine));
      latest.current.onSpent();
    },
    [client],
  );

  const link = useCallback(
    async (id: string, stream?: string): Promise<string> => connected(client).sessionLink(id, stream),
    [client],
  );

  const unrealProjects = useCallback(
    async (engineId: string): Promise<UnrealProject[]> => connected(client).unrealProjects(projectId, engineId),
    [client, projectId],
  );

  const engineClock = useCallback(
    async (engineId: string): Promise<EngineClock> => connected(client).engineClock(projectId, engineId),
    [client, projectId],
  );

  const keepEngine = useCallback(
    async (engineId: string): Promise<EngineClock> => connected(client).keepEngine(projectId, engineId),
    [client, projectId],
  );

  const putAsset = useCallback((asset: Asset): void => {
    setLibrary((previous) =>
      previous === null
        ? { sections: [asset.section], assets: [asset] }
        : { ...previous, assets: upsert(previous.assets, asset) },
    );
  }, []);

  const uploadMedia = useCallback(
    async (assetId: string, file: File): Promise<Asset> => {
      const asset = await connected(client).uploadMedia(projectId, assetId, file);
      putAsset(asset);
      return asset;
    },
    [client, projectId, putAsset],
  );

  const attach = useCallback(
    async (file: File, progress: (fraction: number) => void, signal: AbortSignal): Promise<Asset> => {
      const made = await connected(client).attach(projectId, file, progress, signal);
      putAsset(made);
      return made;
    },
    [client, projectId, putAsset],
  );

  const createAsset = useCallback(
    async (asset: NewAsset, file: File | null): Promise<Asset> => {
      const made = await connected(client).createAsset(projectId, asset);
      putAsset(made);
      return file === null ? made : uploadMedia(made.id, file);
    },
    [client, projectId, putAsset, uploadMedia],
  );

  const deleteAsset = useCallback(
    async (assetId: string): Promise<void> => {
      await connected(client).deleteAsset(projectId, assetId);
      setLibrary((previous) =>
        previous === null ? previous : { ...previous, assets: previous.assets.filter((asset) => asset.id !== assetId) },
      );
    },
    [client, projectId],
  );

  const setAssetStatus = useCallback(
    async (assetId: string, status: AssetStatus): Promise<Asset> => {
      const asset = await connected(client).setAssetStatus(projectId, assetId, status);
      putAsset(asset);
      return asset;
    },
    [client, projectId, putAsset],
  );

  const addFromCatalog = useCallback(
    async (id: string, place: boolean): Promise<ReadyMadeAdded> => {
      const added = await connected(client).addFromCatalog(projectId, id, place);
      putAsset(added.entry);
      if (added.placed !== null) {
        // The world changed outside a turn: its `game` event is read now rather than at the next idle poll.
        readNow();
      }
      return added;
    },
    [client, projectId, putAsset, readNow],
  );

  const sections = useMemo(() => {
    const ordered = [...(library?.sections ?? []), ...project.library_sections];
    for (const asset of library?.assets ?? []) {
      ordered.push(asset.section);
    }
    return [...new Set(ordered.filter((section) => section.trim() !== ''))];
  }, [library, project.library_sections]);

  const addSection = useCallback(
    async (name: string): Promise<void> => {
      const trimmed = name.trim();
      if (trimmed === '' || sections.includes(trimmed)) {
        return;
      }
      const changed = await connected(client).updateProject(projectId, { library_sections: [...sections, trimmed] });
      latest.current.onProject(changed);
      setLibrary((previous) => (previous === null ? previous : { ...previous, sections: changed.library_sections }));
    },
    [client, projectId, sections],
  );

  return {
    events,
    refreshLinks,
    readNow,
    readFresh,
    eventsStatus,
    eventsWhole,
    firstLiveId,
    connection: dismissed ? null : lost,
    trying,
    retry,
    dismissConnection,
    catchingUp: catchingUp && lost === null,
    running: serverRunning || pending !== null,
    runningRead,
    pending,
    send,
    attach,
    stop,
    warm,
    approve,
    environment,
    environmentStatus,
    engines,
    enginesStatus,
    startEngine,
    stopEngine,
    link,
    screenRequest,
    unrealProjects,
    engineClock,
    keepEngine,
    refreshEngines,
    library,
    libraryStatus,
    sections,
    createAsset,
    uploadMedia,
    deleteAsset,
    setAssetStatus,
    addSection,
    addFromCatalog,
  };
}

/**
 * Words a refused message for the composer, where 409 means a card was locked in while a turn
 * still runs rather than a limit.
 *
 * @param error What sending rejected with.
 * @returns The sentence, or `null` when the refusal is not that one.
 */
export function turnRunningText(error: unknown): string | null {
  return error instanceof ApiError && error.status === TURN_RUNNING
    ? 'The agent is still working on the last message. Wait for it to finish, or stop it.'
    : null;
}
