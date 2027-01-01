/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The open project: its header, conversation, and composer in the center, and in the right column
 * the Screen, then Environment (engines, repositories, and what the agent works with) right under
 * it, then Socials (where this project's agent posts, each connected in this project alone:
 * `SocialsPanel.tsx`, `useSocials.ts`, with the ad accounts its agent manages under them: `useAds.ts`),
 * then Scheduled tasks, those Moody runs at their times (`schedule/SchedulePanel.tsx`), which stand
 * right under the Screen instead in a project that has any, since they are work going on, then Ads,
 * the plan and the figures of those accounts, which opens a dashboard over the window
 * (`ads/AdsPanel.tsx`),
 * then the Subagents while one works, then the Latest (the newest version of
 * the piece, once the session has shown one and while the Screen shows something else) and the
 * Library, which starts folded.
 *
 * It renders three regions of the studio's grid (`studio.css`) and is keyed by the project, so
 * opening another project starts its data afresh. Each region knows how to lead to the others: a
 * tag in the agent's prose opens its asset in the library, a started engine goes on the screen,
 * and the screen's empty state leads to the Environment panel, unfolding the panel and showing
 * the right column. Every module of the right column folds, and so does each section inside
 * Environment; what is folded is remembered per project (`folds.ts`).
 *
 * On a narrow screen the right column is a view of its own, in the conversation's place under the
 * header, and the header's two icons open the sidebar's drawer and switch between the two views.
 * What the person asks to see (an engine, a picture, a panel) shows that view; what the agent puts
 * on screen does not, and leaves them reading. Leading back to an entry of the conversation shows
 * the conversation again. The view that is not shown stays mounted, so a stream stays loaded.
 *
 * What the screen shows is chosen here. While no engine is at work on it, that is the work itself
 * (`work.ts`): the piece the project was left at, or the one a running turn makes, or an earlier one
 * the person went back to, until a newer one arrives. The engine that takes its place, and which of
 * its pictures (an Unreal engine's Desktop, and Unreal or its Game view), is chosen by whoever chose
 * last: the person, with the screen's toggle, its keys, or an engine's card, or the agent, whose
 * `screen` event the screen follows as it arrives and shows on opening the project until the person
 * picks something else.
 *
 * The conversation is folded here from the project's events, once for both the views that read
 * it: the center pane, and the library's Process tab, which gathers the media the session showed
 * and leads from each file back to the entry it appeared in (`reveal`).
 *
 * A project created from a link into the studio arrives with its first message, which is sent
 * once the project is open, so it shows as sent at once. One that a visitor's first reply became
 * as they signed in (`arrived`) opens with that reply in full, the message box focused, and a
 * polite word that they are signed in.
 *
 * A page the agent published opens in a viewer that takes the right column's place
 * (`ArtifactViewer.tsx`): when the person opens its card, or, on a wide screen, as the agent
 * publishes or updates it while the project is open, never for one the log replays. On a narrow
 * screen the viewer covers the conversation, so a live publish only adds its card there, and the
 * person opens it with a tap. The newest version of the page's name is the one shown, so an
 * update shows in a viewer already open on it, and one published while the viewer slides closed
 * keeps it open: whether it is closing is the workspace's state (`viewing.leaving`), which a
 * publish clears. Beside the viewer the conversation is narrower, so its header drops the
 * repository and keeps the project's name readable. The right column stays mounted under the
 * viewer, inert, so a stream on the Screen goes on; on a narrow screen, and expanded, the viewer
 * fills the window and the conversation under it is inert too.
 *
 * A tab opened from the viewer's "open in a new tab" names the page in its address
 * (`artifactTab.ts`): the viewer opens on it, expanded, once the log read holds it, and a name the
 * log never holds leaves the project open as usual. The parameter stays while that page is open, so
 * a reload stays on it, and goes when the viewer closes or shows another page.
 *
 * A project whose kind is a game played in the tab (`useGameEngine.ts`) has the game from the start:
 * it stands first among the project's engines, and the screen shows it while it is the project's
 * work. The starter nobody changed is that only until the first message: what the project makes
 * after it is, whatever it is. What the agent asks of the game arrives as it does for an app in the
 * tab, and puts it on screen for as long as the turn goes on without newer work. The person can put
 * it there too, until newer work arrives. A project that became an Unreal one keeps its browser
 * game on screen until an engine runs or newer work arrives. The welcome of a project with no
 * conversation yet leads to it with one button, which on a narrow screen opens the Screen's view and
 * on a wide one enters focus mode with the keys in the game.
 *
 * While subagents work, the tag over the composer that counts them leads to the Subagents panel the
 * same way, unfolding it and showing the right column (on a narrow screen, its view).
 *
 * A step of the agent's refused for want of a plan (a cloud engine, a video) opens the plans as it
 * arrives, once per such step, beside the line it leaves in the conversation.
 *
 * Files dropped anywhere on the center pane, the conversation or the composer, are attached to
 * the next message (`useAttachments.ts`), which the composer shows and sends.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState, type DragEvent, type RefObject } from 'react';
