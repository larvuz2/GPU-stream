/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The values a card's inputs hold: what each starts as, how each reads in words, and when two
 * of them are the same.
 *
 * A card's answer is `{id: value}`, and the shape of a value is its component's: a number for a
 * slider, an option's value for a select, a list for checkboxes, an order for a reorderable
 * list, a view for a 3D model, each layer's visibility and opacity for a composite, the library
 * entry a file the person gave became, the card picked on a showcase, the video style picked or
 * the person's own, the style, light, and color of a look. This module
 * is the one place that knows those shapes. The functions are taken by component in
 * `registry.ts`, beside the renderers, so a component's start, its words, and its drawing are
 * registered together.
 * @module
 */
import { isBoolean, isNumber, isRecord, isString } from '../../lib/narrow';
import { flag, idOf, isScalar, items, number, options, show, text, type Scalar, type UiNode } from './tree';

/** Where a 3D model is seen from. */
export interface ModelView {
  /** Degrees around the model, 0 facing its front. */
  azimuth: number;
  /** Degrees above its middle. */
  elevation: number;
  /** How close: 1 frames the whole model, 2 is twice as near. */
  zoom: number;
}

/** One layer of a composite, as the person set it. */
export interface LayerSetting {
  /** Whether it is drawn. */
  visible: boolean;
  /** How opaque, 0 to 100. */
  opacity: number;
}

/** A composite's answer: the layer in the inspector, and every layer's setting by name. */
export interface LayersValue {
  selected: string;
  layers: Record<string, LayerSetting>;
}

/** A file the person gave an `upload` input, as the entry of the project's library it became. */
export interface UploadedFile {
  /** The entry's tag, which is how the agent names it. */
  tag: string;
  /** The file's name. */
  name: string;
  /** What the file is: `image`, `video`, `audio`, or `file`. */
  kind: string;
}

/** A style of the style library picked on a `style_picker`: its id, which the agent acts on, and its name. */
export interface PickedStyle {
  /** The style's identifier, such as `cf-503`. */
  id: string;
  /** Its name, as the person read it. */
  name: string;
}

/** A card picked on a `showcase`, as what it answers with and what the person read on it. */
export interface PickedItem {
  /** Its value; from a library, its kind's identifier, with a film's after it where one was picked. */
  id: Scalar;
  /** Its title. */
  name: string;
}

/**
 * A style of the person's own given on a `style_picker` in place of one of the library's: their
 * line, empty where a picture attached to the same message says it all.
 */
export interface OwnStyle {
  own: true;
  /** How they put it in words. */
  line: string;
}

/**
 * A `look_picker`'s answer: what is picked of each part the card asks. A style in the person's own
 * words (`own`) stands in place of `style`, with any picture attached to the same message.
 */
export interface LookValue {
  style?: PickedStyle;
  light?: PickedStyle;
  color?: PickedStyle;
  own?: { line: string };
}

/** The parts of a look, in the order of its tabs: the value's key, the card's list, and the name the person reads. */
export const LOOK_PARTS = [
  { part: 'style', list: 'styles', label: 'Style' },
  { part: 'light', list: 'lights', label: 'Lighting' },
  { part: 'color', list: 'colors', label: 'Color' },
] as const;

/** One part of a look. */
export type LookPart = (typeof LOOK_PARTS)[number]['part'];

/** One layer of a composite, as the card defines it. */
export interface LayerSpec {
  name: string;
  src: string;
  visible: boolean;
  opacity: number;
  blend: string;
}

/**
 * Keeps a number inside a range.
 *
 * @param value The number.
 * @param low The least it may be.
 * @param high The most it may be.
 * @returns The number, or the bound it passed.
 */
export function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}

/**
 * Whether a value is a 3D model's view.
 *
 * @param value The value to check.
 * @returns `true` for an azimuth, an elevation, and a zoom.
 */
export function isModelView(value: unknown): value is ModelView {
  return isRecord(value) && isNumber(value.azimuth) && isNumber(value.elevation) && isNumber(value.zoom);
}

/**
 * Whether a value is one layer's setting.
 *
 * @param value The value to check.
 * @returns `true` for a visibility and an opacity.
 */
function isLayerSetting(value: unknown): value is LayerSetting {
  return isRecord(value) && isBoolean(value.visible) && isNumber(value.opacity);
}

/**
 * Whether a value is a composite's answer.
 *
 * @param value The value to check.
 * @returns `true` for a selected layer and a setting per layer.
 */
