/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The editing model of a take card: what the person changes on a take before it is made, as pure
 * functions over {@link TakeFields}, which the card (`TakeCard.tsx`) draws and the answer sends.
 *
 * A take's words are text in which a library tag (`@mara`) stands for an entry. The card shows each
 * tag the take names as a chip, so the text is read as segments ({@link segmentsOf}): runs of words
 * and tags, which join back to the same text ({@link textOf}). A tag the take does not name stays
 * words, as the control plane would refuse it. Editing works on the text, so a chip lives through
 * every edit around it.
 *
 * A take's time is a timeline from 0 to its length with no gap or overlap, the rule the control
 * plane holds it to (`takes.check_timeline`). The edits here keep it so: moving the line between
 * two beats ({@link moveBoundary}) gives one what the other loses; changing the length
 * ({@link setDuration}) lets the last beat take the difference, or shares it in proportion where
 * the last beat would be too short; adding a beat splits one, removing one gives its time to a
 * neighbor, and moving one keeps every beat's length and re-flows the starts. Times are tenths of
 * a second, as the control plane reads them. {@link timelineProblem} says what is wrong where a
 * take arrives broken.
 *
 * {@link History} keeps the takes as they were before each edit, for undo and redo, and
 * {@link pickable} orders the library entries a reference is added from: approved first.
 * @module
 */
import type {
  Asset,
  TakeBeat,
  TakeFields,
  TakeModel,
  TakeReference,
} from "../../lib/api";
import {
  arrayOf,
  isBoolean,
  isNumber,
  isRecord,
  isString,
  recordOf,
} from "../../lib/narrow";
import { standingOf, tagsInUse, type Standing } from "../libraryView";

/** The shortest a beat runs, in seconds, as `takes.SHORTEST_BEAT` holds it. */
export const SHORTEST_BEAT = 0.5;

/** The most beats a take has, as `takes.MOST_BEATS` holds it. */
export const MOST_BEATS = 16;

/** A tag as a take's words write it, as `takes.TAG_IN_TEXT` reads one. */
const TAG = /@[A-Za-z0-9][A-Za-z0-9_-]{0,47}/g;

/** A run of a take's words: plain text, or a tag the take names, which the card shows as a chip. */
export type Segment =
  | { kind: "text"; text: string }
  | { kind: "tag"; tag: string };

/**
 * A take's words as runs of text and the tags the take names.
 *
 * @param text The words.
 * @param named The tags the take names, lowercase with their `@`.
 * @returns The runs, in order; text runs never sit side by side.
 */
export function segmentsOf(
  text: string,
  named: ReadonlySet<string>,
): Segment[] {
  const segments: Segment[] = [];
  const words = (piece: string): void => {
    if (piece === "") {
      return;
    }
    const last = segments.at(-1);
    if (last?.kind === "text") {
      last.text += piece;
    } else {
      segments.push({ kind: "text", text: piece });
    }
  };
  let at = 0;
  for (const match of text.matchAll(TAG)) {
    const tag = match[0].toLowerCase();
    words(text.slice(at, match.index));
    if (named.has(tag)) {
      segments.push({ kind: "tag", tag });
    } else {
      words(match[0]);
    }
    at = match.index + match[0].length;
  }
  words(text.slice(at));
  return segments;
}

/**
 * The words that runs make.
 *
 * @param segments The runs.
 * @returns The text, each tag written as itself.
 */
export function textOf(segments: readonly Segment[]): string {
  return segments
    .map((segment) => (segment.kind === "tag" ? segment.tag : segment.text))
    .join("");
}

/**
 * The tags a take names, as {@link segmentsOf} reads them.
 *
 * @param take The take.
 * @returns Each reference's tag, lowercase.
 */
export function namedTags(take: TakeFields): Set<string> {
  return new Set(
    take.references.map((reference) => reference.tag.toLowerCase()),
  );
}

/**
 * A time as a take keeps it: to a tenth of a second.
 *
 * @param seconds The time.
 * @returns It, rounded.
 */
export function tenth(seconds: number): number {
  return Math.round(seconds * 10) / 10;
}

