/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Library panel's body: the project's assets under a tab per section, everything the session
 * showed under Process, an asset's detail, and adding one.
 *
 * The tabs are one row that scrolls sideways and never wraps (a wheel turned over it, a mouse
 * dragged along it, a swipe, or the arrow keys): "All", then the project's own sections
 * (`useProject`, `sections`), then "Process", each a small icon and its word. A section's icon
 * follows what it is to the project (`sectionRole`: the style, the characters, the places, the
 * archive) and is a neutral one otherwise. A film has characters, environments, and props, a
 * commercial products and shots, and the agent adds sections as the work needs them, so nothing
 * here names one: a tab appears when its section does.
 *
 * All is what the project is built from, read from the library (`libraryView.ts`), a block per
 * section (`sectionBlocks`) with its icon, name, count, and See all: the art style chosen, one tile
 * for each character, round like a profile picture with the name under it, and for each place,
 * wide, each opening it with every picture of it laid out by what it is ({@link GroupDialog}), then
 * every other section's entries in use, square. Each block ends in a dashed Add tile that opens the
 * form adding an entry with that section chosen, so a section with nothing in it yet still shows.
 * What was proposed and not chosen is under Proposals at its end, folded until opened. See all
 * opens the section's own tab: every entry of it as it is, the proposals marked as such, so nothing
 * is ever out of reach. An entry is approved, or moved to the proposals, from its dialog or its
 * detail (`setAssetStatus`), as the control plane also marks it when the person picks an option on
 * a card. The panel is as quiet as the rest of the column: plain words, the tab shown on a soft
 * pill, and each asset its picture with its name and `@tag` under it, with no card around it. An
 * asset's detail shows its media, description, and metadata, and takes more media.
 *
 * Every picture here is the file's small one where the control plane made it (`thumb_url`), so the
 * grid draws at once. An asset or a file without one is drawn by its picture where it is one, and
 * otherwise by its kind's icon, as the conversation's line for a new entry draws it
 * (`AssetThumb.tsx`). An asset opened shows the small picture at once at the full size of its
 * frame and the file over it once loaded ({@link FileView}). A person adds an asset with a name, a
 * tag, a description, and optionally a first file, in an existing section or a new one.
 *
 * Process is no section and holds no assets: it is every picture, video, and sound the session
 * showed (what the agent's and its subagents' tools returned, previews, an engine's screenshots),
 * newest first, derived from the conversation (`processMedia`), so it is there without anyone
 * filing anything. Its address is the signed one the log returned, which expires: a file that
 * fails to load asks for the log to be read again (`refreshLinks`), is shown again once that
 * reading brought another address for it, and otherwise says it is no longer available. A library
 * with entries opens on All, the project as it stands; an empty one opens on Process where the
 * session has shown a file, and on All otherwise. The tab a person picks holds while the panel
 * stays open.
 *
 * Pressing a tab never moves the column. The tabs sit above what they show, so a shorter tab
 * would shorten the column under a person scrolled down to it, and the browser, which cannot
 * leave the column scrolled past its end, would pull the tab row away from the pointer. The body
 * therefore keeps, through the press, the height that holds the column where it was
 * ({@link heldHeight}): a shorter tab leaves room below itself instead.
 *
 * Pressing a file, an entry's picture, or a sound's name opens it large ({@link MediaDialog}): a
 * picture, a video, or a PDF in the studio's media viewer (`viewer/`), where it zooms and pans, the
 * entry's other such files are its arrows away, and its bar leads to the entry's detail and the
 * conversation, and anything else in a dialog with the studio's own players. Either downloads it,
 * and the entry's detail (description, metadata, more media, deleting it) is a press away.
 * An entry with no file yet opens its detail at once, where a file is added. Where the
 * conversation showed the file (`leads.ts`), a quiet icon at the item's corner, shown
 * while the pointer or the keyboard is on it and in the dialog everywhere, leads to that entry of
 * the conversation; on a touch screen, which has no hovering, only the dialog offers it.
 *
 * A sound has no picture, so an entry whose newest file is a sound, and a sound under Process,
 * is a row rather than a square ({@link SoundRow}): a round play button, the name, and how long
 * it plays once that is known, listed after the squares of its section. The row plays the sound
 * in place, and nothing of it is fetched before play is pressed. The library plays one sound at
 * a time: starting one pauses the one playing.
 *
 * Above the tabs, where the site offers the ready-made shelf (`readyMadeShelf` in `lib/env.ts`,
 * off by default) and the control plane has one, one control opens it (`ReadyMadeShelf.tsx`): free
 * pieces a person adds with a press, which then stand in the library as any other entry, and in a
 * Three.js game's world as well.
 * @module
 */
import {
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent,
  type ReactNode,
  type RefObject,
  type SubmitEvent,
} from 'react';
import {
  ArrowLeft,
  Box,
  Check,
  ChevronDown,
  Download,
  History,
  Image,
  Images,
  ImageOff,
  ImagePlus,
  Layers,
  MessageSquare,
  Palette,
  Pause,
  Play,
  Plus,
  Shapes,
  Trash2,
  Upload,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import { Dialog } from '../components/Dialog';
import type { Asset, AssetStatus, Media, NewAsset, ReadyMadeAdded } from '../lib/api';
import { cx } from '../lib/cx';
import { isRecord } from '../lib/narrow';
import { clock, countOf, detailRows, shortDateTime, tagText } from '../lib/format';
import { AssetThumb, MediaThumb } from './AssetThumb';
import { FileLink } from './FileLink';
import { MadeWithButton } from './MadeWith';
import { useLiveSource } from './freshAddress';
import { entryCover, entrySound, filePicture } from './kinds';
import { MediaView } from './MediaView';
import { ErrorNotice, Notice } from './Notice';
import { PLACEHOLDER_TONE } from './Placeholder';
import { normalizeTag } from './present';
import { Prose } from './Prose';
import { ReadyMadeDialog, ReadyMadeEntry } from './ReadyMadeShelf';
import type { ReadyMadeShelf } from './useReadyMade';
import { leadOf, type Lead, type LibraryLeads } from './leads';
import {
  groupShelves,
  projectView,
  sectionBlocks,
  sectionRole,
  standingOf,
  tagsInUse,
  type EntryGroup,
  type GroupFile,
  type ProjectView,
  type SectionRole,
  type Standing,
} from './libraryView';
import type { ProcessEntry } from './transcript';
import type { ProjectData } from './useProject';
import { VideoStill } from './VideoPlayer';
import { useVideoShape } from './videoShape';
import { isPdf, viewerIndex, viewerItem, viewerItems, type ViewerItem } from './viewer/items';
import { MediaViewer } from './viewer/MediaViewer';
import { Viewable } from './viewer/Viewable';

/**
 * The height the library's body keeps through a press of a tab, so the column does not move.
 *
 * A scrolled box cannot stay scrolled past its end: where the tab pressed is shorter by more than
 * the column has below its visible part, the browser pulls the column's position back and the tab
 * row moves out from under the pointer. Holding the body at its height less what lies below the
 * visible part keeps the column exactly where it was, and costs a shorter tab only room below it.
 *
 * @param body The library's body.
 * @returns The least height in pixels, or `0` where none is needed.
 */
function heldHeight(body: HTMLElement | null): number {
  if (body === null) {
    return 0;
  }
  const scroller = scrollingAncestor(body);
  const below = scroller.scrollHeight - scroller.scrollTop - scroller.clientHeight;
  return Math.max(0, Math.ceil(body.getBoundingClientRect().height - below));
}

/**
 * The box an element scrolls in: its nearest ancestor that scrolls, else the page.
 *
 * @param element The element.
 * @returns The scrolling box.
 */
function scrollingAncestor(element: HTMLElement): Element {
  for (let parent = element.parentElement; parent !== null; parent = parent.parentElement) {
    const { overflowY } = getComputedStyle(parent);
    if ((overflowY === 'auto' || overflowY === 'scroll') && parent.scrollHeight > parent.clientHeight) {
      return parent;
    }
  }
  return document.scrollingElement ?? document.documentElement;
}

/** What the media dialog shows: a file, or a library entry's files, and where each showed. */
interface Viewing {
  /** The files, the entry's newest first. */
  files: readonly Media[];
  /** The one shown first. */
  start: number;
  /** The entry's name, or what showed the file. */
  name: string;
  /** The entry's tag as written, or `null` for none. */
  tag: string | null;
  /** The library entry, whose detail the dialog leads to, or `null` for a file only the session showed. */
  assetId: string | null;
  /** Where in the conversation each file showed, in the order of {@link Viewing.files}. */
  leads: readonly (Lead | null)[];
  /**
   * The entry each file belongs to, in the order of {@link Viewing.files}, where the files span
   * several entries (a character's or a place's group); without it every file is `assetId`'s.
   */
  owners?: readonly Asset[];
}

/** The file types an asset's media upload offers first; any file is still accepted. */
const MEDIA_ACCEPT = 'image/*,video/*,audio/*,.pdf,.txt,.md,.fountain';

/** Props of {@link LibraryBody}. */
interface LibraryBodyProps {
  /** The project's live data. */
  data: ProjectData;
  /** The asset whose detail is open, or `null` for the grid. */
  openAssetId: string | null;
  /** Opens an asset's detail, or goes back to the grid. */
  onOpenAsset: (id: string | null) => void;
  /** Whether the form that adds an asset is open. */
  adding: boolean;
  /** Opens or closes that form. */
  onAdding: (adding: boolean) => void;
  /** Whether this server can generate media; `false` adds a note, `null` says nothing. */
  generation: boolean | null;
  /** Every picture, video, and sound the session showed, newest first. */
  process: ProcessEntry[];
  /** Where in the conversation the library's files showed (`libraryLeads`). */
  leads: LibraryLeads;
  /** Leads to the entry of the conversation that showed a file. */
  onShowInConversation: (lead: Lead) => void;
  /** The ready-made shelf the library offers, or `null` where there is none. */
  shelf: ReadyMadeShelf | null;
  /** Whether the project is a Three.js game, where a ready-made piece is also placed in its world. */
  inGame: boolean;
  /** Opens a video entry in the Score Room, or `null` where the project has none. */
  onScore: ((assetId: string) => void) | null;
}

/** The All tab, what the project is built from section by section, and the tab of what the session showed. */
const PROJECT_TAB = '\u0000project';
const PROCESS_TAB = '\u0000process';

/** The icon of each part a section can be, which the agent names in the person's language. */
const ROLE_ICONS: Readonly<Record<SectionRole, LucideIcon>> = {
  style: Palette,
  characters: UserRound,
  places: Image,
  archive: Box,
  other: Layers,
};

/** The shape of a section's tiles: a character's a face, a place's a landscape, anything else a square. */
type TileShape = 'round' | 'wide' | 'square';

/**
 * The shape of the tiles of a section of a part.
 *
 * @param role What the section is.
 * @returns The shape.
 */
function shapeOf(role: SectionRole): TileShape {
  return role === 'characters' ? 'round' : role === 'places' ? 'wide' : 'square';
}

/**
 * Whether the project's view counts an entry as part of the project: approved, or unmarked in a
 * section shown as it is (`libraryView.ts`), which the person moves to the proposals from its
 * dialog; anything else they approve.
 *
 * @param asset The entry.
 * @param standing What it is to the project ({@link standingOf}).
 * @returns Whether it is in the project.
 */
function inProject(asset: Asset, standing: Standing): boolean {
  return standing === 'approved' || (standing === 'unmarked' && sectionRole(asset.section) === 'other');
}

/**
 * Renders the library.
 *
 * @param props The component's props.
 * @returns The library's body.
 */
export function LibraryBody({
  data,
  openAssetId,
  onOpenAsset,
  adding,
  onAdding,
  generation,
  process,
  leads,
  onShowInConversation,
  shelf,
  inGame,
  onScore,
}: LibraryBodyProps) {
  const [picked, setPicked] = useState<string | null>(null);
  // The section an Add tile chose for the form that adds an entry, which opens on it
  const [addTo, setAddTo] = useState<string | null>(null);
  const addForm = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (adding) {
      addForm.current?.scrollIntoView({ block: 'nearest' });
    }
  }, [adding, addTo]);
  const [shelfOpen, setShelfOpen] = useState(false);
  // What each ready-made piece added while the library is open became, which the shelf marks.
  const [readyAdded, setReadyAdded] = useState<ReadonlyMap<string, ReadyMadeAdded>>(new Map());
  const [viewing, setViewing] = useState<Viewing | null>(null);
  // The character or place open, by its main entry, which stays open under a picture opened from it
  const [groupId, setGroupId] = useState<string | null>(null);
  // The least height the body keeps since a tab was pressed, so the column stays where it was.
  const [floor, setFloor] = useState(0);
  const [floorFor, setFloorFor] = useState(openAssetId);
  if (floorFor !== openAssetId) {
    setFloorFor(openAssetId);
    setFloor(0);
  }
  const body = useRef<HTMLDivElement>(null);
  const panelId = useId();
  // The sound playing, which another one's start pauses.
  const playing = useRef<HTMLAudioElement | null>(null);
  const claim = (audio: HTMLAudioElement): void => {
    if (playing.current !== audio) {
      playing.current?.pause();
      playing.current = audio;
    }
  };
  const assets = useMemo(() => data.library?.assets ?? [], [data.library]);
  const open = openAssetId === null ? undefined : assets.find((asset) => asset.id === openAssetId);
  const view = useMemo(() => projectView(data.sections, assets), [data.sections, assets]);
  const inUse = useMemo(() => tagsInUse(assets), [assets]);
  const everyGroup = useMemo(
    () => [...view.characters, ...view.places, ...view.proposals.flatMap((entries) => entries.groups)],
    [view],
  );
  const group = everyGroup.find((candidate) => candidate.root.id === groupId) ?? null;
  const standing = (asset: Asset): Standing => standingOf(asset, inUse);

  /**
   * Shows a tab, keeping the column where it was.
   *
   * @param tab The tab.
   */
  function pick(tab: string): void {
    setFloor(heldHeight(body.current));
    setPicked(tab);
  }

  /**
   * Opens a library entry's files in the dialog, or its detail where it has none yet.
   *
   * @param asset The entry.
   * @param first The file shown first, where not its cover.
   */
  function viewAsset(asset: Asset, first?: Media): void {
    const cover = first ?? entryCover(asset) ?? asset.media[0];
    if (cover === undefined) {
      onOpenAsset(asset.id);
      return;
    }
    setViewing({
      files: asset.media,
      start: Math.max(0, asset.media.indexOf(cover)),
      name: asset.name,
      tag: asset.tag === null || asset.tag === '' ? null : tagText(asset.tag),
      assetId: asset.id,
      leads: asset.media.map((media) => leadOf(leads, media, asset.id)),
    });
  }

  /**
   * Opens a character's or a place's files in the dialog, over the group's own, as one set.
   *
   * @param files Every file the group lays out, in its order.
   * @param at The one pressed.
   */
  function viewGroup(files: readonly GroupFile[], at: number): void {
    const first = files[at] ?? files[0];
    if (first === undefined) {
      return;
    }
    setViewing({
      files: files.map((file) => file.media),
      start: Math.max(0, at),
      name: first.asset.name,
      tag: first.asset.tag === null || first.asset.tag === '' ? null : tagText(first.asset.tag),
      assetId: first.asset.id,
      leads: files.map((file) => leadOf(leads, file.media, file.asset.id)),
      owners: files.map((file) => file.asset),
    });
  }

  /**
   * Opens a file the session showed in the dialog.
   *
   * @param entry The file, and where it showed.
   */
  function viewShown(entry: ProcessEntry): void {
    setViewing({
      files: [entry.media],
      start: 0,
      name: entry.media.name ?? entry.caption,
      tag: null,
      assetId: null,
      leads: [{ itemKey: entry.itemKey, agentId: entry.agentId }],
    });
  }

  /**
   * The entry of the conversation an item of the grid leads to: where its cover showed.
   *
   * @param asset The library entry.
   * @param media The file that stands for it.
   * @returns The entry, or `null` where none is known.
   */
  function assetLead(asset: Asset, media: Media | undefined): Lead | null {
    return media === undefined ? (leads.byAsset.get(asset.id) ?? null) : leadOf(leads, media, asset.id);
  }

  const dialog = (
    <MediaDialog
      viewing={viewing}
      onClose={() => {
        setViewing(null);
      }}
      onShow={(lead) => {
        setViewing(null);
        onShowInConversation(lead);
      }}
      onDetails={(id) => {
        setViewing(null);
        setGroupId(null);
        onOpenAsset(id);
      }}
      onStale={data.refreshLinks}
      entryOf={(id) => assets.find((asset) => asset.id === id)}
      standing={standing}
      onStatus={data.setAssetStatus}
      onScore={
        onScore === null
          ? null
          : (id) => {
              setViewing(null);
              onScore(id);
            }
      }
    />
  );
  const groupDialog = (
    <GroupDialog
      group={group}
      assets={assets}
      onClose={() => {
        setGroupId(null);
      }}
      onView={viewGroup}
      onDetails={(id) => {
        setGroupId(null);
        onOpenAsset(id);
      }}
      onStatus={data.setAssetStatus}
    />
  );

  if (data.libraryStatus === 'loading') {
    return (
      <div className="grid grid-cols-2 gap-x-3 gap-y-4" aria-label="Loading the library">
        {[0, 1, 2, 3].map((tile) => (
          <div key={tile} className={cx('aspect-[4/3] rounded-lg', PLACEHOLDER_TONE)} />
        ))}
      </div>
    );
  }
  if (data.libraryStatus === 'missing' || data.libraryStatus === 'offline') {
    return <p className="text-sm text-faint">The library arrives with the studio&rsquo;s backend.</p>;
  }
  if (data.libraryStatus === 'failed') {
    return <p className="text-sm text-bad">Could not read the library.</p>;
  }
  if (open !== undefined) {
    return (
      <AssetDetail
        asset={open}
        onBack={() => {
          onOpenAsset(null);
        }}
        onUpload={(file) => data.uploadMedia(open.id, file)}
        onStale={data.refreshLinks}
        onDelete={async () => {
          await data.deleteAsset(open.id);
          onOpenAsset(null);
        }}
        included={inProject(open, standing(open))}
        onStatus={data.setAssetStatus}
      />
    );
  }

  // A section that is gone leaves its tab's viewer on the stacked view.
  const first = assets.length > 0 || process.length === 0 ? PROJECT_TAB : PROCESS_TAB;
  const tab =
    picked === null
      ? first
      : picked === PROJECT_TAB || picked === PROCESS_TAB || data.sections.includes(picked)
        ? picked
        : PROJECT_TAB;
  const shown = tab === PROCESS_TAB || tab === PROJECT_TAB ? null : tab;
  const lists: EntryHandlers = {
    leadOf: assetLead,
    onView: viewAsset,
    onOpenGroup: (opened) => {
      setGroupId(opened.root.id);
    },
    onShow: onShowInConversation,
    onPlay: claim,
    onStale: data.refreshLinks,
  };
  // Under a section's own tab a proposal says it is one, so the section reads the same as the stacked view
  const markOf = (asset: Asset): string | null => {
    const now = standing(asset);
    return now === 'rejected' ? 'Not chosen' : inProject(asset, now) ? null : 'Proposal';
  };
  return (
    <div ref={body} className="@container" style={floor > 0 ? { minHeight: floor } : undefined}>
      {dialog}
      {groupDialog}
      {shelf === null ? null : (
        <>
          <ReadyMadeEntry
            first={shelf.first}
            inGame={inGame}
            onOpen={() => {
              setShelfOpen(true);
            }}
          />
          <ReadyMadeDialog
            open={shelfOpen}
            onClose={() => {
              setShelfOpen(false);
            }}
            shelf={shelf}
            inGame={inGame}
            added={readyAdded}
            onAdd={async (item) => {
              const added = await data.addFromCatalog(item.id, inGame);
              setReadyAdded((previous) => new Map(previous).set(item.id, added));
              return added;
            }}
          />
        </>
      )}
      {generation === false ? (
        <div className="mb-3">
          <Notice tone="info">
            Image and video generation is not configured here yet. Add references yourself meanwhile.
          </Notice>
        </div>
      ) : null}
      <SectionTabs
        sections={data.sections}
        selected={tab}
        panelId={panelId}
        onSelect={pick}
        onAddSection={data.addSection}
        adding={adding}
        onAdding={(next) => {
          setAddTo(null);
          onAdding(next);
        }}
      />
      {adding ? (
        <div ref={addForm} className="scroll-mt-3">
          <AddAsset
            key={addTo ?? ''}
            sections={data.sections}
            initialSection={addTo ?? shown ?? data.sections[0] ?? ''}
            onCancel={() => {
              onAdding(false);
            }}
            onCreate={async (asset, file) => {
              const made = await data.createAsset(asset, file);
              onAdding(false);
              onOpenAsset(made.id);
            }}
          />
        </div>
      ) : null}
      {tab === PROCESS_TAB ? (
        <ProcessGrid
          id={panelId}
          entries={process}
          onView={viewShown}
          onShow={onShowInConversation}
          onStale={data.refreshLinks}
          onPlay={claim}
        />
      ) : data.sections.length === 0 && assets.length === 0 ? (
        <p id={panelId} role="tabpanel" className="mt-3 text-sm text-faint">
          Nothing here yet. The agent fills the library as the work takes shape: characters, places, products, whatever
          the project needs.
        </p>
      ) : tab === PROJECT_TAB || shown === null ? (
        <ProjectPanel
          id={panelId}
          sections={data.sections}
          view={view}
          lists={lists}
          onSeeAll={pick}
          onAdd={(section) => {
            setAddTo(section);
            onAdding(true);
          }}
        />
      ) : (
        <div id={panelId} role="tabpanel" aria-label={shown} className="mt-3">
          {assets.some((asset) => asset.section === shown) ? null : <p className="text-xs text-faint">Nothing yet.</p>}
          <EntryList
            assets={assets.filter((asset) => asset.section === shown)}
            groups={[]}
            lists={lists}
            markOf={markOf}
            shape={shapeOf(sectionRole(shown))}
            onAdd={() => {
              setAddTo(shown);
              onAdding(true);
            }}
          />
        </div>
      )}
    </div>
  );
}

