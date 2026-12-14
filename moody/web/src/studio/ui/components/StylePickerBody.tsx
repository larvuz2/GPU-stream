/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `style_picker` input's body: the styles the agent offers as the style library's own tiles,
 * the whole library a press away, and a tile for a style of the person's own.
 *
 * Each offered style is a tile of the AI video maker page's explorer (`styles/StyleTile.tsx`), its
 * poster always in place and its example clip playing under a resting mouse or from its play
 * button, and pressing it picks the style. More styles opens the explorer's own browser
 * (`styles/StyleBrowser.tsx`), the four filter groups and all, in a dialog, so the card offers what
 * the page offers from one source; a style picked there answers the card as an offered one does,
 * and takes the first place among the tiles once the card is locked.
 *
 * A style of their own is a picture, a line, or both. The picture is attached as any file is to the
 * person's next message (the composer's attachments, {@link Card.attachments}), so it shows in the
 * composer too and reaches the agent as an attachment; the answer is set with `attached`, which
 * sends those files with it, and the tile shows the picture while it is described. On a page with
 * no composer the tile takes a line alone. Once the card is locked, the styles not picked step back.
 *
 * The answer is `{id, name}` for a style of the library and `{own: true, line}` for their own
 * (`values.ts`).
 * @module
 */
import { useId, useRef, useState } from 'react';
import { ImagePlus, Sparkles } from 'lucide-react';
import { isString } from '../../../lib/narrow';
import { findStyleEntry, type StyleEntry } from '../../../styles/catalog';
import { StyleBrowser } from '../../../styles/StyleBrowser';
import { StyleTile } from '../../../styles/StyleTile';
import { Dialog } from '../../../components/Dialog';
import { AttachmentChips } from '../../Attachments';
import { useCard } from '../context';
import { flag, idOf, type UiNode } from '../tree';
import { useInput, type ViewProps } from '../view';
import { isOwnStyle, isPickedStyle } from '../values';

/** The longest line a style of their own is described in. */
const LINE_MAX = 200;

/**
 * Reads the styles a picker offers, in its order, each once, leaving out any the library lacks.
 *
 * @param node The picker.
 * @returns The styles.
 */
function offeredStyles(node: UiNode): StyleEntry[] {
  const ids = node.props.styles;
  if (!Array.isArray(ids)) {
    return [];
  }
  const entries: StyleEntry[] = [];
  for (const id of ids) {
    const entry = isString(id) ? findStyleEntry(id) : undefined;
    if (entry !== undefined && !entries.includes(entry)) {
      entries.push(entry);
    }
  }
  return entries;
}

/**
 * Renders the picker: the offered tiles, More styles, and a style of the person's own.
 *
 * @param props The component's props.
 * @returns The picker.
 */
export function StylePickerBody({ node }: ViewProps) {
  const card = useCard();
  const input = useInput(node);
  const own = flag(node, 'own');
  const [previewing, setPreviewing] = useState<string | null>(null);
  const [browsing, setBrowsing] = useState(false);
  const [writing, setWriting] = useState(false);
  const [line, setLine] = useState('');
  const picture = useRef<HTMLInputElement>(null);
  const uid = useId();
  const titleId = `${uid}-more`;
  const panelId = `${uid}-own`;
  const lineId = `${uid}-line`;

  const picked = isPickedStyle(input.value) ? input.value.id : null;
  const ownAnswer = isOwnStyle(input.value) ? input.value : null;
  const offered = offeredStyles(node);
  const pickedEntry = picked === null ? undefined : findStyleEntry(picked);
  const tiles =
    pickedEntry === undefined || offered.includes(pickedEntry) ? offered : [pickedEntry, ...offered];

  const attachments = card.attachments;
  const pictures = attachments?.items ?? [];
  const hasPicture = pictures.some((item) => item.state === 'ready');
  const busy = attachments !== null && (attachments.uploading || attachments.failed);
  const ready = (line.trim() !== '' || hasPicture) && !busy;
  const shownPicture =
    writing && !input.frozen ? (pictures.find((item) => item.preview !== null && item.state !== 'failed')?.preview ?? null) : null;

  /**
   * Answers the card with a style of the library.
   *
   * @param entry The style.
   */
  const pick = (entry: StyleEntry): void => {
    setPreviewing(null);
    setBrowsing(false);
    input.set({ id: entry.id, name: entry.name });
  };

  /** Answers the card with a style of the person's own, sending any picture with it. */
  const answerOwn = (): void => {
    const id = idOf(node);
    if (id !== null && ready) {
      card.set(id, { own: true, line: line.trim() }, hasPicture);
    }
  };

  const ownMeta =
    ownAnswer === null ? 'A picture or a line' : ownAnswer.line === '' ? 'Your picture' : `“${ownAnswer.line}”`;

  return (
    <div className="ui-styles">
      <ul className="sx-grid ui-styles-grid" aria-label={input.label}>
        {tiles.map((entry) => (
          <StyleTile
            key={entry.id}
            entry={entry}
            playing={previewing === entry.id}
            onPreview={(play) => {
              setPreviewing((current) => (play ? entry.id : current === entry.id ? null : current));
            }}
            action={{
              onPick: () => {
                pick(entry);
              },
              picked: picked === entry.id,
              disabled: input.frozen,
            }}
          />
        ))}
        {own ? (
          <li className="sx-tile">
            <button
              type="button"
              className="sx-open"
              aria-pressed={input.frozen ? ownAnswer !== null : undefined}
              aria-expanded={input.frozen ? undefined : writing}
              aria-controls={input.frozen ? undefined : panelId}
              disabled={input.frozen}
              onClick={() => {
                setPreviewing(null);
                setWriting((open) => !open);
              }}
            >
              <span className="sx-frame ui-styles-own" data-open={writing || ownAnswer !== null ? 'true' : undefined}>
                {shownPicture === null ? (
                  <ImagePlus className="size-6" aria-hidden="true" />
                ) : (
                  <img src={shownPicture} alt="" />
                )}
              </span>
              <span className="sx-name">Your own style</span>
              <span className="sx-meta ui-styles-own-meta">{ownMeta}</span>
            </button>
          </li>
        ) : null}
      </ul>

      {own && writing && !input.frozen ? (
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
              <button
                type="button"
                className="btn btn-ghost btn-sm justify-self-start"
                onClick={() => picture.current?.click()}
              >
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
                answerOwn();
              }
            }}
          />
          <div className="ui-styles-actions">
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={!ready}
              onClick={answerOwn}
            >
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
      ) : null}

      {input.frozen ? null : (
        <button
          type="button"
          className="btn btn-ghost btn-sm ui-styles-more"
          onClick={() => {
            setPreviewing(null);
            setBrowsing(true);
          }}
        >
          <Sparkles className="size-4" aria-hidden="true" />
          More styles
        </button>
      )}

      <Dialog
        open={browsing}
        onClose={() => {
          setBrowsing(false);
        }}
        labelledBy={titleId}
        wide
        focusTitle
      >
        <h2 id={titleId} tabIndex={-1} className="ui-styles-more-title">
          More styles
        </h2>
        <StyleBrowser
          action={(entry) => ({
            onPick: () => {
              pick(entry);
            },
            picked: picked === entry.id,
            disabled: false,
          })}
        />
      </Dialog>
    </div>
  );
}