/**
 * A time as the card says it: whole seconds bare (`3`), else to a tenth (`2.5`).
 *
 * @param seconds The time.
 * @returns The words.
 */
export function secondsSaid(seconds: number): string {
  const rounded = tenth(seconds);
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
}

/**
 * The beats laid end to end from 0 at the given lengths, keeping their words.
 *
 * @param beats The beats, in their new order.
 * @param lengths How long each runs.
 * @returns The beats re-flowed.
 */
function laid(
  beats: readonly TakeBeat[],
  lengths: readonly number[],
): TakeBeat[] {
  let start = 0;
  return beats.map((beat, index) => {
    const end = tenth(start + (lengths[index] ?? 0));
    const placed = { ...beat, start: tenth(start), end };
    start = end;
    return placed;
  });
}

/**
 * How long each beat runs.
 *
 * @param beats The beats.
 * @returns Their lengths, in order.
 */
function lengthsOf(beats: readonly TakeBeat[]): number[] {
  return beats.map((beat) => tenth(beat.end - beat.start));
}

/**
 * Moves the line between a beat and the next, so one runs longer as the other runs shorter.
 *
 * @param beats The beats.
 * @param index The beat whose end moves.
 * @param seconds Where it is asked to end; held so both beats keep {@link SHORTEST_BEAT}.
 * @returns The beats; unchanged for the last beat, whose end is the take's length.
 */
export function moveBoundary(
  beats: readonly TakeBeat[],
  index: number,
  seconds: number,
): TakeBeat[] {
  const beat = beats[index];
  const next = beats[index + 1];
  if (beat === undefined || next === undefined || !Number.isFinite(seconds)) {
    return [...beats];
  }
  const end = tenth(
    Math.min(
      Math.max(seconds, beat.start + SHORTEST_BEAT),
      next.end - SHORTEST_BEAT,
    ),
  );
  return beats.map((each, at) =>
    at === index
      ? { ...each, end }
      : at === index + 1
        ? { ...each, start: end }
        : each,
  );
}

/**
 * Changes a take's length and re-flows its beats to it.
 *
 * The last beat takes the difference where it stays at least {@link SHORTEST_BEAT}; otherwise
 * every beat is scaled in proportion, and the last ends on the length exactly.
 *
 * @param take The take.
 * @param duration Its new length, in whole seconds.
 * @returns The take.
 */
export function setDuration(take: TakeFields, duration: number): TakeFields {
  const lengths = lengthsOf(take.beats);
  const last = lengths.length - 1;
  const total = lengths.reduce((sum, length) => sum + length, 0);
  const lastLength = (lengths[last] ?? 0) + duration - total;
  let scaled: number[];
  if (lastLength >= SHORTEST_BEAT) {
    scaled = lengths.map((length, index) =>
      index === last ? tenth(lastLength) : length,
    );
  } else {
    scaled = lengths.map((length) =>
      Math.max(SHORTEST_BEAT, tenth((length * duration) / (total || 1))),
    );
    const rest = scaled.slice(0, last).reduce((sum, length) => sum + length, 0);
    scaled[last] = tenth(duration - rest);
  }
  return {
    ...take,
    duration_seconds: duration,
    beats: laid(take.beats, scaled),
  };
}

/**
 * Adds a beat by splitting one in two at its middle; the new one, after it, starts empty.
 *
 * @param beats The beats.
 * @param index The beat to split.
 * @returns The beats; unchanged where the beat is too short to split or the take has
 *   {@link MOST_BEATS}.
 */
export function splitBeat(
  beats: readonly TakeBeat[],
  index: number,
): TakeBeat[] {
  const beat = beats[index];
  if (
    beat === undefined ||
    beats.length >= MOST_BEATS ||
    beat.end - beat.start < 2 * SHORTEST_BEAT
  ) {
    return [...beats];
  }
  const middle = tenth((beat.start + beat.end) / 2);
  const added: TakeBeat = {
    start: middle,
    end: beat.end,
    action: "",
    camera: "",
    sound: "",
  };
  return [
    ...beats.slice(0, index),
    { ...beat, end: middle },
    added,
    ...beats.slice(index + 1),
  ];
}

