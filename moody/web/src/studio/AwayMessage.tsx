/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The message the agent left after working while the person was away (an `away` event).
 *
 * It reads as any message of the agent's: its words, then what it tried, as pictures the size the
 * conversation shows generated ones, two across or one on a phone, each opening in the media
 * viewer, then what it wrote, each piece a folded row that opens in place as a tool call's does,
 * then a take card where it prepared one (`take/TakeCard.tsx`), then up to three next steps as the quiet numbered list a question's answers are
 * (`AskCard` in `Conversation.tsx`), the first one marked as recommended. A press sends the step's
 * words as the person's message. Nothing counts down and nothing is chosen for the person, and once
 * they have written anything the steps stay in view but no longer press.
 *
 * Under it, where the work was charged, a line in the style of a turn's footer says when, how many
 * credits, and leads to the setting that turns the work off. The pictures are named by their
 * library entries, so they show once the library is read.
 * @module
 */
import { useState, type ReactNode } from 'react';
import { Check, ChevronRight, FileText } from 'lucide-react';
import type { Asset, AwayData, AwayPicture } from '../lib/api';
import { cx } from '../lib/cx';
import { chargeText, shortDateTime } from '../lib/format';
import { useNow } from './hooks';
import { MediaView } from './MediaView';
import { ErrorNotice } from './Notice';
import { agoText } from './present';
import { Prose } from './Prose';
import { sameAnswer } from './transcript';
import { viewerItems } from './viewer/items';
import { Viewable } from './viewer/Viewable';

/** Props of {@link AwayMessage}. */
interface AwayMessageProps {
  /** What the agent wrote, tried, offers, and charged. */
  away: AwayData;
  /** When it was written, as an ISO 8601 timestamp. */
  at: string;
  /** What the person first wrote after it, or `null` while its steps are open. */
  reply: string | null;
  /** The library's entries, which the pictures are found among; `null` while it loads. */
  assets: readonly Asset[] | null;
  /** The library's tags, which become references. */
  tags: ReadonlySet<string>;
  /** Opens the asset a tag names. */
  onTag: (tag: string) => void;
  /** Whether a step can be sent now. */
  live: boolean;
  /** Sends a step. */
  onChoose: (text: string) => Promise<void>;
  /** Opens Settings where the work is turned off, or `null` where there are no settings. */
  onTurnOff: (() => void) | null;
  /** The take card the message holds, or `null`. */
  take: ReactNode;
}

/**
 * Renders the message.
 *
 * @param props The component's props.
 * @returns The message.
 */
export function AwayMessage({ away, at, reply, assets, tags, onTag, live, onChoose, onTurnOff, take }: AwayMessageProps) {
  const [sending, setSending] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const open = reply === null;

  /**
   * Sends a step as the person's message.
   *
   * @param label The step.
   */
  async function choose(label: string): Promise<void> {
    setSending(label);
    setError(null);
    try {
      await onChoose(label);
    } catch (failure) {
      setError(failure);
    } finally {
      setSending(null);
    }
  }

  return (
    <div className="away">
      <Prose text={away.text} tags={tags} onTag={onTag} />
      <Pictures pictures={away.pictures} assets={assets} />
      {away.notes.length === 0 ? null : (
        <div className="mt-3 grid gap-1">
          {away.notes.map((note, index) => (
            <details key={`${String(index)}:${note.title}`} className="tool-row">
              <summary>
                <FileText className="tool-mark text-faint" aria-hidden="true" />
                <span className="tool-title">{note.title}</span>
                <ChevronRight className="tool-chevron" aria-hidden="true" />
              </summary>
              <div className="away-writing">
                <Prose text={note.text} tags={tags} onTag={onTag} />
              </div>
            </details>
          ))}
        </div>
      )}
      {take === null ? null : <div className="mt-3">{take}</div>}
      <div className="ask">
        <ul className="ask-options" aria-label="Next steps">
          {away.options.map((option, index) => {
            const chosen = !open && sameAnswer(option.label, reply);
            return (
              <li key={`${String(index)}:${option.label}`}>
                <button
                  type="button"
                  className="ask-option away-option"
                  data-chosen={open ? undefined : chosen}
                  data-recommended={index === 0 ? true : undefined}
                  disabled={!open || !live || sending !== null}
                  onClick={() => {
                    void choose(option.label);
                  }}
                >
                  <span className="ask-key" aria-hidden="true">
                    {chosen ? <Check className="size-2.5 text-fg" /> : index + 1}
                  </span>
                  <span className="min-w-0 flex-1">
                    {option.label}
                    {index === 0 ? <span className="ask-recommended"> (recommended)</span> : null}
                    {option.note === '' ? null : <span className="away-why">{option.note}</span>}
                  </span>
                  {sending === option.label ? <span className="spinner size-3" aria-hidden="true" /> : null}
                </button>
              </li>
            );
          })}
        </ul>
      </div>
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
      {away.credits === undefined ? null : <Charge at={at} credits={away.credits} onTurnOff={onTurnOff} />}
    </div>
  );
}

