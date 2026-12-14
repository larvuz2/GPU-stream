/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The settings a generated file was made with: a pencil beside its download, and the view it opens.
 *
 * Every file a recorded model call made carries the record's identifier (`made_with` on
 * {@link Media}); a file without one, made before calls were recorded or by no model, shows no
 * pencil. Every surface that draws a generated file with its download (the conversation's tool
 * and preview cards, the Latest panel, the versions and movie screens, the library) puts a
 * {@link MadeWithButton} beside it, and one {@link MadeWithViews} at the top of the open project
 * holds the view they open, so a surface adds a single element and the view is mounted once.
 *
 * The view reads the record when it opens ({@link ControlPlane.madeWith}) and keeps it while the
 * project is open: a record never changes. It opens at once, under the file's own name, with
 * text-free shapes where the record will be, and fills in; a record it cannot read shows what it
 * has. It is read-only, and its one action copies the prompt. In order:
 *
 * - The model's name as its title, and the kind of call under it.
 * - The references the call sent, as tiles in a row: each one's picture (a video's first frame), a
 *   sound's glyph and length, or a hatched shape where the file is gone, over the label the model
 *   was given. A tile enlarges its picture or plays its file in a stage inside the view; nothing
 *   in it opens a storage address. An outside address a call was sent is its host and file name,
 *   as text.
 * - The first and the last frame, side by side, only for a call that sent frames.
 * - The prompt as the model received it, with its line breaks and headings, every mention of a
 *   reference drawn as a chip of its tiny picture and label (`madeWith.ts`).
 * - The settings as quiet chips, then "More": every other input as a row of its name and value.
 * @module
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { Binary, ChevronRight, Film, ImageIcon, Link2, Music, Pencil, Play, X } from 'lucide-react';
import { CopyButton } from '../components/Copy';
import { Dialog } from '../components/Dialog';
import type { ControlPlane, MadeWith, MadeWithReference, Media } from '../lib/api';
import { cx } from '../lib/cx';
import { MediaView } from './MediaView';
import {
  chipText,
  clockText,
  frameSlots,
  moreRows,
  promptLines,
  settingChips,
  shownPrompt,
  type PromptLine,
} from './madeWith';
import './made-with.css';

/** Opens the settings view of a file; `null` outside an open project, where there is none to read. */
const MadeWithContext = createContext<((media: Media) => void) | null>(null);

/** Reads a record by its identifier. */
type ReadRecord = (id: string) => Promise<MadeWith>;

/** Props of {@link MadeWithViews}. */
interface MadeWithViewsProps {
  /** The control plane, or `null` where none is connected. */
  client: ControlPlane | null;
  /** The open project. */
  projectId: string;
  /** What is drawn inside the project. */
  children: ReactNode;
}

/**
 * Offers every pencil drawn inside an open project the view it opens, and mounts that view once.
 *
 * Each record is asked for once while the project is open, so opening the same file's settings
 * again, from the same surface or another, shows them at once.
 *
 * @param props The component's props.
 * @returns The children, under the context, and the view.
 */
export function MadeWithViews({ client, projectId, children }: MadeWithViewsProps) {
  const [shown, setShown] = useState<Media | null>(null);
  const read = useMemo((): ReadRecord | null => {
    if (client === null) {
      return null;
    }
    const asked = new Map<string, Promise<MadeWith>>();
    return (id: string): Promise<MadeWith> => {
      const held = asked.get(id) ?? client.madeWith(projectId, id);
      asked.set(id, held);
      // A refusal is not kept, so the next opening asks again.
      held.catch(() => {
        asked.delete(id);
      });
      return held;
    };
  }, [client, projectId]);
  return (
    <MadeWithContext value={read === null ? null : setShown}>
      {children}
      {read === null ? null : (
        <MadeWithDialog
          media={shown}
          read={read}
          onClose={() => {
            setShown(null);
          }}
        />
      )}
    </MadeWithContext>
  );
}

/** Props of {@link MadeWithButton}. */
interface MadeWithButtonProps {
  /** The file. */
  media: Media;
  /** Whether it takes the faint form of the conversation's download beside it (`SaveLink`). */
  quiet?: boolean;
}

/**
 * Renders the pencil that opens a file's settings, or nothing for a file no recorded call made.
 *
 * @param props The component's props.
 * @returns The button, or `null`.
 */
