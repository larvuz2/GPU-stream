/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sound with the browser's own controls, playing from an address kept live: one about to lapse
 * is signed afresh before the element is given it, as the pointer or keyboard focus reaches it,
 * and when a play starts or waits for data on one, which then goes on from where it was
 * (`useLiveSource` in `freshAddress.ts`).
 * @module
 */
import type { ComponentProps } from 'react';
import { useLiveSource } from './freshAddress';

/** Props of {@link LiveAudio}: an audio element's, but for the handlers that keep its address live. */
type LiveAudioProps = Omit<
  ComponentProps<'audio'>,
  'onPlay' | 'onWaiting' | 'onLoadedMetadata' | 'onPointerEnter' | 'onFocus'
>;

/**
 * Renders an audio element whose address stays live.
 *
 * @param props The element's props.
 * @returns The element.
 */
export function LiveAudio({ src, onError, ...props }: LiveAudioProps) {
  const live = useLiveSource(src);
  return (
    <audio
      {...props}
      src={live.src}
      onPointerEnter={(event) => {
        live.warm(event.currentTarget);
      }}
      onFocus={(event) => {
        live.warm(event.currentTarget);
      }}
      onPlay={(event) => {
        live.renewIfLapsing(event.currentTarget);
      }}
      onWaiting={(event) => {
        live.renewIfLapsing(event.currentTarget);
      }}
      onLoadedMetadata={(event) => {
        void live.resume(event.currentTarget)?.catch(() => undefined);
      }}
      onError={(event) => {
        if (!live.renewing()) {
          onError?.(event);
        }
      }}
    />
  );
}
