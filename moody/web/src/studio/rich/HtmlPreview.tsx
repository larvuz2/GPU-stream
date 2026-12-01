/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A page the agent wrote in a reply, running live: its markup, its styles, and its script.
 *
 * The page is model output, so it runs exactly where an `html` card does (`ui/sandbox.ts`): in a
 * frame with no origin, no network, and no way to navigate out, inside a shell that confines it,
 * which the control plane serves where one is connected. It can draw, animate, and answer clicks
 * and keys, and it can reach nothing: not the page around it, not the person's session, not the
 * web. It gets the conversation's type and colors as defaults its own styles override.
 *
 * Unlike a card, a preview is not an answer, so of the bridge (`ui/bridge.ts`) only the height
 * the document reports is used, to size the frame to the page within its bounds; anything else
 * the document says is ignored.
 * @module
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { cardFrameUrl } from '../../lib/env';
import { isNumber, isRecord } from '../../lib/narrow';
import { cardWindow, useFrameFont } from '../ui/frame';
import { cardDocument, policy, shellDocument, themeDeclarations } from '../ui/sandbox';
import { clamp } from '../ui/values';

/** How tall a preview starts, and the bounds the document's own height is kept within, in CSS pixels. */
interface PreviewHeight {
  start: number;
  least: number;
  most: number;
}

/** A preview in the conversation. */
const INLINE_HEIGHT: PreviewHeight = { start: 320, least: 60, most: 640 };

/** A preview opened larger. */
const LARGE_HEIGHT: PreviewHeight = { start: 640, least: 240, most: 4000 };

/** Props of {@link HtmlPreview}. */
interface HtmlPreviewProps {
  /** The page, whole or a fragment. */
  html: string;
  /** What the page is, for the frame's accessible name. */
  title: string;
  /** Whether it is the preview opened larger, which may grow to the page's full height. */
  large?: boolean;
}

/**
 * Runs a page in its sandbox.
 *
 * @param props The component's props.
 * @returns The frame.
 */
export function HtmlPreview({ html, title, large = false }: HtmlPreviewProps) {
  const bounds = large ? LARGE_HEIGHT : INLINE_HEIGHT;
  const frame = useRef<HTMLIFrameElement>(null);
  const [id] = useState(() => crypto.randomUUID());
  const font = useFrameFont();
  const [height, setHeight] = useState(bounds.start);

  const built = useMemo(() => {
    if (font === undefined) {
      return null;
    }
    const csp = policy([]);
    const card = cardDocument(html, { id, state: null, locked: false, media: {} }, csp, themeDeclarations(), font);
    return { card, shell: cardFrameUrl === null ? shellDocument(card, csp, title) : null };
  }, [html, id, font, title]);

  const handed = useRef({ card: built?.card ?? null, title });
  useEffect(() => {
    handed.current = { card: built?.card ?? null, title };
  });

  const { least, most } = bounds;
  useEffect(() => {
    /**
     * Takes a message from the shell or the page's window.
     *
     * @param event The message.
     */
    function onMessage(event: MessageEvent<unknown>): void {
      const message = event.data;
      if (!isRecord(message)) {
        return;
      }
      const shell = frame.current?.contentWindow ?? null;
      if (message.moodyFrame === 'ready' && shell !== null && event.source === shell) {
        const { card, title: name } = handed.current;
        if (card !== null) {
          shell.postMessage({ moodyFrame: 'open', document: card, title: name }, '*');
        }
        return;
      }
      if (message.moodyCard === id && event.source === cardWindow(frame.current) && message.type === 'height' && isNumber(message.height)) {
        setHeight(clamp(message.height, least, most));
      }
    }
    window.addEventListener('message', onMessage);
    return () => {
      window.removeEventListener('message', onMessage);
    };
  }, [id, least, most]);

  if (built === null) {
    return <div className="rich-html-frame" style={{ height }} role="status" aria-label={`Opening ${title}`} />;
  }
  return (
    <iframe
      ref={frame}
      title={title}
      className="rich-html-frame"
      sandbox="allow-scripts"
      src={built.shell === null ? (cardFrameUrl ?? undefined) : undefined}
      srcDoc={built.shell ?? undefined}
      style={{ height }}
    />
  );
}
