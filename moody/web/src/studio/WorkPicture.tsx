/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture on the Screen: a still the work is, or a document's first page as the control plane
 * drew it.
 *
 * It is shown whole on the dark box. Its small picture stands while the file loads, and the picture
 * before it stays until the next can be drawn, so a new version changes it in place. Its addresses
 * are signed afresh where they are about to lapse (`freshAddress.ts`), and one that no longer loads
 * gives way to a line.
 * @module
 */
import { useState } from 'react';
import { useLiveSource } from './freshAddress';
import { aspectOf } from './videoShape';

/** Props of {@link WorkPicture}. */
interface WorkPictureProps {
  /** The picture's address. */
  url: string;
  /** Its small picture's, where one was made. */
  thumb: string | undefined;
  /** What it is called. */
  name: string;
  /** Is told its shape, width over height, as each of the two loads. */
  onShape: (aspect: number) => void;
}

/**
 * Renders the picture.
 *
 * @param props The component's props.
 * @returns It, or a line in its place where it is gone.
 */
export function WorkPicture({ url, thumb, name, onShape }: WorkPictureProps) {
  const file = useLiveSource(url).src;
  const small = useLiveSource(thumb).src;
  const [shown, setShown] = useState<string | null>(null);
  const [gone, setGone] = useState<string | null>(null);
  if (gone === url) {
    return <p className="work-gone">{name} is no longer available here.</p>;
  }
  const sources = shown !== null && shown === file ? [file] : [...new Set([shown, small, file])];
  return sources.map((source) =>
    source == null ? null : (
      <img
        key={source}
        src={source}
        alt={source === shown ? name : ''}
        decoding="async"
        className="work-fill object-contain"
        data-shown={source === shown}
        onLoad={({ currentTarget }) => {
          setShown((held) => (held !== null && held === file ? held : source));
          const aspect = aspectOf(currentTarget.naturalWidth, currentTarget.naturalHeight);
          if (aspect !== undefined) {
            onShape(aspect);
          }
        }}
        onError={() => {
          if (source === file) {
            setGone(url);
          }
        }}
      />
    ),
  );
}