/**
 * Removes a beat, giving its time to the beat before it, or after it for the first.
 *
 * @param beats The beats.
 * @param index The beat to remove.
 * @returns The beats; unchanged for a take's only beat.
 */
export function removeBeat(
  beats: readonly TakeBeat[],
  index: number,
): TakeBeat[] {
  if (beats.length <= 1 || beats[index] === undefined) {
    return [...beats];
  }
  const lengths = lengthsOf(beats);
  const into = index === 0 ? 1 : index - 1;
  lengths[into] = tenth((lengths[into] ?? 0) + (lengths[index] ?? 0));
  return laid(
    beats.filter((_, at) => at !== index),
    lengths.filter((_, at) => at !== index),
  );
}

/**
 * Moves a beat one place earlier or later; every beat keeps its length and the starts re-flow.
 *
 * @param beats The beats.
 * @param index The beat to move.
 * @param by `-1` for earlier, `1` for later.
 * @returns The beats; unchanged where the beat cannot move that way.
 */
export function moveBeat(
  beats: readonly TakeBeat[],
  index: number,
  by: -1 | 1,
): TakeBeat[] {
  const other = index + by;
  if (beats[index] === undefined || beats[other] === undefined) {
    return [...beats];
  }
  const swapped = (at: number): number =>
    at === index ? other : at === other ? index : at;
  const lengths = lengthsOf(beats);
  return laid(
    beats.map((beat, at) => beats[swapped(at)] ?? beat),
    beats.map((_, at) => lengths[swapped(at)] ?? 0),
  );
}

/**
 * What is wrong with a take's timeline, as the control plane would say it, or `null`.
 *
 * @param beats The beats.
 * @param duration The take's length.
 * @returns The first problem, in words.
 */
export function timelineProblem(
  beats: readonly TakeBeat[],
  duration: number,
): string | null {
  const first = beats[0];
  if (first === undefined) {
    return "A take has at least one beat.";
  }
  if (first.start !== 0) {
    return `The first beat starts at 0, not ${secondsSaid(first.start)}s.`;
  }
  for (const [index, beat] of beats.entries()) {
    if (tenth(beat.end - beat.start) < SHORTEST_BEAT) {
      return `Beat ${String(index + 1)} is shorter than ${secondsSaid(SHORTEST_BEAT)}s.`;
    }
    const before = beats[index - 1];
    if (before !== undefined && beat.start !== before.end) {
      return beat.start > before.end
        ? `There is a gap from ${secondsSaid(before.end)}s to ${secondsSaid(beat.start)}s before beat ${String(index + 1)}.`
        : `Beat ${String(index + 1)} starts inside beat ${String(index)}.`;
    }
  }
  const last = beats.at(-1);
  if (last !== undefined && last.end !== duration) {
    return `The beats end at ${secondsSaid(last.end)}s and the take runs ${String(duration)}s.`;
  }
  for (const [index, beat] of beats.entries()) {
    if (beat.action.trim() === "") {
      return `Beat ${String(index + 1)} says nothing of what happens.`;
    }
  }
  return null;
}

/**
 * Switches a take to another model, holding its length and resolution to what that model makes.
 *
 * @param take The take.
 * @param model The model.
 * @returns The take, its beats re-flowed where its length changed.
 */
export function setModel(take: TakeFields, model: TakeModel): TakeFields {
  const [shortest = take.duration_seconds, longest = take.duration_seconds] =
    model.seconds;
  const duration = Math.min(Math.max(take.duration_seconds, shortest), longest);
  const resolution = model.resolutions.includes(take.resolution)
    ? take.resolution
    : (model.resolutions.find((each) => each === "720p") ??
      model.resolutions[0] ??
      take.resolution);
  const switched = { ...take, model: model.id, resolution };
  return duration === take.duration_seconds
    ? switched
    : setDuration(switched, duration);
}

/**
 * Adds a library entry to what a take names.
 *
 * @param take The take.
 * @param reference The entry's tag and its role to the take.
 * @returns The take; unchanged where it names the tag already.
 */
