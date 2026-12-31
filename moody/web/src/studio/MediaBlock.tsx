/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one block every file the conversation shows is drawn in: the media, one caption line under
 * it, and one menu with what can be done with each file.
 *
 * A preview, a call's generated media, and a file the person asked to take away all read the same:
 * what it is above, what it is called below, and at the line's end a menu that opens it in the media
 * viewer, downloads it, and shows the settings it was made with. A preview that is not the result
 * says `Draft` as the first word of its caption, never with a frame of its own.
 * The menu opens upward, over the media it acts on: the newest file sits just above the composer.
 * @module
 */
import { useContext, type ReactNode } from 'react';
import { Download, Ellipsis, Maximize2, SlidersHorizontal } from 'lucide-react';
import type { Media } from '../lib/api';
import { isFullAddress } from '../lib/api';
import { MintContext } from './freshAddress';
import { useMadeWith } from './madeWithOpen';
import { Menu, type MenuAction } from './Menu';
import { saveFile } from './saveFile';
import { useViewer } from './viewer/context';
import { viewerItems } from './viewer/items';

/** Props of {@link MediaMenu}. */
interface MediaMenuProps {
  /** The files the menu acts on. */
  files: readonly Media[];
  /** Further actions, after the files' own. */
  extra?: readonly MenuAction[];
}

/**
 * Renders the one menu of a block of files.
 *
 * @param props The component's props.
 * @returns The menu, or nothing for no files and no actions.
 */
export function MediaMenu({ files, extra = [] }: MediaMenuProps) {
  const mint = useContext(MintContext);
  const viewer = useViewer();
  const madeWith = useMadeWith();
  const viewable = viewerItems(files);
  const download = (media: Media): void => {
    if (mint === null || !isFullAddress(media.url)) {
      saveFile(media, media.url);
      return;
    }
    void mint(media.url).then(
      (fresh) => {
        saveFile(media, fresh);
      },
      () => {
        // The held address may be dead, and following it would leave the session for an error page.
      },
    );
  };
  const named = (action: string, media: Media): string => (files.length === 1 ? action : `${action} ${media.name ?? media.kind}`);
  const items: MenuAction[] = [
    ...(viewer === null || viewable.length === 0
      ? []
      : [
          {
            label: 'Open',
            icon: <Maximize2 className="size-4" aria-hidden="true" />,
            onSelect: () => {
              viewer({ items: viewable });
            },
          },
        ]),
    ...files.map((media, index) => ({
      label: named('Download', media) + (files.slice(0, index).some((other) => other.name === media.name) ? ` (${String(index + 1)})` : ''),
      icon: <Download className="size-4" aria-hidden="true" />,
      onSelect: () => {
        download(media);
      },
    })),
    ...files.flatMap((media) => {
      const open = madeWith(media);
      return open === null
        ? []
        : [{ label: named('Settings', media), icon: <SlidersHorizontal className="size-4" aria-hidden="true" />, onSelect: open }];
    }),
    ...extra,
  ];
  return items.length === 0 ? null : (
    <Menu
      label={files.length === 1 ? `Options for ${files[0]?.name ?? 'this file'}` : 'File options'}
      trigger={<Ellipsis className="size-4" aria-hidden="true" />}
      triggerClassName="icon-btn icon-btn-sm media-menu-button"
      menuClassName="max-w-72"
      placement="above-end"
      items={items}
    />
  );
}

/** Props of {@link MediaBlock}. */
interface MediaBlockProps {
  /** The one line under the media. */
  caption: string;
  /** A quiet second part of the line, such as a file's type and size. */
  facts?: string | undefined;
  /** Whether it is work in progress rather than a result, said as one word of the line. */
  draft?: boolean;
  /** The files the menu acts on. */
  files: readonly Media[];
  /** Further actions. */
  extra?: readonly MenuAction[];
  /** Classes of the block. */
  className?: string;
  /** The media. */
  children: ReactNode;
}

/**
 * Renders media with its caption line and menu.
 *
 * @param props The component's props.
 * @returns The block.
 */
export function MediaBlock({ caption, facts, draft = false, files, extra, className, children }: MediaBlockProps) {
  return (
    <figure className={className === undefined ? 'media-block' : `media-block ${className}`}>
      {children}
      <figcaption className="media-caption">
        <span className="media-caption-text" title={caption}>
          {draft ? <span className="media-draft">Draft</span> : null}
          {caption}
          {facts === undefined || facts === '' ? null : <span className="media-facts"> · {facts}</span>}
        </span>
        <MediaMenu files={files} extra={extra ?? []} />
      </figcaption>
    </figure>
  );
}
