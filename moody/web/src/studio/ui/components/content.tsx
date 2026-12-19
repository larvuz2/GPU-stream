/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a card shows: text, a picture, a video, a gallery, a before and after pair, and a palette.
 *
 * A picture and a video take a look (`adjust.ts`) whose amounts can follow the card's inputs, so
 * a slider's change is seen on the same frame. A text shows inputs' values where it names them as
 * `{id}`. A before and after pair is two pictures under one divider, the after picture carrying
 * the look, which is how a card compares a grade with what it started from; the divider is a
 * native range input laid over the pair, so it moves by pointer, touch, and the arrow keys.
 *
 * Every picture and video a card draws opens in the studio's media viewer (`viewer/`), at full
 * size, with zoom and pan: a picture and a gallery's tile are themselves the button that opens it
 * (`Viewable`), the gallery's pictures one set the viewer's arrows move through; a video, whose
 * press plays it, and a before and after pair, whose press moves the divider, open it by a corner
 * button of their own (`ExpandButton`), the pair as its two pictures. The card is the result the
 * agent shows the person, so its pictures are drawn large, unlike a step of the work under its
 * call (`ToolCard.tsx`).
 * @module
 */
import { useMemo, useState, type ReactNode } from 'react';
import { Maximize2 } from 'lucide-react';
import { isString } from '../../../lib/narrow';
import { lookOf, type Look } from '../adjust';
import { useCard } from '../context';
import { fill, items, number, text, type UiMedia } from '../tree';
import type { ViewProps } from '../view';
import { VideoStill } from '../../VideoPlayer';
import { useVideoShape } from '../../videoShape';
import { viewerItem, viewerItems, type ViewerItem } from '../../viewer/items';
import { ExpandButton, Viewable } from '../../viewer/Viewable';
import { Adjusted, Missing } from './Adjusted';

/** A look that changes nothing. */
const PLAIN: Look = { filters: [], scale: [1, 1, 1], lift: 0, grain: 0, vignette: 0 };

/**
 * The viewer's set of one card file, under the name the card gives it.
 *
 * @param media The file, or `null` where the card does not carry it.
 * @param name Its caption, where the card gives one.
 * @returns The set, empty for a file the viewer does not show.
 */
function useOneItem(media: UiMedia | null, name: string | null) {
  return useMemo(() => {
    const item = media === null ? null : viewerItem({ ...media, name: name ?? media.name });
    return item === null ? [] : [item];
  }, [media, name]);
}

/** The shape a frame takes until its picture has loaded and said its own. */
const DEFAULT_ASPECT = '16 / 9';

/**
 * Renders a line or a paragraph, with inputs' values in its `{id}` places.
 *
 * @param props The component's props.
 * @returns The text.
 */
export function Text({ node }: ViewProps) {
  const card = useCard();
  const words = fill(text(node, 'text') ?? '', card.words);
  const tone = text(node, 'tone') ?? 'body';
  if (tone === 'heading') {
    return <h4 className="ui-text-heading">{words}</h4>;
  }
  // A readout changes as the person moves an input, which assistive technology is told politely.
  return (
    <p className={`ui-text-${tone}`} aria-live={tone === 'readout' ? 'polite' : undefined}>
      {words}
    </p>
  );
}

/** Props of {@link Captioned}. */
interface CaptionedProps {
  /** The words under the frame, or `null` for none. */
  caption: string | null;
  /** The frame. */
  children: ReactNode;
}

/**
 * Renders a frame with its caption under it.
 *
 * @param props The component's props.
 * @returns The figure.
 */
function Captioned({ caption, children }: CaptionedProps) {
  const card = useCard();
  return (
    <figure className="ui-figure">
      {children}
      {caption === null ? null : <figcaption className="ui-caption">{fill(caption, card.words)}</figcaption>}
    </figure>
  );
}

/**
 * Renders a picture under its look.
 *
 * @param props The component's props.
 * @returns The picture, or its placeholder where the card does not carry it.
 */
export function Image({ node }: ViewProps) {
  const card = useCard();
  const media = card.media(node.props.src);
  const caption = text(node, 'caption');
  const items = useOneItem(media, caption);
  if (media === null) {
    return <Missing name={text(node, 'src') ?? 'A picture'} />;
  }
  return (
    <Captioned caption={caption}>
      <Viewable items={items} className="ui-frame ui-frame-open">
        <Adjusted
          media={media}
          look={lookOf(node.props.adjust, card.state)}
          alt={caption ?? media.name}
          className="ui-picture"
        />
      </Viewable>
    </Captioned>
  );
}

/**
 * Renders a video under its look, in a frame of the clip's shape no taller than a card's picture
 * (`videoShape.ts`).
 *
 * @param props The component's props.
 * @returns The player, or its placeholder where the card does not carry the file.
 */
export function Video({ node }: ViewProps) {
  const card = useCard();
  const media = card.media(node.props.src);
  const caption = text(node, 'caption');
  const shape = useVideoShape(media?.url ?? '');
  const items = useOneItem(media, caption);
  if (media === null) {
    return <Missing name={text(node, 'src') ?? 'A video'} />;
  }
  return (
    <Captioned caption={caption}>
      <div className="ui-frame group video-fit [--video-tall:26rem]" style={shape.style}>
        <ExpandButton items={items} className="top-1.5 right-1.5" />
        <Adjusted
          media={media}
          look={lookOf(node.props.adjust, card.state)}
          alt={caption ?? media.name}
          loop={node.props.loop === true}
          className="ui-picture"
          onShape={shape.onShape}
        />
      </div>
    </Captioned>
  );
}

