/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A track's files to take away: each by its name, and all of them in one zip.
 *
 * One file is one link ({@link FileLink}, which signs its address as it is followed). All of them
 * are fetched under addresses signed the same way, one after another, and saved as one zip written in
 * the page (`zip.ts`). A file that cannot be read stops it and is named, since a zip that lacks a
 * part without a word is worse than none.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { Download, FolderDown } from 'lucide-react';
import { FileLink } from '../../FileLink';
import { useFreshAddress } from '../../freshAddress';
import { saveFile } from '../../saveFile';
import { savedName } from '../savedName';
import { carriesAll, type TakeFile } from './files';
import { zipOf, type ZipEntry } from './zip';

/** Where gathering all the files stands. */
type Gathering = { phase: 'idle' } | { phase: 'reading'; done: number } | { phase: 'failed'; label: string };

/** Props of {@link TakeAway}. */
interface TakeAwayProps {
  /** The element's id, which the button that opens the list names. */
  id: string;
  /** The piece's title, which the zip is named by. */
  title: string;
  /** The files. */
  files: readonly TakeFile[];
}

/**
 * Renders the list of a track's files.
 *
 * @param props The component's props.
 * @returns The list, headed by all the files together unless the agent made that file itself.
 */
export function TakeAway({ id, title, files }: TakeAwayProps) {
  const sign = useFreshAddress();
  const [gathering, setGathering] = useState<Gathering>({ phase: 'idle' });
  const leaving = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      leaving.current?.abort();
    },
    [],
  );

  /** Reads every file and saves them as one zip. */
  async function gather(): Promise<void> {
    const going = new AbortController();
    leaving.current = going;
    const entries: ZipEntry[] = [];
    for (const { label, media } of files) {
      setGathering({ phase: 'reading', done: entries.length });
      try {
        const answer = await fetch(await sign(media.url), { signal: going.signal });
        if (!answer.ok) {
          throw new Error(`The file answered ${answer.status}.`);
        }
        entries.push({ name: media.name ?? label, bytes: await answer.arrayBuffer() });
      } catch {
        if (!going.signal.aborted) {
          setGathering({ phase: 'failed', label });
        }
        return;
      }
    }
    const url = URL.createObjectURL(zipOf(entries, new Date()));
    saveFile({ kind: 'file', url, name: savedName(`${title}.zip`, 'all.zip') }, url);
    // The browser reads the address as the save starts, after this task.
    window.setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 60_000);
    setGathering({ phase: 'idle' });
  }

  const reading = gathering.phase === 'reading';
  return (
    <div id={id} className="track-files" role="group" aria-label={`Download ${title}`}>
      <ul className="track-file-list">
        {carriesAll(files) ? null : (
          <li>
            <button
              type="button"
              className="track-file"
              aria-disabled={reading}
              onClick={() => {
                if (!reading) {
                  void gather();
                }
              }}
            >
              <span className="truncate">
                {reading ? `Gathering ${gathering.done + 1} of ${files.length}` : 'All files, ZIP'}
              </span>
              <FolderDown className="size-4 flex-none" aria-hidden="true" />
            </button>
          </li>
        )}
        {files.map(({ label, media }) => (
          <li key={media.url}>
            <FileLink download={media} className="track-file" aria-label={`Download ${label}`} title={media.name}>
              <span className="truncate">{label}</span>
              <Download className="size-4 flex-none" aria-hidden="true" />
            </FileLink>
          </li>
        ))}
      </ul>
      <p className="ui-text-muted" role="status">
        {gathering.phase === 'failed' ? `${gathering.label} could not be read, so nothing was saved. Press All files to try again.` : ''}
      </p>
    </div>
  );
}