export function isLayersValue(value: unknown): value is LayersValue {
  return (
    isRecord(value) &&
    isString(value.selected) &&
    isRecord(value.layers) &&
    Object.values(value.layers).every(isLayerSetting)
  );
}

/**
 * Whether a value is a file's entry in the library.
 *
 * @param value The value to check.
 * @returns `true` for a tag, a name, and a kind.
 */
export function isUploadedFile(value: unknown): value is UploadedFile {
  return isRecord(value) && isString(value.tag) && isString(value.name) && isString(value.kind);
}

/**
 * A file's name as plain words, for telling a recording by its name: no ending, no case, and
 * hyphens, underscores, and spaces alike.
 *
 * @param name The name.
 * @returns The words, such as `para 1` for `para-1.m4a`.
 */
function plainWords(name: string): string {
  return name
    .replace(/\.[a-z0-9]+$/i, '')
    .toLowerCase()
    .split(/[\s_-]+/)
    .filter((word) => word !== '')
    .join(' ');
}

/**
 * Whether the file an `upload` input holds is the recording it made: a recording is named after
 * its input (`Recorder.tsx`), where an attached file keeps its own name.
 *
 * @param node The input.
 * @param file The file it holds.
 * @returns `true` for an input that records, holding a file named after it.
 */
export function isRecordingOf(node: UiNode, file: UploadedFile): boolean {
  const id = idOf(node);
  return flag(node, 'record') && id !== null && plainWords(file.name) === plainWords(id);
}

/**
 * Whether a value is a style of the library picked on a style picker.
 *
 * @param value The value to check.
 * @returns `true` for an identifier and a name.
 */
export function isPickedStyle(value: unknown): value is PickedStyle {
  return isRecord(value) && isString(value.id) && isString(value.name);
}

/**
 * Whether a value is a card picked on a showcase.
 *
 * @param value The value to check.
 * @returns `true` for a value and a title.
 */
export function isPickedItem(value: unknown): value is PickedItem {
  return isRecord(value) && isScalar(value.id) && isString(value.name);
}

/**
 * Whether a value is a style of the person's own given on a style picker.
 *
 * @param value The value to check.
 * @returns `true` for `own` and a line.
 */
export function isOwnStyle(value: unknown): value is OwnStyle {
  return isRecord(value) && value.own === true && isString(value.line);
}

/**
 * Whether a value is a look picker's answer.
 *
 * @param value The value to check.
 * @returns `true` for a record whose parts, where there are any, are each a pick or a line.
 */
export function isLookValue(value: unknown): value is LookValue {
  return (
    isRecord(value) &&
    LOOK_PARTS.every(({ part }) => value[part] === undefined || isPickedStyle(value[part])) &&
    (value.own === undefined || (isRecord(value.own) && isString(value.own.line)))
  );
}

/**
 * What a look picker starts at: the first of each list it offers, which is the recommendation,
 * under the name the control plane wrote beside it (`names`), so neither library is needed for it.
 *
 * @param node The `look_picker`.
 * @returns The picks.
 */
function startLook(node: UiNode): LookValue {
  const names = isRecord(node.props.names) ? node.props.names : {};
  const start: LookValue = {};
  for (const { part, list } of LOOK_PARTS) {
    const ids = node.props[list];
    const first: unknown = Array.isArray(ids) ? ids[0] : undefined;
    if (isString(first)) {
      const name = names[first];
      start[part] = { id: first, name: isString(name) ? name : first };
    }
  }
  return start;
}

/**
 * A look picker's answer in words, each part named.
 *
 * @param value The answer.
 * @returns "Style: Cinematic · Lighting: Golden hour · Color: Teal and orange".
 */
export function lookWords(value: unknown): string {
  if (!isLookValue(value)) {
    return show(value);
  }
  return LOOK_PARTS.flatMap(({ part, label }) => {
    if (part === 'style' && value.own !== undefined) {
      const line = value.own.line.trim();
      return [line === '' ? 'Style: my own' : `Style: my own, “${line}”`];
    }
    const picked = value[part];
    return picked === undefined ? [] : [`${label}: ${picked.name}`];
  }).join(' · ');
}

/**
 * A style picker's answer in words, as the message that locks it says it: the style's name, or
 * the person's own style with their line.
 *
 * @param value The answer.
 * @returns "Rain lenses", "My own style: “grainy, like a home video”".
 */
export function styleWords(value: unknown): string {
  if (isPickedStyle(value)) {
    return value.name;
  }
  if (isOwnStyle(value)) {
    const line = value.line.trim();
    return line === '' ? 'My own style' : `My own style: “${line}”`;
  }
  return show(value);
}

