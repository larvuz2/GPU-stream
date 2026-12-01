/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The frame every rich block of a reply sits in: a quiet header that names what the block is and
 * holds its actions, over the block itself.
 *
 * A block that can be seen two ways (a page and its source, a diagram and its text) offers both as
 * a pair of tabs; the copy button always copies the source, whichever is shown, since the source
 * is what a person pastes elsewhere. The header is the conversation's neutral scale: these blocks
 * are the reply's content, not the intelligence at work, so they carry no lavender.
 * @module
 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Check, Copy } from 'lucide-react';
import { cx } from '../../lib/cx';

/** One way a block can be seen. */
export interface BlockView {
  /** What the view is called in code. */
  id: string;
  /** What its tab reads. */
  label: string;
}

/** Props of {@link BlockFrame}. */
interface BlockFrameProps {
  /** What the block is, such as "Python" or "Diagram". */
  label: string;
  /** The ways the block can be seen, for one that has more than one. */
  views?: readonly BlockView[];
  /** The view shown. */
  view?: string;
  /** Shows another view. */
  onView?: (view: string) => void;
  /** The text the copy button copies; no button without one. */
  copy?: string;
  /** Buttons of the block's own, before the copy button. */
  actions?: ReactNode;
  /** Whether the body runs to the frame's edges, as code and pages do. */
  flush?: boolean;
  /** The block. */
  children: ReactNode;
}

/**
 * Renders a rich block in its frame.
 *
 * @param props The component's props.
 * @returns The frame.
 */
export function BlockFrame({ label, views, view, onView, copy, actions, flush = false, children }: BlockFrameProps) {
  return (
    <figure className="rich-block">
      <figcaption className="rich-block-head">
        <span className="rich-block-label">{label}</span>
        <span className="rich-block-actions">
          {views !== undefined && views.length > 1 ? (
            <span className="rich-tabs" role="group" aria-label={`Show the ${label.toLowerCase()} as`}>
              {views.map((one) => (
                <button
                  key={one.id}
                  type="button"
                  className="rich-tab"
                  aria-pressed={one.id === view}
                  onClick={() => {
                    onView?.(one.id);
                  }}
                >
                  {one.label}
                </button>
              ))}
            </span>
          ) : null}
          {actions}
          {copy === undefined ? null : <CopyButton text={copy} />}
        </span>
      </figcaption>
      <div className={cx('rich-block-body', flush && 'rich-block-flush')}>{children}</div>
    </figure>
  );
}

/** Props of {@link CopyButton}. */
interface CopyButtonProps {
  /** What it copies. */
  text: string;
  /** What it says it copies, for assistive technology. */
  label?: string;
}

/** How long the button shows that it copied, in milliseconds. */
const COPIED_MS = 1600;

/**
 * Renders a button that copies text, and says for a moment that it did.
 *
 * @param props The component's props.
 * @returns The button.
 */
export function CopyButton({ text, label = 'Copy' }: CopyButtonProps) {
  const [copied, setCopied] = useState(false);
  const timer = useRef<number | undefined>(undefined);
  useEffect(
    () => () => {
      window.clearTimeout(timer.current);
    },
    [],
  );
  return (
    <button
      type="button"
      className="rich-icon-button"
      aria-label={copied ? 'Copied' : label}
      title={copied ? 'Copied' : label}
      onClick={() => {
        void navigator.clipboard.writeText(text).then(() => {
          setCopied(true);
          window.clearTimeout(timer.current);
          timer.current = window.setTimeout(() => {
            setCopied(false);
          }, COPIED_MS);
        });
      }}
    >
      {copied ? <Check className="size-3.5" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
    </button>
  );
}

/** Props of {@link IconButton}. */
interface IconButtonProps {
  /** What the button does, for its tooltip and assistive technology. */
  label: string;
  /** The icon. */
  children: ReactNode;
  /** Does it. */
  onClick: () => void;
}

/**
 * Renders a small icon button of a block's header.
 *
 * @param props The component's props.
 * @returns The button.
 */
export function IconButton({ label, children, onClick }: IconButtonProps) {
  return (
    <button type="button" className="rich-icon-button" aria-label={label} title={label} onClick={onClick}>
      {children}
    </button>
  );
}
