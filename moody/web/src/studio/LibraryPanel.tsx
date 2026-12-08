/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Library panel's body: the project's assets under a tab per section, everything the session
 * showed under Process, an asset's detail, and adding one.
 *
 * The tabs are "All", then the project's own sections (`useProject`, `sections`), then "Process".
 * A film has characters, environments, and props, a commercial products and shots, and the agent
 * adds sections as the work needs them, so nothing here names one: a tab appears when its section
 * does. The tabs and the grid are as quiet as the rest of the column: plain words, the selected
 * tab underlined, and each asset its picture with its name and `@tag` under it, with no card
 * around it. An asset's detail shows its media, description, and metadata, and takes more media.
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
 * filing anything. A file there leads back to the entry of the conversation it appeared in. Its
 * address is the signed one the log returned, which expires: a file that fails to load asks for
 * the log to be read again (`refreshLinks`), is shown again once that reading brought another
 * address for it, and otherwise says it is no longer available. The library opens on Process
 * where the session has shown a file, and on All where it has shown none, since an empty tab is a
 * poor first sight; the tab a person picks holds while the panel stays open.
 *
 * A sound has no picture, so an entry whose newest file is a sound, and a sound under Process,
 * is a row rather than a square ({@link SoundRow}): a round play button, the name, and how long
 * it plays once that is known, listed after the squares of its section. The row plays the sound
 * in place, and nothing of it is fetched before play is pressed. The library plays one sound at
 * a time: starting one pauses the one playing.
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState, type SubmitEvent } from 'react';
import { ArrowLeft, CornerUpLeft, ImageOff, ImagePlus, Pause, Play, Plus, Trash2, Upload } from 'lucide-react';
import type { Asset, Media, NewAsset } from '../lib/api';
import { cx } from '../lib/cx';
import { clock, shortDateTime, tagText } from '../lib/format';
import { AssetThumb, MediaThumb } from './AssetThumb';
import { FileLink } from './FileLink';
import { useLiveSource } from './freshAddress';
import { entrySound, filePicture } from './kinds';
import { MediaView } from './MediaView';
import { ErrorNotice, Notice } from './Notice';
import { PLACEHOLDER_TONE } from './Placeholder';
import { normalizeTag } from './present';
import { Prose } from './Prose';
import type { ProcessEntry } from './transcript';
import type { ProjectData } from './useProject';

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
  /** Leads to where one of them appeared in the conversation. */
  onShowInConversation: (entry: ProcessEntry) => void;
}

/** The tab that shows every section, and the tab that shows what the session showed. */
const ALL_TAB = '\u0000all';
const PROCESS_TAB = '\u0000process';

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
  onShowInConversation,
}: LibraryBodyProps) {
  const [picked, setPicked] = useState<string | null>(null);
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
      />
    );
  }

  // A section that is gone leaves its tab's viewer on All.
  const first = process.length > 0 ? PROCESS_TAB : ALL_TAB;
  const tab = picked === null ? first : picked === PROCESS_TAB || data.sections.includes(picked) ? picked : ALL_TAB;
  const shown = tab === ALL_TAB || tab === PROCESS_TAB ? null : tab;
  const groups = (shown === null ? data.sections : [shown]).map((section) => {
    const inSection = assets.filter((asset) => asset.section === section);
    return {
      section,
      assets: inSection,
      tiles: inSection.filter((asset) => entrySound(asset) === undefined),
      sounds: inSection.flatMap((asset) => {
        const sound = entrySound(asset);
        return sound === undefined ? [] : [{ asset, sound }];
      }),
    };
  });
  return (
    <div className="@container">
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
        onSelect={setPicked}
        onAddSection={data.addSection}
        adding={adding}
        onAdding={onAdding}
      />
      {adding ? (
        <AddAsset
          sections={data.sections}
          initialSection={shown ?? data.sections[0] ?? ''}
          onCancel={() => {
            onAdding(false);
          }}
          onCreate={async (asset, file) => {
            const made = await data.createAsset(asset, file);
            onAdding(false);
            onOpenAsset(made.id);
          }}
        />
      ) : null}
      {tab === PROCESS_TAB ? (
        <ProcessGrid
          id={panelId}
          entries={process}
          onShow={onShowInConversation}
          onStale={data.refreshLinks}
          onPlay={claim}
        />
      ) : data.sections.length === 0 ? (
        <p id={panelId} role="tabpanel" className="mt-3 text-sm text-faint">
          Nothing here yet. The agent fills the library as the work takes shape: characters, places, products, whatever
          the project needs.
        </p>
      ) : (
        <div id={panelId} role="tabpanel" className="mt-3 grid grid-cols-1 gap-5">
          {groups.map((group) => (
            <section key={group.section} aria-label={group.section}>
              {shown === null ? (
                <h4 className="mb-2 flex items-baseline gap-2 text-xs text-muted">
                  {group.section}
                  <span className="text-faint tabular-nums">{group.assets.length}</span>
                </h4>
              ) : null}
              {group.assets.length === 0 ? (
                <p className="text-xs text-faint">Nothing yet.</p>
              ) : null}
              {group.tiles.length === 0 ? null : (
                <ul className="grid grid-cols-2 gap-x-3 gap-y-4 @[30rem]:grid-cols-3">
                  {group.tiles.map((asset) => (
                    <li key={asset.id}>
                      <AssetCard
                        asset={asset}
                        onOpen={() => {
                          onOpenAsset(asset.id);
                        }}
                      />
                    </li>
                  ))}
                </ul>
              )}
              {group.sounds.length === 0 ? null : (
                <ul className={cx(group.tiles.length > 0 && 'mt-3')}>
                  {group.sounds.map(({ asset, sound }) => (
                    <li key={asset.id}>
                      <SoundRow
                        media={sound}
                        name={asset.name}
                        tag={asset.tag === null || asset.tag === '' ? null : tagText(asset.tag)}
                        onOpen={() => {
                          onOpenAsset(asset.id);
                        }}
                        onPlay={claim}
                        onStale={data.refreshLinks}
                      />
                    </li>
                  ))}
                </ul>
              )}
            </section>
          ))}
        </div>
      )}
    </div>
  );
}

