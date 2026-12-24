/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A document's own opening, drawn where a player would stand: in the Latest module
 * (`LatestPanel.tsx`) and on the Screen (`WorkScreen.tsx`).
 * @module
 */
import { useEffect, useState } from 'react';
import { FileText } from 'lucide-react';
import type { Media } from '../lib/api';
import { Prose } from './Prose';

/** The documents whose opening a preview reads, by extension, and how it draws them. */
const TEXT_FORMATS: ReadonlyMap<string, 'markdown' | 'text'> = new Map([
  ['md', 'markdown'],
  ['markdown', 'markdown'],
  ['txt', 'text'],
]);

/** The most of a text document's opening that its preview reads, in characters. */
const OPENING = 4000;

/**
 * Reads the opening of a text file, taking no more of it than the preview shows: a document may
 * run to megabytes, and the preview is its first lines.
 *
 * @param response The file's response.
 * @returns Its first `OPENING` characters, or fewer where it is shorter.
 */
async function openingOf(response: Response): Promise<string> {
  const reader = response.body?.getReader();
  if (reader === undefined) {
    return (await response.text()).slice(0, OPENING);
  }
  const decoder = new TextDecoder();
  let text = '';
  while (text.length < OPENING) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    text += decoder.decode(value, { stream: true });
  }
  void reader.cancel();
  return text.slice(0, OPENING);
}

/** Props of {@link DocumentPreview}. */
interface DocumentPreviewProps {
  /** The document. */
  media: Media;
  /** What it is called. */
  name: string;
  /** Whether a text is read to its end rather than its opening, for a caller that scrolls it. */
  whole?: boolean;
}

/**
 * Renders a preview of a document in the player's place.
 *
 * A document with a `thumb_url` (a PDF's first page, as the control plane draws it) shows that
 * picture. A Markdown file's opening is read from its address and drawn as the conversation
 * draws the agent's text ({@link Prose}), and a plain text file's opening as it is, its spacing
 * kept. Anything else, and a text that is still on its way or cannot be read, is a still tile of
 * the kind's icon and the document's name: never a loading animation. The site's content
 * security policy lets the page read any `https:` address (`connect-src`) and show any `https:`
 * picture (`img-src`), and embeds no document (`object-src 'none'`), which is why a PDF is shown
 * by its picture.
 *
 * @param props The component's props.
 * @returns The preview.
 */
export function DocumentPreview({ media, name, whole = false }: DocumentPreviewProps) {
  const [opening, setOpening] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const extension = /\.([a-z]+)$/i.exec(media.name ?? new URL(media.url, window.location.href).pathname)?.[1] ?? '';
  const format = media.thumb_url === undefined ? (TEXT_FORMATS.get(extension.toLowerCase()) ?? null) : null;
  const url = media.url;

  useEffect(() => {
    if (format === null) {
      return;
    }
    const leaving = new AbortController();
    fetch(url, { signal: leaving.signal })
      .then((response) => (!response.ok ? null : whole ? response.text() : openingOf(response)))
      .then((text) => {
        if (text !== null) {
          setOpening(text);
        }
      })
      .catch(() => {
        // Gone, or the page moved on: the tile stays.
      });
    return () => {
      leaving.abort();
    };
  }, [url, format, whole]);

  if (media.thumb_url !== undefined && !failed) {
    return (
      <img
        src={media.thumb_url}
        alt={name}
        decoding="async"
        className="latest-page"
        onError={() => {
          setFailed(true);
        }}
      />
    );
  }
  if (opening !== null && format !== null) {
    return (
      <div className="latest-doc" role="document" aria-label={name}>
        {format === 'markdown' ? <Prose text={opening} /> : <pre className="mono text-[0.6875rem]">{opening}</pre>}
      </div>
    );
  }
  return (
    <div className="grid aspect-video w-full place-content-center justify-items-center gap-2 p-4 text-xs text-faint">
      <FileText className="size-6" aria-hidden="true" />
      <span className="max-w-full truncate">{name}</span>
    </div>
  );
}
