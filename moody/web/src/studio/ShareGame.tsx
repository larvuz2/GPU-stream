/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen's Share: a link that plays the project for anyone, with no account, for a Three.js
 * game ({@link ShareGame}) and for an Unreal project ({@link ShareUnreal}) alike.
 *
 * The button in the Screen's header opens a small popover beside it ({@link SharePopover}). The
 * popover is a non-modal dialog: Escape and a press outside close it and give the focus back to the
 * button, its controls are reached with Tab, and once a change is drawn the focus goes to its first
 * control, or to the popover itself where the change left none. On a narrow screen the button is
 * its icon alone. Both show the link (`/play/<id>` on this site, `games/hostLink.ts`) with Copy link
 * and Stop sharing, which ends the link for everyone who has it; a stopped link says so and offers
 * to share again, which makes a new one.
 *
 * A game's link plays the game as it is, so opening the popover on a game that is not shared makes
 * the link at once (`GameEngine.share`), and one press gives the person something to send; while
 * the link is made, a text-free shape stands where it will be. A control plane that offers no
 * sharing (the demo's game) gets no button at all.
 *
 * An Unreal project's link plays its newest publish for the browser, which the control plane makes
 * on the project's machine and keeps up to date as the project changes; a publish takes minutes, so
 * nothing is published until the person asks. The popover reads where it stands each time it opens
 * (`GET /v1/projects/{id}/web`) and, while a publish is under way, again every {@link POLL_MS} for
 * as long as the popover is open and the tab is seen. Publish, Update, and Try again all start a
 * publish; the link plays the last one that went live while the next is under way or after it
 * failed. The times it shows are counted on the control plane's clock (`now`), so a page whose
 * own clock is off still says how long ago. A publish, and a link made again, take the game out of
 * Moody, so each asks for the person's agreement to Epic's license first where they have not given
 * it (`UnrealAgreement.tsx`).
 * @module
 */
import { useCallback, useEffect, useId, useRef, useState, useSyncExternalStore, type ReactNode } from 'react';
import { Check, Copy, Share2 } from 'lucide-react';
import { playAddress } from '../games/hostLink';
import { ApiError, TURN_RUNNING, type GameShare, type WebRead } from '../lib/api';
import { cx } from '../lib/cx';
import type { GameEngine, GameSharing } from './gameEngine';
import { useNow } from './hooks';
import { describeError } from './messages';
import { agoText } from './present';
import { useUnrealGate } from './unrealGate';

/**
 * How many times one call asks for the agreement to Epic's license after the control plane refused
 * it for want of that agreement; past that, the refusal's own sentence is shown.
 */
const LICENSE_ASKS = 2;

/** How long Copy link says that it copied. */
const COPIED_MS = 2000;

/** How often an Unreal project's link is read again while a publish of it is under way. */
const POLL_MS = 5000;

/** Props of {@link SharePopover}. */
interface SharePopoverProps {
  /** Whether the screen is narrow, where the button is its icon alone. */
  narrow: boolean;
  /** Whether the popover is open. */
  open: boolean;
  /** Opens or closes it. */
  onOpenChange: (open: boolean) => void;
  /** Whether a change is under way, which moving the focus waits for. */
  busy: boolean;
  /** Raised by one each time the focus is to move into the popover once what changed is drawn. */
  focusRequest: number;
  /** What the popover holds. */
  children: ReactNode;
}

/**
 * Renders the Share button and, while open, the popover beside it, which Escape and a press
 * outside close. A press inside a modal dialog opened over it (the agreement to Epic's license a
 * publish asks for) is not outside: the popover stays open behind the dialog and after it.
 *
 * The control a change ends on exists only once its outcome is drawn, which can be a render after
 * the change's promise settled, so the focus moves after a render with nothing under way: to the
 * popover's first control (`data-first`), or to the popover itself where it has none.
 *
 * @param props The component's props.
 * @returns The button and the popover.
 */
function SharePopover({ narrow, open, onOpenChange, busy, focusRequest, children }: SharePopoverProps) {
  const container = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const popover = useRef<HTMLDivElement>(null);
  const refocus = useRef(false);
  const seenRequest = useRef(focusRequest);
  const id = useId();

  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent): void => {
      if (event.target instanceof Element && event.target.closest('dialog[open]') !== null) {
        return;
      }
      if (event.target instanceof Node && container.current?.contains(event.target) !== true) {
        onOpenChange(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape' && container.current?.contains(document.activeElement) === true) {
        onOpenChange(false);
        button.current?.focus();
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open, onOpenChange]);

  useEffect(() => {
    if (seenRequest.current !== focusRequest) {
      seenRequest.current = focusRequest;
      refocus.current = true;
    }
    if (!open) {
      refocus.current = false;
      return;
    }
    if (busy || !refocus.current) {
      return;
    }
    const target = popover.current?.querySelector<HTMLElement>('[data-first]') ?? popover.current;
    if (target) {
      refocus.current = false;
      target.focus();
    }
  });

  return (
    <div ref={container} className="relative">
      <button
        ref={button}
        type="button"
        className={narrow ? 'icon-btn' : 'btn btn-ghost btn-sm h-8 gap-1.5 px-2.5 text-[0.8125rem]'}
        aria-label={narrow ? 'Share' : undefined}
        title="Share"
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onClick={() => {
          refocus.current = !open;
          onOpenChange(!open);
        }}
      >
        <Share2 className="size-3.5" aria-hidden="true" />
        {narrow ? null : 'Share'}
      </button>
      {open ? (
        <div ref={popover} id={id} role="dialog" aria-label="Share" tabIndex={-1} className="share-popover">
          {children}
        </div>
      ) : null}
    </div>
  );
}

/** Props of {@link LinkField}. */
interface LinkFieldProps {
  /** The link. */
  link: string;
  /** What is said above it. */
  note: string;
  /** The controls after Copy link. */
  children: ReactNode;
}

/**
 * Renders a shared link: a sentence about it, the link, ready to select, and Copy link, which says
 * for a moment that it copied, or to copy it by hand where the clipboard is refused.
 *
 * @param props The component's props.
 * @returns The link and its controls.
 */
function LinkField({ link, note, children }: LinkFieldProps) {
  const [copied, setCopied] = useState<'copied' | 'failed' | null>(null);
  const field = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (copied === null) {
      return;
    }
    const timer = window.setTimeout(() => {
      setCopied(null);
    }, COPIED_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [copied]);

  /** Copies the link and says so for a moment. */
  async function copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(link);
      setCopied('copied');
    } catch {
      // The clipboard is refused without focus or outside a secure context: the link stays selected to copy by hand.
      field.current?.select();
      setCopied('failed');
    }
  }

  return (
    <>
      <p className="text-xs text-muted">{note}</p>
      <input
        ref={field}
        className="field field-sm mt-2 w-full font-mono text-xs"
        readOnly
        value={link}
        aria-label="Link"
        onFocus={(event) => {
          event.target.select();
        }}
      />
      <div className="mt-2.5 flex items-center gap-2">
        <button
          type="button"
          data-first
          className="btn btn-primary btn-sm h-8 px-3 text-[0.8125rem]"
          onClick={() => {
            void copy();
          }}
        >
          {copied === 'copied' ? (
            <Check className="size-3.5" aria-hidden="true" />
          ) : (
            <Copy className="size-3.5" aria-hidden="true" />
          )}
          <span aria-live="polite">
            {copied === 'copied' ? 'Copied' : copied === 'failed' ? 'Copy it by hand' : 'Copy link'}
          </span>
        </button>
        {children}
      </div>
    </>
  );
}

