/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A style of the person's own, given on a style picker or a look picker in place of one of the
 * library's: a picture, a line, or both, in a panel that Your own style opens.
 *
 * The picture is attached as any file is to the person's next message (the composer's attachments,
 * {@link Card.attachments}), so it shows in the composer too and reaches the agent as an
 * attachment; the picker sets its answer with `attached`, which sends those files with it. On a page
 * with no composer the panel takes a line alone.
 * @module
 */
import { useId, useRef, useState, type ReactNode } from 'react';
import { ImagePlus } from 'lucide-react';
import { AttachmentChips } from '../../Attachments';
import { useCard } from '../context';

/** The longest line a style of their own is described in. */
const LINE_MAX = 200;

/** What a picker places for a style of the person's own. */
export interface OwnStyleParts {
  /** The button that opens the panel. */
  button: ReactNode;
  /** The panel while it is open, or `null`. */
  panel: ReactNode;
  /** Whether a picture is attached and ready to go with the answer. */
  hasPicture: boolean;
}

/**
 * Keeps what the person writes of a style of their own.
 *
 * @param give Answers the card with it: their line, and whether a picture goes with it.
 * @returns The button, the panel, and whether there is a picture.
 */
export function useOwnStyle(give: (line: string, hasPicture: boolean) => void): OwnStyleParts {
  const card = useCard();
  const [writing, setWriting] = useState(false);
  const [line, setLine] = useState('');
  const picture = useRef<HTMLInputElement>(null);
  const uid = useId();
  const panelId = `${uid}-own`;
  const lineId = `${uid}-line`;

  const attachments = card.attachments;
  const pictures = attachments?.items ?? [];
  const hasPicture = pictures.some((item) => item.state === 'ready');
  const busy = attachments !== null && (attachments.uploading || attachments.failed);
  const ready = (line.trim() !== '' || hasPicture) && !busy;

  /** Answers the card with what is written, if there is anything to answer with. */
  const answer = (): void => {
    if (ready) {
      give(line.trim(), hasPicture);
    }
  };

  const button = (
    <button
      type="button"
      className="sc-select"
      aria-expanded={writing}
      aria-controls={panelId}
      aria-label="Your own style"
      onClick={() => {
        setWriting((open) => !open);
      }}
    >
      <ImagePlus className="size-3.5" aria-hidden="true" />
      <span>
        Your own<span className="sc-spare"> style</span>
      </span>
    </button>
  );

  const panel = writing ? (
    <div id={panelId} className="ui-styles-panel">
      {attachments === null ? null : (
        <>
          <AttachmentChips items={pictures} onRemove={attachments.remove} />
          <input
            ref={picture}
            type="file"
            accept="image/*"
            hidden
            tabIndex={-1}
            onChange={(event) => {
              attachments.add(Array.from(event.target.files ?? []));
              event.target.value = '';
            }}
          />
          <button type="button" className="btn btn-ghost btn-sm justify-self-start" onClick={() => picture.current?.click()}>
            <ImagePlus className="size-4" aria-hidden="true" />
            Add a picture
          </button>
        </>
      )}
      <label htmlFor={lineId} className="ui-label">
        {attachments === null ? 'Describe it in a line' : 'Or describe it in a line'}
      </label>
      <input
        id={lineId}
        type="text"
        className="ui-field"
        value={line}
        maxLength={LINE_MAX}
        placeholder="Warm and grainy, like an old home video"
        onChange={(event) => {
          setLine(event.target.value);
        }}
        onKeyDown={(event) => {
          if (event.key === 'Enter') {
            event.preventDefault();
            answer();
          }
        }}
      />
      <div className="ui-styles-actions">
        <button type="button" className="btn btn-primary btn-sm" disabled={!ready} onClick={answer}>
          Use my style
        </button>
        <button
          type="button"
          className="btn btn-quiet btn-sm"
          onClick={() => {
            setWriting(false);
          }}
        >
          Cancel
        </button>
      </div>
    </div>
  ) : null;

  return { button, panel, hasPicture };
}
