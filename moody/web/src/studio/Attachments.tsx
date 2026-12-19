/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files of a message, as chips: in the composer while they are attached, and on the message
 * once it is sent.
 *
 * A chip in the composer is the file's icon (or, for a picture, the picture itself), its name, and
 * its size, with how much of it has been sent while it is on its way and why it was refused where
 * it was; its remove button cancels it (`useAttachments.ts`). A sent message shows each entry it
 * attaches by the same chip, read from the library, and a picture as a thumbnail. A picture, a
 * video, or a PDF opens in the studio's media viewer (`viewer/`), with the entry's other files a
 * press of its arrows away; any other file opens its entry in the Library panel. An entry deleted
 * since the message was sent is said to be gone.
 * @module
 */
import { X } from 'lucide-react';
import type { Asset } from '../lib/api';
import { percentage, sizeText } from '../lib/format';
import { AssetThumb, KindIcon } from './AssetThumb';
import { entryKind } from './kinds';
import type { Attachment } from './useAttachments';
import { viewerItem, viewerItems } from './viewer/items';
import { Viewable } from './viewer/Viewable';

/** Props of {@link AttachmentChips}. */
interface AttachmentChipsProps {
  /** The attachments, in order. */
  items: readonly Attachment[];
  /** Removes one. */
  onRemove: (key: string) => void;
}

/**
 * Renders the composer's attachments, each a chip that can be removed by pointer or by keyboard.
 *
 * @param props The component's props.
 * @returns The list, or nothing while there are none.
 */
export function AttachmentChips({ items, onRemove }: AttachmentChipsProps) {
  if (items.length === 0) {
    return null;
  }
  return (
    <ul className="attachment-chips" aria-label="Attached files">
      {items.map((item) => (
        <li key={item.key} className="attachment-chip" data-state={item.state}>
          <span className="attachment-chip-icon" aria-hidden="true">
            {item.preview === null ? (
              <KindIcon kind={item.kind} className="size-4" />
            ) : (
              <img src={item.preview} alt="" />
            )}
          </span>
          <span className="min-w-0 flex-1">
            <span className="attachment-chip-name" title={item.name}>
              {item.name}
            </span>
            {item.state === 'failed' ? (
              <span className="attachment-chip-error" role="alert">
                {item.error}
              </span>
            ) : (
              <span className="attachment-chip-meta">
                {sizeText(item.size)}
                {item.state === 'uploading' ? ` · ${percentage(item.progress)}` : null}
              </span>
            )}
          </span>
          <button
            type="button"
            className="icon-btn icon-btn-sm"
            aria-label={`Remove ${item.name}`}
            title="Remove"
            onClick={() => {
              onRemove(item.key);
            }}
          >
            <X aria-hidden="true" />
          </button>
          {item.state === 'uploading' ? (
            <span
              className="attachment-chip-bar"
              role="progressbar"
              aria-label={`Uploading ${item.name}`}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(item.progress * 100)}
              style={{ width: percentage(item.progress) }}
            />
          ) : null}
        </li>
      ))}
    </ul>
  );
}

/** Props of {@link MessageAttachments}. */
interface MessageAttachmentsProps {
  /** The entries the message attaches, by identifier, in order. */
  ids: readonly string[];
  /** The library's entries, which the message's are found among; `null` while it loads. */
  assets: readonly Asset[] | null;
  /** Opens an entry in the Library panel. */
  onOpen: (id: string) => void;
  /** Whether the message is still on its way, which dims it as its words are. */
  pending?: boolean;
}

/**
 * Renders the files a sent message attaches: a picture as its thumbnail, any other file as a chip.
 *
 * @param props The component's props.
 * @returns The list, or nothing for a message that attaches none.
 */
export function MessageAttachments({ ids, assets, onOpen, pending = false }: MessageAttachmentsProps) {
  if (ids.length === 0) {
    return null;
  }
  return (
    <ul className="message-attachments" aria-label="Attached files" data-pending={pending}>
      {ids.map((id) => {
        const asset = assets?.find((entry) => entry.id === id);
        if (asset === undefined) {
          return (
            <li key={id} className="attachment-chip" data-state="gone">
              <span className="attachment-chip-meta">{assets === null ? 'A file' : 'No longer in the library'}</span>
            </li>
          );
        }
        const [file] = asset.media;
        const name = file?.name ?? asset.name;
        const picture = entryKind(asset) === 'image' && file !== undefined;
        return (
          <li key={id}>
            {picture ? (
              <Viewable items={viewerItems(asset.media, asset.name)} className="message-attachment-picture" title={`Open ${name} larger`}>
                <AssetThumb asset={asset} className="size-full" iconClassName="size-5" />
              </Viewable>
            ) : file !== undefined && viewerItem(file, asset.name) !== null ? (
              <Viewable items={viewerItems(asset.media, asset.name)} className="attachment-chip" title={`Open ${name} larger`}>
                <span className="attachment-chip-icon" aria-hidden="true">
                  <KindIcon kind={entryKind(asset)} className="size-4" />
                </span>
                <span className="min-w-0 flex-1 text-left">
                  <span className="attachment-chip-name">{name}</span>
                  {file.size === undefined ? null : <span className="attachment-chip-meta">{sizeText(file.size)}</span>}
                </span>
              </Viewable>
            ) : (
              <button
                type="button"
                className="attachment-chip"
                title={`Open ${name} in the library`}
                onClick={() => {
                  onOpen(id);
                }}
              >
                <span className="attachment-chip-icon" aria-hidden="true">
                  <KindIcon kind={entryKind(asset)} className="size-4" />
                </span>
                <span className="min-w-0 flex-1 text-left">
                  <span className="attachment-chip-name">{name}</span>
                  {file?.size === undefined ? null : <span className="attachment-chip-meta">{sizeText(file.size)}</span>}
                </span>
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