/** What every list of entries does with a press, a lead, and a sound. */
interface EntryHandlers {
  /** The entry of the conversation an item leads to, where its file showed. */
  leadOf: (asset: Asset, media: Media | undefined) => Lead | null;
  /** Opens an entry's files in the media dialog, from one of them where given. */
  onView: (asset: Asset, first?: Media) => void;
  /** Opens a character or a place with every picture of it. */
  onOpenGroup: (group: EntryGroup) => void;
  /** Leads to where a file showed in the conversation. */
  onShow: (lead: Lead) => void;
  /** Reports a sound starting, so the one playing pauses. */
  onPlay: (audio: HTMLAudioElement) => void;
  /** Reports that a file failed to load, as an expired address does. */
  onStale: () => void;
}

/** Props of {@link ShelfHeading}. */
interface ShelfHeadingProps {
  /** What the shelf holds. */
  label: string;
  /** How many items it holds. */
  count: number;
}

/**
 * Renders the small heading over a section of the library, with how many it holds.
 *
 * @param props The component's props.
 * @returns The heading.
 */
function ShelfHeading({ label, count }: ShelfHeadingProps) {
  return (
    <h4 className="mb-2 flex items-baseline gap-2 text-xs text-muted">
      {label}
      <span className="text-faint tabular-nums">{count}</span>
    </h4>
  );
}

