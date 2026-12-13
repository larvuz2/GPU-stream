/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The first question a project chosen from the style library opens on: "You chose the <name>
 * style. What is your video about?", with the style's poster and line, as Moody's first message.
 *
 * The page writes it itself, before anything is asked of the control plane, and nothing is sent
 * until the person answers: the guest studio asks it of a visitor who has not signed in yet
 * (`GuestStudio.tsx`), and the signed-in studio's conversation asks it in a project that has a
 * style and no messages (`Conversation.tsx`). Both read the style the same way
 * (`useChosenStyle.ts`) and show it with the same component ({@link StyleOpening}).
 *
 * The poster sits on a frame painted in quiet colors, so a file that has not arrived, or is
 * missing, leaves the colors rather than a broken image; a tall poster is shown whole over the
 * same picture blurred to fill the frame, painted once the poster has loaded, from the image
 * already fetched.
 * @module
 */
import { useState } from 'react';
import { cx } from '../lib/cx';
import { Prose } from './Prose';
import type { ChosenStyle } from './useChosenStyle';

/** Props of {@link StyleOpening}. */
interface StyleOpeningProps {
  /** The style chosen, as `useChosenStyle` read it. */
  style: ChosenStyle;
}

/**
 * Renders Moody's first words in a project chosen from the style library: the style, shown with
 * its poster, and the question of what the video is about.
 *
 * @param props The component's props.
 * @returns The message.
 */
export function StyleOpening({ style }: StyleOpeningProps) {
  const [failed, setFailed] = useState(false);
  const [loaded, setLoaded] = useState(false);
  if (style.name === null) {
    return <Prose text="What is your video about?" streaming={false} />;
  }
  const tall = style.height > style.width;
  return (
    <div className="grid gap-3">
      <Prose text={`You chose the **${style.name}** style. What is your video about?`} streaming={false} />
      <figure className="guest-style">
        <span
          className={cx('guest-style-frame', tall && 'guest-style-tall')}
          data-loaded={loaded ? '' : undefined}
          style={tall && style.backdrop !== null ? { '--guest-poster': style.backdrop } : undefined}
        >
          {failed || style.poster === null ? null : (
            <img
              ref={(image) => {
                if (image?.complete === true) {
                  if (image.naturalWidth === 0) {
                    setFailed(true);
                  } else {
                    setLoaded(true);
                  }
                }
              }}
              src={style.poster}
              alt=""
              width={style.width}
              height={style.height}
              decoding="async"
              draggable={false}
              onLoad={() => {
                setLoaded(true);
              }}
              onError={() => {
                setFailed(true);
              }}
            />
          )}
        </span>
        <figcaption className="min-w-0">
          <span className="block truncate text-sm font-semibold text-fg">{style.name}</span>
          <span className="mt-0.5 block text-xs text-muted">{style.line}</span>
        </figcaption>
      </figure>
    </div>
  );
}