import { PanelLeftOpen, PanelRightClose, PanelRightOpen } from 'lucide-react';
import {
  BROWSER_TIER,
  browserEngineId,
  HOSTED_NETWORKS,
  isActive,
  type AgentModels,
  type ControlPlane,
  type Run,
  type Project,
  type Session,
  type TurnLimit,
} from '../lib/api';
import { AUTO_REGION, asksKind, brand, catalog, findDiscipline, projectGame, startsFor } from '../lib/catalog';
import { askFor, firstSend, unfinished } from '../lib/starts';
import { ENGINE_PARAMETER, engineInAddress } from '../lib/engineHost';
import { adWaysFor } from './adConnect';
import { AdsPanel } from './ads/AdsPanel';
import { AskNote } from './ads/AskNote';
import { useAsking } from './ads/useAsking';
import { useDepartment } from './ads/useDepartment';
import { ArtifactViewer } from './ArtifactViewer';
import { pageAddress, pageInAddress, withoutPage } from './artifactTab';
import { useCreditsWay } from './billing/credits';
import { Composer } from './Composer';
import { Conversation } from './Conversation';
import { AgentEnvironment } from './EnvironmentAgent';
import { EngineSection, GitHubSection, type EpicReturn, type GitHubReturn } from './EnvironmentPanel';
import { GitHubMark } from './Menu';
import { FileLinks } from './FileLink';
import { ViewerHost } from './viewer/ViewerHost';
import { MadeWithViews } from './MadeWith';
import { FoldsContext, useFolds } from './folds';
import { useNow } from './hooks';
import { LatestBody } from './LatestPanel';
import { libraryLeads } from './leads';
import { LibraryBody } from './LibraryPanel';
import { WorkingBody } from './WorkingPanel';
import { describeError } from './messages';
import { Panel } from './Panel';
import { SocialsPanel, type SocialReturn } from './SocialsPanel';
import { useAds } from './useAds';
import { DisciplineIcon } from '../components/DisciplineIcon';
import { disciplineName, normalizeTag } from './present';
import { describeAnswer } from './ui/answer';
import type { Uploaded } from './ui/context';
import { pointerStore } from './pointing';
import { Stage, type StreamStandIn } from './Stage';
import { doingText } from './activity';
import {
  buildTranscript,
  newestArtifacts,
  newestMovie,
  openQuestion,
  processMedia,
  versions,
  workingSubagents,
  type Reveal,
} from './transcript';
import { connected, type Account, type Epic, type GitHub, type Projects } from './useAccount';
import type { PageShareCalls } from './pageShare';
import type { WebLinkCalls } from './webLink';
import type { LibraryWrites } from './browserEngine';
import { useBrowserEngines } from './useBrowserEngine';
import { useGameEngine, type GameView } from './useGameEngine';
import { useReadyMade } from './useReadyMade';
import { useAttachments } from './useAttachments';
import { boardPictures, useHandover, type HandoverCalls } from './unrealEditor';
import { useNaming } from './useNaming';
import { useProject } from './useProject';
import { ScheduleContext } from './schedule/context';
import { ScheduleDialog } from './schedule/ScheduleDialog';
import { SchedulePanel, type ScheduleView } from './schedule/SchedulePanel';
import { hasTasks, useSchedule } from './schedule/useSchedule';
import { useSocials } from './useSocials';
import { openViewer } from './viewer/context';
import { viewerItem } from './viewer/items';
import { takeServices } from './take/context';
import { workNow, workPage, workPlace } from './work';

/** A module of the right column, by the id it folds under. */
type Module = 'screen' | 'working' | 'latest' | 'environment' | 'socials' | 'schedule' | 'ads' | 'library';

/** A picture of an engine, as the person or the agent put it on screen. */
interface Picked {
  /** The engine. */
  engineId: string;
  /** The picture's name. */
  stream: string;
}

/** Why the agent cannot be reached where the control plane says it is not switched on. */
export const AGENT_OFF =
  'The agent is not switched on for this server yet: it needs its model key. Engines and the library still work.';

/** What a project made in a new conversation (`NewChat.tsx`) starts with. */
export interface FirstMessage {
  /** The words written there. */
  text: string;
  /** Whether they are sent at once, rather than left in the composer. */
  send: boolean;
  /** The files attached there, which the composer attaches. */
  files: readonly File[];
  /** Whether the words are sent only where no turn runs, and dropped where one does. */
  idleOnly?: boolean;
}

/** Props of {@link Workspace}. */
interface WorkspaceProps {
  /** The control plane, or `null` when none is connected. */
  client: ControlPlane | null;
  /** The open project. */
  project: Project;
  /** The account and what the control plane can do. */
  account: Account;
  /** The loops and models the agent can run on, which name each turn's in the conversation; `null` until read. */
  agent: AgentModels | null;
  /** The projects, which the open one reports its changes to. */
  projects: Projects;
  /** The GitHub connection. */
  github: GitHub;
  /** The outcome of a return from GitHub, shown once. */
  githubReturned: GitHubReturn;
  /** The Epic connection, which Unreal Engine's editor is pulled with. */
  epic: Epic;
  /** The outcome of a return from connecting Epic, shown once. */
  epicReturned: EpicReturn;
  /** The outcome of a return from Discord's page or a hosted sign-in page, until the Socials panel takes it. */
  socialReturned: SocialReturn;
  /** Called once the Socials panel has taken that return, so no other project shows it again. */
  onSocialReturnTaken: () => void;
  /** A scheduled run to show in the conversation, asked for from another project, or `null`. */
  openRun: string | null;
  /** Opens another project, on a scheduled run of it where one is named. */
  onOpenRun: (projectId: string, runId: string | null) => void;
  /** What the scheduled tasks' dialog opens on as the project does, which only the demo asks for. */
  scheduleStart?: ScheduleView | null;
  /** Whether focus mode is on. */
  focus: boolean;
  /** Turns focus mode on or off. */
  onFocus: (focus: boolean) => void;
  /** Whether the screen is narrow: the sidebar a drawer, and the right column a view in the conversation's place. */
  narrow: boolean;
  /** Opens the sidebar's drawer on a narrow screen. */
  onOpenSidebar: () => void;
  /** Whether the right column is folded away, or, on a narrow screen, the conversation shown in its place. */
  paneCollapsed: boolean;
  /** Folds or unfolds the right column, or, on a narrow screen, switches to the conversation or to it. */
  onPaneCollapsed: (collapsed: boolean) => void;
  /**
   * Takes what is sent from this project while another is being made or found to open in its
   * place, so a message typed in that moment goes to the new project's box and cannot land here;
   * `null` or absent the rest of the time.
   */
  onHeld?: ((text: string) => void) | null;
  /** What a project just made in a new conversation starts with, or `null`. */
  firstMessage: FirstMessage | null;
  /** Called once the first message has been sent or put in the composer. */
  onFirstMessageTaken: () => void;
  /** Whether the project is the one a first reply written before the sign-in just became. */
  arrived?: boolean;
  /** The style the project was started in, which its empty conversation asks about; `undefined` for none. */
  styleId?: string;
  /** Opens Settings on Connections, where the accounts the agent's connectors stand on are managed. */
  onConnections: () => void;
  /** Opens Settings on the Agent tab, at the limit a turn reached, or `null` where there are none to set. */
  onLimits: ((reached: TurnLimit) => void) | null;
  /** Opens a session left unfinished and goes on with it. */
  onContinue: (project: Project) => void;
  /** Opens Settings on the Memory tab. */
  onMemory: () => void;
  /** Opens Settings on the Agent tab, where work done while the person is away is turned off, or `null`. */
  onAwaySettings: (() => void) | null;
  /** Drawn instead of the stream, where there is none to show. */
  standIn?: StreamStandIn;
  /** Told whether a turn of the project is running, as that changes, and that none is once it closes. */
  onRunning?: (running: boolean) => void;
}

/**
 * Renders the open project's regions.
 *
 * @param props The component's props.
 * @returns The center, the stage, and the right column, as children of the studio's grid.
 */
