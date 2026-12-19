/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The two ways a surface opens a file in the media viewer (`MediaViewer.tsx`): the picture itself
 * as the button ({@link Viewable}), and, where a press on the picture already means something
 * else, such as choosing it, a small button of its own at its corner ({@link ExpandButton}).
 *
 * Both open the page's one viewer (`ViewerHost.tsx`) on a file of a set, which the viewer's
 * arrows move through; outside any provider, as on a page that mounts none, each draws a viewer of
 * its own, so a surface opens its files wherever it is drawn. The pointer over a picture that
 * opens is a magnifier (`cursor: zoom-in`). The corner button shows while the pointer is over the
 * group it belongs to or the keyboard is in it, and always on a screen that cannot hover, where
 * there is no other way to reach it.
 * @module
 */
import { useState, type ButtonHTMLAttributes, type ReactNode } from 'react';
import { Maximize2 } from 'lucide-react';
import { cx } from '../../lib/cx';
import { useViewer, type ViewerRequest } from './context';
import type { ViewerItem } from './items';
import { MediaViewer } from './MediaViewer';

/**
 * Gives a way to open the viewer, through the page's provider where there is one, else through a
 * viewer of the caller's own.
 *
 * @returns The function that opens it, and the viewer the caller draws where it has its own.
 */
function useOpen(): [(request: ViewerRequest) => void, ReactNode] {
  const shared = useViewer();
  const [own, setOwn] = useState<ViewerRequest | null>(null);
  if (shared !== null) {
    return [shared, null];
  }
  return [
    setOwn,
    <MediaViewer
      key="viewer"
      items={own?.items ?? null}
      start={own?.index ?? 0}
      actions={own?.actions}
      onClose={() => {
        setOwn(null);
      }}
    />,
  ];
}

/** Props of {@link Viewable}: a button's, but for what it does. */
interface ViewableProps extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'type' | 'onClick'> {
  /** The set the file belongs to, in order; one file is a set of one. */
  items: readonly ViewerItem[];
  /** Which of them this is. */
  index?: number;
  /** What the button says to assistive technology; "Open … larger" where left out. */
  label?: string;
  /** What draws the file. */
  children: ReactNode;
}

/**
 * Renders a file's picture as the button that opens it in the viewer.
 *
 * @param props The component's props.
 * @returns The button, or its children alone where the set holds nothing to open.
 */
export function Viewable({ items, index = 0, label, className, children, ...button }: ViewableProps) {
  const [open, viewer] = useOpen();
  const item = items[index];
  if (item === undefined) {
    return <>{children}</>;
  }
  return (
    <>
      <button
        {...button}
        type="button"
        className={cx('viewer-opener', className)}
        aria-label={label ?? `Open ${item.name} larger`}
        aria-haspopup="dialog"
        data-viewer-src={item.url}
        onClick={() => {
          open({ items, index });
        }}
      >
        {children}
      </button>
      {viewer}
    </>
  );
}

/** Props of {@link ExpandButton}. */
interface ExpandButtonProps {
  /** The set the file belongs to. */
  items: readonly ViewerItem[];
  /** Which of them it opens. */
  index?: number;
  /** What the button says; "Open … larger" where left out. */
  label?: string;
  /** Classes that place it, such as at a corner of a `relative` frame. */
  className?: string;
}

/**
 * Renders the small corner button that opens a file in the viewer, for a picture a press chooses.
 *
 * It shows while the pointer is over its nearest `group` or the focus is in it, and always where
 * nothing hovers. It must not sit inside the label or the button that chooses, which would take its
 * press as a choice.
 *
 * @param props The component's props.
 * @returns The button, or nothing where the set holds nothing to open.
 */
export function ExpandButton({ items, index = 0, label, className }: ExpandButtonProps) {
  const [open, viewer] = useOpen();
  const item = items[index];
  if (item === undefined) {
    return null;
  }
  const said = label ?? `Open ${item.name} larger`;
  return (
    <>
      <button
        type="button"
        className={cx('viewer-expand', className)}
        aria-label={said}
        title={said}
        aria-haspopup="dialog"
        data-viewer-src={item.url}
        onClick={(event) => {
          event.stopPropagation();
          open({ items, index });
        }}
      >
        <Maximize2 aria-hidden="true" />
      </button>
      {viewer}
    </>
  );
}
