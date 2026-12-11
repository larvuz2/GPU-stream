/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Game view: what the Screen shows of an Unreal engine on a machine without a GPU, which builds
 * the game with no editor picture (`Session.picture` `board`), and the hand-over to and from the
 * Unreal Editor.
 *
 * The view is drawn by the page from what the project already holds, so it costs the machine
 * nothing to look at: the newest view of the level from above, large, and the newest picture of
 * each asset under it (`unrealEditor.ts`, from the agent's previews marked for it), where the game
 * stands for the browser and the Play that opens its link in a tab of its own, and the way to the
 * Unreal Editor. The game's link cannot be framed here: the play page needs cross-origin isolation,
 * which the studio, framing streams and pictures from other origins, cannot have; so Play opens a
 * new tab, and the link is the real picture of the game. Playing a link that exists asks nothing;
 * a publish, and a link made again, ask for the person's agreement to Epic's license first, as the
 * Share in the Screen's header does, whose reading of the link this view shares (`webLink.ts`).
 *
 * Before anything is made, each part says what will appear there rather than standing empty: the
 * level's place is a grid like an editor's top view, which says the map lands there. A first
 * publish takes minutes and says when it started; a failed one says why, with the way to try again.
 *
 * Opening the Unreal Editor stops this machine and starts one with a GPU, at the higher rate the
 * confirmation states before anything happens, with the same project opened where it was
 * ({@link HandoverScreen} follows it); Close Unreal Editor ({@link CloseEditor}) goes back the same
 * way. The person never chooses between two running machines: one machine at a time writes the
 * project.
 * @module
 */
import { useEffect, useId, useState, type ReactNode } from 'react';
import {
  ArrowRight,
  Box,
  Check,
  CircleAlert,
  Gamepad2,
  Map as MapIcon,
  MonitorDown,
  MonitorUp,
  Play,
} from 'lucide-react';
import { Dialog } from '../components/Dialog';
import { playAddress } from '../games/hostLink';
import { HANDOVER_STATES, type Session, type UnrealHandover, type WebRead } from '../lib/api';
import { defaultTier, editorTier, findApp, findTier, type Tier } from '../lib/catalog';
import { cx } from '../lib/cx';
import { clock, creditCount } from '../lib/format';
import { UNREAL_APP } from '../lib/unreal';
import { useNow } from './hooks';
import { PictureDialog } from './PictureDialog';
import { agoText } from './present';
import { handoverSteps, type BoardPictures, type BoardShot, type Handover } from './unrealEditor';
import { useUnrealGate } from './unrealGate';
import { refusal, runWebCall, useWebLink, type WebLinkCalls } from './webLink';

/** What credits an hour the control plane charges, by tier, as its health reports them. */
type Rates = Readonly<Record<string, number>> | null;

/**
 * A tier's rate in words.
 *
 * @param rates The rates, or `null` before they are read.
 * @param tier The tier.
 * @returns Text such as `124 credits an hour`, or the words without the figure where it is unknown.
 */
function rateText(rates: Rates, tier: Tier | undefined): string {
  const rate = tier === undefined ? undefined : rates?.[tier.id];
  return rate === undefined ? 'its hourly rate' : `${creditCount(rate)} credits an hour`;
}

/**
 * A tier's name with its GPU, as the confirmation names the machine.
 *
 * @param tier The tier.
 * @returns Text such as `Pro, with an NVIDIA L4`, or the name alone for one without a GPU.
 */
function machineName(tier: Tier): string {
  return tier.gpu === null ? tier.name : `${tier.name}, with an NVIDIA ${tier.gpu}`;
}

/** Props of {@link UnrealBoard}. */
interface UnrealBoardProps {
  /** The Unreal engine on screen, which shows no editor picture. */
  engine: Session;
  /** The pictures the agent showed of the game. */
  pictures: BoardPictures;
  /** The calls of the project's link for the browser. */
  webLink: WebLinkCalls;
  /** The project's hand-over to and from the Unreal Editor. */
  handover: Handover;
  /** The credits an hour of each tier, or `null` before they are read. */
  rates: Rates;
  /** The tiers that can start now, or `null` where the control plane lists none. */
  openTiers: readonly string[] | null;
  /** Whether Play opens the link; the demo's link plays nothing, so its Play opens nothing. */
  playable: boolean;
  /** Whether the Screen is in focus mode, where the view lays the pictures beside the rest. */
  wide: boolean;
}

/**
 * Renders the Game view.
 *
 * @param props The component's props.
 * @returns The view.
 */
export function UnrealBoard({ engine, pictures, webLink, handover, rates, openTiers, playable, wide }: UnrealBoardProps) {
  const [enlarged, setEnlarged] = useState<BoardShot | null>(null);
  const now = useNow(true, 30_000);
  const { overview, assets } = pictures;
  return (
    <div className="unreal-board" data-wide={wide}>
      <figure className="board-overview">
        <div className="board-frame">
          {overview === null ? (
            <div className="board-blank">
              <div className="max-w-[18rem] text-center">
                <MapIcon className="mx-auto size-6 text-faint" aria-hidden="true" />
                <p className="mt-2 text-sm font-medium">The level&rsquo;s map shows here</p>
                <p className="mt-1 text-xs leading-relaxed text-muted">
                  As the agent builds, it draws the level from above and a picture of every model it brings in.
                </p>
              </div>
            </div>
          ) : (
            <button
              type="button"
              className="board-picture"
              aria-label={`Enlarge: ${overview.caption}`}
              onClick={() => {
                setEnlarged(overview);
              }}
            >
              <img src={overview.url} alt={overview.caption} />
            </button>
          )}
        </div>
        {overview === null ? null : (
          <figcaption className="board-caption">
            <MapIcon className="size-3.5 flex-none" aria-hidden="true" />
            <span className="min-w-0 truncate">{overview.caption}</span>
            <span className="ml-auto flex-none text-faint">{agoText(overview.at, now)}</span>
          </figcaption>
        )}
      </figure>
      <div className="board-side">
        <PlayCard calls={webLink} playable={playable} />
        {assets.length === 0 ? null : (
          <section className="board-card" aria-label="Assets">
            <h3 className="board-heading">
              <Box className="size-3.5" aria-hidden="true" />
              Assets
              <span className="ml-auto font-normal text-faint">{assets.length}</span>
            </h3>
            <ul className="board-assets thin-scroll">
              {assets.map((shot) => (
                <li key={shot.name}>
                  <button
                    type="button"
                    className="board-asset"
                    title={shot.caption}
                    onClick={() => {
                      setEnlarged(shot);
                    }}
                  >
                    <img src={shot.thumb ?? shot.url} alt="" loading="lazy" />
                    <span className="truncate">{shot.caption}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
        <EditorCard engine={engine} handover={handover} rates={rates} openTiers={openTiers} />
      </div>
      {enlarged === null ? null : (
        <PictureDialog
          open
          onClose={() => {
            setEnlarged(null);
          }}
          url={enlarged.url}
          name={enlarged.caption}
          detail={agoText(enlarged.at, now)}
        />
      )}
    </div>
  );
}

/** Props of {@link PlayCard}. */
interface PlayCardProps {
  /** The calls of the project's link for the browser. */
  calls: WebLinkCalls;
  /** Whether Play opens the link. */
  playable: boolean;
}

/**
 * Renders where the game stands for the browser: Play for a live link, the publish under way, why
 * the last one failed, or the way to a first publish.
 *
 * @param props The component's props.
 * @returns The card.
 */
function PlayCard({ calls, playable }: PlayCardProps) {
  const { read, refresh, take, withShare } = useWebLink(calls, 'always');
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const unrealGate = useUnrealGate();
  const web = read?.web ?? null;
  const build = web?.build ?? null;
  const now = useNow(build?.state === 'building', 15_000) + (read?.skew ?? 0);
  const link = web?.share != null && build?.id != null ? playAddress(web.share) : null;

  useEffect(() => {
    refresh().catch((failure: unknown) => {
      setNote(refusal(failure));
    });
  }, [refresh]);

  /**
   * Runs one call of the link, saying why where it fails.
   *
   * @param call The call.
   * @param licensed Whether it asks for the agreement to Epic's license first.
   */
  async function run(call: () => Promise<WebRead | null>, licensed: boolean): Promise<void> {
    setBusy(true);
    setNote(null);
    try {
      const answer = await runWebCall(unrealGate, call, licensed);
      if (answer != null) {
        take(answer);
      }
    } catch (failure) {
      setNote(refusal(failure));
    } finally {
      setBusy(false);
    }
  }

  /** Starts a publish. */
  const publish = (): void => {
    void run(() => calls.publish(), true);
  };

  const started = build?.started == null ? '' : `Started ${agoText(build.started, now)}.`;
  const publishLabel = (label: string, primary = false): ReactNode => (
    <button
      type="button"
      className={cx('btn btn-sm h-8 flex-none px-3 text-[0.8125rem]', primary ? 'btn-primary' : 'btn-ghost')}
      disabled={busy}
      onClick={publish}
    >
      {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
      {label}
    </button>
  );

  let status: ReactNode;
  let action: ReactNode = null;
  let extra: ReactNode = null;
  if (web === null) {
    status =
      note === null ? (
        <span className="share-shape w-32" aria-hidden="true" />
      ) : (
        <span className="text-soft">{note}</span>
      );
    action =
      note === null ? null : (
        <button
          type="button"
          className="btn btn-ghost btn-sm h-8 flex-none px-3 text-[0.8125rem]"
          onClick={() => {
            setNote(null);
            refresh().catch((failure: unknown) => {
              setNote(refusal(failure));
            });
          }}
        >
          Try again
        </button>
      );
  } else if (link !== null && build !== null) {
    status = (
      <>
        <span className="flex items-center gap-1.5 font-medium text-fg">
          <span className="dot dot-live" aria-hidden="true" />
          Playable in a browser
        </span>
        <span className="block text-faint">
          {build.at === null ? 'Up to date.' : `Updated ${agoText(build.at, now)}.`}
        </span>
      </>
    );
    action = playable ? (
      <a className="btn btn-primary btn-sm h-8 flex-none gap-1.5 px-3.5 text-[0.8125rem]" href={link} target="_blank" rel="noopener noreferrer">
        <Play className="size-3.5 fill-current" aria-hidden="true" />
        Play
      </a>
    ) : (
      <button
        type="button"
        className="btn btn-primary btn-sm h-8 flex-none gap-1.5 px-3.5 text-[0.8125rem]"
        title="The demo’s link plays nothing"
      >
        <Play className="size-3.5 fill-current" aria-hidden="true" />
        Play
      </button>
    );
    if (build.state === 'building') {
      extra = (
        <p className="board-sub" role="status">
          <span className="spinner size-3 text-lavender" aria-hidden="true" />
          <span>Publishing&hellip; the link plays the last version until this one is live. {started}</span>
        </p>
      );
    } else if (build.state === 'failed') {
      extra = (
        <div className="board-sub">
          <CircleAlert className="size-3.5 flex-none text-bad" aria-hidden="true" />
          <p className="min-w-0 flex-1 text-soft" role="status">
            {build.error ?? 'The last update did not finish.'} The link plays the last version.
          </p>
          {publishLabel('Try again')}
        </div>
      );
    }
  } else if (build === null) {
    status = (
      <>
        <span className="block font-medium text-fg">Not published yet</span>
        <span className="block text-faint">Publish to play it in a browser and share it.</span>
      </>
    );
    action = publishLabel('Publish', true);
  } else if (build.state === 'building') {
    status = (
      <>
        <span className="flex items-center gap-1.5 font-medium text-lavender">
          <span className="dot dot-busy dot-live" aria-hidden="true" />
          Publishing&hellip;
        </span>
        <span className="block text-faint">
          {build.id === null ? 'The first one takes several minutes.' : null} {started}
        </span>
      </>
    );
    extra = <div className="progress mt-3 rounded-full" aria-hidden="true" />;
  } else if (build.state === 'failed') {
    status = (
      <>
        <span className="flex items-center gap-1.5 font-medium text-fg">
          <CircleAlert className="size-3.5 text-bad" aria-hidden="true" />
          Publishing did not finish
        </span>
        <span className="block text-soft">{build.error ?? 'Try again, or ask the agent what went wrong.'}</span>
      </>
    );
    action = publishLabel('Try again');
  } else {
    status = (
      <>
        <span className="block font-medium text-fg">Sharing stopped</span>
        <span className="block text-faint">The link no longer plays. Share again for a new one.</span>
      </>
    );
    action = (
      <button
        type="button"
        className="btn btn-ghost btn-sm h-8 flex-none px-3 text-[0.8125rem]"
        disabled={busy}
        onClick={() => {
          void run(async () => {
            withShare((await calls.share()).share);
            return null;
          }, true);
        }}
      >
        Share again
      </button>
    );
  }

  return (
    <section className="board-card" aria-label="Play">
      <h3 className="board-heading">
        <Gamepad2 className="size-3.5" aria-hidden="true" />
        Game
      </h3>
      <div className="flex items-center gap-3">
        <p className="min-w-0 flex-1 text-xs leading-relaxed" role="status">
          {status}
        </p>
        {action}
      </div>
      {extra}
      {note === null || web === null ? null : (
        <p className="mt-2 text-xs text-soft" role="status">
          {note}
        </p>
      )}
    </section>
  );
}

/** Props of {@link EditorCard}. */
interface EditorCardProps {
  /** The engine on screen. */
  engine: Session;
  /** The project's hand-over. */
  handover: Handover;
  /** The credits an hour of each tier. */
  rates: Rates;
  /** The tiers that can start now. */
  openTiers: readonly string[] | null;
}

/**
 * Renders the way to the Unreal Editor: what it is and costs, Open Unreal Editor and its
 * confirmation, and why the last opening failed, with the way to try again.
 *
 * @param props The component's props.
 * @returns The card.
 */
function EditorCard({ engine, handover, rates, openTiers }: EditorCardProps) {
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const app = findApp(UNREAL_APP);
  const editor = app === undefined ? undefined : editorTier(app, openTiers);
  const here = findTier(engine.tier);
  const failed =
    handover.current?.state === 'failed' && handover.current.to === 'stream' && handover.current.from_engine_id === engine.id
      ? handover.current
      : null;
  return (
    <section className="board-card" aria-label="Unreal Editor">
      <h3 className="board-heading">
        <MonitorUp className="size-3.5" aria-hidden="true" />
        Unreal Editor
      </h3>
      {failed === null ? (
        <p className="text-xs leading-relaxed text-muted">
          {editor === undefined
            ? 'Watch and work in the editor yourself on a machine with a GPU. None can start right now.'
            : `Watch and work in the editor yourself, on ${editor.name} at ${rateText(rates, editor)}.`}
        </p>
      ) : (
        <p className="flex gap-1.5 text-xs leading-relaxed text-soft" role="status">
          <CircleAlert className="mt-0.5 size-3.5 flex-none text-bad" aria-hidden="true" />
          <span>
            The Unreal Editor did not open. {failed.error ?? 'Your work is saved; try again in a minute.'}
          </span>
        </p>
      )}
      <button
        type="button"
        className="btn btn-ghost btn-sm mt-3 h-8 w-full gap-1.5 px-3 text-[0.8125rem]"
        disabled={editor === undefined}
        onClick={() => {
          setError(null);
          setConfirming(true);
        }}
      >
        <MonitorUp className="size-3.5" aria-hidden="true" />
        {failed === null ? 'Open Unreal Editor' : 'Try again'}
      </button>
      {error === null ? null : (
        <p className="mt-2 text-xs text-soft" role="status">
          {error}
        </p>
      )}
      {editor === undefined ? null : (
        <EditorDialog
          open={confirming}
          direction="open"
          editor={editor}
          builder={here}
          rates={rates}
          onClose={() => {
            setConfirming(false);
          }}
          onConfirm={async () => {
            try {
              await handover.open(editor.id);
              setConfirming(false);
            } catch (failure) {
              setConfirming(false);
              setError(refusal(failure));
            }
          }}
        />
      )}
    </section>
  );
}

/** Props of {@link EditorDialog}. */
interface EditorDialogProps {
  /** Whether it is shown. */
  open: boolean;
  /** Whether it confirms opening the editor or closing it. */
  direction: 'open' | 'close';
  /** The tier with a GPU the editor runs on. */
  editor: Tier | undefined;
  /** The tier without one that builds the game. */
  builder: Tier | undefined;
  /** The credits an hour of each tier. */
  rates: Rates;
  /** Closes it, changing nothing. */
  onClose: () => void;
  /** Starts the hand-over; resolves once the control plane answered, whatever it answered. */
  onConfirm: () => Promise<void>;
}

/**
 * Renders the confirmation of a hand-over: which machine starts, what it costs an hour, which one
 * stops, and that the work is saved and opens again.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function EditorDialog({ open, direction, editor, builder, rates, onClose, onConfirm }: EditorDialogProps) {
  const title = useId();
  const lines = useId();
  const [busy, setBusy] = useState(false);
  const opening = direction === 'open';
  return (
    <Dialog open={open} onClose={onClose} labelledBy={title} describedBy={lines}>
      <h2 id={title} className="pr-10 text-xl font-semibold tracking-tight">
        {opening ? 'Open the Unreal Editor?' : 'Close the Unreal Editor?'}
      </h2>
      <div id={lines} className="lede mt-2 grid gap-2 text-sm">
        {opening ? (
          <>
            <p>
              The editor runs on{' '}
              <strong className="font-semibold text-fg">{editor === undefined ? 'a machine with a GPU' : machineName(editor)}</strong>, at{' '}
              <strong className="font-semibold text-fg">{rateText(rates, editor)}</strong>. It takes the place of{' '}
              {builder === undefined ? 'this machine' : builder.name}
              {builder === undefined ? '' : `, at ${rateText(rates, builder)}`}, which stops.
            </p>
            <p>Your work is saved first and opens in the editor where you left it. It takes a minute or two.</p>
            <p>Close the Unreal Editor when you are done to go back to building at the lower rate.</p>
          </>
        ) : (
          <>
            <p>
              Your work is saved, and Unreal Engine goes on building your game on{' '}
              <strong className="font-semibold text-fg">{builder === undefined ? 'a machine without a GPU' : builder.name}</strong>
              {builder === undefined ? '' : (
                <>
                  , at <strong className="font-semibold text-fg">{rateText(rates, builder)}</strong>
                </>
              )}
              , without the editor&rsquo;s picture. The agent&rsquo;s previews and the play link show the game instead.
            </p>
            <p>It takes a minute or two.</p>
          </>
        )}
      </div>
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet btn-sm" onClick={onClose}>
          {opening ? 'Cancel' : 'Keep it open'}
        </button>
        <button
          type="button"
          className="btn btn-primary btn-sm gap-1.5"
          disabled={busy}
          onClick={() => {
            setBusy(true);
            void onConfirm().finally(() => {
              setBusy(false);
            });
          }}
        >
          {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
          {opening ? 'Open Unreal Editor' : 'Close Unreal Editor'}
        </button>
      </div>
    </Dialog>
  );
}

/** Props of {@link CloseEditor}. */
interface CloseEditorProps {
  /** The project's hand-over. */
  handover: Handover;
  /** The credits an hour of each tier. */
  rates: Rates;
  /** The tiers that can start now. */
  openTiers: readonly string[] | null;
  /** Whether the Screen is in focus mode, where the button has room for its words. */
  wide: boolean;
  /** Says what closing came to where the control plane refused it. */
  onError: (message: string) => void;
}

/**
 * Renders Close Unreal Editor in the Screen's header, for an Unreal engine that streams the editor,
 * and its confirmation.
 *
 * @param props The component's props.
 * @returns The button and its dialog.
 */
export function CloseEditor({ handover, rates, openTiers, wide, onError }: CloseEditorProps) {
  const [confirming, setConfirming] = useState(false);
  const app = findApp(UNREAL_APP);
  const builder = app === undefined ? undefined : defaultTier(app, openTiers);
  return (
    <>
      <button
        type="button"
        className={wide ? 'btn btn-ghost btn-sm h-8 gap-1.5 px-2.5 text-[0.8125rem]' : 'icon-btn'}
        aria-label={wide ? undefined : 'Close Unreal Editor'}
        title="Close Unreal Editor"
        onClick={() => {
          setConfirming(true);
        }}
      >
        <MonitorDown className="size-3.5" aria-hidden="true" />
        {wide ? 'Close Unreal Editor' : null}
      </button>
      <EditorDialog
        open={confirming}
        direction="close"
        editor={undefined}
        builder={builder}
        rates={rates}
        onClose={() => {
          setConfirming(false);
        }}
        onConfirm={async () => {
          try {
            await handover.close();
          } catch (failure) {
            onError(refusal(failure));
          } finally {
            setConfirming(false);
          }
        }}
      />
    </>
  );
}

/** Props of {@link HandoverScreen}. */
interface HandoverScreenProps {
  /** The hand-over under way. */
  handover: UnrealHandover;
  /** The project's engines, the one it leaves among them while the page still lists it. */
  engines: readonly Session[];
}

/**
 * Renders a hand-over under way in the Screen's place: which machine it leaves and which it starts,
 * its four steps with the one under way marked, and how long it has taken.
 *
 * @param props The component's props.
 * @returns The screen.
 */
export function HandoverScreen({ handover, engines }: HandoverScreenProps) {
  const now = useNow(true);
  const from = engines.find((engine) => engine.id === handover.from_engine_id);
  const steps = handoverSteps(handover, from);
  const at = HANDOVER_STATES.indexOf(handover.state);
  const started = Date.parse(handover.started);
  const fromTier = from === undefined ? undefined : findTier(from.tier);
  const toTier = findTier(handover.tier);
  const opening = handover.to === 'stream';
  return (
    <div className="board-handover" role="status" aria-live="polite">
      <div className="board-handover-card">
        <p className="flex items-center justify-center gap-2 text-[0.6875rem] text-faint">
          <span className="board-chip">{fromTier === undefined ? (opening ? 'This machine' : 'Unreal Editor') : tierChip(fromTier)}</span>
          <ArrowRight className="size-3" aria-hidden="true" />
          <span className="board-chip board-chip-to">{toTier === undefined ? handover.tier : tierChip(toTier)}</span>
        </p>
        <h3 className="mt-3 text-center text-[0.9375rem] font-semibold tracking-tight">
          {opening ? 'Opening the Unreal Editor' : 'Closing the Unreal Editor'}
        </h3>
        <ol className="mt-4 grid gap-2">
          {steps.map((step) => {
            const index = HANDOVER_STATES.indexOf(step.state);
            const phase = index < at ? 'done' : index === at ? 'now' : 'next';
            return (
              <li key={step.state} className="board-step" data-phase={phase}>
                <span className="board-step-mark" aria-hidden="true">
                  {phase === 'done' ? <Check className="size-3" /> : phase === 'now' ? <span className="spinner size-3" /> : null}
                </span>
                <span className="min-w-0 truncate">{step.label}</span>
                {phase === 'now' ? <span className="sr-only">, under way</span> : null}
              </li>
            );
          })}
        </ol>
        <p className="mt-4 text-center text-[0.6875rem] text-faint">
          Usually a minute or two{Number.isNaN(started) ? '' : ` · ${clock(now - started)}`}
        </p>
      </div>
    </div>
  );
}

/**
 * A tier as the hand-over's chips name it.
 *
 * @param tier The tier.
 * @returns Its name, with its GPU where it has one, such as `Pro · L4`.
 */
function tierChip(tier: Tier): string {
  return tier.gpu === null ? tier.name : `${tier.name} · ${tier.gpu}`;
}

/** Props of {@link HandoverNote}. */
interface HandoverNoteProps {
  /** The hand-over that failed, or the refusal of one, in a sentence. */
  message: string;
  /** Hides the line. */
  onDismiss: () => void;
}

/**
 * Renders the line under the Screen's header that says a hand-over failed or was refused, on an
 * engine whose Game view does not say it itself.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function HandoverNote({ message, onDismiss }: HandoverNoteProps) {
  return (
    <p className="mx-4 mb-2 flex items-start gap-1.5 text-xs text-soft" role="status">
      <CircleAlert className="mt-0.5 size-3.5 flex-none text-bad" aria-hidden="true" />
      <span className="min-w-0 flex-1">{message}</span>
      <button type="button" className="link flex-none" onClick={onDismiss}>
        Dismiss
      </button>
    </p>
  );
}
