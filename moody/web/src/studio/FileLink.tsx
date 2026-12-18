/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A link to one of the open project's files, whose address is signed at the moment it is followed.
 *
 * The addresses a reading of the log or the library returned expire within the hour, and the page
 * keeps what it read, so the address a link holds may be dead by the time the person follows it.
 * A file a view shows renews itself when it fails to load (`refreshLinks` in `useProject.ts`), but
 * following a link is a navigation, not a load, so nothing would tell the page it failed. A
 * {@link FileLink} asks the control plane for an address to the same file, signed now
 * ({@link ControlPlane.freshLink}), as it is followed, and follows that.
 *
 * It is still a real link to the address held, so the context menu, a middle click, and a click
 * with a modifier key do what the browser does with any link. A plain click, or the keyboard's,
 * is the one it takes over, in one of two forms:
 *
 * - A download ({@link downloadAddress}) saves the file under the fresh address, through a
 *   link made for the moment with the same `download` attribute. When no fresh address comes
 *   nothing happens: following the held one would take the session's own tab to the storage's
 *   error page.
 * - A link that opens the file in a new tab opens the tab at once, while the click still counts as
 *   the person's gesture, and sends it to the fresh address ({@link openMintedTab}). When no fresh
 *   address comes, the tab goes to the address held, which costs the session nothing. Where the
 *   browser refuses a tab opened by the page, the click is left to the link itself, which a
 *   browser follows to the address held.
 *
 * An address the page serves or holds itself (the demo's, a `blob:` or `data:` one) never expires
 * and is followed as it is, and so is every address outside an open project, where no
 * {@link FileLinks} offers a way to sign one. A link the agent wrote in a reply (`rich/Embeds.tsx`)
 * is not one of these: its address is the agent's own, to anywhere, and no reading signs it.
 *
 * {@link SaveLink} is the download in its quietest form, the icon beside a file the conversation
 * shows, and `useFreshAddress` (`freshAddress.ts`) signs an address afresh for a view that reads the file itself,
 * as the viewer of a published page does each time it opens.
 * @module
 */
import { useContext, useMemo, type AnchorHTMLAttributes, type MouseEvent, type ReactNode } from 'react';
import { Download } from 'lucide-react';
import { downloadAddress, fileAddress, isFullAddress, type ControlPlane, type Media } from '../lib/api';
import { MintContext, PictureContext } from './freshAddress';
import { openMintedTab } from './present';

/** Props of {@link FileLinks}. */
interface FileLinksProps {
  /** The control plane, or `null` where none is connected. */
  client: ControlPlane | null;
  /** The open project. */
  projectId: string;
  /** What is drawn inside the project. */
  children: ReactNode;
}

/**
 * Offers the links drawn inside an open project a way to sign its files' addresses afresh, and the
 * players a way to find a file's small picture by its address.
 *
 * A picture is asked for once per file while the project is open, by the file's address without
 * its query (the signature, which differs from one reading to the next), so ten players of one
 * file, or one drawn again, ask once.
 *
 * @param props The component's props.
 * @returns The children, under the contexts.
 */
export function FileLinks({ client, projectId, children }: FileLinksProps) {
  const mint = useMemo(
    () => (client === null ? null : (url: string) => client.freshLink(projectId, url)),
    [client, projectId],
  );
  const picture = useMemo(() => {
    if (client === null) {
      return null;
    }
    const asked = new Map<string, Promise<string | null>>();
    return (url: string): Promise<string | null> => {
      if (/^(blob|data):/i.test(url)) {
        // A file the page holds itself, such as one picked to upload, is no file of the project's.
        return Promise.resolve(null);
      }
      const file = fileAddress(url);
      const held = asked.get(file) ?? client.pictureLink(projectId, url).catch(() => null);
      asked.set(file, held);
      return held;
    };
  }, [client, projectId]);
  return (
    <MintContext value={mint}>
      <PictureContext value={picture}>{children}</PictureContext>
    </MintContext>
  );
}

/** Props of {@link FileLink}: an anchor's, but for its address and its click. */
type FileLinkProps = Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href' | 'download' | 'onClick'> &
  (
    | {
        /** The file the link downloads. */
        download: Media;
        href?: never;
        name?: never;
      }
    | {
        /** The address held for the file the link opens. */
        href: string;
        /** What the file is called, for the title of the tab while it waits. */
        name: string;
        download?: never;
      }
  );

/**
 * Renders a link to one of the project's files that signs its address afresh as it is followed.
 *
 * @param props The component's props.
 * @returns The link.
 */
export function FileLink({ download, href, name, ...anchor }: FileLinkProps) {
  const mint = useContext(MintContext);
  const held = download === undefined ? href : download.url;

  /**
   * Takes over a plain click, or the keyboard's, on a full address inside an open project.
   *
   * @param event The click.
   */
  const follow = (event: MouseEvent<HTMLAnchorElement>): void => {
    if (
      mint === null ||
      !isFullAddress(held) ||
      event.defaultPrevented ||
      event.button !== 0 ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }
    if (download === undefined) {
      const tab = window.open('', '_blank');
      if (tab !== null) {
        event.preventDefault();
        void openMintedTab(() => mint(held).catch(() => held), name, tab);
      }
      return;
    }
    event.preventDefault();
    mint(held).then(
      (fresh) => {
        save(download, fresh);
      },
      () => {
        // The held address may be dead, and following it would leave the session for an error page.
      },
    );
  };

  return (
    <a
      {...anchor}
      href={download === undefined ? href : downloadAddress(download)}
      download={download === undefined ? undefined : (download.name ?? '')}
      onClick={follow}
    />
  );
}

/** Props of {@link SaveLink}. */
interface SaveLinkProps {
  /** The file it hands over. */
  media: Media;
}

/**
 * Renders the faint icon that hands a file the conversation shows to the person to keep.
 *
 * It ends the row of a sound or a document, and sits under the corner of a picture or a video
 * rather than over it: a video's corners hold its player's controls and badge. Its margins are
 * drawn in so that a row it ends keeps the height its text gives it, and it lies over the link
 * such a row stretches across itself.
 *
 * @param props The component's props.
 * @returns The link.
 */
export function SaveLink({ media }: SaveLinkProps) {
  const label = `Download ${media.name ?? media.kind}`;
  return (
    <FileLink
      download={media}
      className="icon-btn icon-btn-sm relative -my-1 text-faint hover:text-fg"
      aria-label={label}
      title={label}
    >
      <Download aria-hidden="true" />
    </FileLink>
  );
}

/**
 * Saves a file from an address, as a click on a link with a `download` attribute does.
 *
 * @param media The file, for its name.
 * @param url An address to it, signed now.
 */
function save(media: Media, url: string): void {
  const link = document.createElement('a');
  link.href = downloadAddress({ ...media, url });
  link.download = media.name ?? '';
  document.body.append(link);
  link.click();
  link.remove();
}
