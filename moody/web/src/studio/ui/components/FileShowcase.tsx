/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A `showcase` of the card's own files: the pictures and clips the agent put side by side, in the
 * tabs it gave them.
 *
 * A file arrives with an address and no size or length, so both are read from the file itself
 * ({@link measure}): the shape where the card did not say it, since it decides the row a file
 * stands in, and how long a clip lasts. The rows wait for the shapes the card left out, for no
 * more than {@link PATIENCE_MS}, so cards do not change rows under the person's hand; a length
 * appears on its card when it is known. Each file keeps its own shape, and is never cropped to fill
 * a wider row than it is made for.
 * @module
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { isRecord, isString } from '../../../lib/narrow';
import { aspectOf, WIDE_ASPECT } from '../../videoShape';
import { viewerItems } from '../../viewer/items';
import { useCard, type Card } from '../context';
import type { Piece, ShowcaseTab } from '../showcase/pieces';
import { shapeOf, type Shape } from '../showcase/rows';
import { Showcase } from '../showcase/Showcase';
import { ShowcaseBlank } from '../showcase/ShowcaseBlank';
import { idOf, isScalar, items, type Scalar, type UiMedia, type UiNode } from '../tree';
import { isPickedItem } from '../values';
import { useInput, type ViewProps } from '../view';

/** How long the rows wait for a file to say its shape, in milliseconds. */
const PATIENCE_MS = 2000;

/** One item of a tab, as the card gives it. */
interface Item {
  value: Scalar;
  title: string;
  line: string | null;
  media: UiMedia | null;
  /** Its shape, where the card says it. */
  shape: Shape | null;
}

/** One tab, as the card gives it. */
interface Tab {
  label: string;
  items: Item[];
}

/** What a file says of itself. */
interface Measure {
  /** Its width over its height. */
  aspect: number;
  /** How long it lasts, or `null` for a picture. */
  seconds: number | null;
}

/** What is taken of a file that does not say, since it could not be read. */
const UNKNOWN: Measure = { aspect: WIDE_ASPECT, seconds: null };

/**
 * Reads a shape.
 *
 * @param value What the card gives.
 * @returns The shape, or `null` for none.
 */
function shapeIn(value: unknown): Shape | null {
  return value === 'vertical' || value === 'horizontal' || value === 'ultrawide' ? value : null;
}

/**
 * Reads the tabs a showcase gives, leaving out an item with nothing to answer or to call it by.
 *
 * @param node The showcase.
 * @param media Finds one of the card's files.
 * @returns The tabs.
 */
function tabsIn(node: UiNode, media: Card['media']): Tab[] {
  return items(node, 'tabs', 'showcase_tab').map((tab) => ({
    label: isString(tab.label) ? tab.label : '',
    items: (Array.isArray(tab.items) ? tab.items : []).flatMap((item: unknown): Item[] =>
      isRecord(item) && isScalar(item.value) && isString(item.title)
        ? [
            {
              value: item.value,
              title: item.title,
              line: isString(item.line) ? item.line : null,
              media: media(item.media),
              shape: shapeIn(item.shape),
            },
          ]
        : [],
    ),
  }));
}

/**
 * Reads a file's shape and length from the file, a clip's from its first bytes alone.
 *
 * @param file The file.
 * @returns What it says, or {@link UNKNOWN} for one that cannot be read.
 */
function measure(file: UiMedia): Promise<Measure> {
  return new Promise((resolve) => {
    if (file.kind !== 'video') {
      const picture = new Image();
      picture.onload = () => {
        resolve({ aspect: aspectOf(picture.naturalWidth, picture.naturalHeight) ?? WIDE_ASPECT, seconds: null });
      };
      picture.onerror = () => {
        resolve(UNKNOWN);
      };
      picture.src = file.thumb_url ?? file.url;
      return;
    }
    const clip = document.createElement('video');
    clip.preload = 'metadata';
    clip.onloadedmetadata = () => {
      resolve({
        aspect: aspectOf(clip.videoWidth, clip.videoHeight) ?? WIDE_ASPECT,
        seconds: Number.isFinite(clip.duration) ? clip.duration : null,
      });
      clip.removeAttribute('src');
      clip.load();
    };
    clip.onerror = () => {
      resolve(UNKNOWN);
    };
    clip.src = file.url;
  });
}

