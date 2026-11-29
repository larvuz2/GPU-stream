/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files the person is attaching to their next message, each on its way into the library.
 *
 * A file is uploaded the moment it is attached, whether it was picked, dropped, or pasted, so that
 * by the time the message is written it is an entry of the library under Attachments, and the
 * message only names it (`ControlPlane.attach`, then `sendMessage` with the entries' identifiers).
 * Each attachment is in one of three states: on its way, with how much of it has been sent; in the
 * library, with its entry; or refused, with why in words the person can read. A file over the
 * library's limit, which the control plane reports ({@link Health.media_limit_bytes}), or an empty
 * one, is refused at once, without sending anything.
 *
 * Removing an attachment cancels its upload, or, once it is in the library, deletes the entry it
 * became: the entry was made for this message alone, and a message not sent should leave no file
 * behind. Sending the message clears the attachments and keeps their entries, which the message
 * now names. A picture shows itself from the person's own copy while it is on its way, an address
 * of this page that is let go of when the attachment goes.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { Asset, MediaKind } from '../lib/api';
import { sizeText } from '../lib/format';
import { fileKind, type FileKind } from './kinds';
import { describeError } from './messages';

/** One file being attached to the next message. */
export interface Attachment {
  /** Tells this attachment from every other, the same file attached twice included. */
  key: string;
  /** The file's name. */
  name: string;
  /** The file's size in bytes. */
  size: number;
  /** What the file is, for its icon. */
  kind: FileKind;
  /** A picture of it from the person's own copy, for an image, or `null`. */
  preview: string | null;
  /** Where it is: on its way, in the library, or refused. */
  state: 'uploading' | 'ready' | 'failed';
  /** How much of it has been sent, from 0 to 1. */
  progress: number;
  /** The entry it became, once it is in the library. */
  asset: Asset | null;
  /** Why it was refused, or `null`. */
  error: string | null;
}

/** The attachments of the next message, and what changes them. */
export interface Attaching {
  /** The attachments, in the order they were attached. */
  items: readonly Attachment[];
  /** Attaches files: each is uploaded at once, or refused at once where it cannot be. */
  add: (files: Iterable<File>) => void;
  /** Removes an attachment: cancels its upload, or deletes the entry it became. */
  remove: (key: string) => void;
  /**
   * Lets go of the attachments a message was sent with, keeping their entries, which it names; one
   * attached while it was on its way stays for the next.
   */
  clear: (keys: readonly string[]) => void;
  /** Whether a file is still on its way. */
  uploading: boolean;
  /** Whether a file was refused, which the person removes before sending. */
  failed: boolean;
  /** The entries of the attachments in the library, in order: what the message names. */
  ids: string[];
}

/** Takes a file into the library, telling how much of it has been sent. */
type Upload = (file: File, progress: (fraction: number) => void, signal: AbortSignal) => Promise<Asset>;

/**
 * What the library calls a file by its type, as the control plane does (`media_kind`): a picture,
 * a video, or a sound, and a file for everything else, a vendor's own format among them.
 *
 * @param type The file's content type.
 * @returns Its kind.
 */
function kindOfType(type: string): MediaKind {
  const [family = '', subtype = ''] = type.split('/');
  return (family === 'image' || family === 'video' || family === 'audio') && !subtype.startsWith('vnd.')
    ? family
    : 'file';
}

/**
 * Follows the files attached to the next message.
 *
 * @param upload Takes a file into the library.
 * @param discard Deletes an entry an attachment became, when the attachment is removed.
 * @param limit The largest file the library takes, in bytes, or `null` where the control plane
 *   does not say, which leaves the refusal to it.
 * @returns The attachments and what changes them.
 */
export function useAttachments(
  upload: Upload,
  discard: (assetId: string) => Promise<void>,
  limit: number | null,
): Attaching {
  const [items, setItems] = useState<Attachment[]>([]);
  const uploads = useRef(new Map<string, AbortController>());
  const previews = useRef(new Map<string, string>());
  const counter = useRef(0);

  const change = useCallback((key: string, changes: Partial<Attachment>): void => {
    setItems((previous) => previous.map((item) => (item.key === key ? { ...item, ...changes } : item)));
  }, []);

  const letGo = useCallback((key: string): void => {
    uploads.current.get(key)?.abort();
    uploads.current.delete(key);
    const preview = previews.current.get(key);
    if (preview !== undefined) {
      URL.revokeObjectURL(preview);
      previews.current.delete(key);
    }
  }, []);

  useEffect(() => {
    const held = { uploads: uploads.current, previews: previews.current };
    return () => {
      for (const controller of held.uploads.values()) {
        controller.abort();
      }
      for (const preview of held.previews.values()) {
        URL.revokeObjectURL(preview);
      }
    };
  }, []);

  const add = useCallback(
    (files: Iterable<File>): void => {
      const added: Attachment[] = [];
      for (const file of files) {
        counter.current += 1;
        const key = `attachment-${String(counter.current)}`;
        const type = kindOfType(file.type);
        const refusal =
          file.size === 0
            ? 'That file is empty.'
            : limit !== null && file.size > limit
              ? `It is over the ${sizeText(limit)} a file can be.`
              : null;
        let preview: string | null = null;
        if (type === 'image' && refusal === null) {
          preview = URL.createObjectURL(file);
          previews.current.set(key, preview);
        }
        added.push({
          key,
          name: file.name,
          size: file.size,
          kind: fileKind({ kind: type, url: '', name: file.name }),
          preview,
          state: refusal === null ? 'uploading' : 'failed',
          progress: 0,
          asset: null,
          error: refusal,
        });
        if (refusal !== null) {
          continue;
        }
        const controller = new AbortController();
        uploads.current.set(key, controller);
        upload(
          file,
          (fraction) => {
            change(key, { progress: fraction });
          },
          controller.signal,
        )
          .then((asset) => {
            uploads.current.delete(key);
            change(key, { state: 'ready', progress: 1, asset });
          })
          .catch((failure: unknown) => {
            if (controller.signal.aborted) {
              return;
            }
            uploads.current.delete(key);
            change(key, { state: 'failed', error: describeError(failure) });
          });
      }
      if (added.length > 0) {
        setItems((previous) => [...previous, ...added]);
      }
    },
    [upload, change, limit],
  );

  const remove = useCallback(
    (key: string): void => {
      letGo(key);
      const made = items.find((item) => item.key === key)?.asset;
      if (made !== undefined && made !== null) {
        discard(made.id).catch(() => {
          // The entry stays in the library, where the person can delete it.
        });
      }
      setItems((previous) => previous.filter((item) => item.key !== key));
    },
    [items, letGo, discard],
  );

  const clear = useCallback(
    (keys: readonly string[]): void => {
      for (const key of keys) {
        letGo(key);
      }
      setItems((previous) => previous.filter((item) => !keys.includes(item.key)));
    },
    [letGo],
  );

  return useMemo(
    () => ({
      items,
      add,
      remove,
      clear,
      uploading: items.some((item) => item.state === 'uploading'),
      failed: items.some((item) => item.state === 'failed'),
      ids: items.flatMap((item) => (item.asset === null ? [] : [item.asset.id])),
    }),
    [items, add, remove, clear],
  );
}