/** Props of {@link Pictures}. */
interface PicturesProps {
  /** The pictures, by their entries. */
  pictures: readonly AwayPicture[];
  /** The library's entries, or `null` while it loads. */
  assets: readonly Asset[] | null;
}

/**
 * Renders what the agent tried. While the library loads each has an empty frame of its size, so
 * nothing moves when it arrives; one whose entry is gone, or holds no picture, is left out.
 *
 * @param props The component's props.
 * @returns The pictures, or nothing.
 */
function Pictures({ pictures, assets }: PicturesProps) {
  const files =
    assets === null
      ? []
      : pictures.flatMap((picture) => {
          const media = assets.find((asset) => asset.id === picture.asset_id)?.media.find((file) => file.kind === 'image');
          return media === undefined ? [] : [{ ...media, name: picture.name }];
        });
  const count = assets === null ? pictures.length : files.length;
  if (count === 0) {
    return null;
  }
  const set = viewerItems(files);
  const frame = 'overflow-hidden rounded-xl border border-line';
  return (
    <div className={cx('mt-3 grid gap-2', count > 1 ? 'sm:grid-cols-2' : 'max-w-md')}>
      {assets === null
        ? pictures.map((picture) => <div key={picture.asset_id} className={cx(frame, 'aspect-[3/2] bg-ink-800')} />)
        : files.map((media, index) => (
            <Viewable key={`${String(index)}:${media.url}`} items={set} index={index} className={cx('block w-full', frame)}>
              <MediaView media={media} cover className="aspect-[3/2] w-full" />
            </Viewable>
          ))}
    </div>
  );
}

/** Props of {@link Charge}. */
interface ChargeProps {
  /** When the message was written, as an ISO 8601 timestamp. */
  at: string;
  /** The credits charged. */
  credits: number;
  /** Opens Settings where the work is turned off, or `null` where there are no settings. */
  onTurnOff: (() => void) | null;
}

/**
 * Renders the line that says what the work was charged. It is a turn's footer in style, but stays
 * in view, since a charge is not something to find by hovering.
 *
 * @param props The component's props.
 * @returns The line.
 */
function Charge({ at, credits, onTurnOff }: ChargeProps) {
  const now = useNow(true, 30_000);
  return (
    <div className="turn-footer away-charge">
      <time dateTime={at} title={shortDateTime(at)}>
        {agoText(at, now)}
      </time>
      <span aria-hidden="true">·</span>
      <span>Used {chargeText(credits)}</span>
      {onTurnOff === null ? null : (
        <>
          <span aria-hidden="true">·</span>
          <button type="button" className="link" onClick={onTurnOff}>
            Turn off
          </button>
        </>
      )}
    </div>
  );
}
