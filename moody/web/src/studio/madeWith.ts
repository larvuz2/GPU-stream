/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the settings view (`MadeWith.tsx`) reads a model call's record: the prompt cut into lines
 * whose mentions of a reference are found, the settings in the order they are shown, and the
 * rest as rows.
 *
 * A prompt names a reference in two ways. The model is given place names (`Image 1`, `@Image1`,
 * `Video 2`, `Audio 1`, in the form its endpoint takes), and the agent writes library tags
 * (`@mara`), which the control plane replaces with those place names before the call. Both
 * resolve to the same reference: a tag by the reference's `tag`, a place name by its `label`,
 * whatever its spacing, its case, or its `@`. A mention that resolves to nothing stays text, so
 * "Image 3" in a call that sent two pictures is never drawn as one, and an address such as
 * `a@b.com` is not a mention at all.
 *
 * A line that opens with a bracketed heading (`[Shot 1]`) keeps it apart, so a long structured
 * prompt reads by its sections; every line break is kept.
 * @module
 */
import type { MadeWith, MadeWithReference, MadeWithValue } from '../lib/api';
import { normalizeTag } from './present';

/** A run of a prompt's text, or a mention of one of the call's references. */
export type PromptPart =
  | {
      /** The text as written. */
      text: string;
      reference?: never;
    }
  | {
      /** The mention as written. */
      text: string;
      /** The index of the reference it names, in {@link MadeWith.references}. */
      reference: number;
    };

/** One line of a prompt: a bracketed heading it opens with, where it has one, and the rest. */
export interface PromptLine {
  /** The heading, brackets and all, such as `[Shot 1]`. */
  heading?: string;
  /** The rest of the line. */
  parts: PromptPart[];
}

/**
 * A mention: a tag (`@mara`, `@Image1`) not inside a word or an address, or a place name
 * (`Image 1`, `Video2`) that starts a word and ends its number.
 */
const MENTION = /(?<![\p{L}\p{N}_.@])@[\p{L}\p{N}]+(?:[-_][\p{L}\p{N}]+)*|(?<![\p{L}\p{N}_])(?:Image|Video|Audio) ?\p{N}+(?!\p{N})/gu;

/** A place name, with or without its `@` or its space, in any case. */
const PLACE = /^@?(image|video|audio) ?(\p{N}+)$/iu;

/** A bracketed heading at the start of a line, and the space after it. */
const HEADING = /^(\s*\[[^\]\n]{1,80}\])\s*/u;

/**
 * Writes a place name the way labels are compared: lowercase, with no space and no `@`.
 *
 * @param text The place name or label.
 * @returns Its key, such as `image1`, or `null` for text that is no place name.
 */
function placeKey(text: string): string | null {
  const match = PLACE.exec(text.trim());
  return match === null ? null : `${(match[1] ?? '').toLowerCase()}${match[2] ?? ''}`;
}

/**
 * Finds the reference a mention names.
 *
 * @param mention The mention as written.
 * @param references The call's references.
 * @returns The reference's index, or `-1` where it names none.
 */
export function mentionedReference(mention: string, references: readonly MadeWithReference[]): number {
  if (mention.startsWith('@')) {
    const tag = normalizeTag(mention);
    const tagged = references.findIndex((reference) => reference.tag !== undefined && normalizeTag(reference.tag) === tag);
    if (tagged >= 0) {
      return tagged;
    }
  }
  const key = placeKey(mention);
  return key === null ? -1 : references.findIndex((reference) => placeKey(reference.label) === key);
}

/**
 * Cuts text into runs and the mentions of a reference in it.
 *
 * @param text The text.
 * @param references The call's references.
 * @returns The parts, in order; text with no mention is one part.
 */
export function mentionParts(text: string, references: readonly MadeWithReference[]): PromptPart[] {
  const parts: PromptPart[] = [];
  let from = 0;
  for (const match of text.matchAll(MENTION)) {
    const reference = mentionedReference(match[0], references);
    if (reference < 0) {
      continue;
    }
    if (match.index > from) {
      parts.push({ text: text.slice(from, match.index) });
    }
    parts.push({ text: match[0], reference });
    from = match.index + match[0].length;
  }
  if (from < text.length || parts.length === 0) {
    parts.push({ text: text.slice(from) });
  }
  return parts;
}

/**
 * Cuts a prompt into its lines, each with its heading apart and its mentions found.
 *
 * @param prompt The prompt.
 * @param references The call's references.
 * @returns The lines, one for every line of the prompt, empty ones too.
 */
export function promptLines(prompt: string, references: readonly MadeWithReference[]): PromptLine[] {
  return prompt.split(/\r?\n/).map((line) => {
    const heading = HEADING.exec(line);
    if (heading === null) {
      return { parts: mentionParts(line, references) };
    }
    const rest = line.slice(heading[0].length);
    return { heading: (heading[1] ?? '').trim(), parts: rest === '' ? [] : mentionParts(rest, references) };
  });
}

/**
 * The prompt the view shows: the prompt as the model received it, else as the agent wrote it.
 *
 * @param record The record.
 * @returns The prompt, or `''` for a call that had none.
 */