/** Props of {@link ShareGame}. */
interface ShareGameProps {
  /** The game. */
  engine: GameEngine;
  /** Whether and how the game is shared now. */
  sharing: GameSharing;
  /** Whether the screen is narrow, where the button is its icon alone. */
  narrow: boolean;
}

/**
 * Renders a Three.js game's Share button and, while open, its popover.
 *
 * @param props The component's props.
 * @returns The button, or nothing where sharing is not offered.
 */
export function ShareGame({ engine, sharing, narrow }: ShareGameProps) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [focusRequest, setFocusRequest] = useState(0);
  const link = sharing.id === null ? null : playAddress(sharing.id);

  if (!sharing.offered) {
    return null;
  }

  /**
   * Runs one change of the link, saying why where it fails.
   *
   * @param change The change.
   */
  async function run(change: () => Promise<unknown>): Promise<void> {
    setBusy(true);
    setError(null);
    setFocusRequest((request) => request + 1);
    try {
      await change();
    } catch (failure) {
      setError(describeError(failure));
    } finally {
      setBusy(false);
    }
  }

  return (
    <SharePopover
      narrow={narrow}
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next) {
          setError(null);
          if (sharing.id === null) {
            void run(() => engine.share());
          }
        }
      }}
      busy={busy}
      focusRequest={focusRequest}
    >
      {link !== null ? (
        <LinkField link={link} note="Anyone with the link can play.">
          <button
            type="button"
            className="btn btn-ghost btn-sm h-8 px-3 text-[0.8125rem]"
            disabled={busy}
            onClick={() => {
              void run(() => engine.stopSharing());
            }}
          >
            Stop sharing
          </button>
        </LinkField>
      ) : busy ? (
        <div aria-hidden="true">
          <span className="share-shape w-40" />
          <span className="share-shape mt-2.5 h-8 w-full" />
          <span className="share-shape mt-2.5 h-8 w-28" />
        </div>
      ) : (
        <>
          <p className={cx('text-xs', error === null ? 'text-muted' : 'text-soft')} role="status">
            {error ?? 'Sharing stopped. The link no longer plays.'}
          </p>
          <button
            type="button"
            data-first
            className="btn btn-ghost btn-sm mt-2.5 h-8 px-3 text-[0.8125rem]"
            onClick={() => {
              void run(() => engine.share());
            }}
          >
            {error === null ? 'Share again' : 'Try again'}
          </button>
        </>
      )}
      {link !== null && error !== null ? (
        <p className="mt-2 text-xs text-soft" role="status">
          {error}
        </p>
      ) : null}
    </SharePopover>
  );
}

