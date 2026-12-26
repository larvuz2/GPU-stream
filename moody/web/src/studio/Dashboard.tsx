/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shell of a dashboard over the studio, which the Ads and Growth panels open.
 *
 * It is a modal `<dialog>` opened with `showModal()`, as the media viewer is
 * (`viewer/MediaViewer.tsx`), so the studio under it stays mounted and inert (the transcript, the
 * draft, and a stream on the Screen go on), the focus stays inside it, Escape closes it, and the
 * focus goes back to what opened it. It is drawn from the document's body, since the right column
 * that holds the panel can be folded away or covered while it is open.
 * @module
 */
import { useEffect, useRef, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import './dashboard.css';

/** Props of {@link Dashboard}. */
interface DashboardProps {
  /** Whether it is open. */
  open: boolean;
  /** The element that names it and takes the focus as it opens. */
  titleId: string;
  /** Called as it closes, by Escape or its close button. */
  onClose: () => void;
  /** Its content, mounted only while it is open. */
  children: ReactNode;
}

/**
 * Renders the dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function Dashboard({ open, titleId, onClose, children }: DashboardProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (dialog === null) {
      return;
    }
    if (open && !dialog.open) {
      dialog.showModal();
      document.getElementById(titleId)?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open, titleId]);
  return createPortal(
    <dialog ref={ref} className="board" aria-labelledby={titleId} onClose={onClose}>
      {open ? children : null}
    </dialog>,
    document.body,
  );
}
