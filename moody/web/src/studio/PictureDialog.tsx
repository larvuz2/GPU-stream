/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture shown larger, over the page, for a caller that holds whether it is open itself.
 *
 * It is the studio's media viewer (`viewer/MediaViewer.tsx`) on one picture, so it zooms and pans
 * as every picture the studio opens does; a caller that has no state of its own to keep opens the
 * same viewer by wrapping its picture in `Viewable` (`viewer/Viewable.tsx`) instead. The picture's
 * address is storage's, signed for a short while, so the viewer's "Open in new tab" and Download
 * sign it afresh as they are followed (`FileLink.tsx`).
 *
 * @module
 */
import { useMemo } from 'react';
import { viewerItem } from './viewer/items';
import { MediaViewer } from './viewer/MediaViewer';

/** The props of {@link PictureDialog}. */
interface PictureDialogProps {
  /** Whether the dialog is open. */
  open: boolean;
  /** Called when the person closes it. */
  onClose: () => void;
  /** The picture's address, at full size. */
  url: string;
  /** The picture's name, its caption and its alternative text. */
  name: string;
  /** What follows the name in the caption, such as the picture's size. */
  detail?: string;
  /** Its small picture, drawn while the picture itself loads, where one was made. */
  thumb?: string;
}

/**
 * Renders a picture in the viewer while it is open.
 *
 * @param props The component's props.
 * @returns The viewer.
 */
export function PictureDialog({ open, onClose, url, name, detail, thumb }: PictureDialogProps) {
  const items = useMemo(() => {
    const item = viewerItem({ kind: 'image', url, name, thumb_url: thumb }, name, detail);
    return item === null ? [] : [item];
  }, [url, name, detail, thumb]);
  return <MediaViewer items={open ? items : null} start={0} onClose={onClose} />;
}