export function MadeWithButton({ media, quiet = false }: MadeWithButtonProps) {
  const show = useContext(MadeWithContext);
  if (show === null || media.made_with === undefined || media.made_with === null || media.made_with === '') {
    return null;
  }
  return (
    <button
      type="button"
      className={cx('icon-btn icon-btn-sm', quiet && 'relative -my-1 text-faint hover:text-fg')}
      aria-label="Settings"
      title="Settings"
      onClick={() => {
        show(media);
      }}
    >
      <Pencil aria-hidden="true" />
    </button>
  );
}

/** Props of {@link MadeWithDialog}. */
interface MadeWithDialogProps {
  /** The file whose settings are shown, or `null` while the view is closed. */
  media: Media | null;
  /** Reads a record. */
  read: ReadRecord;
  /** Closes the view. */
  onClose: () => void;
}

/**
 * Renders the view of a file's settings in a dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function MadeWithDialog({ media, read, onClose }: MadeWithDialogProps) {
  const title = useId();
  return (
    <Dialog open={media !== null} onClose={onClose} labelledBy={title} wide focusTitle>
      {media === null || typeof media.made_with !== 'string' ? null : (
        <MadeWithBody key={media.made_with} id={media.made_with} name={media.name ?? 'Settings'} read={read} titleId={title} />
      )}
    </Dialog>
  );
}

/** What the view knows of its record: not read yet, read, or refused. */
type Reading = { state: 'reading' } | { state: 'read'; record: MadeWith } | { state: 'failed' };

/** Props of {@link MadeWithBody}. */
interface MadeWithBodyProps {
  /** The record's identifier. */
  id: string;
  /** The file's name, the title until the record names the model. */
  name: string;
  /** Reads a record. */
  read: ReadRecord;
  /** The `id` of the title, which labels the dialog. */
  titleId: string;
}

/**
 * Renders the content of the view: its title, and the record once it is read.
 *
 * Escape closes an enlarged reference first, and the view only after it.
 *
 * @param props The component's props.
 * @returns The content.
 */
function MadeWithBody({ id, name, read, titleId }: MadeWithBodyProps) {
  const [reading, setReading] = useState<Reading>({ state: 'reading' });
  const [selected, setSelected] = useState<number | null>(null);

  useEffect(() => {
    let current = true;
    read(id).then(
      (record) => {
        if (current) {
          setReading({ state: 'read', record });
        }
      },
      () => {
        if (current) {
          setReading({ state: 'failed' });
        }
      },
    );
    return () => {
      current = false;
    };
  }, [id, read]);

  const record = reading.state === 'read' ? reading.record : null;
  const kindOfCall = record?.call === undefined || record.call === 'other' ? null : callText(record.call);

  useEffect(() => {
    if (selected === null) {
      return;
    }
    // Caught before the dialog sees it, wherever focus is, so Escape closes the stage alone.
    const closeStage = (event: globalThis.KeyboardEvent): void => {
      if (event.key === 'Escape') {
        event.preventDefault();
        event.stopPropagation();
        setSelected(null);
      }
    };
    window.addEventListener('keydown', closeStage, true);
    return () => {
      window.removeEventListener('keydown', closeStage, true);
    };
  }, [selected]);

  return (
    <div className="flex flex-col gap-5">
      <header className="pr-10">
        <h2 id={titleId} tabIndex={-1} className="display text-2xl break-words outline-none">
          {record?.model ?? record?.endpoint ?? name}
        </h2>
        {kindOfCall === null ? null : <p className="mt-1 text-sm text-muted">{kindOfCall}</p>}
      </header>
      {reading.state === 'reading' ? <Shapes /> : null}
      {reading.state === 'failed' ? <p className="text-sm text-muted">These settings could not be read.</p> : null}
      {record === null ? null : <RecordView record={record} selected={selected} onSelect={setSelected} />}
    </div>
  );
}

/**
 * Writes a kind of call for the line under the title: `image-to-video` as "Image to video".
 *
 * @param call The kind of call as the record names it.
 * @returns The kind, in words.
 */