/**
 * Reads a composite's layers.
 *
 * @param node The `layers` component.
 * @returns Its layers, the first at the bottom.
 */
export function layerSpecs(node: UiNode): LayerSpec[] {
  return items(node, 'layers', 'layer').flatMap((item): LayerSpec[] => {
    if (!isString(item.name) || !isString(item.src)) {
      return [];
    }
    return [
      {
        name: item.name,
        src: item.src,
        visible: item.visible !== false,
        opacity: isNumber(item.opacity) ? clamp(item.opacity, 0, 100) : 100,
        blend: isString(item.blend) ? item.blend : 'normal',
      },
    ];
  });
}

/**
 * The range of a slider or a number input.
 *
 * @param node The component.
 * @returns Its least and most, either of which a number input may leave open, and its step.
 */
export function range(node: UiNode): { min: number | null; max: number | null; step: number } {
  const step = number(node, 'step');
  return { min: number(node, 'min'), max: number(node, 'max'), step: step !== null && step > 0 ? step : 1 };
}

/**
 * What a slider or a number input starts at: its value, else zero where the range holds it, else its least.
 *
 * @param node The component.
 * @returns The number.
 */
function startNumber(node: UiNode): number {
  const { min, max } = range(node);
  const given = number(node, 'value') ?? 0;
  return clamp(given, min ?? -Infinity, max ?? Infinity);
}

/**
 * What an input of one choice starts at.
 *
 * @param node The component.
 * @returns Its value where that is one of its options, else its first option, else nothing.
 */
function startChoice(node: UiNode): Scalar | null {
  const values = options(node).map((option) => option.value);
  const given = node.props.value;
  return isScalar(given) && values.includes(given) ? given : (values[0] ?? null);
}

/**
 * What an input of several choices starts at.
 *
 * @param node The component.
 * @param allowed The values that may be chosen.
 * @returns The ones of its value that are allowed.
 */
function startChoices(node: UiNode, allowed: Scalar[]): Scalar[] {
  const given = node.props.value;
  return Array.isArray(given) ? allowed.filter((value) => given.includes(value)) : [];
}

/**
 * The first cell of each of a table's rows, which is what a picked row answers with.
 *
 * @param node The `table` component.
 * @returns The cells, one per row that has one.
 */
export function rowKeys(node: UiNode): Scalar[] {
  const rows: unknown = node.props.rows;
  if (!Array.isArray(rows)) {
    return [];
  }
  return rows.flatMap((row: unknown): Scalar[] => {
    const first: unknown = Array.isArray(row) ? row[0] : undefined;
    return isScalar(first) ? [first] : [];
  });
}

/**
 * The value each of a `tabs` component's tabs answers with.
 *
 * @param node The `tabs` component.
 * @returns One value per tab: its `value`, else its label.
 */
export function tabValues(node: UiNode): Scalar[] {
  return node.children.map((tab, index) => {
    const value = tab.props.value;
    return isScalar(value) ? value : (text(tab, 'label') ?? index);
  });
}

/** What each component that answers starts as. */
export const STARTS = {
  slider: startNumber,
  number: startNumber,
  select: startChoice,
  segmented: startChoice,
  toggle: (node: UiNode): boolean => flag(node, 'value'),
  checkboxes: (node: UiNode): Scalar[] =>
    startChoices(
      node,
      options(node).map((option) => option.value),
    ),
  field: (node: UiNode): string => text(node, 'value') ?? '',
  color: (node: UiNode): string => {
    const given = node.props.value;
    const suggested: unknown = Array.isArray(node.props.suggest) ? node.props.suggest[0] : undefined;
    return isString(given) ? given : isString(suggested) ? suggested : (text(node, 'value') ?? '');
  },
  pick: (node: UiNode): Scalar | Scalar[] | null => {
    const values = options(node).map((option) => option.value);
    const given = node.props.value;
    if (flag(node, 'many')) {
      return startChoices(node, values);
    }
    return isScalar(given) && values.includes(given) ? given : null;
  },
  reorder: (node: UiNode): Scalar[] => options(node).map((option) => option.value),
  tabs: (node: UiNode): Scalar | null => tabValues(node)[0] ?? null,
  table: (node: UiNode): Scalar | Scalar[] | null => {
    const keys = rowKeys(node);
    const given = node.props.value;
    if (text(node, 'pick') === 'many') {
      return startChoices(node, keys);
    }
    return isScalar(given) && keys.includes(given) ? given : null;
  },
  model: (node: UiNode): ModelView => ({
    azimuth: number(node, 'azimuth') ?? 0,
    elevation: number(node, 'elevation') ?? 0,
    zoom: 1,
  }),
  upload: (): null => null,
  style_picker: (): null => null,
  look_picker: startLook,
  showcase: (): null => null,
  layers: (node: UiNode): LayersValue => {
    const layers = layerSpecs(node);
    return {
      selected: layers.at(-1)?.name ?? '',
      layers: Object.fromEntries(
        layers.map((layer): [string, LayerSetting] => [layer.name, { visible: layer.visible, opacity: layer.opacity }]),
      ),
    };
  },
};

