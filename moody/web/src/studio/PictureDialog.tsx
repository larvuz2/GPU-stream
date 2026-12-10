/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture shown larger, in a dialog over the page.
 *
 * Every picture in the conversation opens this way. A picture never opens its own address in a
 * tab: that address is storage's, signed for a short while, and nothing a person should be sent
 * to. A download is `SaveLink`'s, beside the picture.
 *
 * @module
 */
import { useId } from 'react';
import { Dialog } from '../components/Dialog';

/** The props of {@link PictureDialog}. */
interface PictureDialogProps {
  /** Whether the dialog is open. */
  open: boolean;
  /** Called when the person closes it. */
  onClose: () => void;
  /** The picture's address. */
  url: string;
  /** The picture's name, its caption and its alternative text. */
  name: string;
  /** What follows the name in the caption, such as the picture's size. */
  detail?: string;
}

/**
 * Renders a picture as large as the window allows, under its name.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function PictureDialog({ open, onClose, url, name, detail }: PictureDialogProps) {
  const title = useId();
  return (
    <Dialog open={open} onClose={onClose} labelledBy={title} wide>
      <p id={title} className="mono truncate pr-10 text-xs text-muted">
        {name}
        {detail === undefined ? '' : ` · ${detail}`}
      </p>
      <img src={url} alt={name} className="mt-3 max-h-[72dvh] w-full rounded-lg bg-black object-contain" />
    </Dialog>
  );
}