/** Props of {@link SectionTabs}. */
interface SectionTabsProps {
  /** The sections. */
  sections: string[];
  /** The tab shown: a section, {@link ALL_TAB}, or {@link PROCESS_TAB}. */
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
 * Renders the library's tabs (All, the project's sections, Process), the control that adds a
 * section, and at the row's end the upload button that opens the form adding an entry.
 *
 * @param props The component's props.
 * @returns The tabs.
 */
function SectionTabs({ sections, selected, panelId, onSelect, onAddSection, adding, onAdding }: SectionTabsProps) {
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

  const tabs = [
    { id: ALL_TAB, label: 'All' },
    ...sections.map((section) => ({ id: section, label: section })),
    { id: PROCESS_TAB, label: 'Process' },
  ];
  return (
    <div>
      <div className="flex items-start gap-2">
        <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1">
          <div className="contents" role="tablist" aria-label="Library">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                className="rounded-sm py-0.5 text-xs text-faint decoration-1 underline-offset-[5px] transition-colors hover:text-muted aria-selected:text-fg aria-selected:underline"
                aria-selected={selected === tab.id}
                aria-controls={panelId}
                onClick={() => {
                  onSelect(tab.id);
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>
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
  /** Leads to where a file appeared in the conversation. */
  onShow: (entry: ProcessEntry) => void;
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
function ProcessGrid({ id, entries, onShow, onStale, onPlay }: ProcessGridProps) {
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
                onShow={() => {
                  onShow(entry);
                }}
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
                openLabel="Show in the conversation"
                onOpen={() => {
                  onShow(entry);
                }}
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
  /** Leads to where it appeared in the conversation. */
  onShow: () => void;
  /** Reports that it failed to load. */
  onStale: () => void;
}

/**
 * Renders one picture or video the session showed, as a tile that leads back to the conversation.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function ProcessTile({ entry, onShow, onStale }: ProcessTileProps) {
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
    <button
      type="button"
      className="group block w-full min-w-0 rounded-lg text-left"
      aria-label={`Show ${name} in the conversation`}
      title="Show in the conversation"
      onClick={onShow}
    >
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
          <video src={media.url} muted playsInline preload="metadata" onError={fail} />
        )}
        {media.kind === 'video' && !gone ? (
          <span className="preview-badge bottom-1.5 left-1.5 px-1">
            <Play className="size-2.5 fill-current" aria-hidden="true" />
          </span>
        ) : null}
        <span className="preview-badge top-1.5 right-1.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
          <CornerUpLeft className="size-3" aria-hidden="true" />
        </span>
      </span>
      <span className="mt-1.5 block truncate text-[0.8125rem] leading-tight">{caption}</span>
      {gone ? <span className="mt-0.5 block text-[0.6875rem] text-faint">No longer available here</span> : null}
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
  /** What pressing the name does, where it is not opening the entry. */
  openLabel?: string;
  /** Opens the entry, or leads to where the sound appeared. */
  onOpen: () => void;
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
function SoundRow({ media, name, tag, openLabel, onOpen, onPlay, onStale }: SoundRowProps) {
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
      className="relative flex min-h-9 items-center gap-2.5 py-1"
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
        title={openLabel}
        onClick={onOpen}
      >
        <span className="truncate">{name}</span>
        {tag === null ? null : <span className="mono truncate text-[0.6875rem] text-faint">{tag}</span>}
      </button>
      {failed === media.url ? (
        <span className="text-[0.6875rem] text-faint">Could not play</span>
      ) : length > 0 ? (
        <span className="text-[0.6875rem] text-faint tabular-nums">{clock(length * 1000)}</span>
      ) : null}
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
  /** Opens its detail. */
  onOpen: () => void;
}

/**
 * Renders one asset of the grid.
 *
 * @param props The component's props.
 * @returns The card.
 */
function AssetCard({ asset, onOpen }: AssetCardProps) {
  return (
    <button type="button" className="group block w-full min-w-0 rounded-lg text-left" onClick={onOpen}>
      <AssetThumb
        asset={asset}
        className="rounded-lg transition-opacity group-hover:opacity-85"
        iconClassName="size-5"
        marked
      />
      <span className="mt-1.5 block truncate text-[0.8125rem] leading-tight">{asset.name}</span>
      {asset.tag === null || asset.tag === '' ? null : (
        <span className="mono mt-0.5 block truncate text-[0.6875rem] text-faint">{tagText(asset.tag)}</span>
      )}
    </button>
  );
}

/** Props of {@link FileView}. */
interface FileViewProps {
  /** The file. */
  media: Media;
  /** A name for it where the file carries none: the asset's. */
  label: string;
}

/**
 * Renders the file an asset's detail shows, its small picture first.
 *
 * A picture's small one is drawn at once at the frame's full size (the grid has most often put it
 * in the browser's cache already), and the file itself is laid over it, hidden until it has
 * loaded and then shown in one step, so the picture sharpens in place: the two have one shape and
 * the small one holds the frame's size, so nothing moves and nothing flickers. A document's first
 * page opens the document. A video, a sound, and a file without a small picture are drawn by
 * {@link MediaView}, which shows a video's small picture as its poster. Where either picture fails
 * to load (an address signed for an hour has expired), the view gives way to {@link MediaView},
 * which says the file is no longer available here until a fresh reading brings new addresses.
 *
 * @param props The component's props.
 * @returns The file's view.
 */
function FileView({ media, label }: FileViewProps) {
  const [loaded, setLoaded] = useState(false);
  const [broken, setBroken] = useState(false);
  const name = media.name ?? label;
  const fail = (): void => {
    setBroken(true);
  };
  if (!broken && media.thumb_url !== undefined && media.kind === 'image') {
    return (
      <div className="relative">
        <img src={media.thumb_url} alt="" className="block max-h-80 w-full object-contain" onError={fail} />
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
      </div>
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
          className="block max-h-80 w-full object-contain"
          onError={fail}
        />
      </FileLink>
    );
  }
  return <MediaView media={media} label={label} className="max-h-80 w-full" />;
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
}

/**
 * Writes a metadata value for the detail's table.
 *
 * @param value The value as recorded.
 * @returns Text for it.
 */
function metadataText(value: unknown): string {
  if (typeof value === 'string') {
    return value;
  }
  if (typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  if (Array.isArray(value) && value.every((item) => typeof item === 'string')) {
    return value.join(', ');
  }
  return JSON.stringify(value);
}

/**
 * Renders an asset's detail: its media, description, and metadata.
 *
 * An asset opened from far down the grid would open scrolled past its top, so the detail brings
 * its first line into view as it opens, and leaves the column where it is when that line shows.
 *
 * @param props The component's props.
 * @returns The detail.
 */
function AssetDetail({ asset, onBack, onUpload, onDelete, onStale }: AssetDetailProps) {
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
  const metadata = Object.entries(asset.metadata ?? {});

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
            <FileView key={media.url} media={media} label={asset.name} />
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
              <dt className="text-faint">{key.replaceAll('_', ' ')}</dt>
              <dd className="break-words text-muted">{metadataText(value)}</dd>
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