export function Workspace(props: WorkspaceProps) {
  const { client, project, account, projects, github, focus, onFocus, narrow } = props;
  // The app this tab was opened to run, from the tab that had it (the Screen's "open in a new tab").
  const [takenOver] = useState(engineInAddress);
  const locals = useBrowserEngines(project, client, takenOver);
  useEffect(() => {
    const address = new URL(window.location.href);
    if (address.searchParams.has(ENGINE_PARAMETER)) {
      address.searchParams.delete(ENGINE_PARAMETER);
      window.history.replaceState(null, '', address);
    }
  }, []);
  // A step the agent could not take without a plan opens the plans as it is refused.
  const creditsWay = useCreditsWay();
  const socials = useSocials(
    client,
    project.id,
    HOSTED_NETWORKS.some((network) => (account.health?.socials[network]?.length ?? 0) > 0),
  );
  const ads = useAds(client, project.id);
  const data = useProject(client, project, {
    onProject: projects.accept,
    onTouched: () => {
      projects.touch(project.id);
    },
    onSeen: () => projects.seen(project.id),
    onProjectsStale: projects.refresh,
    onSpent: account.refreshMe,
    onScreen: (request) => {
      setPicked({ engineId: request.engineId, stream: request.stream });
      showEngine(request.engineId, false);
    },
    onArtifact: (artifact) => {
      // The Screen shows the page as it is published; the viewer is for where it cannot be seen there.
      if (!narrow && (covered || !workSeen)) {
        // A page named in the address that the log did not hold leaves no viewer to stay expanded.
        if (viewed === undefined) {
          setExpanded(false);
        }
        setViewing((open) =>
          open?.name === artifact.name && !open.leaving ? open : { name: artifact.name, takeFocus: false, leaving: false },
        );
      }
    },
    onPlanNeeded: () => {
      creditsWay?.open();
    },
    onBrowserRequest: (request) => {
      const played = gameRef.current;
      if (played !== null && played.engine.app.id === request.app) {
        // The game is looked at where it is drawn, so what the agent asks of it puts it on screen.
        showGame(true);
        played.engine.handle(request);
        return;
      }
      const local = locals.find((one) => one.engine.app.id === request.app);
      if (local === undefined) {
        return;
      }
      // The app works only while it is drawn, so what the agent asks of it puts it on screen.
      if (request.op !== 'close') {
        setWorkOver(null);
        showEngine(local.engine.id, false);
      }
      local.engine.handle(request);
    },
  });
  const { onRunning } = props;
  const running = data.running;
  const adsOn = Object.values(adWaysFor(account.health, account.me)).some((ways) => ways.length > 0);
  const department = useDepartment(client, project.id, adsOn, running);
  useEffect(() => {
    onRunning?.(running);
  }, [onRunning, running]);
  useEffect(
    () => () => {
      onRunning?.(false);
    },
    [onRunning],
  );
  // The newest `schedule` event, by which the list is read again.
  const scheduleMark = String(data.events.findLast((event) => event.kind === 'schedule')?.id ?? '');
  // The health is read once, as the studio opens; a task in the log says as much to a page open since before.
  const scheduling = account.health?.schedule === true || scheduleMark !== '';
  const scheduled = useSchedule(client, project.id, scheduling, scheduleMark, data.readNow);
  const schedules = scheduling && !scheduled.missing;
  const [scheduleView, setScheduleView] = useState<ScheduleView | null>(props.scheduleStart ?? null);
  const scheduleLink = schedules
    ? {
        tasks: scheduled.schedule?.tasks ?? [],
        open: (id: string) => {
          setScheduleView({ view: 'task', id });
        },
        openList: () => {
          setScheduleView({ view: 'list' });
        },
      }
    : null;
  const game = useGameEngine(project, client, data.events);
  const playable = game !== null;
  const shelf = useReadyMade(client);
  const projectId = project.id;
  // One object for the project, so the Share that reads it starts no new read on every render.
  const webLink = useMemo<WebLinkCalls>(
    () => ({
      read: () => connected(client).getWeb(projectId),
      publish: () => connected(client).publishWeb(projectId),
      share: () => connected(client).shareGame(projectId),
      stop: () => connected(client).stopSharingGame(projectId),
    }),
    [client, projectId],
  );
  // And for who may open the project's published pages.
  const pageShareCalls = useMemo<PageShareCalls>(
    () => ({
      read: (name) => connected(client).readPageShare(projectId, name),
      share: (name) => connected(client).sharePage(projectId, name),
      stop: (name) => connected(client).stopSharingPage(projectId, name),
    }),
    [client, projectId],
  );
  // The same for the hand-over to and from the Unreal Editor.
  const handoverCalls = useMemo<HandoverCalls>(
    () => ({
      open: (tier) => connected(client).openUnrealEditor(projectId, tier),
      close: () => connected(client).closeUnrealEditor(projectId),
    }),
    [client, projectId],
  );
  const handover = useHandover(data.events, project, handoverCalls);
  const board = useMemo(() => boardPictures(data.events), [data.events]);
  const gameRef = useRef<GameView | null>(null);
  useEffect(() => {
    gameRef.current = game;
  });
  // The engines that run in this tab stand among the project's engines, before those in the cloud.
  const machines = [...locals.flatMap((one) => (one.session === null ? [] : [one.session])), ...data.engines];
  // The game stands first on the Screen; it is never started or stopped, so the Environment panel does not list it.
  const engines = game === null ? machines : [game.session, ...machines];
  const folds = useFolds(project.id);
  const unfolded = (module: Module): boolean => !folds.folded.has(module);
  // A project that opened on the card asking its kind has the kind answered first.
  const discipline = findDiscipline(project.discipline);
  const asking = project.format === '' && discipline !== undefined && asksKind(discipline);
  // A first message waits here where it is not to be sent at once: the kind is asked first, or the
  // person picked a kind or attached files before sending anything.
  const [draft, setDraft] = useState(() =>
    props.firstMessage !== null && (asking || !props.firstMessage.send) ? props.firstMessage.text : '',
  );
  const [screenId, setScreenId] = useState<string | null>(takenOver === null ? null : browserEngineId(takenOver));
  // When the person last put an engine on screen, which one that had already ended is shown from.
  const [screenAt, setScreenAt] = useState(0);
  const [picked, setPicked] = useState<Picked | null>(null);
  const [openAssetId, setOpenAssetId] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [ledTo, setLedTo] = useState<Reveal | null>(null);
  const items = useMemo(() => buildTranscript(data.events), [data.events]);
  const sketch = useMemo(() => items.findLast((item) => item.type === 'sketch') ?? null, [items]);
  // A run asked for from another project is led to once its line is read.
  const runKey = items.find((item) => item.type === 'scheduled' && item.runId === props.openRun)?.key;
  const runLed = useMemo((): Reveal | null => (runKey === undefined ? null : { key: runKey, agentId: null, seq: 1 }), [runKey]);
  const artifacts = useMemo(() => newestArtifacts(data.events), [data.events]);
  // The page open beside the conversation, by name, whether the person opened it, and whether it is sliding closed.
  const [viewing, setViewing] = useState<{ name: string; takeFocus: boolean; leaving: boolean } | null>(() => {
    const name = pageInAddress(window.location.href, project.id);
    return name === null ? null : { name, takeFocus: true, leaving: false };
  });
  const [expanded, setExpanded] = useState(() => pageInAddress(window.location.href, project.id) !== null);
  useEffect(() => {
    const next = withoutPage(window.location.href, viewing?.name ?? null);
    if (next !== window.location.href) {
      window.history.replaceState(null, '', next);
    }
  }, [viewing]);
  const process = useMemo(() => processMedia(items), [items]);
  const leads = useMemo(() => libraryLeads(items), [items]);
  const working = useMemo(() => workingSubagents(items), [items]);
  const shown = useMemo(() => versions(items), [items]);
  // What the Screen's player takes, from the newest whose edit is known: a document is a version of the work, though nothing plays it.
  const played = useMemo(
    () => shown.slice(shown.findIndex((version) => version.edit !== null)).filter((version) => version.media.kind !== 'file'),
    [shown],
  );
  // The newest render of a movie with its timeline, which takes the versions' place on the Screen.
  const movie = useMemo(() => newestMovie(items), [items]);
  // Where the person is on that movie, from the Screen to the message box.
  const [pointer] = useState(pointerStore);
  const environmentRef = useRef<HTMLDivElement>(null);
  const socialsRef = useRef<HTMLDivElement>(null);
  const libraryRef = useRef<HTMLDivElement>(null);
  const workingRef = useRef<HTMLDivElement>(null);
  // Each time the person types in the composer, which stops a question counting down to its recommendation.
  const [typed, setTyped] = useState(0);
  const firstTaken = useRef(false);

  const work = useMemo(() => workNow(data.events, running, playable), [data.events, running, playable]);
  const viewed = viewing === null ? undefined : (artifacts.get(viewing.name) ?? workPage(work, viewing.name));
  // What the viewer stands over: the right column, and the whole window on a narrow screen or expanded.
  const covered = viewed !== undefined;
  const filled = covered && (narrow || expanded);
  const newest = work.pieces[0] ?? null;
  // An earlier piece the person went back to stays until a newer one arrives, which the newest's key tells.
  const [pickedPiece, setPickedPiece] = useState<{ key: string; newest: string | null } | null>(null);
  const piece =
    (pickedPiece !== null && pickedPiece.newest === (newest?.key ?? null)
      ? work.pieces.find((one) => one.key === pickedPiece.key)
      : undefined) ?? newest;
  // The game put on screen over other work: by the person, until newer work arrives or they leave it, and by the
  // agent, while its turn goes on.
  const [gameOver, setGameOver] = useState<{ newest: string | null; byAgent: boolean } | null>(null);
  const gameHeld =
    gameOver !== null && (focus || (gameOver.newest === (newest?.key ?? null) && (running || !gameOver.byAgent)));
  // The starter is what a new game project is about until something is said there.
  const reading = data.eventsStatus === 'loading' || (data.eventsStatus === 'ready' && !data.eventsWhole);
  const untouched = !reading && newest === null && !data.events.some((event) => event.kind === 'user_message');
  const gameWorked = piece === null ? untouched : piece.kind === 'game';
  if (gameOver !== null && !gameHeld) {
    // It gave way to the work for good, rather than to come back with focus mode.
    setGameOver(null);
  }
  const agentShown = data.screenRequest;
  // A minute's tick is enough for an engine that ended a while ago to leave the screen
  const now = useNow(true, 60_000);
  const screen =
    (gameHeld ? game?.session : undefined) ??
    pickScreen(machines, screenId, screenAt, agentShown?.engineId ?? null, now, gameWorked ? game : null);
  // The work has the screen while no engine is at work on it, and over the one engine the person
  // chose it over, so another engine put on screen shows itself.
  const [workOver, setWorkOver] = useState<string | null>(null);
  const drawnWork = piece === null || piece.kind === 'game' ? null : piece;
  const workShown = drawnWork !== null && (screen === null || !isActive(screen) || workOver === screen.id);
  // Whether newer work shows itself on the Screen: only the game gives way to it, and not while it is played.
  const engineStays = screen !== null && isActive(screen) && workOver !== screen.id;
  const gameGives = screen !== null && screen.id === game?.session.id && !focus;
  const workSeen = unfolded('screen') && (focus || !props.paneCollapsed) && (!engineStays || gameGives);
  const doing = useMemo(() => (running ? doingText(items) : null), [items, running]);
  const screenEngineId = screen?.id ?? null;
  const shownPicture =
    [picked, agentShown].find((choice) => choice !== null && choice.engineId === screenEngineId)?.stream ?? null;
  const chooseStream = useCallback(
    (name: string): void => {
      if (screenEngineId !== null) {
        setPicked({ engineId: screenEngineId, stream: name });
      }
    },
    [screenEngineId],
  );
  const tags = useMemo(
    () =>
      new Set(
        (data.library?.assets ?? []).flatMap((asset) =>
          asset.tag === null || asset.tag === '' ? [] : [normalizeTag(asset.tag)],
        ),
      ),
    [data.library],
  );

  let blocked: string | null = null;
  if (client === null) {
    blocked = 'The control plane is not connected, so the agent cannot be reached from here.';
  } else if (account.health?.agent === false) {
    blocked = AGENT_OFF;
  } else if (data.eventsStatus === 'missing') {
    blocked = 'This server does not run the studio’s agent yet.';
  }

  // What an app in the tab delivers is followed by a message of the person's, while one can be sent.
  useEffect(() => {
    const ask =
      blocked === null
        ? (text: string, attachments: string[]) => data.send(text, undefined, undefined, attachments)
        : null;
    const writes: LibraryWrites = {
      attach: (_project, file, progress, signal) =>
        data.attach(file, progress ?? (() => undefined), signal ?? new AbortController().signal),
      createAsset: (_project, fields) => data.createAsset(fields, null),
      uploadMedia: (_project, id, file) => data.uploadMedia(id, file),
    };
    for (const local of locals) {
      local.engine.speaks(ask, writes);
    }
  });
  const scoreRoom = locals.find((local) => local.engine.app.id === 'scoreroom');
  const attaching = useAttachments(data.attach, data.deleteAsset, account.health?.media_limit_bytes ?? null);
  const [dropping, setDropping] = useState(false);
  const { onPaneCollapsed } = props;
  const adsAsks = useAsking({
    send: data.send,
    running,
    canSend: blocked === null && (props.onHeld ?? null) === null,
    draft,
    onDraft: setDraft,
    onShow: () => {
      if (narrow) {
        onPaneCollapsed(true);
      }
    },
  });

  /**
   * Takes files dragged over the center pane, while the agent can take a message.
   *
   * @param event The drag.
   * @returns Whether the drag carries files the pane takes.
   */
  function takesFiles(event: DragEvent<HTMLElement>): boolean {
    if (blocked !== null || !event.dataTransfer.types.includes('Files')) {
      return false;
    }
    event.preventDefault();
    event.dataTransfer.dropEffect = 'copy';
    return true;
  }

  const { firstMessage, onFirstMessageTaken } = props;
  const { send } = data;
  const { add: attach } = attaching;
  useEffect(() => {
    if (firstMessage === null || firstTaken.current || blocked !== null || data.eventsStatus !== 'ready') {
      return;
    }
    const sending = firstSend(firstMessage, data.runningRead ? data.running : null);
    if (sending === 'wait') {
      return;
    }
    firstTaken.current = true;
    onFirstMessageTaken();
    if (firstMessage.files.length > 0) {
      attach(firstMessage.files);
    }
    if (asking || sending === 'keep') {
      return;
    }
    send(firstMessage.text).catch(() => {
      // Refused (a turn already running, say): the message waits in the composer instead.
      setDraft(firstMessage.text);
    });
  }, [firstMessage, onFirstMessageTaken, send, attach, blocked, data.eventsStatus, data.running, data.runningRead, asking]);

  useNaming(
    client,
    project,
    data.events.some(
      (event) => event.kind === 'user_message' && event.data.scheduled === undefined && event.data.text.trim() !== '',
    ),
    projects.accept,
  );

  /**
   * Unfolds a panel and brings it into view, showing the right column.
   *
   * @param name The panel.
   * @param ref Its element.
   */
  function reveal(name: Module, ref: RefObject<HTMLDivElement | null>): void {
    folds.unfold(name);
    if (props.paneCollapsed) {
      props.onPaneCollapsed(false);
    }
    window.requestAnimationFrame(() => {
      ref.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }

  /**
   * Opens an asset in the library.
   *
   * @param id The asset.
   */
  function openAsset(id: string): void {
    setOpenAssetId(id);
    setAdding(false);
    reveal('library', libraryRef);
  }

  /**
   * Leads to where a file the session showed appeared in the conversation.
   *
   * @param entry The file: the conversation's entry it appeared in, and the subagent whose card
   *   holds it, where one does.
   */
  function showInConversation(entry: { itemKey: string; agentId?: string | null }): void {
    setLedTo({ key: entry.itemKey, agentId: entry.agentId ?? null, seq: (ledTo?.seq ?? 0) + 1 });
    if (narrow) {
      props.onPaneCollapsed(true);
    }
  }

  /**
   * Puts an engine on screen, noting when.
   *
   * @param id The engine.
   */
  function pickEngine(id: string): void {
    if (id === game?.engine.id) {
      setWorkOver(null);
      setGameOver({ newest: newest?.key ?? null, byAgent: false });
    } else {
      setGameOver(null);
      setScreenId(id);
      setScreenAt(Date.now());
    }
  }

  /**
   * Puts an engine on screen.
   *
   * @param id The engine.
   * @param switchView Whether a narrow screen switches from the conversation to the Screen: the
   *   person's own request does, while the agent's leaves them reading the conversation.
   */
  function showEngine(id: string, switchView = true): void {
    pickEngine(id);
    unfoldScreen(switchView);
  }

  /**
   * Puts an app of this tab on screen as the person opens it themselves, and on a wide screen in
   * focus mode: it is a place to work in, which the right column is too small for. What the agent
   * starts, and an engine opened again after a reload, stay in the column.
   *
   * @param id The engine.
   */
  function openLocal(id: string): void {
    setWorkOver(null);
    showEngine(id);
    if (!narrow) {
      onFocus(true);
    }
  }

  /**
   * Unfolds the Screen in the right column.
   *
   * @param switchView Whether a narrow screen switches from the conversation to it.
   */
  function unfoldScreen(switchView: boolean): void {
    folds.unfold('screen');
    if (props.paneCollapsed && !focus && (switchView || !narrow)) {
      props.onPaneCollapsed(false);
    }
  }

  /**
   * Puts the project's game on screen over any other work.
   *
   * @param byAgent Whether the agent asked something of it, rather than the person.
   */
  function showGame(byAgent: boolean): void {
    setWorkOver(null);
    setGameOver({ newest: newest?.key ?? null, byAgent });
    unfoldScreen(!byAgent);
  }

  /** Puts the game on screen for the person, and on a wide one enters focus mode with the keys in it. */
  function playGame(): void {
    showGame(false);
    if (!narrow) {
      onFocus(true);
      game?.engine.focus();
    }
  }

  /**
   * Opens a page the agent published in its viewer.
   *
   * @param name The page's name.
   */
  function openPage(name: string): void {
    if (viewed === undefined) {
      setExpanded(false);
    }
    setViewing({ name, takeFocus: true, leaving: false });
  }

  /**
   * Puts one picture of an engine on screen.
   *
   * @param id The engine.
   * @param stream The picture's name.
   */
  function showPicture(id: string, stream: string): void {
    setPicked({ engineId: id, stream });
    showEngine(id);
  }

  /**
   * Takes a file a card's upload input was given into the library: a new entry named after the
   * file, with it as the entry's first file, in the section the card names or, where it names
   * none, the library's first one. Its tag is made from the file's name, numbered where an entry
   * already has that tag, as when the same file is given twice.
   *
   * @param file The file.
   * @param into Where the card wants it.
   * @returns The entry as the card is answered with it.
   * @throws Error When the entry could not be made or the file could not be stored, with the
   *   reason as the card shows it.
   */
  async function upload(file: File, into: { section: string | null }): Promise<Uploaded> {
    const name = file.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ').trim() || 'Upload';
    const taken = new Set((data.library?.assets ?? []).map((asset) => normalizeTag(asset.tag ?? '')));
    const stem = normalizeTag(name);
    let tag = stem;
    for (let copy = 2; tag !== '' && taken.has(tag); copy += 1) {
      tag = `${stem}-${copy}`;
    }
    try {
      const made = await data.createAsset(
        { section: into.section ?? data.sections[0] ?? 'Uploads', name, ...(tag === '' ? {} : { tag }) },
        file,
      );
      const stored = made.media.at(-1);
      return { tag: made.tag ?? '', name: made.name, kind: stored?.kind ?? 'file', url: stored?.url ?? '' };
    } catch (failure) {
      throw new Error(describeError(failure), { cause: failure });
    }
  }

  const takes = useMemo(() => takeServices(client, project.id), [client, project.id]);

  /**
   * Opens the file a scheduled run made: in the media viewer, else in the library of its project.
   *
   * @param projectId The run's project.
   * @param assetId The library entry.
   */
  async function openRunFile(projectId: string, assetId: string): Promise<void> {
    // A library that cannot be read sends the person to the run's project instead.
    const library =
      projectId === project.id
        ? data.library
        : await connected(client)
            .getLibrary(projectId)
            .catch(() => null);
    const asset = library?.assets.find((candidate) => candidate.id === assetId);
    const media = asset?.media.at(-1);
    const item = media === undefined ? null : viewerItem(media, asset?.name);
    if (item !== null) {
      openViewer({ items: [item] });
    } else if (projectId === project.id) {
      setScheduleView(null);
      openAsset(assetId);
    } else {
      props.onOpenRun(projectId, null);
    }
  }

  /**
   * Shows the turn a scheduled run was, in its project's conversation.
   *
   * @param run The run.
   */
  function openInChat(run: Run): void {
    if (run.project_id !== project.id) {
      props.onOpenRun(run.project_id, run.id);
      return;
    }
    setScheduleView(null);
    const line = items.find((item) => item.type === 'scheduled' && item.runId === run.id);
    if (line !== undefined) {
      showInConversation({ itemKey: line.key });
    }
  }

  const toggle = (name: Module) => () => {
    folds.toggle(name);
  };

  // Its place waits for the first reading, so that the panel does not jump from one to the other.
  const atWork = schedules ? hasTasks(scheduled) : null;
  const schedulePanel = (
    <SchedulePanel
      scheduled={scheduled}
      open={unfolded('schedule')}
      onToggle={toggle('schedule')}
      onOpen={setScheduleView}
      onFile={(projectId, assetId) => {
        void openRunFile(projectId, assetId);
      }}
    />
  );

  return (
    <FoldsContext value={folds}>
      <ScheduleContext value={scheduleLink}>
      <FileLinks client={client} projectId={project.id}>
        <MadeWithViews client={client} projectId={project.id}>
          <ViewerHost />
          <main
            className="studio-center"
            aria-label={project.name}
            inert={filled}
            onDragEnter={(event) => {
              setDropping(takesFiles(event));
            }}
            onDragOver={(event) => {
              setDropping(takesFiles(event));
            }}
            onDragLeave={(event) => {
              if (!(event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget))) {
                setDropping(false);
              }
            }}
            onDrop={(event) => {
              if (takesFiles(event)) {
                const files = Array.from(event.dataTransfer.files);
                attaching.add(files);
                if (items.length === 0 && draft === '') {
                  setDraft(askFor(files, startsFor(project.discipline, project.format)));
                }
              }
              setDropping(false);
            }}
          >
            {dropping ? (
              <div className="drop-files" aria-hidden="true">
                <p>Drop to attach to your message</p>
              </div>
            ) : null}
            <header
              className="studio-head flex min-h-14 flex-none items-center gap-3 border-b border-[var(--studio-line)] px-4 py-2 sm:px-5"
            >
              {narrow ? <SidebarButton onOpen={props.onOpenSidebar} /> : null}
              <span className="icon-tile size-8 rounded-lg">
                <DisciplineIcon id={project.discipline} className="size-6" />
              </span>
              <div className="min-w-0 flex-1">
                <h1 className="truncate text-[0.9375rem] leading-tight font-semibold tracking-tight">{project.name}</h1>
                <p className="truncate text-xs text-muted">
                  {disciplineName(project.discipline)}
                  {project.format === '' ? null : (
                    <>
                      {' '}
                      <span className="text-faint">·</span> {project.format}
                    </>
                  )}
                </p>
              </div>
              {data.running ? (
                <span className="hidden items-center gap-2 text-xs text-fg sm:flex">
                  <span className="dot dot-busy dot-live" aria-hidden="true" />
                  Agent working
                </span>
              ) : blocked === null ? (
                <span className="hidden items-center gap-2 text-xs text-muted sm:flex">
                  <span className="dot dot-live" aria-hidden="true" />
                  Agent online
                </span>
              ) : null}
              {project.github_repo === null || covered ? null : (
                <a
                  className="pill hidden h-7 gap-1.5 text-muted transition-colors hover:text-fg md:inline-flex"
                  href={`https://github.com/${project.github_repo}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  title={`${project.github_repos.join(', ')} on GitHub`}
                >
                  <GitHubMark className="size-3.5" />
                  <span className="max-w-40 truncate">{project.github_repo}</span>
                  {project.github_repos.length > 1 ? (
                    <span className="text-faint">+{project.github_repos.length - 1}</span>
                  ) : null}
                </a>
              )}
              <button
                type="button"
                className="icon-btn flex-none"
                aria-label={props.paneCollapsed ? 'Show the panels' : 'Hide the panels'}
                title={props.paneCollapsed ? 'Show the panels' : 'Hide the panels'}
                aria-pressed={!props.paneCollapsed}
                onClick={() => {
                  props.onPaneCollapsed(!props.paneCollapsed);
                }}
              >
                {props.paneCollapsed ? <PanelRightOpen aria-hidden="true" /> : <PanelRightClose aria-hidden="true" />}
              </button>
            </header>
            <Conversation
              project={project}
              styleId={props.styleId}
              data={data}
              items={items}
              reveal={ledTo ?? runLed}
              onStale={data.refreshLinks}
              tags={tags}
              canSend={blocked === null && (props.onHeld ?? null) === null}
              onTag={(tag) => {
                const asset = data.library?.assets.find(
                  (candidate) => candidate.tag !== null && normalizeTag(candidate.tag) === normalizeTag(tag),
                );
                if (asset !== undefined) {
                  openAsset(asset.id);
                }
              }}
              onOpenAsset={openAsset}
              onShowEngine={showEngine}
              onOpenArtifact={openPage}
              onChoose={data.send}
              onApprove={data.approve}
              onLimits={props.onLimits}
              memoryWrites={client}
              takeServices={takes}
              onOpenMemory={props.onMemory}
              onAwaySettings={props.onAwaySettings}
              onLock={async (ui, value, attached) => {
                // An answer that carries the files being attached sends those in the library, as the composer does.
                const carried = attached === true ? attaching.items.filter((item) => item.asset !== null) : [];
                await data.send(
                  describeAnswer(ui, value),
                  { ui_id: ui.ui_id, value },
                  undefined,
                  carried.flatMap((item) => (item.asset === null ? [] : [item.asset.id])),
                );
                attaching.clear(carried.map((item) => item.key));
                if (ui.sets !== undefined) {
                  // The answer changed the project itself (its kind), which the header and the sidebar show.
                  client
                    ?.getProject(project.id)
                    .then(projects.accept)
                    .catch(() => {
                      // The project is read again with the next change to it.
                    });
                }
              }}
              onUpload={upload}
              attachments={attaching}
              onStart={(ask) => {
                data.send(ask).catch(() => {
                  // Refused (a turn already running, say): the words wait in the composer instead.
                  setDraft(ask);
                });
              }}
              onStartFiles={(files, ask) => {
                attaching.add(files);
                setDraft(ask);
              }}
              left={unfinished(projects.list, project.id, catalog.untitled)}
              onContinue={props.onContinue}
              me={account.me}
              onPlay={game === null ? null : playGame}
              agent={props.agent}
              typed={typed}
            />
            <AskNote note={adsAsks.note} />
            <Composer
              value={draft}
              onChange={(value) => {
                setDraft(value);
                if (value !== '') {
                  setTyped((count) => count + 1);
                  data.warm();
                }
              }}
              running={data.running}
              blocked={blocked}
              onHeld={props.onHeld ?? null}
              agree={openQuestion(items)?.recommended ?? null}
              onSend={(text, attachments, priority, screen) => data.send(text, undefined, priority, attachments, screen)}
              pointer={pointer}
              onStop={data.stop}
              attachments={attaching}
              subagents={working.length}
              onSubagents={() => {
                reveal('working', workingRef);
              }}
              autoFocus={props.arrived === true}
            />
            {props.arrived === true ? (
              <p className="sr-only" role="status">
                Signed in. {brand}&rsquo;s reply is above the message box.
              </p>
            ) : null}
          </main>

          <Stage
            covered={covered && (!focus || filled)}
            engines={engines}
            engine={screen}
            onSelect={pickEngine}
            stream={shownPicture}
            onStream={chooseStream}
            focus={focus}
            onFocus={onFocus}
            open={unfolded('screen')}
            onToggle={toggle('screen')}
            link={async (id, stream) => {
              const local = locals.find((one) => one.engine.id === id);
              if (local === undefined) {
                return data.link(id, stream);
              }
              // In a new tab the app runs in the studio there, on this project, and ends here; what is
              // unsaved goes to the project first, since the new tab opens what the project holds.
              await local.engine.saveNow();
              const address = new URL(window.location.href);
              address.searchParams.set(ENGINE_PARAMETER, local.engine.app.id);
              return address.href;
            }}
            locals={locals}
            readClock={data.engineClock}
            keepEngine={data.keepEngine}
            onEngineGone={() => {
              void data.refreshEngines();
            }}
            onStartEngine={() => {
              folds.unfold('environment.engines');
              reveal('environment', environmentRef);
            }}
            narrow={narrow}
            standIn={props.standIn}
            work={{
              piece,
              pieces: work.pieces,
              look: work.look,
              shown: workShown ? drawnWork : null,
              reading,
              activity: doing,
              versions: played,
              movie,
              pointer,
              sketch,
              onPick: (one) => {
                setPickedPiece({ key: one.key, newest: newest?.key ?? null });
                setGameOver(null);
                setWorkOver(one.kind === 'game' ? null : (screen?.id ?? null));
              },
              onOver: (over) => {
                setGameOver(null);
                setWorkOver(over ? (screen?.id ?? null) : null);
              },
              onOpenPage: openPage,
              placeOf: (one) => workPlace(one, items),
              onShow: showInConversation,
              onPlay: game === null ? null : playGame,
            }}
            game={game}
            webLink={webLink}
            away={props.paneCollapsed && !focus}
            board={board}
            handover={handover}
            rates={account.health?.rates ?? null}
            openTiers={account.health?.tiers ?? null}
          />

          <aside className="studio-pane thin-scroll" aria-label="Project panels" inert={covered}>
            {atWork === true ? schedulePanel : null}
            <div ref={environmentRef}>
              <Panel
                title="Environment"
                open={unfolded('environment')}
                onToggle={toggle('environment')}
                badge={countRunning(machines)}
              >
                <div className="grid grid-cols-1 gap-5">
                  <EngineSection
                    project={project}
                    engines={machines}
                    enginesStatus={data.enginesStatus}
                    screenId={screen?.id ?? null}
                    health={account.health}
                    me={account.me}
                    epic={props.epic}
                    epicReturned={props.epicReturned}
                    onStart={async (app, tier) => {
                      const local = tier === BROWSER_TIER ? locals.find((one) => one.engine.app.id === app) : undefined;
                      if (local !== undefined) {
                        local.engine.start();
                        openLocal(local.engine.id);
                        return;
                      }
                      const engine = await data.startEngine({ app, tier, region: AUTO_REGION });
                      showEngine(engine.id, false);
                    }}
                    onStop={async (id) => {
                      const local = locals.find((one) => one.engine.id === id);
                      await (local === undefined ? data.stopEngine(id) : local.engine.stop());
                    }}
                    onShow={showEngine}
                    onShowPicture={showPicture}
                    unrealProjects={data.unrealProjects}
                    agentRunning={data.running}
                    canAsk={blocked === null}
                    onAsk={data.send}
                    elsewhere={locals.filter((one) => one.snapshot.phase === 'elsewhere')}
                    onTakeOver={(one) => {
                      one.engine.takeOver();
                      setWorkOver(null);
                      showEngine(one.engine.id);
                    }}
                  />
                  <GitHubSection
                    project={project}
                    github={github}
                    health={account.health}
                    returned={props.githubReturned}
                    onLink={async (link) => {
                      projects.accept(await connected(client).linkRepo(project.id, link));
                      data.readNow();
                    }}
                    onUnlink={async (repo) => {
                      projects.accept(await connected(client).unlinkRepo(project.id, repo));
                    }}
                  />
                  <AgentEnvironment
                    environment={data.environment}
                    status={data.environmentStatus}
                    onConnections={props.onConnections}
                  />
                </div>
              </Panel>
            </div>
            <div ref={socialsRef}>
              <SocialsPanel
                socials={socials}
                ads={ads}
                health={account.health}
                me={account.me}
                open={unfolded('socials')}
                onToggle={toggle('socials')}
                returned={props.socialReturned}
                onReturnTaken={props.onSocialReturnTaken}
                onReveal={() => {
                  reveal('socials', socialsRef);
                }}
              />
            </div>
            {atWork === false ? schedulePanel : null}
            <AdsPanel
              department={department}
              ads={ads}
              on={adsOn}
              projectName={project.name}
              open={unfolded('ads')}
              onToggle={toggle('ads')}
              onAsk={adsAsks.ask}
            />
            {working.length === 0 ? null : (
              <div ref={workingRef}>
                <Panel
                  title="Subagents"
                  open={unfolded('working')}
                  onToggle={toggle('working')}
                  badge={String(working.length)}
                >
                  <WorkingBody working={working} />
                </Panel>
              </div>
            )}
            {shown.length === 0 || (workShown && (unfolded('screen') || focus)) ? null : (
              <Panel
                title="Latest"
                open={unfolded('latest')}
                onToggle={toggle('latest')}
                // Unfolded, the panel names what it shows itself, under the player.
                badge={unfolded('latest') ? undefined : (shown[0]?.label ?? undefined)}
              >
                <LatestBody versions={shown} onShow={showInConversation} />
              </Panel>
            )}
            <div ref={libraryRef}>
              <Panel
                title="Library"
                open={unfolded('library')}
                onToggle={toggle('library')}
                badge={data.library === null ? undefined : String(data.library.assets.length)}
              >
                <LibraryBody
                  data={data}
                  openAssetId={openAssetId}
                  onOpenAsset={setOpenAssetId}
                  adding={adding}
                  onAdding={setAdding}
                  generation={account.health?.generation ?? null}
                  process={process}
                  leads={leads}
                  onShowInConversation={showInConversation}
                  shelf={shelf}
                  inGame={projectGame(project) !== undefined}
                  onScore={
                    scoreRoom === undefined
                      ? null
                      : (assetId) => {
                          scoreRoom.engine.openWith(assetId);
                          openLocal(scoreRoom.engine.id);
                        }
                  }
                />
              </Panel>
            </div>
          </aside>
          {viewed === undefined || viewing === null ? null : (
            <ArtifactViewer
              version={viewed}
              shareCalls={pageShareCalls}
              expanded={expanded}
              tabAddress={
                pageInAddress(window.location.href, project.id) === viewing.name
                  ? null
                  : pageAddress(window.location.href, project.id, viewing.name)
              }
              onExpand={setExpanded}
              takeFocus={viewing.takeFocus}
              leaving={viewing.leaving}
              onLeave={() => {
                setViewing((open) => (open === null ? null : { ...open, leaving: true }));
              }}
              onClose={() => {
                setViewing(null);
                setExpanded(false);
              }}
            />
          )}
        </MadeWithViews>
      </FileLinks>
      </ScheduleContext>
      {schedules ? (
        <ScheduleDialog
          view={scheduleView}
          onView={setScheduleView}
          client={client}
          project={project}
          own={scheduled}
          socials={socials.list}
          tags={tags}
          onTag={(tag) => {
            const asset = data.library?.assets.find(
              (candidate) => candidate.tag !== null && normalizeTag(candidate.tag) === normalizeTag(tag),
            );
            if (asset !== undefined) {
              setScheduleView(null);
              openAsset(asset.id);
            }
          }}
          onFile={(projectId, assetId) => {
            void openRunFile(projectId, assetId);
          }}
          onOpenInChat={openInChat}
          onOpenProject={(projectId) => {
            props.onOpenRun(projectId, null);
          }}
          mark={scheduleMark}
          onChanged={data.readNow}
        />
      ) : null}
    </FoldsContext>
  );
}

/** Props of {@link SidebarButton}. */
interface SidebarButtonProps {
  /** Opens the sidebar's drawer. */
  onOpen: () => void;
}

/**
 * Renders the icon at the top left of a narrow screen that opens the sidebar's drawer, in the
 * project's header or, with no project open, in the bar that stands in for it.
 *
 * @param props The component's props.
 * @returns The button.
 */
export function SidebarButton({ onOpen }: SidebarButtonProps) {
  return (
    <button
      type="button"
      className="icon-btn -ml-1.5 flex-none"
      aria-label="Open the sidebar"
      title="Open the sidebar"
      onClick={onOpen}
    >
      <PanelLeftOpen aria-hidden="true" />
    </button>
  );
}

/** How long after it ended an engine the agent put on screen still shows there, saying how it ended. */
const RECENT_END_MS = 10 * 60 * 1000;

/**
 * The engine the screen shows: the one chosen while it is active, else the project's game where
 * that is what the project works on, else the newest running one, else the newest coming up. The
 * game is shown whatever its status, so a game that could not start says why where it would have
 * played. The browser game of a project that became a cloud kind gives way to an engine that runs,
 * and is there to play until one does.
 *
 * With none active, an ended engine shows for `RECENT_END_MS` after it ended, or after the person
 * put it on screen in this page where that was later, and only where they or the agent chose it.
 * Past that the Screen has nothing to show and folds to its header again. The agent's request is
 * kept in the project's log for good, so without the bound an engine that ended yesterday would
 * greet every visit with how it ended, and the page would keep asking it for a link it cannot give.
 *
 * @param engines The project's engines but for its game.
 * @param picked The engine the person put on screen in this page, or `null`.
 * @param pickedAt When they did, in milliseconds since the epoch.
 * @param asked The engine the agent last put on screen, or `null`.
 * @param now The time to measure "recently" from, in milliseconds.
 * @param game The project's game, where it is the project's work; else `null`.
 * @returns The engine, or `null` when none is to be shown.
 */
function pickScreen(
  engines: Session[],
  picked: string | null,
  pickedAt: number,
  asked: string | null,
  now: number,
  game: GameView | null,
): Session | null {
  const active = engines.filter(isActive).sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));
  const chosen = picked ?? asked;
  const lingers = (engine: Session, since = 0): boolean =>
    engine.ended_at !== null && now - Math.max(Date.parse(engine.ended_at), since) < RECENT_END_MS;
  const running = active.find((engine) => engine.status === 'running');
  return (
    active.find((engine) => engine.id === chosen && (game?.former !== true || engine.status === 'running' || engine.id === picked)) ??
    (game?.former === true ? running : undefined) ??
    game?.session ??
    running ??
    active[0] ??
    engines.find((engine) => engine.id === picked && lingers(engine, pickedAt)) ??
    engines.find((engine) => engine.id === asked && lingers(engine)) ??
    null
  );
}

/**
 * The Environment panel's badge: how many engines are running.
 *
 * @param engines The project's engines.
 * @returns Text such as `1 running`, or `undefined` for none.
 */
function countRunning(engines: Session[]): string | undefined {
  const running = engines.filter((engine) => engine.status === 'running').length;
  return running === 0 ? undefined : `${running} running`;
}
