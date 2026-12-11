/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A post on X that a reply links to, shown as the post itself, which opens on X when clicked.
 *
 * The post is X's own embed page in a frame (`xpost.ts`, {@link embedAddress}), which runs X's
 * script in X's origin and none in the studio's: its sandbox lets it run scripts and keep its own
 * origin, which its requests for the post need, and nothing else, so it cannot open windows,
 * navigate the studio, or submit forms, and it sends no referrer. The frame tells its height by
 * message; only a message from that frame's own window at X's embed origin is read, and checked
 * into its shape ({@link embedMessage}), so the card is exactly as tall as the post.
 *
 * Until X says the post is drawn the frame takes no room, so a post that does not load (deleted,
 * private, or X out of reach) leaves the reply as it reads without the card: the link the reply
 * wrote. Once drawn, a link laid over the frame takes every click on the post and opens the
 * post's address in a new tab; it is left out of the tab order and of what a screen reader
 * reads, since the reply's own link to the post, which stays beside it, is the same link.
 * @module
 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { EMBED_ORIGIN, embedAddress, embedMessage, type PostLink } from './xpost';

/** Props of {@link XPost}. */
interface XPostProps {
  /** The post. */
  post: PostLink;
  /** The reply's own link to the post, shown under it; `null` where the reply's text carries it. */
  link: ReactNode;
}

/**
 * Renders a post on X.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function XPost({ post, link }: XPostProps) {
  const frame = useRef<HTMLIFrameElement>(null);
  const [height, setHeight] = useState<number | null>(null);
  const [drawn, setDrawn] = useState(false);
  useEffect(() => {
    /**
     * Reads a message of this card's frame.
     *
     * @param event The message.
     */
    const listen = (event: MessageEvent): void => {
      const from = frame.current?.contentWindow;
      if (event.origin !== EMBED_ORIGIN || from === null || from === undefined || event.source !== from) {
        return;
      }
      const message = embedMessage(event.data);
      if (message === null) {
        return;
      }
      if (message.height !== null) {
        setHeight(message.height);
      }
      if (message.method === 'rendered') {
        setDrawn(true);
      } else if (message.method === 'no_results') {
        setDrawn(false);
      }
    };
    window.addEventListener('message', listen);
    return () => {
      window.removeEventListener('message', listen);
    };
  }, []);
  const shown = drawn && height !== null;
  return (
    <div className="rich-post" data-shown={shown ? true : undefined} data-bare={link === null ? true : undefined}>
      <div className="rich-post-frame" style={{ height: shown ? height : 0 }}>
        <iframe
          ref={frame}
          src={embedAddress(post.id)}
          title="Post on X"
          sandbox="allow-scripts allow-same-origin"
          referrerPolicy="no-referrer"
          loading="lazy"
          tabIndex={-1}
          style={{ height: height ?? 0 }}
        />
        {shown ? (
          <a className="rich-post-open" href={post.href} target="_blank" rel="noopener noreferrer" tabIndex={-1} aria-hidden="true" />
        ) : null}
      </div>
      {link === null ? null : <p className="rich-post-link">{link}</p>}
    </div>
  );
}
