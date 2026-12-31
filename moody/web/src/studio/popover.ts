/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the popovers that share a link have in common, the Screen's Share (`ShareGame.tsx`) and a
 * published page's (`SharePage.tsx`): what closes one ({@link useDismiss}), where the focus goes in
 * it ({@link useRefocus}), and copying its link ({@link useCopy}).
 *
 * Each is a non-modal dialog beside its button, so the page around it stays live: a press outside
 * closes it, and Escape closes it and gives the focus back to the button.
 * @module
 */
import { useCallback, useEffect, useRef, useState, type RefObject } from 'react';

/** How long a copy button says that it copied. */
const COPIED_MS = 2000;

/** What {@link useDismiss} closes and how. */
interface Dismissal {
  /** Whether the popover is open. */
  open: boolean;
  /** What holds the button and the popover, a press inside which leaves it open. */
  container: RefObject<HTMLElement | null>;
  /** The button, which has the focus again after Escape. */
  trigger: RefObject<HTMLElement | null>;
  /** Closes the popover. */
  close: () => void;
  /**
   * Whether it also closes on Escape wherever the focus is, which then does nothing else, and as
   * the focus moves into a frame. A press inside a frame reaches this document only as the
   * window's `blur`, so a popover over a frame the person works in asks for it; one over a game,
   * whose frame takes the focus on its own, does not.
   */
  everywhere?: boolean;
}

/**
 * Closes a popover on a press outside it and on Escape. A press inside a modal dialog opened over
 * it (the agreement to Epic's license a publish asks for) is not outside: the popover stays open
 * behind the dialog and after it.
 *
 * Escape is heard on the document, ahead of the window's listeners, so one that
 * {@link Dismissal.everywhere} answers is marked handled before a layer under the popover reads it.
 *
 * @param dismissal What closes and how.
 */
export function useDismiss({ open, container, trigger, close, everywhere = false }: Dismissal): void {
  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent): void => {
      if (event.target instanceof Element && event.target.closest('dialog[open]') !== null) {
        return;
      }
      if (event.target instanceof Node && container.current?.contains(event.target) !== true) {
        close();
      }
    };
    const onKeyDown = (event: KeyboardEvent): void => {
      if (event.key !== 'Escape') {
        return;
      }
      if (everywhere) {
        if (event.defaultPrevented || document.querySelector('dialog[open]') !== null) {
          return;
        }
        event.preventDefault();
      } else if (container.current?.contains(document.activeElement) !== true) {
        return;
      }
      close();
      trigger.current?.focus();
    };
    const onBlur = (): void => {
      if (document.activeElement instanceof HTMLIFrameElement) {
        close();
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    if (everywhere) {
      window.addEventListener('blur', onBlur);
    }
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('blur', onBlur);
    };
  }, [open, container, trigger, close, everywhere]);
}

/**
 * Moves the focus into a popover once what it is to stand on is drawn: to its first control
 * (`data-first`), or to the popover itself where it has none. The control a change ends on exists
 * only once its outcome is drawn, which can be a render after the change's promise settled, so the
 * focus moves after a render with nothing under way.
 *
 * @param popover The popover.
 * @param open Whether it is open.
 * @param busy Whether a change is under way, which moving the focus waits for.
 * @param request Raised by one each time the focus is to move again.
 * @returns Asks for the move, or drops one still waiting: what a press on the button says.
 */
export function useRefocus(
  popover: RefObject<HTMLElement | null>,
  open: boolean,
  busy: boolean,
  request: number,
): (wanted: boolean) => void {
  const waiting = useRef(false);
  const seen = useRef(request);
  useEffect(() => {
    if (seen.current !== request) {
      seen.current = request;
      waiting.current = true;
    }
    if (!open) {
      waiting.current = false;
      return;
    }
    if (busy || !waiting.current) {
      return;
    }
    const target = popover.current?.querySelector<HTMLElement>('[data-first]') ?? popover.current;
    if (target) {
      waiting.current = false;
      target.focus();
    }
  });
  return useCallback((wanted: boolean): void => {
    waiting.current = wanted;
  }, []);
}

/** How the last copy of a link went, while that is said: `failed` where the clipboard refused it. */
export type Copied = 'copied' | 'failed' | null;

/**
 * Copies a link, and keeps how that went for {@link COPIED_MS}.
 *
 * @param link The link.
 * @param field The field showing it, selected to copy by hand where the clipboard is refused.
 * @returns How the last copy went, and what copies.
 */
export function useCopy(link: string, field: RefObject<HTMLInputElement | null>): { copied: Copied; copy: () => void } {
  const [copied, setCopied] = useState<Copied>(null);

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

  const copy = (): void => {
    void (async (): Promise<void> => {
      try {
        await navigator.clipboard.writeText(link);
        setCopied('copied');
      } catch {
        // The clipboard is refused without focus or outside a secure context: the link stays selected to copy by hand.
        field.current?.select();
        setCopied('failed');
      }
    })();
  };

  return { copied, copy };
}
