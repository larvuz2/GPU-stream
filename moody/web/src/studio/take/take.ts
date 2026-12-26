/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The editing model of a take card: what the person changes on a take before it is made, as pure
 * functions over {@link TakeFields}, which the card (`TakeCard.tsx`) draws and the answer sends.
 *
 * The card opens folded on one sentence of what is about to be made ({@link madeLine}): the length,
 * the number of shots (a take's beats), and the model, or for a card of several takes their total,
 * with the pictures those takes are made from ({@link madeFrom}).
 *
 * Unfolded, a take's beats are one text the person edits as a page ({@link shotsText}): each shot
 * opens on its time, such as `0–3s`, then says what happens, and lines that open on `Camera:` or
 * `Sound:` say what the camera does and what is heard. {@link readShots} reads the text back into
 * beats, the fields the control plane's answer format (`takes.read_answer`) carries, so the format
 * does not change with the way the card shows it. A tag the text writes (`@mara`) stays as typed;
 * the control plane refuses one the take does not name.
 *
 * A take's time is a timeline from 0 to its length with no gap or overlap, the rule the control
 * plane holds it to (`takes.check_timeline`). Changing the length ({@link setDuration}) lets the
 * last beat take the difference, or shares it in proportion where the last beat would be too
 * short. Times are tenths of a second, as the control plane reads them. {@link timelineProblem}
 * says what is wrong where a take, as the person typed it or as it arrived, breaks the rule.
 *
 * {@link History} keeps the takes as they were before each edit, for undo and redo, and
 * {@link pickable} orders the library entries a reference is added from: approved first.
 * @module
 */
import type {
  Asset,
  FastFirst,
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
import { countOf, listText } from "../../lib/format";
import { standingOf, tagsInUse, type Standing } from "../libraryView";

/** The shortest a beat runs, in seconds, as `takes.SHORTEST_BEAT` holds it. */
export const SHORTEST_BEAT = 0.5;

/** The most beats a take has, as `takes.MOST_BEATS` holds it. */
export const MOST_BEATS = 16;

/**
 * The tags a take names.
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
 * A line that opens a shot in a take's text: its time, such as `0–3s`, `0-3s`, or `0 to 3 s`, and
 * what happens, where the line goes on past the time.
 */
const SHOT_TIME =
  /^\s*(\d+(?:\.\d+)?)\s*s?\s*(?:[-–—]|to)\s*(\d+(?:\.\d+)?)\s*s(?![a-z])[\s:.,–—-]*(.*)$/i;

/** A line of a shot that says what the camera does or what is heard. */
const SHOT_LINE = /^\s*(camera|sound)\s*:\s*(.*)$/i;

/**
 * A take's beats as the one text the card edits them in: each shot its time on a line of its own,
 * what happens under it, then a `Camera:` and a `Sound:` line where it has them, a blank line
 * between shots. {@link readShots} reads it back.
 *
 * @param beats The beats.
 * @returns The text.
 */
export function shotsText(beats: readonly TakeBeat[]): string {
  return beats
    .map((beat) =>
      [
        `${secondsSaid(beat.start)}–${secondsSaid(beat.end)}s`,
        ...(beat.action === "" ? [] : [beat.action]),
        ...(beat.camera === "" ? [] : [`Camera: ${beat.camera}`]),
        ...(beat.sound === "" ? [] : [`Sound: ${beat.sound}`]),
      ].join("\n"),
    )
    .join("\n\n");
}

/** A take's text read back: its beats, and what keeps them from being read, or `null`. */
export interface ShotsRead {
  /** The beats, in the order the text writes them. */
  beats: TakeBeat[];
  /** Why the text does not read as beats, in words; the beats are not to be used with it. */
  problem: string | null;
}

/**
 * Reads a take's text ({@link shotsText}) back into beats.
 *
 * A line that opens on a time starts a shot, and words after the time on that line are what
 * happens; a `Camera:` or `Sound:` line sets that field of the shot it is under, and every other
 * line goes on with what happens, joined by a space, as a beat's field is one line. Blank lines
 * only part shots. Whether the times make a timeline is {@link timelineProblem}'s to say.
 *
 * @param text The text.
 * @returns The beats, or what keeps the text from reading as them.
 */
export function readShots(text: string): ShotsRead {
  const beats: TakeBeat[] = [];
  for (const line of text.split("\n")) {
    const words = line.trim();
    if (words === "") {
      continue;
    }
    const time = SHOT_TIME.exec(words);
    if (time !== null) {
      beats.push({
        start: tenth(Number(time[1])),
        end: tenth(Number(time[2])),
        action: (time[3] ?? "").trim(),
        camera: "",
        sound: "",
      });
      continue;
    }
    const beat = beats.at(-1);
    if (beat === undefined) {
      return {
        beats: [],
        problem: "Start each shot with its time, like 0–3s.",
      };
    }
    const labeled = SHOT_LINE.exec(words);
    const field =
      labeled === null
        ? "action"
        : labeled[1]?.toLowerCase() === "camera"
          ? "camera"
          : "sound";
    const said = labeled === null ? words : (labeled[2] ?? "").trim();
    beat[field] = beat[field] === "" ? said : `${beat[field]} ${said}`;
  }
  if (beats.length === 0) {
    return {
      beats,
      problem: "Write at least one shot, starting with its time, like 0–3s.",
    };
  }
  if (beats.length > MOST_BEATS) {
    return {
      beats,
      problem: `A take has at most ${String(MOST_BEATS)} shots; make it two takes.`,
    };
  }
  return { beats, problem: null };
}

/**
 * What a card is about to make, in one sentence a person reads at a glance: "A 45-second video in
 * 9 shots, made with Kling 4.5 draft." for one take, and for several their count with the
 * length and the shots they come to.
 *
 * @param takes The takes to be made.
 * @param labelOf A take's model's name.
 * @returns The sentence.
 */
export function madeLine(
  takes: readonly TakeFields[],
  labelOf: (take: TakeFields) => string,
): string {
  const seconds = takes.reduce((sum, take) => sum + take.duration_seconds, 0);
  const shots = countOf(
    takes.reduce((sum, take) => sum + take.beats.length, 0),
    "shot",
  );
  const models = listText([...new Set(takes.map(labelOf))]);
  return takes.length === 1
    ? `A ${String(seconds)}-second video in ${shots}, made with ${models}.`
    : `${countOf(takes.length, "video")}, ${countOf(seconds, "second")} and ${shots} in all, made with ${models}.`;
}

/**
 * What the takes are made from, to show beside the sentence that says what they make: what each
 * reference has to look at, in the takes' order, each tag once.
 *
 * @param takes The takes to be made.
 * @param of What a tag, lowercase, has to look at, or `null` for nothing, which leaves it out.
 * @returns Each tag as first written, with what it shows.
 */
export function madeFrom<T>(
  takes: readonly TakeFields[],
  of: (tag: string) => T | null,
): { tag: string; shows: T }[] {
  const seen = new Set<string>();
  return takes.flatMap((take) =>
    take.references.flatMap(({ tag }) => {
      const key = tag.toLowerCase();
      if (seen.has(key)) {
        return [];
      }
      seen.add(key);
      const shows = of(key);
      return shows === null ? [] : [{ tag, shows }];
    }),
  );
}

/**
 * How long a take is expected to take, as the card says it.
 *
 * @param minutes The minutes.
 * @returns Words such as "About 26 minutes".
 */
export function waitText(minutes: number): string {
  return `About ${countOf(minutes, "minute")}`;
}

/**
 * How long the person waits for the takes a card is about to make, which is its longest, since they
 * are made at the same time.
 *
 * @param minutes Each take's minutes, `undefined` where its model's pace was not measured.
 * @returns The sentence, saying the wait may be more where a take's is unknown, or `null` where all are.
 */
export function waitLine(
  minutes: readonly (number | undefined)[],
): string | null {
  const known = minutes.filter(isNumber);
  if (known.length === 0) {
    return null;
  }
  const more = known.length < minutes.length ? " or more" : "";
  return `${waitText(Math.max(...known))}${more} to make.`;
}

/** The fast first version a card offers of the takes that are long to make, as one offer. */
export interface FastOffer extends FastFirst {
  /** The takes it is of. */
  of: TakeFields[];
}

/**
 * The one offer a card makes of a fast first version, from what the control plane offers beside
 * each take. It is a switch on the card only where every take it is of can be switched.
 *
 * @param offered The takes to be made, each with its own offer; one already on the offer's model has taken it.
 * @returns The offer, or `null` where no take has one.
 */
export function fastFirst(
  offered: readonly { take: TakeFields; fast: FastFirst | undefined }[],
): FastOffer | null {
  return offered.reduce<FastOffer | null>((offer, { take, fast }) => {
    if (fast === undefined || fast.model === take.model) {
      return offer;
    }
    return offer === null
      ? { ...fast, of: [take] }
      : {
          model: offer.model,
          takes: offer.takes + fast.takes,
          expected_minutes: Math.max(
            offer.expected_minutes,
            fast.expected_minutes,
          ),
          switch: offer.switch && fast.switch,
          of: [...offer.of, take],
        };
  }, null);
}

/** The takes a fast version is made in, where they are more than the takes it is of; else nothing. */
const inParts = (offer: FastOffer): string =>
  offer.takes > offer.of.length
    ? `, in ${countOf(offer.takes, "take")} made at the same time`
    : "";

/** The titles of the takes an offer is of. */
const titlesOf = (offer: FastOffer): string =>
  listText(offer.of.map((take) => take.title));

/**
 * The line a card offers a fast first version in.
 *
 * @param offer The offer.
 * @param model Its model's name.
 * @param chosen How many takes the card is about to make.
 * @returns The line, naming the takes where the card has others.
 */
export function fastWords(
  offer: FastOffer,
  model: string,
  chosen: number,
): string {
  const what = chosen === 1 ? "it" : titlesOf(offer);
  const parts = inParts(offer);
  return `Want to see ${what} move first? A fast version on ${model}${parts}${parts === "" ? "" : ","} takes about ${countOf(offer.expected_minutes, "minute")}, and the full one can follow.`;
}

/**
 * What the person's answer asks of the agent where the card cannot switch to the fast version itself.
 *
 * @param offer The offer.
 * @param model Its model's name.
 * @param chosen How many takes the card is about to make.
 * @returns The request, in the person's words.
 */
export function askFastWords(
  offer: FastOffer,
  model: string,
  chosen: number,
): string {
  const what = chosen === 1 ? "" : ` of ${titlesOf(offer)}`;
  return `A fast version${what} first, on ${model}${inParts(offer)}. Leave out what it cannot take.`;
}

/**
 * The length a take of so many seconds has on a model: its own where the model makes it, else the
 * next one up, else the longest. A model with no list of lengths makes any whole second between
 * its shortest and its longest.
 *
 * @param model The model.
 * @param seconds The take's length.
 * @returns The length.
 */
export function lengthFor(model: TakeModel, seconds: number): number {
  const lengths = model.lengths ?? [];
  if (lengths.length > 0) {
    return lengths.find((each) => each >= seconds) ?? lengths.at(-1) ?? seconds;
  }
  const [shortest = seconds, longest = seconds] = model.seconds;
  return Math.min(Math.max(seconds, shortest), longest);
}

/**
 * Switches a take to another model, holding its length, resolution, and frame to what that model
 * makes: the model's own resolution (for a card that does not say it, the take's where the model
 * makes it, else 720p, else the first; none for a model with no choice of one), and the take's
 * frame where the model takes it, else 9:16, else `auto`, else the first it takes.
 *
 * @param take The take.
 * @param model The model.
 * @returns The take, its beats re-flowed where its length changed.
 */
export function setModel(take: TakeFields, model: TakeModel): TakeFields {
  const duration = lengthFor(model, take.duration_seconds);
  const offered = (wanted: string | undefined): string | undefined =>
    model.resolutions.find((each) => each === wanted);
  const resolution =
    offered(model.resolution) ??
    offered(take.resolution) ??
    offered("720p") ??
    model.resolutions[0] ??
    "";
  const shapes = model.shapes ?? [];
  const aspect =
    shapes.length === 0 || shapes.includes(take.aspect_ratio)
      ? take.aspect_ratio
      : (["9:16", "auto"].find((each) => shapes.includes(each)) ??
        shapes[0] ??
        take.aspect_ratio);
  const switched = {
    ...take,
    model: model.id,
    resolution,
    aspect_ratio: aspect,
  };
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
