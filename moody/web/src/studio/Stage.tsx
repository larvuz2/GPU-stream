/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen: the live stream of the engine the person chose, in a frame of the page.
 *
 * The stage is one element for the life of the project, which the layout moves between the top
 * of the right column and the top of the center (`studio.css`), so the stream's iframe is never
 * remounted and its connection survives the move. In the column, a layer over the stream turns a
 * click into focus mode, since a click inside the iframe never reaches this page; in focus mode
 * the layer is gone and the stream takes input.
 *
 * The stream is served from the engine's own origin under a link minted for each load. Some
 * browsers refuse that origin its cookie inside another site's frame, and a frame the stream's
 * server will not be framed by loads empty; neither is visible from this page, since a frame of
 * another origin cannot be read. So the stage says what it can: a frame that has not loaded in
 * twenty seconds is reported as stalled, and the way to open the stream in a tab of its own is
 * always one click away, with a note under a loaded frame for the case this page cannot see.
 *
 * An engine that streams more than its desktop (`Session.streams`: an Unreal engine's Desktop,
 * where the files, the GitHub client, and Blender are, and Unreal, the editor's own stream) gets a
 * toggle between them in the header, in the column and in focus mode alike, with Alt+1, Alt+2,
 * and so on as its keys while this page, rather than the stream, has the keyboard. An Unreal engine
 * on a machine without a GPU has no editor stream (`Session.picture` `board`): its toggle is Game,
 * first and shown unless another is chosen, and Desktop. Game is a view the page draws itself from
 * what the agent showed and where the game's link stands (`UnrealBoard.tsx`), so looking at it costs
 * the machine nothing, and its Desktop is loaded only once it is first shown, then kept like any
 * other picture, rather than encoded unseen on a machine whose processor builds the game. Outside focus
 * mode the toggle takes the place of the engine's name, which only focus mode has room for. Every picture
 * of the engine on screen is loaded at once and kept loaded, the ones not shown hidden rather than
 * removed, so a switch is instant and the stream switched away from keeps its connection: both
 * pictures are streamed for as long as the engine is on screen, which the switching is worth. A
 * picture opens first at the link its listing reported, and a retry mints a fresh one; a later
 * listing's links never reload a frame that is up. Which picture is shown is the workspace's,
 * since the agent switches it too (a `screen` event).
 *
 * The Screen's header is its fold, and says at its right whether anything is on it: with nothing to
 * show (no engine, no versions, and no app of this tab's or another's) a screen-off mark and the
 * word Off; with something, the screen mark in the green of a running engine, folded or not. Its
 * name for assistive technology says the same ("Screen, off"), so the state is never color alone.
 * Off, the Screen is folded, and unfolding it shows the empty screen with the way to start an
 * engine, for that look only, never kept. On, it is unfolded unless the person folded it
 * (`folds.ts`), and putting an engine on screen unfolds it. Folded, the header is the title, the
 * arrow, and the mark; the engine's name and the controls show while it is unfolded. On a narrow
 * screen it heads the right column's view the same way; with no focus mode there, the stream takes
 * the person's input wherever it is shown.
 *
 * Where the project keeps the versions of a video with their edits, the Screen shows them while
 * no engine is on it (`VersionsScreen.tsx`): the newest version playing over its tracks, drawn by
 * the page from the log, which costs no engine at all. An engine put on screen takes their place,
 * and a switch in the header brings the versions back over it. Where the conversation has shown
 * the render of a movie with its timeline, the movie takes the versions' place, under the name
 * Movie (`MovieScreen.tsx`), and the versions stay in the Latest panel. While they are shown over a
 * running engine the stream is not loaded, so the engine encodes no picture nobody watches; going
 * back to it connects again. The engine itself runs on, which the stage says.
 *
 * A running engine's machine stops once nobody uses it for a while and restarts at the longest it
 * runs at a stretch, its work kept either way; one quiet line under the header says so shortly
 * before either (`MachineNotice.tsx`), from a clock read that is not use of the machine.
 *
 * An engine that runs in the person's own tab (`browserEngine.ts`) has the app itself in the
 * stage where another has its stream (`BrowserFrame.tsx`). Its frame is drawn for as long as the
 * engine is open and only hidden while something else has the screen or the panel is folded,
 * since taking it away would end the program; so the stage's body stays in the page, hidden,
 * while such an engine is open. Opening it in a new tab opens the studio there on this project
 * with the engine taken over, which ends it here.
 *
 * A project whose kind is a game played in the tab (`gameEngine.ts`) has the game in the stage
 * from the start (`GameScreen.tsx`): it stands among the project's engines, and the workspace puts
 * it on screen while nothing else was chosen. Its frame is drawn for as long as the project is
 * open, hidden rather than removed while something else has the screen or the panel is folded, and
 * the game is told whether it is seen so it pauses while it is not. In the column a click on it
 * enters focus mode and hands the game the keyboard at once, as one click on a stream enters focus
 * mode, so the person clicks once and plays; on a narrow screen it takes touches directly. Its
 * header has a button that puts the game, with what is drawn over it, in fullscreen where the
 * browser allows it, and none where it does not (an iPhone's Safari), and beside it Share, which
 * makes a link that plays the game for anyone (`ShareGame.tsx`). An Unreal engine's header has the
 * same Share, running or not, whose link plays the project's newest publish for the browser; outside
 * focus mode it is its icon alone, since the column has no room for its word beside the picture toggle.
 * An Unreal engine that streams the editor has Close Unreal Editor beside it, which hands the project
 * back to the machine without the editor's picture; while that hand-over, or the one Open Unreal
 * Editor starts from the Game view, is under way, the Screen follows its steps in the place of the
 * engine leaving and the one starting (`HandoverScreen`), and a hand-over that failed or was refused
 * says so in a line under the header. While a narrow screen's
 * conversation has the window, the stage of a game is laid out out of sight rather than removed
 * (`studio.css`), so the paused game keeps a size to draw the agent's screenshots at.
 * @module
 */
import { useCallback, useEffect, useRef, useState, type ComponentType } from 'react';
import {
  Box,
  ChevronDown,
  Gamepad2,
  ExternalLink,
  Fullscreen,
  Layers,
  Maximize2,
  Minimize2,
  Monitor,
  MonitorOff,
  MonitorPlay,
  RefreshCw,
  type LucideIcon,
} from 'lucide-react';
import {
  DESKTOP_STREAM,
  GAME_STREAM,
  isActive,
  type EngineClock,
  type EngineStream,
  type Session,
} from '../lib/api';
import { BrowserFrame } from './BrowserFrame';
import { GameScreen } from './GameScreen';
import { ShareGame, ShareUnreal } from './ShareGame';
import { CloseEditor, HandoverNote, HandoverScreen, UnrealBoard } from './UnrealBoard';
import { handoverFailure, handoverUnderway, type BoardPictures, type Handover } from './unrealEditor';
import type { WebLinkCalls } from './webLink';
import { UNREAL_APP } from '../lib/unreal';
import { findApp, findTier, type CatalogApp } from '../lib/catalog';
import { cx } from '../lib/cx';
import { clock, timestamp } from '../lib/format';
import { useNow } from './hooks';
import { MachineNotice } from './MachineNotice';
import { describeEndReason, describeError, endedAtTimeLimit } from './messages';
import { GPU_STARTING, GPU_STARTING_TIME, openMintedTab, startingOnGpu } from './present';
import { MovieScreen } from './MovieScreen';
import type { PointerStore } from './pointing';
import type { MovieShown, Version } from './transcript';
import type { LocalEngine } from './useBrowserEngine';
import type { GameView } from './useGameEngine';
import { VersionsScreen } from './VersionsScreen';

/** How long a frame may take to load before the stage calls it stalled. */
const STALL_MS = 20_000;

/** The keys that pick a picture, by its place in the toggle: Alt with the digit's key. */
const PICTURE_KEYS = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9'];

/**
 * What stands in for the stream where there is none to show, as the demo has: drawn for the app,
 * and for the picture of it on screen (`null` for an engine that streams its desktop alone).
 */
export type StreamStandIn = ComponentType<{ app: CatalogApp | undefined; stream: string | null }>;

/** Props of {@link Stage}. */
interface StageProps {
  /** The project's engines. */
  engines: Session[];
  /** The engine on screen, or `null` for none. */
  engine: Session | null;
  /** Puts an engine on screen. */
  onSelect: (id: string) => void;
  /** The picture of the engine on screen that is shown, by name, or `null` for its first. */
  stream: string | null;
  /** Shows another picture of the engine on screen. */
  onStream: (name: string) => void;
  /** Whether focus mode is on. */
  focus: boolean;
  /** Turns focus mode on or off. */
  onFocus: (focus: boolean) => void;
  /** Whether the panel is unfolded while something is on screen, as the person left it. */
  open: boolean;
  /** Folds or unfolds it while something is on screen. */
  onToggle: () => void;
  /** Mints a link to a running engine's desktop, or to the picture named. */
  link: (id: string, stream?: string) => Promise<string>;
  /** Goes to the Environment panel, to start an engine. */
  onStartEngine: () => void;
  /** Whether the screen is narrow, where there is no focus mode. */
  narrow: boolean;
  /** Drawn instead of the stream, where there is none to show. */
  standIn?: StreamStandIn;
  /** Whether something stands over the stage (a published page's viewer), which leaves it running but out of reach. */
  covered?: boolean;
  /** The versions of the piece that can take the screen, the newest first: none where no edit of one is known. */
  versions: readonly Version[];
  /** Whether the versions are on screen, in the stream's place. */
  versionsShown: boolean;
  /** Puts the versions on screen over the engine, or gives the screen back to it. */
  onVersions: (shown: boolean) => void;
  /** Leads to where a version or the movie was shown in the conversation. */
  onShowVersion: (shown: { itemKey: string }) => void;
  /** The newest render of a movie with its timeline, which the Screen shows in the versions' place; `null` for none. */
  movie: MovieShown | null;
  /** Where the person is on that movie, for the message box. */
  pointer: PointerStore;
  /** The project's engines that run in this tab, open or not. */
  locals: readonly LocalEngine[];
  /** Reads when a running engine's machine stops for want of use or restarts at its limit. */
  readClock: (engineId: string) => Promise<EngineClock>;
  /** Counts as use of a running engine's machine, so its idle stop starts over. */
  keepEngine: (engineId: string) => Promise<EngineClock>;
  /** Lists the engines again, once the one on screen is found to be no longer running. */
  onEngineGone: () => void;
  /** The project's game, for a project whose kind is one, or `null`. */
  game: GameView | null;
  /** The calls of the project's link for the browser, which an Unreal engine on screen offers to share. */
  webLink: WebLinkCalls;
  /** Whether the stage is out of sight in the layout (a narrow screen showing the conversation). */
  away: boolean;
  /** The pictures the agent showed of an Unreal game, which its Game view shows. */
  board: BoardPictures;
  /** The project's hand-over to and from the Unreal Editor. */
  handover: Handover;
  /** The credits an hour of each tier, or `null` before they are read. */
  rates: Readonly<Record<string, number>> | null;
  /** The tiers that can start now, or `null` where the control plane lists none. */
  openTiers: readonly string[] | null;
}

/**
 * The icon of a picture in the toggle.
 *
 * @param name The picture's name.
 * @returns A monitor for the desktop, a gamepad for the Game view, a cube for the editor.
 */
function pictureIcon(name: string): LucideIcon {
  return name === DESKTOP_STREAM ? Monitor : name === GAME_STREAM ? Gamepad2 : Box;
}

/**
 * Renders the stage.
 *
 * @param props The component's props.
 * @returns The stage.
 */
export function Stage({
  covered = false,
  engines,
  engine,
  onSelect,
  stream,
  onStream,
  focus,
  onFocus,
  open,
  onToggle,
  link,
  onStartEngine,
  narrow,
  standIn,
  versions,
  versionsShown,
  onVersions,
  onShowVersion,
  movie,
  pointer,
  locals,
  readClock,
  keepEngine,
  onEngineGone,
  game,
  webLink,
  away,
  board,
  handover,
  rates,
  openTiers,
}: StageProps) {
  const [opening, setOpening] = useState(false);
  // What the log draws on the Screen in an engine's place: the movie where there is one, else the versions.
  const drawn = movie !== null || versions.length > 0;
  const drawnName = movie !== null ? 'Movie' : 'Versions';
  const [tabError, setTabError] = useState<string | null>(null);
  const [blockedLink, setBlockedLink] = useState<string | null>(null);
  // A look at the empty screen while nothing is on it, which no reload keeps.
  const [peek, setPeek] = useState(false);
  // The Desktop of the board engine shown so far, loaded from its first showing on.
  const [desktopOf, setDesktopOf] = useState<string | null>(null);
  // The hand-over whose failure the person dismissed, by when it started, and a refusal to close.
  const [dismissed, setDismissed] = useState<string | null>(null);
  const [closeError, setCloseError] = useState<string | null>(null);
  const app = engine === null ? undefined : findApp(engine.app);
  const running = engine?.status === 'running';
  const unreal = engine?.app === UNREAL_APP;
  const boardEngine = unreal && engine.picture === 'board';
  const pictures: EngineStream[] =
    running && !boardEngine && engine.streams !== undefined && engine.streams.length > 1 ? engine.streams : [];
  const pictureNames = running && boardEngine ? [GAME_STREAM, DESKTOP_STREAM] : pictures.map((picture) => picture.name);
  const shownName = pictureNames.find((name) => name === stream) ?? pictureNames[0] ?? null;
  const shown = pictures.find((picture) => picture.name === shownName) ?? null;
  const appName = app?.name ?? engine?.app ?? 'Engine';
  const pictureName = shownName ?? appName;
  const handing = handoverUnderway(handover.current) && (engine === null || unreal) ? handover.current : null;
  const gameView = boardEngine && running && shownName === GAME_STREAM && !versionsShown && handing === null;
  const desktopShown = boardEngine && running && shownName === DESKTOP_STREAM;
  if (desktopShown && desktopOf !== engine.id) {
    setDesktopOf(engine.id);
  }
  const failedHandover =
    handover.current?.state === 'failed' && handover.current.started !== dismissed ? handover.current : null;
  // A failure the Game view says itself is not said again under the header.
  const handoverNote =
    closeError ??
    (failedHandover === null || !unreal || (gameView && failedHandover.to === 'stream')
      ? null
      : handoverFailure(failedHandover));
  // The picture box is out of sight, still loaded, under the Game view or a hand-over.
  const boxCovered = versionsShown || gameView || handing !== null;
  const choices = engines.filter(isActive);
  // The engines in this tab whose frames are drawn, and the one of them on screen.
  const framed = locals.filter((one) => one.snapshot.phase === 'loading' || one.snapshot.phase === 'ready');
  const local = engine === null ? null : (framed.find((one) => one.engine.id === engine.id) ?? null);
  const elsewhere = locals.filter((one) => one.snapshot.phase === 'elsewhere');
  const gameShown = game !== null && engine !== null && engine.id === game.engine.id && !versionsShown;
  const gameBox = useRef<HTMLDivElement>(null);
  const showable =
    engine !== null || versionsShown || framed.length > 0 || elsewhere.length > 0 || game !== null || handing !== null;
  const unfolded = focus || (showable ? open : peek);
  // In the column, a folded Screen is its header alone: the title, the arrow, and whether it is on.
  const headerOnly = !focus && !unfolded;
  const state = focus ? null : showable ? (
    <Monitor className="size-3.5 flex-none text-led" aria-hidden="true" />
  ) : (
    <span className="flex flex-none items-center gap-1.5 text-faint" aria-hidden="true">
      <MonitorOff className="size-3.5" />
      <span className="rounded-full bg-white/[0.06] px-1.5 py-px text-[0.6875rem] leading-4">Off</span>
    </span>
  );
  // By the names alone: the engine list is read again with fresh links, which must not count as
  // new pictures.
  const names = pictureNames.join('\n');

  useEffect(() => {
    const order = names === '' ? [] : names.split('\n');
    if (order.length < 2) {
      return;
    }
    const onKey = (event: KeyboardEvent): void => {
      if (!event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
        return;
      }
      const target = order[PICTURE_KEYS.indexOf(event.code)];
      if (target !== undefined) {
        event.preventDefault();
        onStream(target);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
    };
  }, [names, onStream]);

  /** Opens the picture on screen in a tab of its own. */
  async function openTab(): Promise<void> {
    if (engine === null) {
      return;
    }
    setOpening(true);
    setTabError(null);
    setBlockedLink(null);
    try {
      setBlockedLink(await openMintedTab(() => link(engine.id, shown?.name), pictureName));
    } catch (failure) {
      setTabError(describeError(failure));
    } finally {
      setOpening(false);
    }
  }

  return (
    <section className="studio-stage" aria-label="Screen" inert={covered} data-game={game !== null}>
      <div className={cx('flex min-h-[2.75rem] items-center gap-2 py-1 pr-2', focus ? 'pl-4 sm:pl-6' : 'pl-4')}>
        <button
          type="button"
          className={cx('panel-toggle min-w-0', headerOnly ? 'flex-1' : 'flex-none')}
          aria-expanded={unfolded}
          aria-label={showable ? 'Screen, on' : 'Screen, off'}
          disabled={focus}
          onClick={() => {
            if (showable) {
              onToggle();
            } else {
              setPeek(!peek);
            }
          }}
        >
          <span>Screen</span>
          {focus ? null : (
            <ChevronDown className={cx('panel-chevron', !unfolded && '-rotate-90')} aria-hidden="true" />
          )}
          {headerOnly ? <span className="ml-auto flex pr-1.5">{state}</span> : null}
        </button>
        {headerOnly ? null : (
          <>
            {engine === null || !isActive(engine) ? (
              versionsShown ? (
                <span className="min-w-0 truncate text-xs text-muted">{drawnName}</span>
              ) : null
            ) : drawn ? (
              <div className="segmented min-w-0 flex-none" role="group" aria-label="On screen">
                <button
                  type="button"
                  className="segment"
                  aria-pressed={versionsShown}
                  onClick={() => {
                    onVersions(true);
                  }}
                >
                  <Layers aria-hidden="true" />
                  {drawnName}
                </button>
                <button
                  type="button"
                  className="segment"
                  aria-pressed={!versionsShown}
                  onClick={() => {
                    onVersions(false);
                  }}
                >
                  <span className={cx('dot', engineDot(engine))} aria-hidden="true" />
                  <span className="truncate">{appName}</span>
                </button>
              </div>
            ) : null}
            {engine === null || versionsShown ? null : choices.length > 1 ? (
              <select
                className="field field-sm h-7 w-auto min-w-0 truncate py-0 pr-7 pl-2 text-xs"
                aria-label="Engine on screen"
                value={engine.id}
                onChange={(event) => {
                  onSelect(event.target.value);
                }}
              >
                {choices.map((choice) => (
                  <option key={choice.id} value={choice.id}>
                    {findApp(choice.app)?.name ?? choice.app} · {findTier(choice.tier)?.name ?? choice.tier}
                  </option>
                ))}
              </select>
            ) : drawn || (pictureNames.length > 0 && !focus) ? null : (
              <span className="flex min-w-0 items-center gap-1.5 truncate text-xs text-muted">
                <span className={cx('dot', engineDot(engine))} aria-hidden="true" />
                <span className="truncate">{appName}</span>
              </span>
            )}
            {pictureNames.length > 0 && shownName !== null && !versionsShown && handing === null ? (
              <PictureToggle names={pictureNames} shown={shownName} onStream={onStream} />
            ) : null}
            <div className="ml-auto flex flex-none items-center gap-0.5">
              {gameShown ? <ShareGame engine={game.engine} sharing={game.snapshot.sharing} narrow={narrow} /> : null}
              {unreal && !versionsShown ? <ShareUnreal calls={webLink} narrow={narrow || !focus} /> : null}
              {unreal && running && engine.picture === 'stream' && !versionsShown && handing === null ? (
                <CloseEditor
                  handover={handover}
                  rates={rates}
                  openTiers={openTiers}
                  wide={focus && !narrow}
                  onError={setCloseError}
                />
              ) : null}
              {gameShown && document.fullscreenEnabled ? (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Play in fullscreen"
                  title="Fullscreen"
                  onClick={() => {
                    gameBox.current
                      ?.requestFullscreen()
                      .then(() => {
                        game.engine.focus();
                      })
                      .catch(() => {
                        // The browser refused it (no gesture it counts, say): the game stays where it is.
                      });
                  }}
                >
                  <Fullscreen aria-hidden="true" />
                </button>
              ) : null}
              {running && !versionsShown && !gameShown && !gameView && handing === null ? (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label={`Open ${pictureName} in a new tab`}
                  title="Open in a new tab"
                  disabled={opening}
                  onClick={() => {
                    void openTab();
                  }}
                >
                  {opening ? <span className="spinner size-3.5" aria-hidden="true" /> : <ExternalLink aria-hidden="true" />}
                </button>
              ) : null}
              {narrow || (engine === null && !versionsShown) ? null : focus ? (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm h-8 px-3 text-[0.8125rem]"
                  onClick={() => {
                    onFocus(false);
                  }}
                >
                  <Minimize2 className="size-3.5" aria-hidden="true" />
                  Back to conversation
                </button>
              ) : (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Focus on the screen"
                  title="Focus on the screen"
                  onClick={() => {
                    onFocus(true);
                  }}
                >
                  <Maximize2 aria-hidden="true" />
                </button>
              )}
              {state === null ? null : <span className="flex px-1.5">{state}</span>}
            </div>
          </>
        )}
      </div>

      {headerOnly || handoverNote === null ? null : (
        <HandoverNote
          message={handoverNote}
          onDismiss={() => {
            setCloseError(null);
            setDismissed(handover.current?.started ?? null);
          }}
        />
      )}

      {running && local === null && !gameShown ? (
        <MachineNotice
          key={engine.id}
          engine={engine}
          read={readClock}
          keep={keepEngine}
          onGone={onEngineGone}
        />
      ) : null}

      {!unfolded && framed.length === 0 && game === null ? null : (
        <div
          className={cx('relative flex min-h-0 flex-1 flex-col pb-3', focus ? 'px-4 sm:px-6' : 'px-3')}
          hidden={!unfolded}
        >
          {versionsShown ? (
            <>
              {movie === null ? (
                <VersionsScreen versions={versions} onShow={onShowVersion} />
              ) : (
                <MovieScreen
                  movie={movie}
                  pointer={pointer}
                  onShow={() => {
                    onShowVersion(movie);
                  }}
                />
              )}
              <p className="mt-2 text-[0.6875rem] text-faint">
                {engine !== null && isActive(engine) ? (
                  <>
                    {movie === null ? 'Drawn from the project’s saved versions. ' : ''}
                    {appName} is {running ? 'still running' : 'starting'}.{' '}
                    <button
                      type="button"
                      className="link"
                      onClick={() => {
                        onVersions(false);
                      }}
                    >
                      Show {appName}
                    </button>
                  </>
                ) : movie === null ? (
                  'Drawn from the project’s saved versions. No engine is running for this.'
                ) : null}
              </p>
            </>
          ) : null}
          {handing === null ? null : <HandoverScreen handover={handing} engines={engines} />}
          {gameView ? (
            <UnrealBoard
              engine={engine}
              pictures={board}
              webLink={webLink}
              handover={handover}
              rates={rates}
              openTiers={openTiers}
              playable={standIn === undefined}
              wide={focus}
            />
          ) : null}
          {boxCovered && framed.length === 0 && game === null && !(gameView && desktopOf === engine.id) ? null : (
            <div className="stream-box" data-covered={boxCovered} data-game={gameShown}>
              {game === null ? null : (
                <GameScreen
                  game={game}
                  shown={gameShown}
                  seen={gameShown && unfolded && !covered && !away}
                  box={gameBox}
                >
                  {focus || narrow ? null : (
                    <FocusLayer
                      label={game.engine.app.name}
                      action="Play"
                      onFocus={() => {
                        onFocus(true);
                        game.engine.focus();
                      }}
                    />
                  )}
                </GameScreen>
              )}
              {framed.map((one) => (
                <BrowserFrame key={one.engine.id} local={one} shown={!versionsShown && one === local}>
                  {focus || narrow ? null : (
                    <FocusLayer
                      label={one.engine.app.name}
                      onFocus={() => {
                        onFocus(true);
                      }}
                    />
                  )}
                </BrowserFrame>
              ))}
              {versionsShown || local !== null || gameShown ? null : engine === null ? (
                <Empty
                  engines={engines}
                  elsewhere={elsewhere}
                  onStartEngine={onStartEngine}
                  onTakeOver={(one) => {
                    one.engine.takeOver();
                    onSelect(one.engine.id);
                  }}
                />
              ) : !running ? (
                <Waiting engine={engine} appName={appName} />
              ) : boardEngine ? (
                desktopOf === engine.id ? (
                  <Stream
                    key={`${engine.id} ${DESKTOP_STREAM}`}
                    engine={engine}
                    picture={null}
                    label={DESKTOP_STREAM}
                    app={app}
                    shown={desktopShown}
                    link={link}
                    standIn={standIn}
                    interactive={focus || narrow}
                    onFocus={() => {
                      onFocus(true);
                    }}
                    onOpenTab={() => {
                      void openTab();
                    }}
                  />
                ) : null
              ) : pictures.length === 0 ? (
                <Stream
                  key={engine.id}
                  engine={engine}
                  picture={null}
                  label={appName}
                  app={app}
                  shown
                  link={link}
                  standIn={standIn}
                  interactive={focus || narrow}
                  onFocus={() => {
                    onFocus(true);
                  }}
                  onOpenTab={() => {
                    void openTab();
                  }}
                />
              ) : (
                pictures.map((picture) => (
                  <Stream
                    key={`${engine.id} ${picture.name}`}
                    engine={engine}
                    picture={picture}
                    label={picture.name}
                    app={app}
                    shown={picture.name === shown?.name}
                    link={link}
                    standIn={standIn}
                    interactive={focus || narrow}
                    onFocus={() => {
                      onFocus(true);
                    }}
                    onOpenTab={() => {
                      void openTab();
                    }}
                  />
                ))
              )}
            </div>
          )}
          {versionsShown || gameView || handing !== null ? null : gameShown ? (
            game.snapshot.phase === 'failed' ? null : (
              <p className="mt-2 text-[0.6875rem] text-faint">
                {narrow
                  ? 'Plays in this tab, at no credits. Touch it to play.'
                  : focus
                    ? 'Plays in this tab, at no credits. Click it, then move with W A S D.'
                    : 'Plays in this tab, at no credits. Click it to play.'}
              </p>
            )
          ) : local !== null ? (
            <LocalNote local={local} />
          ) : running && standIn === undefined ? (
            <p className="mt-2 text-[0.6875rem] text-faint">
              Blank, or asking you to sign in? Your browser may keep the stream out of this page.{' '}
              <button
                type="button"
                className="link"
                onClick={() => {
                  void openTab();
                }}
              >
                Open it in a new tab
              </button>
            </p>
          ) : null}
          {tabError === null ? null : <p className="mt-2 text-xs text-bad">{tabError}</p>}
          {blockedLink === null ? null : (
            <p className="mt-2 text-xs text-muted">
              Your browser blocked the new tab.{' '}
              <a className="link" href={blockedLink} target="_blank" rel="noopener noreferrer">
                Open {pictureName}
              </a>
            </p>
          )}
        </div>
      )}
    </section>
  );
}

/** Props of {@link PictureToggle}. */
interface PictureToggleProps {
  /** The names of the engine's pictures, in order. */
  names: readonly string[];
  /** The name of the one shown. */
  shown: string;
  /** Shows another. */
  onStream: (name: string) => void;
}

/**
 * Renders the switch between an engine's pictures, each with its key in its tooltip.
 *
 * @param props The component's props.
 * @returns The toggle.
 */
function PictureToggle({ names, shown, onStream }: PictureToggleProps) {
  return (
    <div className="segmented flex-none" role="group" aria-label="View on screen">
      {names.map((name, index) => {
        const Icon = pictureIcon(name);
        const keys = `Alt+${index + 1}`;
        const chosen = name === shown;
        return (
          <button
            key={name}
            type="button"
            className="segment"
            aria-pressed={chosen}
            aria-keyshortcuts={keys}
            title={`${name} (${keys})`}
            onClick={() => {
              onStream(name);
            }}
          >
            <Icon aria-hidden="true" />
            {name}
          </button>
        );
      })}
    </div>
  );
}

/**
 * The status dot of an engine.
 *
 * @param engine The engine.
 * @returns The dot's classes.
 */
function engineDot(engine: Session): string {
  switch (engine.status) {
    case 'running':
      return 'dot-live';
    case 'starting':
      return 'dot-busy dot-live';
    case 'queued':
      return 'dot-warn dot-live';
    case 'failed':
      return 'dot-bad';
    case 'ended':
      return 'dot-idle';
  }
}

/** Props of {@link LocalNote}. */
interface LocalNoteProps {
  /** The engine in this tab that is on screen. */
  local: LocalEngine;
}

/**
 * Renders the line under an engine that runs in this tab: what it is doing for the agent, whether
 * the person's changes have reached the project, and otherwise what running here means.
 *
 * @param props The component's props.
 * @returns The line.
 */
function LocalNote({ local }: LocalNoteProps) {
  const { snapshot, engine } = local;
  if (snapshot.saveError !== null) {
    return (
      <p className="mt-2 text-xs text-bad" role="status">
        Could not save to the project: {snapshot.saveError} Your changes are still in {engine.app.name}; it is tried
        again when they change.
      </p>
    );
  }
  return (
    <p className="mt-2 flex items-center gap-1.5 text-[0.6875rem] text-faint" role="status">
      {snapshot.busy !== null ? (
        <>
          <span className="dot dot-live dot-busy" aria-hidden="true" />
          <span className="truncate text-lavender">The agent is at work here: {snapshot.busy}</span>
        </>
      ) : snapshot.dirty ? (
        'Saving your changes to the project…'
      ) : (
        'Runs in this tab on your own computer, at no credits, while the tab is in front.'
      )}
    </p>
  );
}

/** Props of {@link Empty}. */
interface EmptyProps {
  /** The project's engines. */
  engines: Session[];
  /** The engines that run in this browser and are open in another of its tabs. */
  elsewhere: readonly LocalEngine[];
  /** Goes to the Environment panel. */
  onStartEngine: () => void;
  /** Takes an engine over from the tab that has it. */
  onTakeOver: (local: LocalEngine) => void;
}

/**
 * Renders the screen with no engine on it.
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
function Empty({ engines, elsewhere, onStartEngine, onTakeOver }: EmptyProps) {
  const [away] = elsewhere;
  if (away !== undefined) {
    return (
      <div className="absolute inset-0 grid place-items-center p-4 text-center">
        <div>
          <MonitorPlay className="mx-auto size-6 text-faint" aria-hidden="true" />
          <p className="mt-2 text-sm font-medium">{away.engine.app.name} is open in another tab</p>
          <p className="mt-1 text-xs text-muted">It runs in one tab of this browser at a time.</p>
          <button
            type="button"
            className="btn btn-ghost btn-sm mt-3 h-8 px-3 text-xs"
            onClick={() => {
              onTakeOver(away);
            }}
          >
            Use it here
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="absolute inset-0 grid place-items-center p-4 text-center">
      <div>
        <MonitorPlay className="mx-auto size-6 text-faint" aria-hidden="true" />
        <p className="mt-2 text-sm font-medium">No engine on screen</p>
        <p className="mt-1 text-xs text-muted">
          {engines.length === 0
            ? 'The agent opens one when the work needs it, or you can.'
            : 'Start one to watch it here.'}
        </p>
        <button type="button" className="btn btn-ghost btn-sm mt-3 h-8 px-3 text-xs" onClick={onStartEngine}>
          Start an engine
        </button>
      </div>
    </div>
  );
}

/**
 * How an engine that is over ended, in the words after its name.
 *
 * Only an engine that never ran "did not start"; one that ran and failed stopped unexpectedly,
 * and one that reached its time limit simply stopped, as the reason under it says.
 *
 * @param engine The engine, ended or failed.
 * @returns The words, such as `did not start`.
 */
function endedHow(engine: Session): string {
  if (engine.status !== 'failed' || endedAtTimeLimit(engine.end_reason)) {
    return 'has stopped';
  }
  return engine.started_at === null ? 'did not start' : 'stopped unexpectedly';
}

/** Props of {@link Waiting}. */
interface WaitingProps {
  /** The engine, queued, starting, or ended. */
  engine: Session;
  /** Its app's name. */
  appName: string;
}

/**
 * Renders the screen of an engine that is not streaming: coming up, or ended.
 *
 * One starting on a GPU says only that its machine is being made ready, and roughly how long that
 * takes (`startingOnGpu`).
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
function Waiting({ engine, appName }: WaitingProps) {
  const coming = engine.status === 'queued' || engine.status === 'starting';
  const now = useNow(coming);
  const since = timestamp(engine.created_at);
  return (
    <div className="absolute inset-0 grid place-items-center p-6 text-center">
      <div className="w-full max-w-xs">
        {startingOnGpu(engine) ? (
          <>
            <p className="text-sm font-medium">
              {GPU_STARTING} <span className="text-xs font-normal text-faint">{GPU_STARTING_TIME}</span>
            </p>
            <div className="progress mx-auto mt-3 w-40" aria-hidden="true" />
          </>
        ) : coming ? (
          <>
            <p className="text-sm font-medium">
              {engine.status === 'queued' ? `${appName} is waiting for a workstation` : `${appName} is starting`}
            </p>
            <div className="progress mx-auto mt-3 w-40" aria-hidden="true" />
            <p className="mt-2.5 text-xs text-muted">
              {engine.status === 'queued' && engine.queue_position !== null
                ? `Number ${engine.queue_position} in line`
                : 'Usually about a minute'}
              {since === null ? '' : ` · ${clock(now - since)}`}
            </p>
          </>
        ) : (
          <>
            <p className="text-sm font-medium">
              {appName} {endedHow(engine)}
            </p>
            <p className="mt-1.5 text-xs text-muted">
              {describeEndReason(engine.end_reason) ?? 'Start it again from Environment.'}
            </p>
          </>
        )}
      </div>
    </div>
  );
}

/** Props of {@link Stream}. */
interface StreamProps {
  /** The running engine. */
  engine: Session;
  /** Its catalog app. */
  app: CatalogApp | undefined;
  /** The picture of it this frame loads, or `null` for an engine that streams its desktop alone. */
  picture: EngineStream | null;
  /** What the frame shows, as the person reads it: the picture's name, or the app's. */
  label: string;
  /** Whether it is the picture on screen; the others stay loaded, hidden. */
  shown: boolean;
  /** Mints a link to the engine's desktop, or to the picture named. */
  link: (id: string, stream?: string) => Promise<string>;
  /** Drawn instead of the stream, where there is none to show. */
  standIn: StreamStandIn | undefined;
  /** Whether the stream takes input, rather than a click entering focus mode. */
  interactive: boolean;
  /** Enters focus mode. */
  onFocus: () => void;
  /** Opens the stream in a tab of its own. */
  onOpenTab: () => void;
}

/**
 * Renders one picture of a running engine, and what became of loading it.
 *
 * Its first load takes the link the engine's listing reported, where there is one, and a retry
 * mints a fresh one. A hidden picture keeps its frame and connection and takes no input.
 *
 * @param props The component's props.
 * @returns The picture's layer of the stream box.
 */
function Stream({
  engine,
  app,
  picture,
  label,
  shown,
  link,
  standIn: StandIn,
  interactive,
  onFocus,
  onOpenTab,
}: StreamProps) {
  const listed = picture?.url ?? null;
  const [src, setSrc] = useState<string | null>(listed);
  const [phase, setPhase] = useState<'minting' | 'loading' | 'loaded' | 'stalled' | 'failed'>(
    listed === null ? 'minting' : 'loading',
  );
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const name = picture?.name;
  const mint = useCallback(() => link(engine.id, name), [link, engine.id, name]);

  useEffect(() => {
    if (StandIn !== undefined || phase !== 'minting') {
      return;
    }
    let current = true;
    mint()
      .then((url) => {
        if (current) {
          setSrc(url);
          setPhase('loading');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setError(describeError(failure));
          setPhase('failed');
        }
      });
    return () => {
      current = false;
    };
  }, [mint, attempt, phase, StandIn]);

  useEffect(() => {
    if (phase !== 'loading') {
      return;
    }
    const timer = window.setTimeout(() => {
      setPhase('stalled');
    }, STALL_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [phase]);

  /** Mints a fresh link and loads the frame again. */
  function retry(): void {
    setSrc(null);
    setError(null);
    setPhase('minting');
    setAttempt(attempt + 1);
  }

  let content;
  if (StandIn !== undefined) {
    content = (
      <>
        <StandIn app={app} stream={name ?? null} />
        {interactive ? null : <FocusLayer label={label} onFocus={onFocus} />}
      </>
    );
  } else {
    content = (
      <>
        {src === null ? null : (
          <iframe
            key={src}
            src={src}
            title={`${label} stream`}
            allow="autoplay; fullscreen; clipboard-read; clipboard-write; microphone; camera; gamepad"
            allowFullScreen
            onLoad={() => {
              setPhase((previous) => (previous === 'loading' || previous === 'stalled' ? 'loaded' : previous));
            }}
          />
        )}
        {phase === 'minting' || phase === 'loading' ? (
          <div className="pointer-events-none absolute inset-0 grid place-items-center">
            <p className="flex items-center gap-2 text-xs text-muted">
              <span className="spinner size-3.5" aria-hidden="true" />
              Connecting to {label}…
            </p>
          </div>
        ) : null}
        {phase === 'stalled' || phase === 'failed' ? (
          <div className="absolute inset-0 grid place-items-center bg-ink-950/85 p-5 text-center backdrop-blur-sm">
            <div className="max-w-xs">
              <p className="text-sm font-medium">
                {phase === 'failed' ? `Could not open ${label}` : `${label} is not loading here`}
              </p>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                {error ?? 'Some browsers block the stream inside another page. It opens in a tab of its own.'}
              </p>
              <div className="mt-3.5 flex justify-center gap-2">
                <button type="button" className="btn btn-primary btn-sm h-8 px-3 text-xs" onClick={onOpenTab}>
                  <ExternalLink className="size-3.5" aria-hidden="true" />
                  Open in a new tab
                </button>
                <button type="button" className="btn btn-ghost btn-sm h-8 px-3 text-xs" onClick={retry}>
                  <RefreshCw className="size-3.5" aria-hidden="true" />
                  Retry
                </button>
              </div>
            </div>
          </div>
        ) : null}
        {interactive || phase !== 'loaded' ? null : <FocusLayer label={label} onFocus={onFocus} />}
      </>
    );
  }
  return (
    <div className="stream-picture" data-shown={shown} inert={!shown} aria-hidden={!shown}>
      {content}
    </div>
  );
}

/** Props of {@link FocusLayer}. */
interface FocusLayerProps {
  /** What the stream shows. */
  label: string;
  /** What a click does, as the layer says it; working in what it shows where left out. */
  action?: string;
  /** Enters focus mode. */
  onFocus: () => void;
}

/**
 * Renders the layer over the small stream that a click turns into focus mode.
 *
 * @param props The component's props.
 * @returns The layer.
 */
function FocusLayer({ label, action, onFocus }: FocusLayerProps) {
  return (
    <button
      type="button"
      className="stream-focus-layer"
      aria-label={action === undefined ? `Focus on ${label}` : `${action} ${label}`}
      onClick={onFocus}
    >
      <span className="flex items-center gap-2 rounded-full border border-white/20 bg-ink-950/70 px-3.5 py-1.5 text-xs font-semibold backdrop-blur">
        <Maximize2 className="size-3.5" aria-hidden="true" />
        {action ?? `Work in ${label}`}
      </span>
    </button>
  );
}