export function addReference(
  take: TakeFields,
  reference: TakeReference,
): TakeFields {
  const tag = reference.tag.toLowerCase();
  if (namedTags(take).has(tag)) {
    return take;
  }
  return {
    ...take,
    references: [...take.references, { tag, role: reference.role }],
  };
}

/**
 * Takes a library entry out of what a take names; where its words wrote the tag, they keep the
 * entry's name in its place, so nothing is sent that names an entry the take no longer shows.
 *
 * @param take The take.
 * @param tag The entry's tag.
 * @param name The entry's name, which its tag becomes in the words.
 * @returns The take.
 */
export function removeReference(
  take: TakeFields,
  tag: string,
  name: string,
): TakeFields {
  const dropped = tag.toLowerCase();
  const plain = (text: string): string =>
    text.replace(TAG, (found) =>
      found.toLowerCase() === dropped ? name : found,
    );
  return {
    ...take,
    references: take.references.filter(
      (reference) => reference.tag.toLowerCase() !== dropped,
    ),
    beats: take.beats.map((beat) => ({
      ...beat,
      action: plain(beat.action),
      camera: plain(beat.camera),
      sound: plain(beat.sound),
    })),
  };
}

/** Where an entry stands in the picker: approved first, then proposed, then the rest. */
const PICK_ORDER: Readonly<Record<Standing, number>> = {
  approved: 0,
  proposed: 1,
  unmarked: 2,
  rejected: 3,
};

/**
 * The library entries a take may add, approved ones first; a rejected one is left out, and stays
 * usable by typing its tag.
 *
 * @param library The project's library.
 * @param named The tags the take names already.
 * @returns The entries with their standing, in the order the picker lists them.
 */
export function pickable(
  library: readonly Asset[],
  named: ReadonlySet<string>,
): { asset: Asset; standing: Standing }[] {
  const inUse = tagsInUse(library);
  return library
    .filter(
      (asset) => asset.tag !== null && !named.has(asset.tag.toLowerCase()),
    )
    .map((asset) => ({ asset, standing: standingOf(asset, inUse) }))
    .filter(({ standing }) => standing !== "rejected")
    .sort((a, b) => PICK_ORDER[a.standing] - PICK_ORDER[b.standing]);
}

/**
 * The library entry a typed tag names, whatever its standing, a rejected one included: the way to
 * add an entry the picker leaves out.
 *
 * @param library The project's library.
 * @param typed What the person typed, with or without its `@`.
 * @returns The entry, or `null` where no entry has the tag.
 */
export function entryTagged(
  library: readonly Asset[],
  typed: string,
): Asset | null {
  const word = typed.trim().toLowerCase();
  if (word === "" || word === "@") {
    return null;
  }
  const tag = word.startsWith("@") ? word : `@${word}`;
  return library.find((asset) => asset.tag?.toLowerCase() === tag) ?? null;
}

/** Checks a value into a {@link TakeBeat}. */
const isBeat = (value: unknown): value is TakeBeat =>
  isRecord(value) &&
  isNumber(value.start) &&
  isNumber(value.end) &&
  isString(value.action) &&
  isString(value.camera) &&
  isString(value.sound);

/** Checks a value into a {@link TakeReference}. */
const isReference = (value: unknown): value is TakeReference =>
  isRecord(value) &&
  isString(value.tag) &&
  isString(value.role) &&
  (value.note === undefined || isString(value.note));

/**
 * Checks a value into {@link TakeFields}, as a card keeps a take it is editing and an answer
 * carries one.
 *
 * @param value The value.
 * @returns Whether it is a take.
 */
export function isTakeFields(value: unknown): value is TakeFields {
  return (
    isRecord(value) &&
    isString(value.take_id) &&
    isString(value.title) &&
    isString(value.model) &&
    isNumber(value.duration_seconds) &&
    isString(value.aspect_ratio) &&
    isString(value.resolution) &&
    (value.audio === null || isBoolean(value.audio)) &&
    arrayOf(isReference)(value.references) &&
    arrayOf(isBeat)(value.beats) &&
    recordOf(isString)(value.standing)
  );
}

