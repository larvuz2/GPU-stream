/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen's Share: a link that plays the game for anyone, with no account.
 *
 * The button in the Screen's header opens a small popover beside it. Opened on a game that is not
 * shared, it makes the link at once (`GameEngine.share`), so one press gives the person something
 * to send; while the link is made, a text-free shape stands where it will be. The popover shows the
 * link (`/play/<id>` on this site, `games/hostLink.ts`), Copy link, and Stop sharing, which ends the
 * link for everyone who has it; a stopped game says so and offers to share again, which makes a new
 * link. The popover is a non-modal dialog: Escape and a press outside close it and give the focus
 * back to the button, and its controls are reached with Tab. On a narrow screen the button is its
 * icon alone. A control plane that offers no sharing (the demo's) gets no button at all.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { Check, Copy, Share2 } from 'lucide-react';
import { playAddress } from '../games/hostLink';
import { cx } from '../lib/cx';
import type { GameEngine, GameSharing } from './gameEngine';
import { describeError } from './messages';

/** How long Copy link says that it copied. */
const COPIED_MS = 2000;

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
 * Renders the Share button and, while open, its popover.
 *
 * @param props The component's props.
 * @returns The button, or nothing where sharing is not offered.
 */
export function ShareGame({ engine, sharing, narrow }: ShareGameProps) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<'copied' | 'failed' | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const popover = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLInputElement>(null);
  /** What takes the focus once a change of the link is drawn, or `null` for nothing. */
  const focusNext = useRef<(() => HTMLElement | null | undefined) | null>(null);
  const id = useId();
  const link = sharing.id === null ? null : playAddress(sharing.id);

  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent): void => {
      if (event.target instanceof Node && container.current?.contains(event.target) !== true) {
        setOpen(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key === 'Escape' && container.current?.contains(document.activeElement) === true) {
        setOpen(false);
        button.current?.focus();
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  // After every render: the control a change of the link ends on exists only once its outcome is drawn,
  // which can be a render after the change's promise settled.
  useEffect(() => {
    const next = focusNext.current;
    if (!open) {
      focusNext.current = null;
      return;
    }
    const target = busy || next === null ? null : next();
    if (target) {
      focusNext.current = null;
      target.focus();
    }
  });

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

  if (!sharing.offered) {
    return null;
  }

  /**
   * Runs one change of the link, saying why where it fails.
   *
   * @param change The change.
   * @param focus What takes the focus once it is done, where the control pressed is gone.
   */
  async function run(change: () => Promise<unknown>, focus: () => HTMLElement | null | undefined): Promise<void> {
    setBusy(true);
    setError(null);
    focusNext.current = focus;
    try {
      await change();
    } catch (failure) {
      setError(describeError(failure));
    } finally {
      setBusy(false);
    }
  }

  /** Copies the link and says so for a moment. */
  async function copy(): Promise<void> {
    if (link === null) {
      return;
    }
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
          if (open) {
            setOpen(false);
            return;
          }
          setOpen(true);
          setError(null);
          if (sharing.id === null) {
            void run(
              () => engine.share(),
              () => popover.current?.querySelector<HTMLElement>('[data-first]'),
            );
          } else {
            window.requestAnimationFrame(() => {
              popover.current?.querySelector<HTMLElement>('[data-first]')?.focus();
            });
          }
        }}
      >
        <Share2 className="size-3.5" aria-hidden="true" />
        {narrow ? null : 'Share'}
      </button>
      {open ? (
        <div
          ref={popover}
          id={id}
          role="dialog"
          aria-label="Share"
          className="share-popover"
        >
          {link !== null ? (
            <>
              <p className="text-xs text-muted">Anyone with the link can play.</p>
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
                <button
                  type="button"
                  className="btn btn-ghost btn-sm h-8 px-3 text-[0.8125rem]"
                  disabled={busy}
                  onClick={() => {
                    void run(
                      () => engine.stopSharing(),
                      () => popover.current?.querySelector<HTMLElement>('[data-first]'),
                    );
                  }}
                >
                  Stop sharing
                </button>
              </div>
            </>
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
                  void run(
                    () => engine.share(),
                    () => popover.current?.querySelector<HTMLElement>('[data-first]'),
                  );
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
        </div>
      ) : null}
    </div>
  );
}