export function shownPrompt(record: MadeWith): string {
  return record.sent_prompt ?? record.prompt ?? '';
}

/** The settings the chips show, in their order; every other setting is a row under "More". */
const CHIP_SETTINGS = ['aspect_ratio', 'resolution', 'duration', 'audio', 'count', 'seed'] as const;

/** One of the settings the view shows as a chip. */
export interface SettingChip {
  /** What the chip says, such as `9:16 · 720p` or `15s`. */
  text: string;
  /** What the setting is, for its tooltip and its accessible name. */
  name: string;
}

/**
 * Writes a length in seconds as a chip says it: `15s`, or the value as sent where it is not a number.
 *
 * @param value The length as sent.
 * @returns The length.
 */
function lengthText(value: MadeWithValue): string {
  const seconds = typeof value === 'number' ? value : typeof value === 'string' && /^\d+(\.\d+)?$/.test(value) ? Number(value) : null;
  return seconds === null ? String(value) : `${String(seconds)}s`;
}

/**
 * The settings shown as quiet chips, in their order: the shape and resolution together, the
 * length, sound on or off, the count, and the seed (the one sent, else the one the model answered
 * with).
 *
 * @param record The record.
 * @returns The chips, leaving out each setting the call did not send.
 */
export function settingChips(record: MadeWith): SettingChip[] {
  const { settings } = record;
  const chips: SettingChip[] = [];
  const frame = [settings.aspect_ratio, settings.resolution].filter((value) => value !== undefined).map(String);
  if (frame.length > 0) {
    chips.push({ text: frame.join(' · '), name: 'Aspect ratio and resolution' });
  }
  if (settings.duration !== undefined) {
    chips.push({ text: lengthText(settings.duration), name: 'Length' });
  }
  if (typeof settings.audio === 'boolean') {
    chips.push({ text: settings.audio ? 'Sound on' : 'Sound off', name: 'Sound' });
  }
  if (settings.count !== undefined) {
    chips.push({ text: `×${String(settings.count)}`, name: 'Count' });
  }
  const seed = settings.seed ?? record.seed_out;
  if (seed !== undefined) {
    chips.push({ text: `Seed ${String(seed)}`, name: 'Seed' });
  }
  return chips;
}

/**
 * Writes an input's value as a row shows it: a string as itself, anything else as its JSON.
 *
 * @param json The value as JSON, as the record keeps the other inputs.
 * @returns The value.
 */
function valueText(json: string): string {
  try {
    const value: unknown = JSON.parse(json);
    return typeof value === 'string' ? value : json;
  } catch {
    return json;
  }
}

/**
 * The rows under "More": the model's endpoint, each setting no chip shows (`audio` among them
 * where it is no switch), and the other inputs, each as its name and value.
 *
 * @param record The record.
 * @returns The rows, in that order.
 */
export function moreRows(record: MadeWith): [string, string][] {
  const rows: [string, string][] = [];
  if (record.endpoint !== undefined) {
    rows.push(['endpoint', record.endpoint]);
  }
  for (const [name, value] of Object.entries(record.settings)) {
    const chipped = CHIP_SETTINGS.some((chip) => chip === name) && !(name === 'audio' && typeof value !== 'boolean');
    if (!chipped) {
      rows.push([name, String(value)]);
    }
  }
  for (const [name, json] of record.other) {
    rows.push([name, valueText(json)]);
  }
  return rows;
}

/** The references the call sent as its frames, by slot, where it sent any. */
export interface FrameSlots {
  /** The first frame's index, in {@link MadeWith.references}. */
  first?: number;
  /** The last frame's index. */
  last?: number;
}

/**
 * The call's frame slots: the indexes the record names, else the references whose role is a frame.
 *
 * @param record The record.
 * @returns The slots, empty for a call that has none.
 */
export function frameSlots(record: MadeWith): FrameSlots {
  const byRole = (role: string): number | undefined => {
    const index = record.references.findIndex((reference) => reference.role === role);
    return index < 0 ? undefined : index;
  };
  const first = record.frames.first ?? byRole('first_frame');
  const last = record.frames.last ?? byRole('last_frame');
  return { ...(first === undefined ? {} : { first }), ...(last === undefined ? {} : { last }) };
}

/**
 * Writes a length as a reference's tile shows it, `00:05` or `01:12`.
 *
 * @param seconds The length in seconds.
 * @returns The length, in minutes and seconds.
 */
export function clockText(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  const minutes = Math.floor(whole / 60);
  return `${String(minutes).padStart(2, '0')}:${String(whole % 60).padStart(2, '0')}`;
}

/**
 * What a mention's chip says: a place name as the label the model was given (`@Image1` reads
 * `Image 1`), a library tag as written, so a reader sees the entry it named.
 *
 * @param written The mention as the prompt wrote it.
 * @param reference The reference it names.
 * @returns The chip's text.
 */
export function chipText(written: string, reference: MadeWithReference): string {
  return placeKey(written) === null ? written : reference.label;
}