/**
 * A take cut to what the control plane reads back: the fields of {@link TakeFields} alone, each
 * reference its tag, its role, and what to take from it.
 *
 * @param take The take, as the card shows it.
 * @returns What the answer and the preview send.
 */
export function fieldsOf(take: TakeFields): TakeFields {
  return {
    take_id: take.take_id,
    title: take.title,
    model: take.model,
    duration_seconds: take.duration_seconds,
    aspect_ratio: take.aspect_ratio,
    resolution: take.resolution,
    audio: take.audio,
    references: take.references.map(({ tag, role, note }) => ({
      tag,
      role,
      note: note ?? "",
    })),
    beats: take.beats.map(({ start, end, action, camera, sound }) => ({
      start,
      end,
      action,
      camera,
      sound,
    })),
    standing: { ...take.standing },
  };
}

/** What a take card's answer is: generate the takes it approves, or ask for changes in words. */
export interface TakeAnswer {
  /** `generate` or `revise`. */
  action: "generate" | "revise";
  /** Every take, as the person left it. */
  takes: TakeFields[];
  /** The takes to make, for `generate`. */
  approve: string[];
  /** What to change, in the person's words, for `revise`. */
  note?: string;
}

/**
 * Reads a locked-in value back as a take card's answer, where it is one.
 *
 * @param value What the card was locked in with.
 * @returns The answer's action, what it approved, and its note, or `null`.
 */
export function readAnswer(
  value: unknown,
): { action: string; approve: string[]; note: string } | null {
  if (!isRecord(value) || !isString(value.action)) {
    return null;
  }
  const approve = Array.isArray(value.approve)
    ? value.approve.filter(isString)
    : [];
  return {
    action: value.action,
    approve,
    note: isString(value.note) ? value.note : "",
  };
}

/**
 * A take card's answer as the person's message says it.
 *
 * @param title The card's title.
 * @param value What it was locked in with.
 * @returns Words such as "Generate The knock." or "Changes to The knock: slower."
 */
export function answerWords(title: string, value: unknown): string {
  const answer = readAnswer(value);
  if (answer?.action === "revise") {
    return answer.note.trim() === ""
      ? `Changes to ${title}.`
      : `Changes to ${title}: ${answer.note.trim()}`;
  }
  const count = answer?.approve.length ?? 0;
  return count > 1
    ? `Generate ${String(count)} takes of ${title}.`
    : `Generate ${title}.`;
}

/**
 * The states a set of takes passed through, for undo and redo.
 *
 * Each edit pushes the state before it; typing in a field is one edit, pushed as the field is left.
 */
export interface History<T> {
  /** The states before the present, oldest first. */
  past: T[];
  /** The state shown. */
  present: T;
  /** The states undone, the next redo last. */
  future: T[];
}

/** The most states {@link History} keeps behind the present. */
const KEPT_STATES = 100;

/**
 * A history that starts at a state.
 *
 * @param present The state.
 * @returns The history.
 */
export function historyOf<T>(present: T): History<T> {
  return { past: [], present, future: [] };
}

/**
 * Moves a history to a new state, keeping the one before it to undo to.
 *
 * @param history The history.
 * @param next The new state; the same object as the present changes nothing.
 * @returns The history.
 */
export function pushed<T>(history: History<T>, next: T): History<T> {
  if (Object.is(next, history.present)) {
    return history;
  }
  return {
    past: [...history.past, history.present].slice(-KEPT_STATES),
    present: next,
    future: [],
  };
}

/**
 * Goes back one state.
 *
 * @param history The history.
 * @returns The history; unchanged with nothing to undo.
 */
export function undone<T>(history: History<T>): History<T> {
  const before = history.past.at(-1);
  if (before === undefined) {
    return history;
  }
  return {
    past: history.past.slice(0, -1),
    present: before,
    future: [...history.future, history.present],
  };
}

/**
 * Goes forward one state that was undone.
 *
 * @param history The history.
 * @returns The history; unchanged with nothing to redo.
 */
export function redone<T>(history: History<T>): History<T> {
  const after = history.future.at(-1);
  if (after === undefined) {
    return history;
  }
  return {
    past: [...history.past, history.present],
    present: after,
    future: history.future.slice(0, -1),
  };
}