function callText(call: string): string {
  const words = call.replace(/[-_]+/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/**
 * Renders the text-free shapes that stand for the record until it is read.
 *
 * @returns The shapes.
 */
function Shapes() {
  return (
    <div className="flex flex-col gap-5" aria-hidden="true">
      <div className="flex gap-3">
        <span className="made-with-shape size-20" />
        <span className="made-with-shape size-20" />
        <span className="made-with-shape size-20" />
      </div>
      <span className="made-with-shape h-28" />
      <div className="flex gap-2">
        <span className="made-with-shape h-6 w-24 rounded-full" />
        <span className="made-with-shape h-6 w-12 rounded-full" />
      </div>
    </div>
  );
}

/** Props of {@link RecordView}. */
interface RecordViewProps {
  /** The record. */
  record: MadeWith;
  /** The reference enlarged or playing, by index, or `null`. */
  selected: number | null;
  /** Enlarges or plays a reference, or closes it with `null`. */
  onSelect: (index: number | null) => void;
}

/**
 * Renders a record: its references, its frames, its prompt, and its settings.
 *
 * @param props The component's props.
 * @returns The record's sections.
 */
function RecordView({ record, selected, onSelect }: RecordViewProps) {
  const prompt = shownPrompt(record);
  const slots = frameSlots(record);
  const framed = new Set([slots.first, slots.last]);
  const listed = record.references.flatMap((reference, index) => (framed.has(index) ? [] : [{ reference, index }]));
  const chips = settingChips(record);
  const rows = moreRows(record);
  const lines = useMemo(() => promptLines(prompt, record.references), [prompt, record.references]);
  const stage = selected === null ? undefined : record.references[selected];

  const tile = (reference: MadeWithReference, index: number, slot?: string): ReactNode => (
    <ReferenceTile
      key={index}
      reference={reference}
      {...(slot === undefined ? {} : { slot })}
      selected={selected === index}
      onSelect={() => {
        onSelect(selected === index ? null : index);
      }}
    />
  );

  return (
    <>
      {stage === undefined ? null : (
        <Stage
          reference={stage}
          onClose={() => {
            onSelect(null);
          }}
        />
      )}
      {listed.length === 0 ? null : (
        <section className="flex flex-col gap-2" aria-label="References">
          <h3 className="made-with-label">References</h3>
          <div className="made-with-refs">{listed.map(({ reference, index }) => tile(reference, index))}</div>
        </section>
      )}
      {slots.first === undefined && slots.last === undefined ? null : (
        <div className="made-with-frames">
          {(['first', 'last'] as const).map((slot) => {
            const index = slots[slot];
            const reference = index === undefined ? undefined : record.references[index];
            const heading = slot === 'first' ? 'First frame' : 'Last frame';
            return (
              <section key={slot} className="flex min-w-0 flex-col gap-2" aria-label={heading}>
                <h3 className="made-with-label">{heading}</h3>
                {index === undefined || reference === undefined ? (
                  <span className="made-with-shape aspect-[16/10] w-full" aria-hidden="true" />
                ) : (
                  tile(reference, index, heading)
                )}
              </section>
            );
          })}
        </div>
      )}
      {prompt === '' ? null : (
        <section className="flex flex-col gap-2" aria-label="Prompt">
          <div className="flex items-center justify-between gap-2">
            <h3 className="made-with-label">Prompt</h3>
            <CopyButton text={prompt} label="Copy prompt" className="-my-1" />
          </div>
          <PromptText lines={lines} references={record.references} />
        </section>
      )}
      {chips.length === 0 ? null : (
        <ul className="flex flex-wrap gap-2" aria-label="Settings">
          {chips.map((chip) => (
            <li key={chip.name} className="made-with-setting" title={chip.name}>
              <span className="sr-only">{chip.name}: </span>
              {chip.text}
            </li>
          ))}
        </ul>
      )}
      {rows.length === 0 && !record.cut ? null : (
        <details className="made-with-more">
          <summary className="made-with-label hover:text-fg">
            <ChevronRight aria-hidden="true" />
            More
          </summary>
          <dl className="made-with-rows mt-3">
            {rows.map(([label, value], index) => (
              <div key={`${label}-${String(index)}`} className="contents">
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {record.cut ? <p className="mt-3 text-xs text-faint">Some long inputs were shortened.</p> : null}
        </details>
      )}
    </>
  );
}

/**
 * The picture that stands for a reference: its small one, else the file itself for a picture.
 *
 * A video's is always its small one, its first frame, so it is never drawn as a black box.
 *
 * @param reference The reference.
 * @returns The picture's address, or `null` for none.
 */
function pictureOf(reference: MadeWithReference): string | null {
  if (reference.gone === true) {
    return null;
  }
  return reference.thumb_url ?? (reference.kind === 'image' ? (reference.url ?? null) : null);
}

/**
 * Whether a reference can be enlarged or played inside the view.
 *
 * @param reference The reference.
 * @returns Whether it has a file or a picture to show.
 */
function opens(reference: MadeWithReference): boolean {
  if (reference.gone === true) {
    return false;
  }
  return reference.kind === 'audio' ? reference.url !== undefined : pictureOf(reference) !== null || reference.url !== undefined;
}

/** Props of {@link ReferencePicture}. */
interface ReferencePictureProps {
  /** The reference. */
  reference: MadeWithReference;
  /** Classes for the icon shown where there is no picture. */
  iconClassName?: string;
}

/**
 * Renders a reference's picture, or the glyph of its kind where it has none, or nothing over the
 * hatched shape of a file that is gone. It is decoration: the label beside it names it.
 *
 * @param props The component's props.
 * @returns The picture.
 */
function ReferencePicture({ reference, iconClassName = 'size-5' }: ReferencePictureProps) {
  const picture = pictureOf(reference);
  const [failed, setFailed] = useState<string | null>(null);
  if (reference.gone === true) {
    return null;
  }
  if (picture !== null && picture !== failed) {
    return (
      <img
        src={picture}
        alt=""
        loading="lazy"
        decoding="async"
        onError={() => {
          setFailed(picture);
        }}
      />
    );
  }
  const Icon =
    reference.kind === 'audio'
      ? Music
      : reference.kind === 'video'
        ? Film
        : reference.kind === 'url'
          ? Link2
          : reference.kind === 'inline'
            ? Binary
            : ImageIcon;
  return (
    <span className="absolute inset-0 grid place-items-center text-faint">
      <Icon className={iconClassName} aria-hidden="true" />
    </span>
  );
}

/**
 * What a tile says under a reference's label: a sound's or a video's length, an outside address's
 * host and file name, data written inline, or the name of what it is.
 *
 * @param reference The reference.
 * @returns The detail, or `null` for none.
 */
function referenceDetail(reference: MadeWithReference): string | null {
  if (reference.kind === 'url') {
    return [reference.host, reference.name].filter((part) => part !== undefined).join(' · ') || null;
  }
  if (reference.kind === 'inline') {
    return reference.bytes === undefined ? 'Inline data' : `Inline data, ${String(reference.bytes)} bytes`;
  }
  return reference.name ?? reference.tag ?? null;
}

/** Props of {@link ReferenceTile}. */
interface ReferenceTileProps {
  /** The reference. */
  reference: MadeWithReference;
  /**
   * The heading of the frame slot it fills, where it fills one rather than a tile of the row; a
   * label that only repeats it (a frame the call sent by its slot alone) is not drawn again.
   */
  slot?: string;
  /** Whether it is the one enlarged or playing. */
  selected: boolean;
  /** Enlarges or plays it, or closes it again. */
  onSelect: () => void;
}

/**
 * Renders one reference: its picture over its label, a sound's or a video's length beside the
 * label, and what it is under it. One that can be shown is a button that enlarges or plays it.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function ReferenceTile({ reference, slot, selected, onSelect }: ReferenceTileProps) {
  const detail = referenceDetail(reference);
  const named = reference.label !== slot;
  const length = (reference.kind === 'audio' || reference.kind === 'video') && reference.seconds !== undefined ? clockText(reference.seconds) : null;
  const content = (
    <>
      <span className={cx('made-with-tile-picture', reference.gone === true && 'made-with-gone')}>
        <ReferencePicture reference={reference} />
        {reference.kind === 'video' && pictureOf(reference) !== null ? (
          <span className="preview-badge bottom-1.5 left-1.5 px-1">
            <Play className="size-2.5 fill-current" aria-hidden="true" />
          </span>
        ) : null}
      </span>
      {named || length !== null ? (
        <span className="made-with-tile-name">
          {named ? <span className="truncate">{reference.label}</span> : null}
          {length === null ? null : <span className="mono text-[0.6875rem] font-normal text-faint">{length}</span>}
        </span>
      ) : null}
      {detail === null ? null : (
        <span className="made-with-tile-detail" title={detail}>
          {detail}
        </span>
      )}
    </>
  );
  const className = cx('made-with-tile', slot !== undefined && 'made-with-frame');
  if (!opens(reference)) {
    return <div className={className}>{content}</div>;
  }
  return (
    <button
      type="button"
      className={className}
      aria-pressed={selected}
      aria-label={`${reference.kind === 'audio' || reference.kind === 'video' ? 'Play' : 'Enlarge'} ${reference.label}${detail === null ? '' : `, ${detail}`}`}
      onClick={onSelect}
    >
      {content}
    </button>
  );
}

/** Props of {@link Stage}. */
interface StageProps {
  /** The reference shown. */
  reference: MadeWithReference;
  /** Closes it. */
  onClose: () => void;
}

/**
 * Renders a reference enlarged, or playing, inside the view: a picture as large as the view
 * allows, a video in the studio's player, and a sound in its row, started as it opens.
 *
 * @param props The component's props.
 * @returns The stage.
 */
function Stage({ reference, onClose }: StageProps) {
  const name = reference.name ?? reference.label;
  const start = useCallback((player: HTMLMediaElement | null) => {
    if (player === null) {
      return;
    }
    const play = (): void => {
      player.play().catch(() => {
        // The browser may refuse to start it; its own controls still can.
      });
    };
    // The player is given its address only once it is checked live (`useLiveSource`).
    if (player.currentSrc === '') {
      player.addEventListener('loadedmetadata', play, { once: true });
    } else {
      play();
    }
  }, []);
  let shown: ReactNode;
  if ((reference.kind === 'audio' || reference.kind === 'video') && reference.url !== undefined) {
    const media: Media = {
      kind: reference.kind,
      url: reference.url,
      name,
      ...(reference.thumb_url === undefined ? {} : { thumb_url: reference.thumb_url }),
    };
    shown = (
      <MediaView
        media={media}
        className={reference.kind === 'video' ? 'max-h-[50dvh] w-full' : 'border-0'}
        onPlayer={start}
      />
    );
  } else {
    const picture = reference.kind === 'image' ? (reference.url ?? reference.thumb_url) : reference.thumb_url;
    shown =
      picture === undefined ? null : (
        <img src={picture} alt={name} className="block max-h-[50dvh] w-full object-contain" />
      );
  }
  return (
    <figure className="made-with-stage">
      {shown}
      <figcaption className="flex items-center gap-2 border-t border-line py-1.5 pr-1.5 pl-3 text-xs text-muted">
        <span className="min-w-0 flex-1 truncate">
          {reference.label}
          {reference.name === undefined ? '' : ` · ${reference.name}`}
        </span>
        <button type="button" className="icon-btn icon-btn-sm" aria-label={`Close ${reference.label}`} title="Close" onClick={onClose}>
          <X aria-hidden="true" />
        </button>
      </figcaption>
    </figure>
  );
}

/** Props of {@link PromptText}. */
interface PromptTextProps {
  /** The prompt, cut into lines. */
  lines: PromptLine[];
  /** The call's references, which its mentions name. */
  references: MadeWithReference[];
}

/**
 * Renders the prompt with its line breaks and headings, and each mention of a reference as a chip.
 *
 * @param props The component's props.
 * @returns The prompt.
 */
function PromptText({ lines, references }: PromptTextProps) {
  return (
    // Focusable so a keyboard can scroll a prompt longer than its box.
    <div className="made-with-prompt" tabIndex={0} role="region" aria-label="Prompt text">
      {lines.map((line, row) => (
        <span key={row}>
          {row === 0 ? null : '\n'}
          {line.heading === undefined ? null : (
            <span className="made-with-heading">
              {line.heading}
              {line.parts.length === 0 ? '' : ' '}
            </span>
          )}
          {line.parts.map((part, index) => {
            const reference = part.reference === undefined ? undefined : references[part.reference];
            return reference === undefined ? (
              <span key={index}>{part.text}</span>
            ) : (
              <MentionChip key={index} reference={reference} written={part.text} />
            );
          })}
        </span>
      ))}
    </div>
  );
}

/** Props of {@link MentionChip}. */
interface MentionChipProps {
  /** The reference mentioned. */
  reference: MadeWithReference;
  /** The mention as the prompt wrote it. */
  written: string;
}

/**
 * Renders a mention of a reference as a chip of its tiny picture (a sound's glyph for a sound) and
 * its label: a place name as the label the model was given (`@Image1` reads "Image 1"), a library
 * tag as written, so a reader sees the entry it named.
 *
 * @param props The component's props.
 * @returns The chip.
 */
function MentionChip({ reference, written }: MentionChipProps) {
  return (
    <span className="made-with-chip" title={reference.name ?? reference.label}>
      <span className={cx('made-with-chip-picture', reference.gone === true && 'made-with-gone')} aria-hidden="true">
        <ReferencePicture reference={reference} iconClassName="" />
      </span>
      {chipText(written, reference)}
    </span>
  );
}