/** What an Unreal project's Share asks of the control plane, for the project on screen. */
export interface WebLinkCalls {
  /** Reads where the project's publish for the browser and its link stand. */
  read: () => Promise<WebRead>;
  /** Starts a publish, or leaves the one under way to run, and answers as `read` does. */
  publish: () => Promise<WebRead>;
  /** Makes the link again after it was stopped, for the publish there is. */
  share: () => Promise<GameShare>;
  /** Stops the link. */
  stop: () => Promise<void>;
}

/** Props of {@link ShareUnreal}. */
interface ShareUnrealProps {
  /** The calls for the project on screen. */
  calls: WebLinkCalls;
  /** Whether the screen is narrow, where the button is its icon alone. */
  narrow: boolean;
}

/**
 * Follows whether the tab is seen.
 *
 * @returns Whether the document is visible now.
 */
function usePageVisible(): boolean {
  return useSyncExternalStore(
    (changed) => {
      document.addEventListener('visibilitychange', changed);
      return () => {
        document.removeEventListener('visibilitychange', changed);
      };
    },
    () => document.visibilityState === 'visible',
  );
}

/**
 * Words why a call of the link failed.
 *
 * @param failure What the call threw.
 * @returns The control plane's own sentence for a refusal of the state the project is in (its
 *   machine is off, say), else the studio's usual words.
 */
function refusal(failure: unknown): string {
  return failure instanceof ApiError && failure.status === TURN_RUNNING ? failure.message : describeError(failure);
}

/**
 * Renders an Unreal project's Share button and, while open, its popover: a way to publish the
 * project for the browser where nothing is, the publish under way, the live link, or why the last
 * publish failed, each read from the project's link route.
 *
 * @param props The component's props.
 * @returns The button and its popover.
 */
