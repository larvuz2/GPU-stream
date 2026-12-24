/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A chart written in a reply: a `chart` block of JSON, drawn by the interactive cards' own chart.
 *
 * The block is the card catalog's `chart` component (`moody/ui.json`) written inline, so a figure
 * in prose and one on a card are the same drawing: ranked bars, a line or an area over an ordered
 * axis, or the shares of a whole. It reads
 * `{"kind": "bar" | "line" | "area" | "share", "label": "…", "unit": "$", "data": [{"label": "…", "value": 1}]}`,
 * and is lenient where models are: `type` for `kind`, `title` for `label`, and `data` as an object
 * of label to value. The chart stands in a card of its own with no inputs, so nothing on it is
 * emphasized and nothing can be answered.
 *
 * What does not read as a chart shows as its source with the reason, never as an empty figure.
 * @module
 */
import { useMemo } from 'react';
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { Chart } from '../ui/components/Chart';
import { CardContext, type Card } from '../ui/context';
import type { UiNode } from '../ui/tree';
import { BlockFrame } from './BlockFrame';
import { CodeBody } from './CodeBlock';
import '../ui/ui.css';

/** The forms a chart takes. */
const KINDS = ['bar', 'line', 'area', 'share'] as const;

/** How many values a chart in prose draws. */
const MAX_POINTS = 200;

/** A card with nothing to answer, which the chart is drawn in. */
const STILL_CARD: Card = {
  state: {},
  set: () => undefined,
  media: () => null,
  frozen: true,
  locked: true,
  instant: false,
  upload: null,
  attachments: null,
  hold: () => undefined,
  sounds: new Set(),
  title: '',
  words: () => '',
  names: new Map(),
  uid: 'prose-chart',
};

/** A chart's props as the block gave them, or why the block is no chart. */
type Read = { ok: true; props: Record<string, unknown>; title: string } | { ok: false; why: string };

/**
 * Reads a chart block.
 *
 * @param text The block's JSON.
 * @returns The chart component's props, or why there are none.
 */
function readChart(text: string): Read {
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch {
    return { ok: false, why: 'This chart is not valid JSON.' };
  }
  if (!isRecord(parsed)) {
    return { ok: false, why: 'A chart is an object with its data.' };
  }
  const raw = parsed.data;
  const data = Array.isArray(raw)
    ? raw.flatMap((item: unknown): { label: string; value: number }[] =>
        isRecord(item) && isNumber(item.value) && Number.isFinite(item.value)
          ? [{ label: isString(item.label) ? item.label : isString(item.name) ? item.name : isString(item.x) ? item.x : isNumber(item.x) ? String(item.x) : '', value: item.value }]
          : [],
      )
    : isRecord(raw)
      ? Object.entries(raw).flatMap(([label, value]): { label: string; value: number }[] =>
          isNumber(value) && Number.isFinite(value) ? [{ label, value }] : [],
        )
      : [];
  if (data.length === 0) {
    return { ok: false, why: 'This chart has no values to draw.' };
  }
  const named = isString(parsed.kind) ? parsed.kind : isString(parsed.type) ? parsed.type : 'bar';
  const kind = KINDS.find((one) => one === named) ?? (named === 'pie' || named === 'donut' ? 'share' : 'bar');
  const label = isString(parsed.label) ? parsed.label : isString(parsed.title) ? parsed.title : null;
  return {
    ok: true,
    title: label ?? 'Chart',
    props: {
      kind,
      data: data.slice(0, MAX_POINTS),
      ...(label === null ? {} : { label }),
      ...(isString(parsed.unit) ? { unit: parsed.unit } : {}),
    },
  };
}

/** Props of {@link ChartBlock}. */
interface ChartBlockProps {
  /** The block's JSON. */
  text: string;
}

/**
 * Renders a chart block.
 *
 * @param props The component's props.
 * @returns The chart in its frame, or its source with the reason it could not be drawn.
 */
export function ChartBlock({ text }: ChartBlockProps) {
  const read = useMemo(() => readChart(text), [text]);
  if (!read.ok) {
    return (
      <BlockFrame label="Chart" copy={text} flush>
        <p className="rich-note">{read.why}</p>
        <CodeBody language="json" text={text} />
      </BlockFrame>
    );
  }
  const node: UiNode = { type: 'chart', path: 'chart', props: read.props, children: [] };
  return (
    <BlockFrame label="Chart" copy={text}>
      <CardContext.Provider value={STILL_CARD}>
        <div className="rich-chart">
          <Chart node={node} render={() => null} />
        </div>
      </CardContext.Provider>
    </BlockFrame>
  );
}
