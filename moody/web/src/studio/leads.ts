/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where in the conversation the library's files showed, so a library item leads back to the entry
 * of the conversation that showed it (`LibraryPanel.tsx`).
 *
 * A file is known by its address without the query, since the query carries a signature that
 * changes with every reading of the log ({@link fileKey}).
 * @module
 */
import type { Media } from '../lib/api';
import { processMedia, type TranscriptItem } from './transcript';

/** An entry of the conversation that showed a file: its key, and the subagent whose card holds it. */
export interface Lead {
  /** The conversation entry's key. */
  itemKey: string;
  /** The subagent whose card holds the file, or `null` for the entry itself. */
  agentId: string | null;
}

/** Where in the conversation the library's files showed, by file and by entry. */
export interface LibraryLeads {
  /** The first entry that showed each file, by its address without the signature ({@link fileKey}). */
  byFile: ReadonlyMap<string, Lead>;
  /** The newest line or file card for each library entry, else the message that attached it, by the entry's id. */
  byAsset: ReadonlyMap<string, Lead>;
}

/**
 * A file's address without its query, which carries a signature that changes with every reading.
 *
 * @param url The address.
 * @returns The address up to its query.
 */
function fileKey(url: string): string {
  const query = url.indexOf('?');
  return query === -1 ? url : url.slice(0, query);
}

/**
 * Finds where in the conversation each file and each library entry showed.
 *
 * A file leads to the first entry that showed it: a tool's result, a preview, a card, or the line
 * for the library entry it was filed under. An entry whose files the conversation never showed
 * leads to its newest line, and one the agent never filed to the message that attached it.
 *
 * @param items The conversation.
 * @returns The leads.
 */
export function libraryLeads(items: readonly TranscriptItem[]): LibraryLeads {
  const byFile = new Map<string, Lead>();
  const byAsset = new Map<string, Lead>();
  const attached = new Map<string, Lead>();
  const note = (url: string, lead: Lead): void => {
    const key = fileKey(url);
    if (!byFile.has(key)) {
      byFile.set(key, lead);
    }
  };
  // Oldest first, so each file leads to where it showed first.
  for (const entry of processMedia(items).reverse()) {
    note(entry.media.url, { itemKey: entry.itemKey, agentId: entry.agentId });
  }
  for (const item of items) {
    if (item.type === 'library' || item.type === 'files') {
      const lead = { itemKey: item.key, agentId: null };
      for (const asset of item.type === 'library' ? [item.asset] : item.assets) {
        byAsset.set(asset.id, lead);
        for (const media of asset.media) {
          note(media.url, lead);
        }
      }
    } else if (item.type === 'user') {
      for (const id of item.attachments) {
        if (!attached.has(id)) {
          attached.set(id, { itemKey: item.key, agentId: null });
        }
      }
    }
  }
  for (const [id, lead] of attached) {
    if (!byAsset.has(id)) {
      byAsset.set(id, lead);
    }
  }
  return { byFile, byAsset };
}

/**
 * The entry of the conversation that showed one of a library entry's files.
 *
 * @param leads Where the conversation showed what.
 * @param media The file.
 * @param assetId The library entry it belongs to, or `null` for a file only the session showed.
 * @returns The entry, or `null` where none is known.
 */
export function leadOf(leads: LibraryLeads, media: Media, assetId: string | null): Lead | null {
  return leads.byFile.get(fileKey(media.url)) ?? (assetId === null ? undefined : leads.byAsset.get(assetId)) ?? null;
}