/** Props of {@link EntryList}. */
interface EntryListProps {
  /** The entries, pictures as squares and sounds as rows. */
  assets: readonly Asset[];
  /** The characters or places, each one square, listed before the entries. */
  groups: readonly EntryGroup[];
  /** What a press does. */
  lists: EntryHandlers;
  /** A few words under an entry that is not part of the project, where the list says so. */
  markOf?: (asset: Asset) => string | null;
  /** The shape of its tiles, by what its section is. */
  shape?: TileShape;
  /** Opens the form that adds an entry to its section, from a dashed tile at the end; none where absent. */
  onAdd?: () => void;
}

/** The grid each shape of tile is laid out in, narrow and wide. */
const TILE_GRIDS: Readonly<Record<TileShape, string>> = {
  round: 'grid-cols-4 gap-x-3 gap-y-3 @[30rem]:grid-cols-6',
  wide: 'grid-cols-2 gap-x-3 gap-y-3 @[30rem]:grid-cols-3',
  square: 'grid-cols-3 gap-x-3 gap-y-3 @[30rem]:grid-cols-4',
};

/**
 * The classes of a tile's picture, by its shape.
 *
 * @param shape The shape.
 * @returns A face's circle, a landscape's frame, or a square, each with its corners.
 */
function thumbShape(shape: TileShape): string {
  return shape === 'round' ? 'aspect-square rounded-full' : shape === 'wide' ? 'aspect-video rounded-lg' : 'aspect-square rounded-lg';
}

/**
 * Renders a list of the library: its characters or places and its pictures as tiles of its
 * section's shape, a dashed Add tile at their end where the list takes one, then its sounds as rows
 * that play; a list of sounds alone takes its Add as a dashed row under them.
 *
 * @param props The component's props.
 * @returns The list, or nothing for an empty one without an Add tile.
 */
function EntryList({ assets, groups, lists, markOf, shape = 'square', onAdd }: EntryListProps) {
  const tiles = assets.filter((asset) => entrySound(asset) === undefined);
  const sounds = assets.flatMap((asset) => {
    const sound = entrySound(asset);
    return sound === undefined ? [] : [{ asset, sound }];
  });
  // A list of sounds alone takes its Add as a row under them, not a tile above them
  const addRow = onAdd !== undefined && tiles.length + groups.length === 0 && sounds.length > 0;
  return (
    <>
      {tiles.length + groups.length === 0 && (onAdd === undefined || addRow) ? null : (
        <ul className={cx('grid', TILE_GRIDS[shape])}>
          {groups.map((group) => (
            <li key={group.root.id}>
              <GroupCard
                group={group}
                shape={shape}
                lead={lists.leadOf(group.cover, entryCover(group.cover) ?? group.cover.media[0])}
                onOpen={() => {
                  lists.onOpenGroup(group);
                }}
                onShow={lists.onShow}
              />
            </li>
          ))}
          {tiles.map((asset) => (
            <li key={asset.id}>
              <AssetCard
                asset={asset}
                shape={shape}
                lead={lists.leadOf(asset, entryCover(asset) ?? asset.media[0])}
                mark={markOf?.(asset) ?? null}
                onOpen={() => {
                  lists.onView(asset);
                }}
                onShow={lists.onShow}
              />
            </li>
          ))}
          {onAdd === undefined ? null : (
            <li>
              <AddTile shape={shape} onAdd={onAdd} />
            </li>
          )}
        </ul>
      )}
      {sounds.length === 0 ? null : (
        <ul className={cx((tiles.length + groups.length > 0 || (onAdd !== undefined && !addRow)) && 'mt-3')}>
          {sounds.map(({ asset, sound }) => (
            <li key={asset.id}>
              <SoundRow
                media={sound}
                name={asset.name}
                tag={asset.tag === null || asset.tag === '' ? null : tagText(asset.tag)}
                mark={markOf?.(asset) ?? null}
                lead={lists.leadOf(asset, sound)}
                onOpen={() => {
                  lists.onView(asset, sound);
                }}
                onShow={lists.onShow}
                onPlay={lists.onPlay}
                onStale={lists.onStale}
              />
            </li>
          ))}
        </ul>
      )}
      {addRow ? (
        <button
          type="button"
          className="library-add mt-2 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs text-faint transition-colors hover:text-fg"
          onClick={onAdd}
        >
          <Plus className="size-3.5" aria-hidden="true" />
          Add
        </button>
      ) : null}
    </>
  );
}

/** Props of {@link AddTile}. */
interface AddTileProps {
  /** The shape of the tiles beside it. */
  shape: TileShape;
  /** Opens the form that adds an entry. */
  onAdd: () => void;
}

/**
 * Renders the dashed tile at the end of a section's tiles that opens the form adding an entry to it.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function AddTile({ shape, onAdd }: AddTileProps) {
  return (
    <button type="button" className="group block w-full min-w-0 text-left" onClick={onAdd}>
      <span
        className={cx(
          'library-add grid place-items-center text-faint transition-colors group-hover:text-fg',
          thumbShape(shape),
        )}
      >
        <span className="flex flex-col items-center gap-1 text-xs">
          <Plus className="size-4" aria-hidden="true" />
          {shape === 'round' ? null : 'Add'}
        </span>
      </span>
      {shape === 'round' ? (
        <span className="mt-1.5 block text-center text-[0.8125rem] leading-tight text-faint">Add</span>
      ) : null}
    </button>
  );
}

/** Props of {@link ProjectPanel}. */
interface ProjectPanelProps {
  /** The identifier the tabs control. */
  id: string;
  /** The project's sections, in order. */
  sections: readonly string[];
  /** The project's view of its library. */
  view: ProjectView;
  /** What a press does. */
  lists: EntryHandlers;
  /** Opens a section's own tab, with everything of it. */
  onSeeAll: (section: string) => void;
  /** Opens the form that adds an entry, on a section. */
  onAdd: (section: string) => void;
}

/**
 * Renders what the project is built from, a block for each section (`sectionBlocks`): the art
 * style, the characters, the places, then every other section, each with its icon, name, and
 * count, See all, which opens its tab, and its tiles ending in a dashed Add tile; at the end the
 * proposals, folded until opened.
 *
 * @param props The component's props.
 * @returns The tab's body.
 */