/** Props of {@link Thumbnail}. */
interface ThumbnailProps {
  /** The file. */
  media: UiMedia;
  /** The words under it, or `null`. */
  caption: string | null;
  /** The gallery's files, as the viewer moves through them. */
  items: readonly ViewerItem[];
  /** Which of them this is. */
  index: number;
}

/**
 * Renders one picture of a gallery, which opens in the viewer among the gallery's others.
 *
 * @param props The component's props.
 * @returns The thumbnail.
 */
function Thumbnail({ media, caption, items, index }: ThumbnailProps) {
  return (
    <figure className="ui-figure">
      <Viewable items={items} index={index} className="ui-frame ui-thumb group">
        {media.kind === 'video' ? (
          <VideoStill src={media.url} poster={media.thumb_url} className="ui-cover" />
        ) : (
          <img src={media.thumb_url ?? media.url} alt="" loading="lazy" decoding="async" className="ui-cover" />
        )}
        <span className="ui-badge right-1.5 bottom-1.5 opacity-0 group-hover:opacity-100 group-focus-visible:opacity-100">
          <Maximize2 className="size-3" aria-hidden="true" />
        </span>
      </Viewable>
      {caption === null ? null : <figcaption className="ui-caption">{caption}</figcaption>}
    </figure>
  );
}

/**
 * Renders pictures in a grid, each opening the viewer, whose arrows move through the gallery.
 *
 * @param props The component's props.
 * @returns The gallery.
 */
export function Gallery({ node }: ViewProps) {
  const card = useCard();
  const pictures = items(node, 'items', 'picture').map((item) => {
    const media = card.media(item.src);
    const caption = isString(item.caption) ? item.caption : null;
    return { item, media, caption };
  });
  const set = viewerItems(
    pictures.flatMap(({ media, caption }) => (media === null ? [] : [{ ...media, name: caption ?? media.name }])),
  );
  // Where each picture is in the viewer's set, which leaves out what the card does not carry.
  const places = pictures.map(
    (_, index) => pictures.slice(0, index).filter(({ media }) => media !== null && viewerItem(media) !== null).length,
  );
  return (
    <div className="ui-grid" data-columns={number(node, 'columns') ?? 3}>
      {pictures.map(({ item, media, caption }, index) => {
        // A gallery's pictures never reorder, and two of them may be the same file.
        const key = `${index}:${isString(item.src) ? item.src : ''}`;
        if (media === null) {
          return <Missing key={key} name={isString(item.src) ? item.src : 'A picture'} />;
        }
        return <Thumbnail key={key} media={media} caption={caption} items={set} index={places[index] ?? 0} />;
      })}
    </div>
  );
}

/**
 * Renders two pictures under one divider: before on its left, after, with the look, on its right.
 *
 * @param props The component's props.
 * @returns The pair, or a placeholder where the card does not carry both.
 */
export function Compare({ node }: ViewProps) {
  const card = useCard();
  const [split, setSplit] = useState(50);
  const [aspect, setAspect] = useState(DEFAULT_ASPECT);
  const before = card.media(node.props.before);
  const after = card.media(node.props.after);
  const pair = useMemo(
    () => viewerItems([before, after].flatMap((media, at) => (media === null ? [] : [{ ...media, name: `${at === 0 ? 'Before' : 'After'}: ${media.name}` }]))),
    [before, after],
  );
  if (before === null || after === null) {
    return <Missing name="The before and after pair" />;
  }
  return (
    <div className="ui-frame ui-compare group" style={{ aspectRatio: aspect }}>
      <Adjusted
        media={after}
        look={lookOf(node.props.adjust, card.state)}
        alt={`After: ${after.name}`}
        className="ui-fill"
        onSize={(width, height) => {
          if (width > 0 && height > 0) {
            setAspect(`${width} / ${height}`);
          }
        }}
      />
      <div className="ui-compare-before" style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}>
        <Adjusted media={before} look={PLAIN} alt={`Before: ${before.name}`} className="ui-fill" />
      </div>
      <span className="ui-compare-divider" style={{ left: `${split}%` }} aria-hidden="true" />
      <span className="ui-badge top-1.5 left-1.5" aria-hidden="true">
        Before
      </span>
      <span className="ui-badge top-1.5 right-1.5" aria-hidden="true">
        After
      </span>
      <input
        type="range"
        min={0}
        max={100}
        value={split}
        aria-label="How much of the picture shows as it was before"
        className="ui-compare-range"
        onChange={(event) => {
          setSplit(event.target.valueAsNumber);
        }}
      />
      <ExpandButton items={pair} index={1} label="Open the pair larger" className="right-1.5 bottom-1.5" />
    </div>
  );
}

/**
 * Renders a palette: its name, and each color with what it is called.
 *
 * @param props The component's props.
 * @returns The palette.
 */
export function Swatches({ node }: ViewProps) {
  const label = text(node, 'label');
  const colors = items(node, 'colors', 'swatch').flatMap((item) =>
    isString(item.color) ? [{ color: item.color, label: isString(item.label) ? item.label : null }] : [],
  );
  return (
    <div className="ui-palette">
      {label === null ? null : <p className="ui-label">{label}</p>}
      <ul className="ui-swatches" aria-label={label ?? 'Palette'}>
        {colors.map((swatch, index) => (
          // A palette's colors never reorder, and it may hold one color twice.
          <li key={`${index}:${swatch.color}`} className="ui-swatch">
            <span className="ui-swatch-color" style={{ background: swatch.color }} aria-hidden="true" />
            <span className="ui-swatch-name">{swatch.label ?? swatch.color.toUpperCase()}</span>
            {swatch.label === null ? null : <span className="ui-swatch-hex">{swatch.color.toUpperCase()}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
}