/**
 * Measures files, each once however often its address is signed afresh.
 *
 * @param files The files.
 * @returns What each has said so far, by its name.
 */
function useMeasures(files: readonly UiMedia[]): ReadonlyMap<string, Measure> {
  const [measures, setMeasures] = useState<ReadonlyMap<string, Measure>>(new Map());
  const asked = useRef(new Set<string>());
  useEffect(() => {
    for (const file of files) {
      if (!asked.current.has(file.name)) {
        asked.current.add(file.name);
        void measure(file).then((found) => {
          setMeasures((known) => new Map(known).set(file.name, found));
        });
      }
    }
  }, [files]);
  return measures;
}

/**
 * Whether a while has passed.
 *
 * @param milliseconds How long.
 * @returns `true` from then on.
 */
function useElapsed(milliseconds: number): boolean {
  const [elapsed, setElapsed] = useState(false);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setElapsed(true);
    }, milliseconds);
    return () => {
      window.clearTimeout(timer);
    };
  }, [milliseconds]);
  return elapsed;
}

/**
 * What tells an item from the others on the page: its value, whose type counts (`1` is not `"1"`).
 *
 * @param value The item's value.
 * @returns The key.
 */
function keyOf(value: Scalar): string {
  return JSON.stringify(value);
}

/**
 * Renders the card's files.
 *
 * @param props The component's props.
 * @returns The showcase, or its empty shape while the shapes it needs are read.
 */
export function FileShowcase({ node }: ViewProps) {
  const card = useCard();
  const input = useInput(node);
  const { media } = card;
  const given = useMemo(() => tabsIn(node, media), [node, media]);
  const listed = useMemo(() => given.flatMap((tab) => tab.items), [given]);
  const files = useMemo(() => listed.flatMap((item) => item.media ?? []), [listed]);
  const measures = useMeasures(files);
  const late = useElapsed(PATIENCE_MS);

  const tabs = useMemo(
    () =>
      given.map((tab): ShowcaseTab => {
        const shown = tab.items.flatMap((item) => (item.media === null ? [] : [{ ...item.media, name: item.title }]));
        const set = viewerItems(shown);
        return {
          id: tab.label,
          label: tab.label,
          pieces: tab.items.map((item): Piece => {
            const file = item.media;
            const found = file === null ? undefined : measures.get(file.name);
            const shape = item.shape ?? shapeOf(found?.aspect ?? WIDE_ASPECT);
            const film = file?.kind === 'video';
            // The small picture is a card's size, not that of one across the whole showcase.
            const picture = film ? file.thumb_url : shape === 'ultrawide' ? file?.url : (file?.thumb_url ?? file?.url);
            return {
              key: keyOf(item.value),
              name: item.title,
              line: item.line,
              shape,
              poster: picture ?? null,
              clip: film ? file.url : null,
              seconds: found?.seconds ?? null,
              opens: file === null ? undefined : { items: set, index: set.findIndex((one) => one.url === file.url) },
            };
          }),
        };
      }),
    [given, measures],
  );

  if (!late && listed.some((item) => item.shape === null && item.media !== null && !measures.has(item.media.name))) {
    return <ShowcaseBlank />;
  }
  const answers = idOf(node) !== null;
  const pieces = tabs.flatMap((tab) => tab.pieces);
  const picked = answers && isPickedItem(input.value) ? keyOf(input.value.id) : null;
  return (
    <Showcase
      label={input.label}
      tabs={tabs}
      borrow={false}
      frames={new Set(pieces.map((piece) => piece.shape)).size > 1}
      kept={answers && card.locked ? (pieces.find((piece) => piece.key === picked) ?? null) : undefined}
      choice={
        answers
          ? {
              picked,
              disabled: input.frozen,
              onPick: (piece) => {
                const item = listed.find((one) => keyOf(one.value) === piece.key);
                if (item !== undefined) {
                  input.set({ id: item.value, name: item.title });
                }
              },
            }
          : null
      }
    />
  );
}