function ProjectPanel({ id, sections, view, lists, onSeeAll, onAdd }: ProjectPanelProps) {
  const [proposalsOpen, setProposalsOpen] = useState(false);
  const proposalsId = useId();
  const blocks = sectionBlocks(sections, view);
  return (
    <div id={id} role="tabpanel" aria-label="All" className="mt-1">
      {blocks.map((block) => {
        const Icon = ROLE_ICONS[block.role];
        return (
          <section key={block.section} aria-label={block.section} className="border-b border-line py-3">
            <div className="mb-2 flex items-center gap-2">
              <Icon className="size-4 flex-none text-muted" aria-hidden="true" />
              <h4 className="min-w-0 truncate text-sm font-semibold">{block.section}</h4>
              <span className="rounded-md bg-ink-800 px-1.5 text-[0.6875rem] text-muted tabular-nums">
                {block.assets.length + block.groups.length}
              </span>
              <button
                type="button"
                className="ml-auto flex-none rounded-sm text-xs text-muted transition-colors hover:text-fg"
                aria-label={`See all of ${block.section}`}
                onClick={() => {
                  onSeeAll(block.section);
                }}
              >
                See all
              </button>
            </div>
            <EntryList
              assets={block.assets}
              groups={block.groups}
              lists={lists}
              shape={shapeOf(block.role)}
              onAdd={() => {
                onAdd(block.section);
              }}
            />
          </section>
        );
      })}
      {view.proposalCount === 0 ? null : (
        <section aria-label="Proposals" className="pt-3">
          <h4 className="fold-title">
            <button
              type="button"
              className="fold-head"
              aria-expanded={proposalsOpen}
              aria-controls={proposalsId}
              onClick={() => {
                setProposalsOpen(!proposalsOpen);
              }}
            >
              <span className="text-muted">Proposals</span>
              <span className="tabular-nums">{view.proposalCount}</span>
              <ChevronDown className="fold-arrow" aria-hidden="true" />
            </button>
          </h4>
          {proposalsOpen ? (
            <div id={proposalsId} className="mt-2 grid grid-cols-1 gap-4">
              <p className="text-xs text-faint">The options not chosen, and the archive. Open one to approve it.</p>
              {view.proposals.map((entries) => (
                <section key={entries.section} aria-label={`${entries.section}, proposals`}>
                  <ShelfHeading label={entries.section} count={entries.assets.length + entries.groups.length} />
                  <EntryList
                    assets={entries.assets}
                    groups={entries.groups}
                    lists={lists}
                    shape={shapeOf(sectionRole(entries.section))}
                  />
                </section>
              ))}
            </div>
          ) : null}
        </section>
      )}
    </div>
  );
}

/** Props of {@link SectionTabs}. */
interface SectionTabsProps {
  /** The sections. */
  sections: string[];
  /** The tab shown: a section, {@link PROJECT_TAB} (All), or {@link PROCESS_TAB}. */
  selected: string;
  /** The element the tabs control. */
  panelId: string;
  /** Shows a tab. */
  onSelect: (tab: string) => void;
  /** Adds a section. */
  onAddSection: (name: string) => Promise<void>;
  /** Whether the form that adds an entry is open. */
  adding: boolean;
  /** Opens or closes that form. */
  onAdding: (adding: boolean) => void;
}

/**
 * Lets a row that overflows sideways be scrolled every way a person reaches for: a touch's swipe
 * and a trackpad's sideways swipe as the browser does, a mouse wheel turned over it, a mouse
 * dragged along it (a drag is no press of the tab it started on), and the arrow keys, which move
 * between its buttons. The button chosen is scrolled into view whenever it changes.
 *
 * @param row The row.
 * @param chosen What is chosen, whose button carries `aria-selected`.
 * @returns What the row's buttons take: whether a press ends a drag, and the arrow keys' handler.
 */
function useSideScroll(
  row: RefObject<HTMLDivElement | null>,
  chosen: string,
): { dragged: () => boolean; onKeyDown: (event: KeyboardEvent<HTMLDivElement>) => void } {
  const drag = useRef<{ x: number; left: number; moved: boolean } | null>(null);
  const wasDrag = useRef(false);
  useEffect(() => {
    const element = row.current;
    if (element === null) {
      return;
    }
    /** Turns a wheel's turn over the row into the row's scroll, where it can go that way. */
    const wheel = (event: WheelEvent): void => {
      const room = element.scrollWidth - element.clientWidth;
      if (room <= 0 || Math.abs(event.deltaX) >= Math.abs(event.deltaY)) {
        return;
      }
      const next = Math.min(room, Math.max(0, element.scrollLeft + event.deltaY));
      if (next !== element.scrollLeft) {
        element.scrollLeft = next;
        event.preventDefault();
      }
    };
    /** Starts following a mouse pressed on the row. */
    const down = (event: PointerEvent): void => {
      if (event.pointerType === 'mouse' && event.button === 0) {
        drag.current = { x: event.clientX, left: element.scrollLeft, moved: false };
      }
    };
    /** Scrolls the row along with the mouse, once it has moved enough to be a drag. */
    const move = (event: PointerEvent): void => {
      const at = drag.current;
      if (at === null) {
        return;
      }
      const by = event.clientX - at.x;
      if (Math.abs(by) > 4) {
        at.moved = true;
      }
      if (at.moved) {
        element.scrollLeft = at.left - by;
      }
    };
    /** Ends a drag, remembering it was one so the press it ends on chooses nothing. */
    const up = (): void => {
      wasDrag.current = drag.current?.moved === true;
      drag.current = null;
    };
    element.addEventListener('wheel', wheel, { passive: false });
    element.addEventListener('pointerdown', down);
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
    return () => {
      element.removeEventListener('wheel', wheel);
      element.removeEventListener('pointerdown', down);
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', up);
    };
  }, [row]);
  useEffect(() => {
    row.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }, [row, chosen]);
  return {
    dragged: () => {
      const was = wasDrag.current;
      wasDrag.current = false;
      return was;
    },
    onKeyDown: (event) => {
      if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') {
        return;
      }
      const buttons = [...(row.current?.querySelectorAll<HTMLButtonElement>('[role="tab"]') ?? [])];
      const at = buttons.findIndex((button) => button === document.activeElement);
      const next = buttons[at + (event.key === 'ArrowRight' ? 1 : -1)];
      if (at >= 0 && next !== undefined) {
        event.preventDefault();
        next.focus();
        next.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      }
    },
  };
}

/**
 * Renders the library's tabs on one row that scrolls sideways and never wraps: All, the stacked
 * view of what the project is built from, then the project's sections, then Process, each a small
 * icon and its word, the one shown on a soft pill. After the row come the control that adds a
 * section and the upload button that opens the form adding an entry.
 *
 * @param props The component's props.
 * @returns The tabs.
 */
function SectionTabs({ sections, selected, panelId, onSelect, onAddSection, adding, onAdding }: SectionTabsProps) {
  const row = useRef<HTMLDivElement>(null);
  const side = useSideScroll(row, selected);
  const [naming, setNaming] = useState(false);
  const [name, setName] = useState('');
  const [error, setError] = useState<unknown>(null);

  /**
   * Adds the section named.
   *
   * @param event The form's submission.
   */
  async function add(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setError(null);
    try {
      await onAddSection(name);
      setName('');
      setNaming(false);
    } catch (failure) {
      setError(failure);
    }
  }

  const tabs: { id: string; label: string; icon: LucideIcon }[] = [
    { id: PROJECT_TAB, label: 'All', icon: Shapes },
    ...sections.map((section) => ({ id: section, label: section, icon: ROLE_ICONS[sectionRole(section)] })),
    { id: PROCESS_TAB, label: 'Process', icon: History },
  ];
  return (
    <div>
      <div className="flex items-center gap-1">
        <div
          ref={row}
          className="library-tabs flex min-w-0 flex-1 items-center gap-1"
          role="tablist"
          aria-label="Library"
          onKeyDown={side.onKeyDown}
        >
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              className="flex flex-none items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs whitespace-nowrap text-faint transition-colors hover:text-muted aria-selected:bg-ink-800 aria-selected:text-fg"
              aria-selected={selected === tab.id}
              aria-controls={panelId}
              onClick={() => {
                if (!side.dragged()) {
                  onSelect(tab.id);
                }
              }}
            >
              <tab.icon className="size-3.5 flex-none" aria-hidden="true" />
              {tab.label}
            </button>
          ))}
        </div>
        <div className="flex flex-none items-center gap-1">
          {naming ? (
            <form
              className="flex items-center"
              onSubmit={(event) => {
                void add(event);
              }}
            >
              <input
                className="field field-sm h-6 w-32 px-2 text-xs"
                aria-label="New section"
                placeholder="Section name"
                maxLength={60}
                value={name}
                autoFocus
                onChange={(event) => {
                  setName(event.target.value);
                }}
                onKeyDown={(event) => {
                  if (event.key === 'Escape') {
                    setNaming(false);
                  }
                }}
              />
            </form>
          ) : (
            <button
              type="button"
              className="icon-btn size-6"
              aria-label="Add a section"
              title="Add a section"
              onClick={() => {
                setNaming(true);
              }}
            >
              <Plus className="size-3.5" aria-hidden="true" />
            </button>
          )}
        </div>
        <button
          type="button"
          className="icon-btn icon-btn-sm"
          aria-label="Add to the library"
          title="Add to the library"
          aria-pressed={adding}
          onClick={() => {
            onAdding(!adding);
          }}
        >
          <Upload aria-hidden="true" />
        </button>
      </div>
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link ProcessGrid}. */
interface ProcessGridProps {
  /** The identifier the tabs control. */
  id: string;
  /** The files, newest first. */
  entries: ProcessEntry[];
  /** Opens a file in the dialog. */
  onView: (entry: ProcessEntry) => void;
  /** Leads to where a file appeared in the conversation. */
  onShow: (lead: Lead) => void;
  /** Reports that a file failed to load, as an expired address does. */
  onStale: () => void;
  /** Reports a sound starting, so the one playing pauses. */
  onPlay: (audio: HTMLAudioElement) => void;
}

/**
 * Renders what the session showed, newest first: the pictures and videos as squares, then the
 * sounds as rows that play.
 *
 * @param props The component's props.
 * @returns The grid, or a line saying what will gather here.
 */
