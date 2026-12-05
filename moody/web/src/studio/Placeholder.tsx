/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The quiet shapes that stand in for what is still loading where the studio has nothing else to
 * show: rounded blocks in the shape of what comes, still, without words, and without a loader.
 *
 * They are decoration: hidden from assistive technology, while the region they stand in says it
 * is busy (`aria-busy`), which is the call site's to set on the element that stays once the
 * content arrives.
 * @module
 */
import { cx } from '../lib/cx';

/**
 * The tone of every quiet shape, these and the library's tiles while it loads: light enough to
 * read as a shape on the studio's dark ground, faint enough not to read as content.
 */
export const PLACEHOLDER_TONE = 'bg-white/[0.06]';

/** What a {@link Placeholder} stands in for: the sidebar's project rows, or a conversation. */
type PlaceholderShape = 'rows' | 'conversation';

/** How many rows stand in for the sidebar's project list. */
const ROWS = 4;

/** The widths of the person's two messages in a conversation's shapes. */
const MESSAGES = ['w-1/2', 'w-1/3'] as const;

/** Props of {@link Placeholder}. */
interface PlaceholderProps {
  /** What it stands in for. */
  shape: PlaceholderShape;
}

/** Props of {@link Block}. */
interface BlockProps {
  /** The block's size and corners. */
  className: string;
}

/**
 * Renders one block.
 *
 * @param props The component's props.
 * @returns The block.
 */
function Block({ className }: BlockProps) {
  return <div className={cx(PLACEHOLDER_TONE, className)} />;
}

/**
 * Renders the shapes of what is loading.
 *
 * The conversation's are a message of the person's at the right, then the agent's answer beside
 * the mark it is drawn with, twice, in the column the conversation is drawn in.
 *
 * @param props The component's props.
 * @returns The shapes.
 */
export function Placeholder({ shape }: PlaceholderProps) {
  if (shape === 'rows') {
    return (
      <div className="grid grid-cols-1 gap-1.5 pt-1" aria-hidden="true">
        {Array.from({ length: ROWS }, (_, row) => (
          <Block key={row} className="h-8 w-full rounded-lg" />
        ))}
      </div>
    );
  }
  return (
    <div className="grid grid-cols-1 gap-y-3" aria-hidden="true">
      {MESSAGES.map((width, turn) => (
        <div key={turn} className="grid grid-cols-1 gap-y-3 [&:not(:first-child)]:mt-5">
          <Block className={cx('ml-auto h-11 max-w-[36rem] rounded-xl', width)} />
          <div className="mt-5 flex gap-3">
            <Block className="size-7 flex-none rounded-full" />
            <div className="grid flex-1 grid-cols-1 gap-2 pt-1">
              <Block className="h-4 w-11/12 rounded-md" />
              <Block className="h-4 w-full rounded-md" />
              <Block className="h-4 w-3/5 rounded-md" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