export function ShareUnreal({ calls, narrow }: ShareUnrealProps) {
  /** The last answer, with how far the control plane's clock is ahead of this page's, in milliseconds. */
  const [read, setRead] = useState<{ web: WebRead; skew: number } | null>(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  const [focusRequest, setFocusRequest] = useState(0);
  const unrealGate = useUnrealGate();
  const visible = usePageVisible();
  const web = read?.web ?? null;
  const build = web?.build ?? null;
  const building = build?.state === 'building';
  const now = useNow(open && build !== null, 15_000) + (read?.skew ?? 0);
  const link = web?.share != null && build?.id != null ? playAddress(web.share) : null;

  const take = useCallback((answer: WebRead) => {
    setRead({ web: answer, skew: answer.now * 1000 - Date.now() });
  }, []);

  const refresh = useCallback(async () => {
    try {
      take(await calls.read());
    } catch (failure) {
      setNote(refusal(failure));
    }
  }, [calls, take]);

  useEffect(() => {
    if (!open || !visible || !building) {
      return;
    }
    const timer = window.setInterval(() => {
      void refresh();
    }, POLL_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [open, visible, building, refresh]);

  /**
   * Runs one call of the link, saying why where it fails.
   *
   * @param call The call, which answers what the popover shows next.
   * @param licensed Whether the call takes the game out of Moody (a publish, or the link made
   *   again), which asks for the person's agreement to Epic's license first where they have not
   *   given it, and again where the control plane refuses the call for want of it, up to
   *   {@link LICENSE_ASKS} times.
   */
  async function run(call: () => Promise<WebRead | null>, licensed = false): Promise<void> {
    setBusy(true);
    setNote(null);
    setFocusRequest((request) => request + 1);
    try {
      if (licensed && !(await unrealGate.agree())) {
        return;
      }
      let answer: WebRead | null = null;
      for (let asked = 0; ; asked += 1) {
        try {
          answer = await call();
          break;
        } catch (failure) {
          if (!(licensed && asked < LICENSE_ASKS && (await unrealGate.refused(failure)))) {
            throw failure;
          }
        }
      }
      if (answer !== null) {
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

  /**
   * Changes the link the popover shows, keeping the rest of what it read.
   *
   * @param id The link's new identifier, or `null` once it is stopped.
   */
  const withShare = (id: string | null): void => {
    setRead((last) => (last === null ? null : { ...last, web: { ...last.web, share: id } }));
  };

  /**
   * A button of the popover.
   *
   * @param label What it says.
   * @param onClick What it does.
   * @param first Whether it is the control the focus goes to.
   * @returns The button.
   */
  const action = (label: string, onClick: () => void, first = false): ReactNode => (
    <button
      type="button"
      data-first={first ? '' : undefined}
      className={cx('btn btn-sm h-8 px-3 text-[0.8125rem]', first ? 'btn-primary' : 'btn-ghost')}
      disabled={busy}
      onClick={onClick}
    >
      {label}
    </button>
  );

  const started = build?.started == null ? '' : ` started ${agoText(build.started, now)}`;
  const publishing = `Publishing…${started}.`;

  let body: ReactNode;
  if (web === null) {
    // The first read: nothing is drawn but a shape until it answers, and a read that failed offers another.
    body =
      note === null ? (
        <div aria-hidden="true">
          <span className="share-shape w-40" />
          <span className="share-shape mt-2.5 h-8 w-28" />
        </div>
      ) : (
        <>
          <p className="text-xs text-soft" role="status">
            {note}
          </p>
          <div className="mt-2.5 flex items-center gap-2">
            {action(
              'Try again',
              () => {
                void run(calls.read);
              },
              true,
            )}
          </div>
        </>
      );
  } else if (link !== null && build !== null) {
    body = (
      <>
        <LinkField link={link} note="Anyone with the link can play. It updates by itself as the project changes.">
          {action('Stop sharing', () => {
            void run(async () => {
              await calls.stop();
              withShare(null);
              return null;
            });
          })}
        </LinkField>
        <div className="mt-2.5 flex min-h-8 items-center gap-2 border-t border-line pt-2.5">
          <p className={cx('min-w-0 flex-1 text-xs', build.state === 'failed' ? 'text-soft' : 'text-muted')} role="status">
            {build.state === 'building'
              ? publishing
              : build.state === 'failed'
                ? (build.error ?? 'The last update did not finish.')
                : build.at === null
                  ? 'Up to date.'
                  : `Updated ${agoText(build.at, now)}.`}
          </p>
          {build.state === 'building' ? null : action(build.state === 'failed' ? 'Try again' : 'Update', publish)}
        </div>
      </>
    );
  } else if (build === null) {
    body = (
      <>
        <p className="text-xs text-muted">Publish a link anyone can open to play this project in a browser.</p>
        <div className="mt-2.5 flex items-center gap-2">{action('Publish', publish, true)}</div>
      </>
    );
  } else if (build.state === 'building') {
    body = (
      <p className="text-xs text-muted" role="status">
        {publishing} {build.id === null ? 'The first one takes several minutes.' : null}
      </p>
    );
  } else if (build.state === 'failed') {
    body = (
      <>
        <p className="text-xs text-soft" role="status">
          {build.error ?? 'Publishing did not finish.'}
        </p>
        <div className="mt-2.5 flex items-center gap-2">{action('Try again', publish, true)}</div>
      </>
    );
  } else {
    body = (
      <>
        <p className="text-xs text-muted" role="status">
          Sharing stopped. The link no longer plays.
        </p>
        <div className="mt-2.5 flex items-center gap-2">
          {action(
            'Share again',
            () => {
              void run(async () => {
                withShare((await calls.share()).share);
                return null;
              }, true);
            },
            true,
          )}
        </div>
      </>
    );
  }

  return (
    <SharePopover
      narrow={narrow}
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (next) {
          setNote(null);
          void refresh();
        }
      }}
      busy={busy}
      focusRequest={focusRequest}
    >
      {body}
      {note === null || web === null ? null : (
        <p className="mt-2 text-xs text-soft" role="status">
          {note}
        </p>
      )}
    </SharePopover>
  );
}