/**
 * Writes a chosen option, or several, by the labels the person read.
 *
 * @param node The component whose options they are.
 * @param value The value or values chosen.
 * @returns The labels, or the values themselves where no option carries them.
 */
function chosenWords(node: UiNode, value: unknown): string {
  const labels = new Map(options(node).map((option) => [option.value, option.label]));
  const name = (one: unknown): string => (isScalar(one) ? (labels.get(one) ?? show(one)) : show(one));
  return Array.isArray(value) ? (value.length === 0 ? '—' : value.map(name).join(', ')) : name(value);
}

/**
 * Writes a number with its unit.
 *
 * @param node The slider or number input.
 * @param value Its value.
 * @returns The number, a leading `$` before it or any other unit after it.
 */
export function withUnit(node: UiNode, value: unknown): string {
  const unit = text(node, 'unit') ?? '';
  const words = show(value);
  return unit === '$' ? `$${words}` : `${words}${unit}`;
}

/** How each component's value reads in words, where that is more than the value itself. */
export const WORDS = {
  slider: withUnit,
  number: withUnit,
  select: chosenWords,
  segmented: chosenWords,
  checkboxes: chosenWords,
  pick: chosenWords,
  reorder: (node: UiNode, value: unknown): string => {
    const labels = new Map(options(node).map((option) => [option.value, option.label]));
    const order = Array.isArray(value) ? value : [];
    return order.map((one: unknown) => (isScalar(one) ? (labels.get(one) ?? show(one)) : show(one))).join(' → ');
  },
  tabs: (node: UiNode, value: unknown): string => {
    const index = tabValues(node).findIndex((one) => one === value);
    const tab = node.children[index];
    return tab === undefined ? show(value) : (text(tab, 'label') ?? show(value));
  },
  // A recording is named after its input, so its name would only repeat the input's.
  upload: (node: UiNode, value: unknown): string =>
    isUploadedFile(value) ? (isRecordingOf(node, value) ? 'recorded' : value.name) : show(value),
  style_picker: (_node: UiNode, value: unknown): string => styleWords(value),
  look_picker: (_node: UiNode, value: unknown): string => lookWords(value),
  showcase: (_node: UiNode, value: unknown): string => (isPickedItem(value) ? value.name : show(value)),
  model: (_node: UiNode, value: unknown): string =>
    isModelView(value)
      ? `${Math.round(value.azimuth)}° around, ${Math.round(value.elevation)}° up, ${show(value.zoom)}× zoom`
      : show(value),
  layers: (_node: UiNode, value: unknown): string =>
    isLayersValue(value)
      ? Object.entries(value.layers)
          .map(([name, layer]) => `${name} ${layer.visible ? `${Math.round(layer.opacity)}%` : 'hidden'}`)
          .join(', ')
      : show(value),
};

/**
 * Whether two values are the same plain data: equal scalars, lists equal in order, records equal
 * by their keys.
 *
 * @param one A value.
 * @param other Another.
 * @returns Whether they are the same answer.
 */
export function sameValue(one: unknown, other: unknown): boolean {
  if (Array.isArray(one) || Array.isArray(other)) {
    return (
      Array.isArray(one) &&
      Array.isArray(other) &&
      one.length === other.length &&
      one.every((item, index) => sameValue(item, other[index]))
    );
  }
  if (isRecord(one) && isRecord(other)) {
    const keys = Object.keys(one);
    return keys.length === Object.keys(other).length && keys.every((key) => sameValue(one[key], other[key]));
  }
  return one === other;
}

/**
 * Whether a value is nothing: no choice, no words, an empty list.
 *
 * @param value The value.
 * @returns `true` for a value a required input may not be locked in with.
 */
export function isEmpty(value: unknown): boolean {
  return value === null || value === undefined || value === '' || (Array.isArray(value) && value.length === 0);
}
