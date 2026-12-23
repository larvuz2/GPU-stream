/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files the person asked for, as the conversation answers with them: an archive, a document,
 * or any file it neither plays nor shows (`takeAway` in `kinds.ts`). One the agent kept unasked
 * is no card but a quiet line (`LibraryLine` in `Conversation.tsx`), so a download never stands
 * where nobody wanted one.
 *
 * Each is a card: the square that stands for its entry, the file's name, a line with its type and
 * size where the library recorded one, and a Download that is always in view. The card's body
 * opens a picture, a video, or a PDF in the studio's media viewer (`viewer/`), as large as the
 * window allows, since the file is the turn's result, and any other file's entry in the library,
 * as the quiet line for any other entry does. A turn that kept
 * more than {@link CARDS_AT_MOST} is one card that lists them, a download on each row, so a long
 * export stays short to scroll past.
 *
 * Every download goes through {@link FileLink}, which signs the address afresh as it is followed
 * and never takes the session's tab to the storage.
 * @module
 */
import { Download } from 'lucide-react';
import type { ReactNode } from 'react';
import type { Asset, Media } from '../lib/api';
import { sizeText } from '../lib/format';
import { AssetThumb } from './AssetThumb';
import { viewerItem } from './viewer/items';
import { Viewable } from './viewer/Viewable';
import { FileLink } from './FileLink';
import { takeAway, typeText } from './kinds';

/** How many files stand as a card each; more are listed in one. */
const CARDS_AT_MOST = 4;

/**
 * What the quiet line under a file's name says of it.
 *
 * @param media The file.
 * @returns Its type and size, such as `ZIP · 12.4 MB`, either where only one is known, or `File`.
 */
function factsOf(media: Media): string {
  const facts = [typeText(media), media.size === undefined ? null : sizeText(media.size)].filter((fact) => fact !== null);
  return facts.length === 0 ? 'File' : facts.join(' · ');
}

/** A file to take away and the entry it is kept in. */
interface Kept {
  /** The entry. */
  asset: Asset;
  /** Its file. */
  media: Media;
}

/**
 * The entries that hand over a file, each with it.
 *
 * @param assets The entries.
 * @returns Each with its file to take away; one with none is left out.
 */
function keptFiles(assets: readonly Asset[]): Kept[] {
  return assets.flatMap((asset) => {
    const media = takeAway(asset);
    return media === undefined ? [] : [{ asset, media }];
  });
}

/** Props of {@link FileCards}. */
interface FileCardsProps {
  /** The entries the turn kept, in order. */
  assets: readonly Asset[];
  /** Opens an entry in the library. */
  onOpenAsset: (id: string) => void;
}

/**
 * Renders a turn's files to take away: a card each, or one card listing them where there are many.
 *
 * @param props The component's props.
 * @returns The cards.
 */
export function FileCards({ assets, onOpenAsset }: FileCardsProps) {
  const kept = keptFiles(assets);
  if (kept.length > CARDS_AT_MOST) {
    return <FileList kept={kept} onOpenAsset={onOpenAsset} />;
  }
  return (
    <div className="grid grid-cols-1 gap-2">
      {kept.map(({ asset, media }) => (
        <FileCard key={asset.id} asset={asset} media={media} onOpenAsset={onOpenAsset} />
      ))}
    </div>
  );
}

/** Props of {@link FileCard}. */
interface FileCardProps extends Kept {
  /** Opens the entry in the library. */
  onOpenAsset: (id: string) => void;
}

/**
 * Renders one file to take away: its square, name, and facts, which open its entry, and its Download.
 *
 * @param props The component's props.
 * @returns The card.
 */
function FileCard({ asset, media, onOpenAsset }: FileCardProps) {
  const name = media.name ?? asset.name;
  return (
    <div className="file-card">
      <OpenFile asset={asset} media={media} onOpenAsset={onOpenAsset}>
        <AssetThumb asset={asset} className="size-10 flex-none rounded-lg" iconClassName="size-4.5" />
        <span className="min-w-0 flex-1">
          <span className="file-card-name">{name}</span>
          <span className="block truncate text-xs text-faint">{factsOf(media)}</span>
        </span>
      </OpenFile>
      <FileLink download={media} className="btn btn-ghost btn-sm flex-none" aria-label={`Download ${name}`}>
        <Download className="size-4" aria-hidden="true" />
        Download
      </FileLink>
    </div>
  );
}

/** Props of {@link OpenFile}. */
interface OpenFileProps extends Kept {
  /** Opens the entry in the library. */
  onOpenAsset: (id: string) => void;
  /** What the button shows. */
  children: ReactNode;
}

/**
 * Renders the press that opens a file to take away: a picture, a video, or a PDF in the studio's
 * media viewer (`viewer/`), where it is seen at full size, and anything else as its library entry.
 *
 * @param props The component's props.
 * @returns The button.
 */
function OpenFile({ asset, media, onOpenAsset, children }: OpenFileProps) {
  const item = viewerItem(media, asset.name);
  if (item !== null) {
    return (
      <Viewable items={[item]} className="file-card-open">
        {children}
      </Viewable>
    );
  }
  return (
    <button
      type="button"
      className="file-card-open"
      onClick={() => {
        onOpenAsset(asset.id);
      }}
    >
      {children}
    </button>
  );
}

/** Props of {@link FileList}. */
interface FileListProps {
  /** The files, each with its entry. */
  kept: readonly Kept[];
  /** Opens an entry in the library. */
  onOpenAsset: (id: string) => void;
}

/**
 * Renders many files to take away as one card: how many, then a row each with its download.
 *
 * @param props The component's props.
 * @returns The card.
 */
function FileList({ kept, onOpenAsset }: FileListProps) {
  return (
    <div className="file-card file-card-list">
      <p className="px-2 pt-1 text-xs text-faint">{kept.length} files</p>
      <ul className="grid">
        {kept.map(({ asset, media }) => {
          const name = media.name ?? asset.name;
          return (
            <li key={asset.id} className="flex items-center gap-1">
              <OpenFile asset={asset} media={media} onOpenAsset={onOpenAsset}>
                <AssetThumb asset={asset} className="size-7 flex-none rounded-md" iconClassName="size-3.5" />
                <span className="file-card-name min-w-0 flex-1">{name}</span>
                <span className="flex-none text-xs text-faint">{factsOf(media)}</span>
              </OpenFile>
              <FileLink download={media} className="icon-btn flex-none" aria-label={`Download ${name}`} title={`Download ${name}`}>
                <Download aria-hidden="true" />
              </FileLink>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