function ProcessGrid({ id, entries, onView, onShow, onStale, onPlay }: ProcessGridProps) {
  if (entries.length === 0) {
    return (
      <p id={id} role="tabpanel" className="mt-3 text-sm text-faint">
        Nothing yet. Every picture, video, and sound the agent shows while it works gathers here by itself, newest
        first.
      </p>
    );
  }
  const tiles = entries.filter((entry) => entry.media.kind !== 'audio');
  const sounds = entries.filter((entry) => entry.media.kind === 'audio');
  return (
    <div id={id} role="tabpanel" aria-label="Process" className="mt-3">
      {tiles.length === 0 ? null : (
        <ul className="grid grid-cols-2 gap-x-3 gap-y-4 @[30rem]:grid-cols-3">
          {tiles.map((entry) => (
            <li key={entry.key}>
              <ProcessTile
                entry={entry}
                onView={() => {
                  onView(entry);
                }}
                onShow={onShow}
                onStale={onStale}
              />
            </li>
          ))}
        </ul>
      )}
      {sounds.length === 0 ? null : (
        <ul className={cx(tiles.length > 0 && 'mt-3')}>
          {sounds.map((entry) => (
            <li key={entry.key}>
              <SoundRow
                media={entry.media}
                name={entry.media.name ?? entry.caption}
                tag={null}
                lead={{ itemKey: entry.itemKey, agentId: entry.agentId }}
                onOpen={() => {
                  onView(entry);
                }}
                onShow={onShow}
                onPlay={onPlay}
                onStale={onStale}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Props of {@link ProcessTile}. */
interface ProcessTileProps {
  /** The file, and where it appeared. */
  entry: ProcessEntry;
  /** Opens it in the dialog. */
  onView: () => void;
  /** Leads to where it appeared in the conversation. */
  onShow: (lead: Lead) => void;
  /** Reports that it failed to load. */
  onStale: () => void;
}

/**
 * Renders one picture or video the session showed, as a tile that opens it large, with the quiet
 * icon at its corner that leads back to the conversation.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function ProcessTile({ entry, onView, onShow, onStale }: ProcessTileProps) {
  const { media, caption } = entry;
  // The addresses that failed, the file's and its picture's apart: each is tried again once the
  // log returns another for it, and a video whose picture failed is still drawn by the video.
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const [failedPicture, setFailedPicture] = useState<string | null>(null);
  const fail = (): void => {
    setFailedUrl(media.url);
    onStale();
  };
  const gone = failedUrl === media.url;
  const name = media.name ?? caption;
  const small = filePicture(media);
  const picture = small !== failedPicture ? small : media.kind === 'image' && small !== media.url ? media.url : null;
  return (
    <div className="library-item">
      <button type="button" className="group block w-full min-w-0 rounded-lg text-left" onClick={onView}>
        <span className="asset-thumb block rounded-lg transition-opacity group-hover:opacity-85">
          {gone ? (
            <span className="absolute inset-0 grid place-items-center text-faint">
              <ImageOff className="size-5" aria-label="No longer available here" />
            </span>
          ) : picture !== null ? (
            <img
              src={picture}
              alt=""
              loading="lazy"
              decoding="async"
              onError={() => {
                if (picture === small && picture !== media.url) {
                  setFailedPicture(picture);
                  onStale();
                } else {
                  fail();
                }
              }}
            />
          ) : (
            <VideoStill src={media.url} onError={fail} />
          )}
          {media.kind === 'video' && !gone ? (
            <span className="preview-badge bottom-1.5 left-1.5 px-1">
              <Play className="size-2.5 fill-current" aria-hidden="true" />
            </span>
          ) : null}
        </span>
        <span className="mt-1.5 block truncate text-[0.8125rem] leading-tight">{caption}</span>
        {gone ? <span className="mt-0.5 block text-[0.6875rem] text-faint">No longer available here</span> : null}
      </button>
      <LeadButton lead={{ itemKey: entry.itemKey, agentId: entry.agentId }} name={name} onShow={onShow} />
    </div>
  );
}

/** Props of {@link LeadButton}. */
interface LeadButtonProps {
  /** The entry of the conversation that showed the file, or `null` where none is known. */
  lead: Lead | null;
  /** What the file is called, for the button's name. */
  name: string;
  /** Leads there. */
  onShow: (lead: Lead) => void;
  /** Whether the button ends a sound's row rather than sitting over a picture's corner. */
  inline?: boolean;
}

/**
 * Renders the quiet icon on a library item that leads to the entry of the conversation that showed
 * it, shown while the pointer or the keyboard is on the item (`.library-lead` in `studio.css`).
 *
 * @param props The component's props.
 * @returns The button, or nothing where no entry is known.
 */
function LeadButton({ lead, name, onShow, inline = false }: LeadButtonProps) {
  if (lead === null) {
    return null;
  }
  return (
    <button
      type="button"
      className={cx('library-lead icon-btn', !inline && 'library-lead-corner')}
      aria-label={`Show ${name} in conversation`}
      title="Show in conversation"
      onClick={() => {
        onShow(lead);
      }}
    >
      <MessageSquare aria-hidden="true" />
    </button>
  );
}

/** Props of {@link SoundRow}. */
interface SoundRowProps {
  /** The sound. */
  media: Media;
  /** What the row is called: the entry's name, or what showed the sound. */
  name: string;
  /** The entry's tag as written, or `null` for none. */
  tag: string | null;
  /** A few words after the name, such as that it is a proposal, or `null` for none. */
  mark?: string | null;
  /** The entry of the conversation that showed the sound, or `null` where none is known. */
  lead: Lead | null;
  /** Opens the sound in the dialog. */
  onOpen: () => void;
  /** Leads to where the sound appeared in the conversation. */
  onShow: (lead: Lead) => void;
  /** Reports the sound starting, so the one playing pauses. */
  onPlay: (audio: HTMLAudioElement) => void;
  /** Reports that the sound failed to load, as an expired address does. */
  onStale: () => void;
}

/**
 * Renders a sound as one row: a round play button, the name that opens it, its tag, how long it
 * plays, and a thin line of how far it has played.
 *
 * The `audio` element reads nothing before play is pressed (`preload="none"`), so a library of
 * dozens of sounds costs nothing to draw, and its length shows once playing has read it. An
 * address that fails asks for the log to be read again; a new address resets the element, and
 * the same one is loaded afresh on the next press, so pressing play again tries once more. One
 * about to lapse is signed afresh as the pointer or keyboard focus reaches the row, or as play is
 * pressed (`useLiveSource`), and plays from that.
 *
 * @param props The component's props.
 * @returns The row.
 */
function SoundRow({ media, name, tag, mark = null, lead, onOpen, onShow, onPlay, onStale }: SoundRowProps) {
  const element = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [length, setLength] = useState(0);
  const [failed, setFailed] = useState<string | null>(null);
  const live = useLiveSource(media.url);

  /** Plays the sound, or pauses it. */
  function toggle(): void {
    const audio = element.current;
    if (audio === null) {
      return;
    }
    if (!audio.paused) {
      audio.pause();
      return;
    }
    if (audio.error !== null) {
      audio.load();
    }
    // A refused start (the address failed) is the element's error, which the row handles.
    audio.play().catch(() => undefined);
  }

  return (
    <div
      className="library-item relative flex min-h-9 items-center gap-2.5 py-1"
      onPointerEnter={() => {
        live.warm(element.current);
      }}
      onFocus={() => {
        live.warm(element.current);
      }}
    >
      <button
        type="button"
        className="grid size-7 flex-none place-items-center rounded-full bg-white/[0.07] text-fg transition-colors hover:bg-white/[0.13]"
        aria-label={playing ? `Pause ${name}` : `Play ${name}`}
        onClick={toggle}
      >
        {playing ? (
          <Pause className="size-3 fill-current" aria-hidden="true" />
        ) : (
          <Play className="ml-px size-3 fill-current" aria-hidden="true" />
        )}
      </button>
      <button
        type="button"
        className="flex min-w-0 flex-1 items-baseline gap-2 rounded-sm text-left text-[0.8125rem] leading-tight hover:text-fg"
        onClick={onOpen}
      >
        <span className="truncate">{name}</span>
        {tag === null ? null : <span className="mono truncate text-[0.6875rem] text-faint">{tag}</span>}
        {mark === null ? null : <span className="flex-none text-[0.6875rem] text-faint">{mark}</span>}
      </button>
      {failed === media.url ? (
        <span className="text-[0.6875rem] text-faint">Could not play</span>
      ) : length > 0 ? (
        <span className="text-[0.6875rem] text-faint tabular-nums">{clock(length * 1000)}</span>
      ) : null}
      <LeadButton lead={lead} name={name} onShow={onShow} inline />
      {time > 0 && length > 0 ? (
        <span className="absolute right-0 bottom-0 left-9.5 h-px bg-line" aria-hidden="true">
          <span className="block h-full bg-muted" style={{ width: `${Math.min(100, (time / length) * 100)}%` }} />
        </span>
      ) : null}
      <audio
        ref={element}
        src={live.src}
        preload="none"
        onPlay={(event) => {
          live.renewIfLapsing(event.currentTarget);
          setPlaying(true);
          setFailed(null);
          onPlay(event.currentTarget);
        }}
        onWaiting={(event) => {
          live.renewIfLapsing(event.currentTarget);
        }}
        onPause={() => {
          setPlaying(false);
        }}
        onLoadedMetadata={(event) => {
          const audio = event.currentTarget;
          if (Number.isFinite(audio.duration)) {
            setLength(audio.duration);
          }
          live.resume(audio)?.catch(() => {
            setPlaying(false);
          });
        }}
        onTimeUpdate={(event) => {
          setTime(event.currentTarget.currentTime);
        }}
        onEnded={() => {
          setTime(0);
        }}
        onError={() => {
          if (live.renewing()) {
            return;
          }
          setPlaying(false);
          setFailed(media.url);
          onStale();
        }}
      />
    </div>
  );
}

/** Props of {@link AssetCard}. */
interface AssetCardProps {
  /** The asset. */
  asset: Asset;
  /** The entry of the conversation that showed its picture, or `null` where none is known. */
  lead: Lead | null;
  /** A few words under its name, such as that it is a proposal, or `null` for none. */
  mark?: string | null;
  /** The shape of its picture, by what its section is. */
  shape?: TileShape;
  /** Opens it in the dialog, or its detail where it has no file. */
  onOpen: () => void;
  /** Leads to where its picture showed in the conversation. */
  onShow: (lead: Lead) => void;
}

/**
 * Renders one asset of the grid, with the quiet icon at its corner that leads to the conversation:
 * its picture in its section's shape, its name under it, and its tag under that but on a face,
 * which goes by its name alone.
 *
 * @param props The component's props.
 * @returns The card.
 */
function AssetCard({ asset, lead, mark = null, shape = 'square', onOpen, onShow }: AssetCardProps) {
  const round = shape === 'round';
  return (
    <div className="library-item">
      <button type="button" className="group block w-full min-w-0 rounded-lg text-left" onClick={onOpen}>
        <AssetThumb
          asset={asset}
          className={cx(thumbShape(shape), 'transition-opacity group-hover:opacity-85')}
          iconClassName="size-5"
          marked
        />
        <span className={cx('mt-1.5 block truncate text-[0.8125rem] leading-tight', round && 'text-center')}>
          {asset.name}
        </span>
        {round || asset.tag === null || asset.tag === '' ? null : (
          <span className="mono mt-0.5 block truncate text-[0.6875rem] text-faint">{tagText(asset.tag)}</span>
        )}
        {mark === null ? null : (
          <span className={cx('mt-0.5 block text-[0.6875rem] text-faint', round && 'text-center')}>{mark}</span>
        )}
      </button>
      <LeadButton lead={lead} name={asset.name} onShow={onShow} />
    </div>
  );
}

/** Props of {@link GroupCard}. */
interface GroupCardProps {
  /** The character or the place. */
  group: EntryGroup;
  /** The shape of its picture: a face for a character, a landscape for a place. */
  shape?: TileShape;
  /** The entry of the conversation that showed its picture, or `null` where none is known. */
  lead: Lead | null;
  /** Opens it with every picture of it. */
  onOpen: () => void;
  /** Leads to where its picture showed in the conversation. */
  onShow: (lead: Lead) => void;
}

/**
 * Renders a character or a place as one tile of the grid: its chosen picture, a character's as a
 * face in a circle and a place's as a landscape, how many files it holds at the picture's corner,
 * its name, and a place's tag.
 *
 * @param props The component's props.
 * @returns The card.
 */
function GroupCard({ group, shape = 'square', lead, onOpen, onShow }: GroupCardProps) {
  const { root, cover, files } = group;
  const round = shape === 'round';
  return (
    <div className="library-item">
      <button
        type="button"
        className="group block w-full min-w-0 rounded-lg text-left"
        aria-label={`${root.name}, ${countOf(files, 'file')}`}
        onClick={onOpen}
      >
        <span className="relative block">
          <AssetThumb
            asset={cover}
            className={cx(thumbShape(shape), 'transition-opacity group-hover:opacity-85')}
            iconClassName="size-5"
          />
          {files > 1 ? (
            <span
              className={cx(
                'preview-badge gap-1 px-1.5 text-[0.6875rem] tabular-nums',
                round ? 'right-0 bottom-0' : 'right-1.5 bottom-1.5',
              )}
            >
              <Images className="size-3" aria-hidden="true" />
              {files}
            </span>
          ) : null}
        </span>
        <span className={cx('mt-1.5 block truncate text-[0.8125rem] leading-tight', round && 'text-center')}>
          {root.name}
        </span>
        {round || root.tag === null || root.tag === '' ? null : (
          <span className="mono mt-0.5 block truncate text-[0.6875rem] text-faint">{tagText(root.tag)}</span>
        )}
      </button>
      <LeadButton lead={lead} name={root.name} onShow={onShow} />
    </div>
  );
}

/** Props of {@link FileView}. */
interface FileViewProps {
  /** The file. */
  media: Media;
  /** A name for it where the file carries none: the asset's. */
  label: string;
  /** Whether it is drawn large, in the media dialog, rather than in the panel's detail. */
  large?: boolean;
  /** The entry's files as the media viewer moves through them, where the picture opens among them. */
  set?: readonly ViewerItem[];
}

/**
 * Renders the file an asset's detail shows, its small picture first.
 *
 * A picture's small one is drawn at once at the frame's full size (the grid has most often put it
 * in the browser's cache already), and the file itself is laid over it, hidden until it has
 * loaded and then shown in one step, so the picture sharpens in place: the two have one shape and
 * the small one holds the frame's size, so nothing moves and nothing flickers. A document's first
 * page opens the document. A video, a sound, and a file without a small picture are drawn by
 * {@link MediaView}, which shows a video's small picture as its poster, a video in a box of the
 * clip's own shape as tall as the frame may be (`videoShape.ts`). Where either picture fails
 * to load (an address signed for an hour has expired), the view gives way to {@link MediaView},
 * which says the file is no longer available here until a fresh reading brings new addresses.
 *
 * @param props The component's props.
 * @returns The file's view.
 */
function FileView({ media, label, large = false, set }: FileViewProps) {
  const [loaded, setLoaded] = useState(false);
  const [broken, setBroken] = useState(false);
  const shape = useVideoShape(media.url);
  const name = media.name ?? label;
  const height = large ? 'max-h-[70dvh]' : 'max-h-80';
  const fail = (): void => {
    setBroken(true);
  };
  if (!broken && media.thumb_url !== undefined && media.kind === 'image') {
    return (
      <Viewable items={set ?? viewerItems([media], label)} index={set === undefined ? 0 : viewerIndex(set.map((item) => item.media), media)} className="relative block w-full">
        <img src={media.thumb_url} alt="" className={cx('block w-full object-contain', height)} onError={fail} />
        <img
          src={media.url}
          alt={name}
          decoding="async"
          className={cx('absolute inset-0 size-full object-contain', !loaded && 'opacity-0')}
          onLoad={() => {
            setLoaded(true);
          }}
          onError={fail}
        />
      </Viewable>
    );
  }
  if (!broken && media.thumb_url !== undefined && media.kind === 'file' && isPdf(media)) {
    return (
      <Viewable items={viewerItems([media], label)} className="block w-full">
        <img src={media.thumb_url} alt={`Open ${name}`} className={cx('block w-full object-contain', height)} onError={fail} />
      </Viewable>
    );
  }
  if (!broken && media.thumb_url !== undefined && media.kind === 'file') {
    return (
      <FileLink
        href={media.url}
        name={name}
        target="_blank"
        rel="noopener noreferrer"
        className="block"
        title={`Open ${name}`}
      >
        <img
          src={media.thumb_url}
          alt={`Open ${name}`}
          className={cx('block w-full object-contain', height)}
          onError={fail}
        />
      </FileLink>
    );
  }
  if (media.kind === 'video') {
    return (
      <div className={cx('video-fit mx-auto', large ? '[--video-tall:70dvh]' : '[--video-tall:20rem]')} style={shape.style}>
        <MediaView media={media} label={label} className="video-shape" onShape={shape.onShape} />
      </div>
    );
  }
  return <MediaView media={media} label={label} className={cx('w-full', height)} />;
}

/** Props of {@link MediaDialog}. */
interface MediaDialogProps {
  /** What is open, or `null` while nothing is. */
  viewing: Viewing | null;
  /** Closes the dialog. */
  onClose: () => void;
  /** Leads to the entry of the conversation that showed a file, closing the dialog. */
  onShow: (lead: Lead) => void;
  /** Opens a library entry's detail, closing the dialog. */
  onDetails: (assetId: string) => void;
  /** Reports that a file failed to load, as an expired address does. */
  onStale: () => void;
  /** The library entry of an identifier as it is now, which the dialog's status reads. */
  entryOf: (assetId: string) => Asset | undefined;
  /** What an entry is to the project. */
  standing: (asset: Asset) => Standing;
  /** Sets an entry's status. */
  onStatus: (assetId: string, status: AssetStatus) => Promise<Asset>;
  /** Opens a video entry in the Score Room, closing the dialog, or `null` where there is none. */
  onScore: ((assetId: string) => void) | null;
}

/**
 * Renders a library file large, over the page, in the studio's dialog (`components/Dialog.tsx`),
 * which keeps focus inside, closes on Escape and on a press outside, and gives focus back to the
 * item pressed.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function MediaDialog({ viewing, onClose, onShow, onDetails, onStale, entryOf, standing, onStatus, onScore }: MediaDialogProps) {
  const titleId = useId();
  const entry = viewing?.assetId === null || viewing === null ? undefined : entryOf(viewing.assetId);
  const status =
    entry === undefined ? null : (
      <StatusButton assetId={entry.id} included={inProject(entry, standing(entry))} onStatus={onStatus} />
    );
  const opened = viewing?.files[viewing.start];
  const shows = opened !== undefined && viewing !== null && viewerItem(opened, viewing.name) !== null;
  const items = useMemo(() => {
    if (viewing === null) {
      return [];
    }
    const { owners } = viewing;
    if (owners === undefined) {
      return viewerItems(viewing.files, viewing.name);
    }
    return viewing.files.flatMap((file, at) => viewerItem(file, owners[at]?.name ?? viewing.name) ?? []);
  }, [viewing]);
  if (shows) {
    const files = viewing.files;
    return (
      <MediaViewer
        items={items}
        start={viewerIndex(files, opened)}
        onClose={onClose}
        actions={(item) => {
          const at = files.findIndex((file) => file.url === item.url);
          const media = files[at];
          const lead = viewing.leads[at] ?? null;
          const owner = viewing.owners?.[at];
          const assetId = owner?.id ?? viewing.assetId;
          const itemEntry = owner === undefined ? entry : entryOf(owner.id);
          return (
            <>
              {itemEntry === undefined ? null : (
                <StatusButton
                  assetId={itemEntry.id}
                  included={inProject(itemEntry, standing(itemEntry))}
                  onStatus={onStatus}
                />
              )}
              {assetId === null || onScore === null || media?.kind !== 'video' ? null : (
                <button
                  type="button"
                  className="btn btn-quiet btn-sm h-8 px-2.5 text-xs"
                  title="Make music for this film in the Score Room"
                  onClick={() => {
                    onScore(assetId);
                  }}
                >
                  Score this film
                </button>
              )}
              {assetId === null ? null : (
                <button
                  type="button"
                  className="btn btn-quiet btn-sm h-8 px-2.5 text-xs"
                  onClick={() => {
                    onDetails(assetId);
                  }}
                >
                  Details
                </button>
              )}
              {lead === null ? null : (
                <button
                  type="button"
                  className="icon-btn viewer-icon"
                  aria-label="Show in conversation"
                  title="Show in conversation"
                  onClick={() => {
                    onShow(lead);
                  }}
                >
                  <MessageSquare aria-hidden="true" />
                </button>
              )}
              {media === undefined ? null : <MadeWithButton media={media} />}
            </>
          );
        }}
      />
    );
  }
  return (
    <Dialog open={viewing !== null} onClose={onClose} labelledBy={titleId} wide>
      {viewing === null ? null : (
        <MediaDialogBody
          viewing={viewing}
          titleId={titleId}
          onShow={onShow}
          onDetails={onDetails}
          onStale={onStale}
          status={status}
        />
      )}
    </Dialog>
  );
}

/** Props of {@link StatusButton}. */
interface StatusButtonProps {
  /** The entry it marks. */
  assetId: string;
  /** Whether the project is built from it now: the button moves it to the proposals, else approves it. */
  included: boolean;
  /** Sets its status. */
  onStatus: (assetId: string, status: AssetStatus) => Promise<Asset>;
}

/**
 * Renders the button that approves an entry for the project, or moves it to the proposals, and
 * says in a word where that could not be done.
 *
 * @param props The component's props.
 * @returns The button.
 */
function StatusButton({ assetId, included, onStatus }: StatusButtonProps) {
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  /** Sets the other status. */
  async function change(): Promise<void> {
    setBusy(true);
    setFailed(false);
    try {
      await onStatus(assetId, included ? 'proposed' : 'approved');
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <span className="flex items-center gap-2">
      <button
        type="button"
        className="btn btn-ghost btn-sm h-8 px-3 text-xs"
        disabled={busy}
        onClick={() => {
          void change();
        }}
      >
        {busy ? (
          <span className="spinner size-3" aria-hidden="true" />
        ) : included ? null : (
          <Check className="size-3.5" aria-hidden="true" />
        )}
        {included ? 'Move to proposals' : 'Approve'}
      </button>
      {failed ? <span className="text-xs text-bad">Could not change it. Try again.</span> : null}
    </span>
  );
}

/** Props of {@link MediaDialogBody}. */
interface MediaDialogBodyProps {
  /** What is open. */
  viewing: Viewing;
  /** The identifier of the dialog's title. */
  titleId: string;
  /** Leads to the entry of the conversation that showed a file. */
  onShow: (lead: Lead) => void;
  /** Opens a library entry's detail. */
  onDetails: (assetId: string) => void;
  /** Reports that a file failed to load. */
  onStale: () => void;
  /** The control that approves the entry or moves it to the proposals, or `null` for a file of no entry. */
  status: ReactNode;
}

/**
 * Renders what the media dialog holds: the name and tag, the file in its viewer, an entry's other
 * files to switch between, and its actions (the conversation entry that showed it, the entry's
 * detail, and downloading it). The dialog mounts it afresh each time it opens, so it opens on the
 * file pressed.
 *
 * @param props The component's props.
 * @returns The dialog's content.
 */
function MediaDialogBody({ viewing, titleId, onShow, onDetails, onStale, status }: MediaDialogBodyProps) {
  const [shown, setShown] = useState(viewing.start);
  const index = Math.min(shown, viewing.files.length - 1);
  const media = viewing.files[index];
  const lead = viewing.leads[index] ?? null;
  const { assetId } = viewing;
  return (
    <div>
      <h2 id={titleId} className="flex min-w-0 items-baseline gap-2 pr-10 text-sm font-semibold">
        <span className="truncate">{viewing.name}</span>
        {viewing.tag === null ? null : <span className="mono truncate text-xs font-normal text-faint">{viewing.tag}</span>}
      </h2>
      {media === undefined ? null : (
        // A file's load error does not bubble, so the frame listens for it on the way down
        <div className="mt-3 overflow-hidden rounded-lg bg-black/40" onErrorCapture={onStale}>
          <FileView key={media.url} media={media} label={viewing.name} large />
        </div>
      )}
      {viewing.files.length > 1 ? (
        <ul className="mt-2 flex gap-1.5 overflow-x-auto pb-1">
          {viewing.files.map((file, at) => (
            // Media are only added at the end, and two files may share an address.
            <li key={`${at}:${file.url}`}>
              <button
                type="button"
                className={cx('block size-12 rounded-md', at === index ? 'ring-1 ring-fg' : 'opacity-70 hover:opacity-100')}
                aria-label={`Show ${file.name ?? `${file.kind} ${at + 1}`}`}
                aria-pressed={at === index}
                onClick={() => {
                  setShown(at);
                }}
              >
                <MediaThumb media={file} className="size-full rounded-[inherit]" iconClassName="size-4" />
              </button>
            </li>
          ))}
        </ul>
      ) : null}
      <div className="mt-3 flex flex-wrap items-center justify-end gap-1">
        {assetId === null ? null : (
          <span className="mr-auto flex items-center gap-1">
            {status}
            <button
              type="button"
              className="btn btn-quiet btn-sm h-8 px-2.5 text-xs"
              onClick={() => {
                onDetails(assetId);
              }}
            >
              Details
            </button>
          </span>
        )}
        {lead === null ? null : (
          <button
            type="button"
            className="icon-btn icon-btn-sm"
            aria-label="Show in conversation"
            title="Show in conversation"
            onClick={() => {
              onShow(lead);
            }}
          >
            <MessageSquare aria-hidden="true" />
          </button>
        )}
        {media === undefined ? null : (
          <>
            <MadeWithButton media={media} />
            <FileLink download={media} className="icon-btn icon-btn-sm" aria-label="Download" title="Download">
              <Download aria-hidden="true" />
            </FileLink>
          </>
        )}
      </div>
    </div>
  );
}

/** Props of {@link GroupDialog}. */
interface GroupDialogProps {
  /** The character or the place open, or `null` while none is. */
  group: EntryGroup | null;
  /** Every entry of the library, for what later work names. */
  assets: readonly Asset[];
  /** Closes the dialog. */
  onClose: () => void;
  /** Opens its files in the media dialog over this one, every picture of the group a set, on the one pressed. */
  onView: (files: readonly GroupFile[], at: number) => void;
  /** Opens its main entry's detail, closing the dialog. */
  onDetails: (assetId: string) => void;
  /** Sets an entry's status. */
  onStatus: (assetId: string, status: AssetStatus) => Promise<Asset>;
}

/**
 * Renders a character or a place with every picture of it, laid out by what each is (its sheet or
 * plates, portrait, expressions, looks, costumes, references, and the options not chosen;
 * `groupShelves`), each opening the media viewer over this one on every picture of the group as
 * one set, so the arrows move through the group; closing it returns here.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function GroupDialog({ group, assets, onClose, onView, onDetails, onStatus }: GroupDialogProps) {
  const titleId = useId();
  const places = group !== null && sectionRole(group.root.section) === 'places';
  const shelves = useMemo(() => (group === null ? [] : groupShelves(group, assets, places)), [group, assets, places]);
  const every = useMemo(() => shelves.flatMap((shelf) => shelf.files), [shelves]);
  return (
    <Dialog open={group !== null} onClose={onClose} labelledBy={titleId} wide>
      {group === null ? null : (
        <div>
          <h2 id={titleId} className="flex min-w-0 items-baseline gap-2 pr-10 text-sm font-semibold">
            <span className="truncate">{group.root.name}</span>
            {group.root.tag === null || group.root.tag === '' ? null : (
              <span className="mono truncate text-xs font-normal text-faint">{tagText(group.root.tag)}</span>
            )}
          </h2>
          {group.root.description === null || group.root.description === '' ? null : (
            <div className="mt-1.5 text-[0.8125rem] leading-relaxed text-muted">
              <Prose text={group.root.description} />
            </div>
          )}
          <div className="mt-4 grid grid-cols-1 gap-4">
            {shelves.map((shelf) => (
              <section key={shelf.label} aria-label={shelf.label}>
                <ShelfHeading label={shelf.label} count={shelf.files.length} />
                <ul className="grid grid-cols-3 gap-2 sm:grid-cols-5">
                  {shelf.files.map(({ asset, media }, at) => (
                    // Media are only added at the end, and two files may share an address.
                    <li key={`${asset.id}:${String(at)}:${media.url}`}>
                      <button
                        type="button"
                        className="group block w-full min-w-0 rounded-lg text-left"
                        aria-label={`Open ${asset.name}`}
                        onClick={() => {
                          onView(every, Math.max(0, every.findIndex((file) => file.asset === asset && file.media === media)));
                        }}
                      >
                        <MediaThumb
                          media={media}
                          className="aspect-square rounded-lg transition-opacity group-hover:opacity-85"
                          iconClassName="size-5"
                        />
                        <span className="mt-1 block truncate text-[0.6875rem] leading-tight text-muted">{asset.name}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-1">
            <StatusButton assetId={group.root.id} included={group.standing === 'approved'} onStatus={onStatus} />
            <button
              type="button"
              className="btn btn-quiet btn-sm h-8 px-2.5 text-xs"
              onClick={() => {
                onDetails(group.root.id);
              }}
            >
              Details
            </button>
          </div>
        </div>
      )}
    </Dialog>
  );
}

/** Props of {@link AssetDetail}. */
interface AssetDetailProps {
  /** The asset. */
  asset: Asset;
  /** Goes back to the grid. */
  onBack: () => void;
  /** Uploads a file to it. */
  onUpload: (file: File) => Promise<Asset>;
  /** Deletes it. */
  onDelete: () => Promise<void>;
  /** Reports that one of its files failed to load, as an expired address does. */
  onStale: () => void;
  /** Whether the project is built from it now. */
  included: boolean;
  /** Sets its status. */
  onStatus: (assetId: string, status: AssetStatus) => Promise<Asset>;
}

/**
 * Renders an asset's detail: its media, description, and metadata, and the control that approves it
 * or moves it to the proposals.
 *
 * An asset opened from far down the grid would open scrolled past its top, so the detail brings
 * its first line into view as it opens, and leaves the column where it is when that line shows.
 * An entry that holds the person's own voice keeps its record under `voice` in its metadata
 * (`voices.py` in the control plane), and deleting the entry deletes that voice at its service, so
 * the confirmation says so. A character's `voice`, a line of words describing it, is no such record.
 * Where the voice cannot be deleted yet the control plane refuses with a reason and keeps the entry,
 * which the notice shows while the entry stays.
 *
 * @param props The component's props.
 * @returns The detail.
 */
function AssetDetail({ asset, onBack, onUpload, onDelete, onStale, included, onStatus }: AssetDetailProps) {
  const [shown, setShown] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const fileId = useId();
  const top = useRef<HTMLButtonElement>(null);
  const media = asset.media[Math.min(shown, asset.media.length - 1)];
  useEffect(() => {
    top.current?.scrollIntoView({ block: 'nearest' });
  }, [asset.id]);
  const metadata = detailRows(asset.metadata);
  const holdsVoice = isRecord(asset.metadata?.voice);

  /**
   * Uploads the files chosen, one after another.
   *
   * @param files The files.
   */
  async function upload(files: FileList | null): Promise<void> {
    if (files === null || files.length === 0) {
      return;
    }
    setUploading(true);
    setError(null);
    try {
      for (const file of files) {
        await onUpload(file);
      }
      setShown(asset.media.length);
    } catch (failure) {
      setError(failure);
    } finally {
      setUploading(false);
    }
  }

  /** Deletes the asset. */
  async function remove(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onDelete();
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <div>
      <button ref={top} type="button" className="btn btn-quiet btn-sm -ml-2 h-7 px-2 text-xs" onClick={onBack}>
        <ArrowLeft className="size-3.5" aria-hidden="true" />
        {asset.section}
      </button>
      <div className="mt-2 flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <h3 className="text-base leading-tight font-semibold">{asset.name}</h3>
          {asset.tag === null || asset.tag === '' ? null : (
            <span className="mono mt-0.5 block text-xs text-faint">{tagText(asset.tag)}</span>
          )}
        </div>
      </div>

      <div className="mt-3">
        {media === undefined ? (
          <label
            htmlFor={fileId}
            className="grid aspect-video place-items-center rounded-lg bg-white/[0.03] text-center text-xs text-faint transition-colors hover:text-muted"
          >
            <span>
              <ImagePlus className="mx-auto mb-1.5 size-5" aria-hidden="true" />
              Upload a reference
            </span>
          </label>
        ) : (
          // A file's load error does not bubble, so the frame listens for it on the way down
          <div className="overflow-hidden rounded-lg bg-black/40" onErrorCapture={onStale}>
            <FileView key={media.url} media={media} label={asset.name} set={viewerItems(asset.media, asset.name)} />
          </div>
        )}
        {asset.media.length > 1 ? (
          <ul className="mt-2 flex gap-1.5 overflow-x-auto pb-1">
            {asset.media.map((file, index) => (
              // Media are only added at the end, and two files may share an address.
              <li key={`${index}:${file.url}`}>
                <button
                  type="button"
                  className={cx('block size-12 rounded-md', index === shown ? 'ring-1 ring-fg' : 'opacity-70 hover:opacity-100')}
                  aria-label={`Show ${file.name ?? `${file.kind} ${index + 1}`}`}
                  aria-pressed={index === shown}
                  onClick={() => {
                    setShown(index);
                  }}
                >
                  <MediaThumb media={file} className="size-full rounded-[inherit]" iconClassName="size-4" />
                </button>
              </li>
            ))}
          </ul>
        ) : null}
      </div>

      {asset.description === null || asset.description === '' ? null : (
        <div className="mt-4">
          <Prose text={asset.description} />
        </div>
      )}

      {metadata.length === 0 ? null : (
        <dl className="mt-4 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-xs">
          {metadata.map(([key, value]) => (
            <div key={key} className="contents">
              <dt className="text-faint">{key}</dt>
              <dd className="break-words text-muted">{value}</dd>
            </div>
          ))}
        </dl>
      )}

      <p className="mt-3 text-[0.6875rem] text-faint">Updated {shortDateTime(asset.updated_at)}</p>

      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <label
          htmlFor={fileId}
          className={cx('btn btn-ghost btn-sm h-8 px-3 text-xs', uploading && 'pointer-events-none opacity-60')}
        >
          {uploading ? (
            <span className="spinner size-3.5" aria-hidden="true" />
          ) : (
            <Upload className="size-3.5" aria-hidden="true" />
          )}
          {uploading ? 'Uploading…' : 'Upload media'}
        </label>
        <StatusButton assetId={asset.id} included={included} onStatus={onStatus} />
        <input
          id={fileId}
          type="file"
          className="sr-only"
          accept={MEDIA_ACCEPT}
          multiple
          disabled={uploading}
          onChange={(event) => {
            void upload(event.target.files);
            event.target.value = '';
          }}
        />
        <span className="ml-auto">
          {confirming ? (
            <span className="flex items-center gap-1">
              <button
                type="button"
                className="btn btn-danger btn-sm h-8 px-3 text-xs"
                disabled={busy}
                onClick={() => {
                  void remove();
                }}
              >
                {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
                Delete
              </button>
              <button
                type="button"
                className="btn btn-quiet btn-sm h-8 px-2.5 text-xs"
                onClick={() => {
                  setConfirming(false);
                }}
              >
                Keep
              </button>
            </span>
          ) : (
            <button
              type="button"
              className="icon-btn"
              aria-label={`Delete ${asset.name}`}
              title="Delete"
              onClick={() => {
                setConfirming(true);
              }}
            >
              <Trash2 aria-hidden="true" />
            </button>
          )}
        </span>
      </div>
      {confirming && holdsVoice ? <p className="mt-2 text-right text-xs text-muted">This also deletes your voice.</p> : null}
    </div>
  );
}

/** The section choice that asks for a new section's name. */
const NEW_SECTION = '\u0000new';

/** Props of {@link AddAsset}. */
interface AddAssetProps {
  /** The existing sections. */
  sections: string[];
  /** The section chosen at first. */
  initialSection: string;
  /** Closes the form. */
  onCancel: () => void;
  /** Adds the asset, with its first file when one is chosen. */
  onCreate: (asset: NewAsset, file: File | null) => Promise<void>;
}

/**
 * Renders the form that adds an asset.
 *
 * @param props The component's props.
 * @returns The form.
 */
function AddAsset({ sections, initialSection, onCancel, onCreate }: AddAssetProps) {
  const ids = {
    section: useId(),
    newSection: useId(),
    name: useId(),
    tag: useId(),
    description: useId(),
    file: useId(),
  };
  const [section, setSection] = useState(initialSection === '' ? NEW_SECTION : initialSection);
  const [newSection, setNewSection] = useState('');
  const [name, setName] = useState('');
  const [tag, setTag] = useState('');
  const [description, setDescription] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const suggestedTag = normalizeTag(name);

  /**
   * Adds the asset.
   *
   * @param event The form's submission.
   */
  async function submit(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const chosen = section === NEW_SECTION ? newSection.trim() : section;
    const finalTag = normalizeTag(tag) || suggestedTag;
    setBusy(true);
    setError(null);
    try {
      await onCreate(
        {
          section: chosen,
          name: name.trim(),
          ...(finalTag === '' ? {} : { tag: finalTag }),
          ...(description.trim() === '' ? {} : { description: description.trim() }),
        },
        file,
      );
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <form
      className="mt-3 grid grid-cols-1 gap-2.5 border-b border-line pb-4"
      onSubmit={(event) => {
        void submit(event);
      }}
    >
      <p className="text-sm font-semibold">Add to the library</p>
      <div className="grid grid-cols-2 gap-2">
        <div>
          <label htmlFor={ids.section} className="text-xs text-muted">
            Section
          </label>
          <select
            id={ids.section}
            className="field field-sm mt-1"
            value={section}
            onChange={(event) => {
              setSection(event.target.value);
            }}
          >
            {sections.map((candidate) => (
              <option key={candidate} value={candidate}>
                {candidate}
              </option>
            ))}
            <option value={NEW_SECTION}>New section…</option>
          </select>
        </div>
        {section === NEW_SECTION ? (
          <div>
            <label htmlFor={ids.newSection} className="text-xs text-muted">
              Section name
            </label>
            <input
              id={ids.newSection}
              className="field field-sm mt-1"
              required
              maxLength={60}
              placeholder="Products"
              value={newSection}
              onChange={(event) => {
                setNewSection(event.target.value);
              }}
            />
          </div>
        ) : (
          <div>
            <label htmlFor={ids.tag} className="text-xs text-muted">
              Tag
            </label>
            <input
              id={ids.tag}
              className="field field-sm mono mt-1"
              maxLength={64}
              placeholder={suggestedTag === '' ? '@tag' : `@${suggestedTag}`}
              value={tag}
              onChange={(event) => {
                setTag(event.target.value);
              }}
            />
          </div>
        )}
      </div>
      <div>
        <label htmlFor={ids.name} className="text-xs text-muted">
          Name
        </label>
        <input
          id={ids.name}
          className="field field-sm mt-1"
          required
          maxLength={120}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </div>
      {section === NEW_SECTION ? (
        <div>
          <label htmlFor={ids.tag} className="text-xs text-muted">
            Tag
          </label>
          <input
            id={ids.tag}
            className="field field-sm mono mt-1"
            maxLength={64}
            placeholder={suggestedTag === '' ? '@tag' : `@${suggestedTag}`}
            value={tag}
            onChange={(event) => {
              setTag(event.target.value);
            }}
          />
        </div>
      ) : null}
      <div>
        <label htmlFor={ids.description} className="text-xs text-muted">
          Description
        </label>
        <textarea
          id={ids.description}
          className="field mt-1 h-auto min-h-16 resize-y py-2 text-sm leading-relaxed"
          rows={2}
          maxLength={4000}
          value={description}
          onChange={(event) => {
            setDescription(event.target.value);
          }}
        />
      </div>
      <div>
        <label htmlFor={ids.file} className="text-xs text-muted">
          Reference <span className="text-faint">(optional)</span>
        </label>
        <input
          id={ids.file}
          type="file"
          accept={MEDIA_ACCEPT}
          className="mt-1 block w-full text-xs text-muted file:mr-3 file:rounded-full file:border file:border-line-strong file:bg-white/5 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-fg"
          onChange={(event) => {
            setFile(event.target.files?.[0] ?? null);
          }}
        />
      </div>
      {error === null ? null : <ErrorNotice error={error} />}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn btn-quiet btn-sm h-8 px-3 text-xs" onClick={onCancel}>
          Cancel
        </button>
        <button
          type="submit"
          className="btn btn-primary btn-sm h-8 px-3.5 text-xs"
          disabled={busy || name.trim() === ''}
        >
          {busy ? (
            <span className="spinner size-3.5" aria-hidden="true" />
          ) : (
            <Plus className="size-3.5" aria-hidden="true" />
          )}
          Add
        </button>
      </div>
    </form>
  );
}
