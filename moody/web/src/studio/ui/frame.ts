/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What every sandboxed frame the page builds shares: finding the document inside its shell, and
 * waiting for the page's font to hand it in.
 *
 * Both an `html` card (`HtmlCard.tsx`) and a page the agent writes in a reply
 * (`rich/HtmlPreview.tsx`) run their document in the frame `sandbox.ts` describes: a shell with one
 * frame inside it. The page talks to the document's window, the shell's only child, and gives the
 * document the page's own font as a `data:` address, which takes a moment to read; a frame is not
 * held back for it past {@link FONT_WAIT_MS}.
 *
 * A shell the control plane serves asks for its document once it is ready, and is handed it by
 * {@link handShell}: in a frame's own message handler where the frame says more (a card, a
 * preview), and through {@link useShellHandoff} where nothing else of its messages is read, as for
 * a published page.
 * @module
 */
import { useEffect, useRef, useState, type RefObject } from 'react';
import { isRecord } from '../../lib/narrow';
import { readPageFont, type FrameFont } from './sandbox';

/** How long a frame waits for the page's font before it is built without it. */
const FONT_WAIT_MS = 1200;

/**
 * Finds a document's window: the one frame inside its shell.
 *
 * @param shell The shell's frame element.
 * @returns The document's window, or `null` before the shell has loaded it.
 */
export function cardWindow(shell: HTMLIFrameElement | null): Window | null {
  const outer = shell?.contentWindow;
  try {
    // A window from another origin gives its frames by number, and nothing where there is none.
    return outer !== null && outer !== undefined && outer.length > 0 ? (outer[0] ?? null) : null;
  } catch {
    return null;
  }
}

/**
 * Reads the page's font for a frame, giving up after {@link FONT_WAIT_MS}.
 *
 * @returns `undefined` while waiting, then the font, or `null` where it could not be read in time.
 */
export function useFrameFont(): FrameFont | null | undefined {
  const [font, setFont] = useState<FrameFont | null | undefined>(undefined);
  useEffect(() => {
    let waiting = true;
    const give = (found: FrameFont | null): void => {
      if (waiting) {
        waiting = false;
        setFont(found);
      }
    };
    const timer = window.setTimeout(() => {
      give(null);
    }, FONT_WAIT_MS);
    void readPageFont().then(give);
    return () => {
      waiting = false;
      window.clearTimeout(timer);
    };
  }, []);
  return font;
}

/**
 * Hands a shell the control plane serves its document when the shell's own window says it is ready,
 * and at no other window's word.
 *
 * The shell has no origin to name, so the document goes to whatever stands in the frame, which
 * only the page and the shell itself could have changed.
 *
 * @param event A message the page received.
 * @param shell The shell's frame element.
 * @param page The document, or `null` while it is not built.
 * @param title What the document is, for the inner frame's accessible name.
 * @returns Whether the message was the shell's word that it is ready, which asks nothing more.
 */
export function handShell(event: MessageEvent<unknown>, shell: HTMLIFrameElement | null, page: string | null, title: string): boolean {
  const message = event.data;
  const frame = shell?.contentWindow ?? null;
  if (!isRecord(message) || message.moodyFrame !== 'ready' || frame === null || event.source !== frame) {
    return false;
  }
  if (page !== null) {
    frame.postMessage({ moodyFrame: 'open', document: page, title }, '*');
  }
  return true;
}

/**
 * Hands a shell its document through {@link handShell}, for a frame none of whose other messages
 * are read.
 *
 * @param shell The shell's frame element.
 * @param page The document, or `null` while it is not built.
 * @param title What the document is, for the inner frame's accessible name.
 */
export function useShellHandoff(shell: RefObject<HTMLIFrameElement | null>, page: string | null, title: string): void {
  const handed = useRef({ page, title });
  useEffect(() => {
    handed.current = { page, title };
  });
  useEffect(() => {
    /**
     * Takes the shell's word that it is ready.
     *
     * @param event The message.
     */
    function onMessage(event: MessageEvent<unknown>): void {
      handShell(event, shell.current, handed.current.page, handed.current.title);
    }
    window.addEventListener('message', onMessage);
    return () => {
      window.removeEventListener('message', onMessage);
    };
  }, [shell]);
}
