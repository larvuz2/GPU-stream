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
 * Unfolded, a take's beats are a list of shots, each with its five written parts
 * ({@link BEAT_PARTS}): the camera, what is in the frame, what happens, the world around it, and
 * the sound, which the person may also edit as one text ({@link shotsText}, {@link readShots}), the fields the control plane's answer format (`takes.read_answer`) carries. A take
 * with no `frame` or `world` reads them as empty. A tag the words write (`@mara`) stays as typed;
 * the control plane refuses one the take does not name.
 *
 * A take's time is a timeline from 0 to its length with no gap or overlap, the rule the control
 * plane holds it to (`takes.check_timeline`). Moving a cut ({@link setCut}), adding a shot
 * ({@link addShot}), removing one ({@link removeShot}), and moving one ({@link moveShot}) keep it
 * so. Changing the length ({@link setDuration}) lets the
 * last beat take the difference, or shares it in proportion where the last beat would be too
 * short. Times are tenths of a second, as the control plane reads them. {@link timelineProblem}
 * says what is wrong where a take, as the person typed it or as it arrived, breaks the rule.
 *
 * Folded, the card says the look in one row and the shots in at most three short lines
 * ({@link shotLines}). A look picked in its place ({@link LookChoice}) is not swapped into the
 * words, which were written for the other: it is asked of the agent, which writes them again.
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
  TakeLook,
  TakeModel,
  TakeReference,
  TakeStanding,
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

/** A part of a shot that is written in words: its field of a {@link TakeBeat} and what the card calls it. */
export interface BeatPart {
  /** Its field. */
  key: "camera" | "frame" | "action" | "world" | "sound";
  /** Its label on the card, in everyday words. */
  label: string;
}

/** A shot's written parts, in the order the card shows them and the prompt writes them. */
export const BEAT_PARTS: readonly BeatPart[] = [
  { key: "camera", label: "Camera" },
  { key: "frame", label: "In the frame" },
  { key: "action", label: "What happens" },
  { key: "world", label: "The world around it" },
  { key: "sound", label: "Sound" },
];

/** A line that opens a shot in a take's text: its time, such as `0–3s`, `0-3s`, or `0 to 3 s`, and any words after it. */
const SHOT_TIME =
  /^\s*(\d+(?:\.\d+)?)\s*s?\s*(?:[-–—]|to)\s*(\d+(?:\.\d+)?)\s*s(?![a-z])[\s:.,–—-]*(.*)$/i;

/** The words that open a line of each part: its label, or the short name of its field. */
const PART_NAMES: ReadonlyMap<string, BeatPart["key"]> = new Map(
  BEAT_PARTS.flatMap((part): [string, BeatPart["key"]][] => [
    [part.label.toLowerCase(), part.key],
    [part.key, part.key],
  ]),
);

/** A line that opens on a word or a few and a colon, which names a part where {@link PART_NAMES} has them. */
const PART_LINE = /^([a-z][a-z ]*?)\s*:\s*(.*)$/i;

/**
 * A take's beats as one text, which the card's "As text" view edits: each shot its time on a line of
 * its own, then a line for each part it has, opening on the part's label ({@link BEAT_PARTS}), a
 * blank line between shots. A part's own line breaks are written as spaces, so no part of it can
 * read as another shot or part. {@link readShots} reads the text back.
 *
 * @param beats The beats.
 * @returns The text.
 */
export function shotsText(beats: readonly TakeBeat[]): string {
  return beats
    .map((beat) =>
      [
        `${secondsSaid(beat.start)}–${secondsSaid(beat.end)}s`,
        ...BEAT_PARTS.flatMap((part) => {
          const words = (beat[part.key] ?? "").replace(/\s*\n\s*/g, " ");
          return words === "" ? [] : [`${part.label}: ${words}`];
        }),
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
 * happens; a line that opens on a part's label (`In the frame:`, or `Frame:`) starts that part, and
 * every other line goes on with the part above it, joined by a space, so a pasted paragraph may
 * wrap. A part the shot leaves out is empty, and blank lines only part shots. Whether the times make
 * a timeline is {@link timelineProblem}'s to say.
 *
 * @param text The text.
 * @returns The beats, or what keeps the text from reading as them.
 */
export function readShots(text: string): ShotsRead {
  const beats: Required<TakeBeat>[] = [];
  let part: BeatPart["key"] = "action";
  for (const line of text.split("\n")) {
    let words = line.trim();
    if (words === "") {
      continue;
    }
    const time = SHOT_TIME.exec(words);
    if (time !== null) {
      beats.push({
        start: tenth(Number(time[1])),
        end: tenth(Number(time[2])),
        camera: "",
        frame: "",
        action: "",
        world: "",
        sound: "",
      });
      part = "action";
      words = (time[3] ?? "").trim();
      if (words === "") {
        continue;
      }
    }
    const beat = beats.at(-1);
    if (beat === undefined) {
      return {
        beats: [],
        problem: "Start each shot with its time, like 0–3s.",
      };
    }
    const labeled = PART_LINE.exec(words);
    const named = PART_NAMES.get((labeled?.[1] ?? "").toLowerCase());
    if (named !== undefined) {
      part = named;
      words = (labeled?.[2] ?? "").trim();
    }
    beat[part] = beat[part] === "" ? words : `${beat[part]} ${words}`.trim();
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
 * Sets one written part of one shot.
 *
 * @param take The take.
 * @param index The shot, from 0.
 * @param part The part's field.
 * @param words What it says now.
 * @returns The take.
 */
export function setPart(
  take: TakeFields,
  index: number,
  part: BeatPart["key"],
  words: string,
): TakeFields {
  return {
    ...take,
    beats: take.beats.map((beat, at) =>
      at === index ? { ...beat, [part]: words } : beat,
    ),
  };
}

/**
 * Moves the cut between a shot and the next one, so the timeline keeps no gap or overlap: the one
 * ends and the other starts at the new time. The time is held so that both shots run at least
 * {@link SHORTEST_BEAT}.
 *
 * @param take The take.
 * @param index The shot before the cut, from 0.
 * @param seconds Where the cut goes.
 * @returns The take; unchanged where there is no next shot or the time is not a number.
 */
export function setCut(
  take: TakeFields,
  index: number,
  seconds: number,
): TakeFields {
  const before = take.beats[index];
  const after = take.beats[index + 1];
  if (before === undefined || after === undefined || Number.isNaN(seconds)) {
    return take;
  }
  const cut = tenth(
    Math.max(
      before.start + SHORTEST_BEAT,
      Math.min(seconds, after.end - SHORTEST_BEAT),
    ),
  );
  if (cut === before.end && cut === after.start) {
    return take;
  }
  return {
    ...take,
    beats: take.beats.map((beat, at) =>
      at === index
        ? { ...beat, end: cut }
        : at === index + 1
          ? { ...beat, start: cut }
          : beat,
    ),
  };
}

/**
 * Moves a shot one place earlier or later. It keeps its words and how long it runs, and the two
 * shots that changed places are laid end to end where they stood.
 *
 * @param take The take.
 * @param index The shot, from 0.
 * @param by -1 for earlier, 1 for later.
 * @returns The take; unchanged where there is no place that way.
 */
export function moveShot(
  take: TakeFields,
  index: number,
  by: -1 | 1,
): TakeFields {
  const moved = take.beats[index];
  const other = take.beats[index + by];
  if (moved === undefined || other === undefined) {
    return take;
  }
  const beats = take.beats
    .toSpliced(index, 1, other)
    .toSpliced(index + by, 1, moved);
  return { ...take, beats: laid(beats, lengthsOf(beats)) };
}

/**
 * Whether a shot can be split for a new one after it: the take has room for one more, and the shot
 * is long enough to give each half {@link SHORTEST_BEAT}.
 *
 * @param take The take.
 * @param index The shot, from 0.
 * @returns Whether it can.
 */
export function canAddShot(take: TakeFields, index: number): boolean {
  const beat = take.beats[index];
  return (
    beat !== undefined &&
    take.beats.length < MOST_BEATS &&
    tenth(beat.end - beat.start) >= 2 * SHORTEST_BEAT
  );
}

/**
 * Adds an empty shot after one, in the second half of its time.
 *
 * @param take The take.
 * @param index The shot it follows, from 0.
 * @returns The take; unchanged where {@link canAddShot} says it cannot.
 */
export function addShot(take: TakeFields, index: number): TakeFields {
  const beat = take.beats[index];
  if (beat === undefined || !canAddShot(take, index)) {
    return take;
  }
  const half = tenth((beat.start + beat.end) / 2);
  const added: TakeBeat = {
    start: half,
    end: beat.end,
    camera: "",
    frame: "",
    action: "",
    world: "",
    sound: "",
  };
  return {
    ...take,
    beats: take.beats.toSpliced(index, 1, { ...beat, end: half }, added),
  };
}

/**
 * Removes a shot, giving its time to the one before it, or to the next where it is the first.
 *
 * @param take The take.
 * @param index The shot, from 0.
 * @returns The take; unchanged where it is the only shot.
 */
export function removeShot(take: TakeFields, index: number): TakeFields {
  const gone = take.beats[index];
  if (gone === undefined || take.beats.length < 2) {
    return take;
  }
  const beats = take.beats.toSpliced(index, 1);
  const at = Math.max(0, index - 1);
  return {
    ...take,
    beats: beats.map((beat, each) =>
      each !== at
        ? beat
        : index === 0
          ? { ...beat, start: gone.start }
          : { ...beat, end: gone.end },
    ),
  };
}

/** What opens the Avoid paragraph's house words for a take with no music paragraph (`takes.AVOID_QUIET`). */
const NO_MUSIC = "No music. ";

/**
 * A standing paragraph of a take as the card shows it, with the house's words for it. A key the take
 * leaves out reads as the house's words. The house's words for Avoid say there is no music only where
 * the take has no music paragraph, as `takes.read_take` reads them, so music written on the card is
 * not contradicted by the words it was shown with.
 *
 * @param take The take.
 * @param paragraph The paragraph.
 * @returns What it says, and what "Reset this section" puts back.
 */
export function paragraphOf(
  take: TakeFields,
  paragraph: TakeStanding,
): { value: string; house: string } {
  const written = take.standing[paragraph.key];
  if (paragraph.key !== "avoid") {
    return { value: written ?? paragraph.default, house: paragraph.default };
  }
  const scored = paragraph.default.startsWith(NO_MUSIC)
    ? paragraph.default.slice(NO_MUSIC.length)
    : paragraph.default;
  const house =
    (take.standing.music ?? "").trim() === "" ? paragraph.default : scored;
  const untouched =
    written === undefined ||
    written === "" ||
    written === scored ||
    written === paragraph.default;
  return { value: untouched ? house : written, house };
}

/**
 * What a card is about to make, in one sentence a person reads at a glance: "A 43-second video in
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
  (value.frame === undefined || isString(value.frame)) &&
  (value.world === undefined || isString(value.world)) &&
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
    beats: take.beats.map((beat) => ({
      start: beat.start,
      end: beat.end,
      camera: beat.camera,
      frame: beat.frame ?? "",
      action: beat.action,
      world: beat.world ?? "",
      sound: beat.sound,
    })),
    standing: { ...take.standing },
  };
}

/** A look picked on a take card: an art style of the library, or a line of the person's own. */
export type LookChoice = { id: string; name: string } | { own: string };

/**
 * The look a card shows, as a choice.
 *
 * @param look The card's look.
 * @returns The art style, or the line that names a look with none.
 */
export function shownChoice(look: TakeLook): LookChoice {
  return look.id === "" ? { own: look.name } : { id: look.id, name: look.name };
}

/**
 * Whether two choices are the same look.
 *
 * @param one A choice.
 * @param other Another.
 * @returns `true` where they name one style, or one line.
 */
export function sameLook(one: LookChoice, other: LookChoice): boolean {
  return "own" in one
    ? "own" in other && one.own === other.own
    : "id" in other && one.id === other.id;
}

/** What a look line says of a picture of the person's own that came with no words. */
export const OWN_PICTURE = "Like the attached picture";

/**
 * The look in a look picker's value: its own line where one was given, else its style.
 *
 * @param value What the picker holds under its id.
 * @returns The choice, or `null` where it picks no style.
 */
export function choiceOf(value: unknown): LookChoice | null {
  if (!isRecord(value)) {
    return null;
  }
  const { own, style } = value;
  if (isRecord(own) && isString(own.line)) {
    return { own: own.line.trim() === "" ? OWN_PICTURE : own.line.trim() };
  }
  return isRecord(style) && isString(style.id) && isString(style.name)
    ? { id: style.id, name: style.name }
    : null;
}

/**
 * A choice in words.
 *
 * @param choice The choice.
 * @returns The style's name, or the person's line in quotes.
 */
export function choiceWords(choice: LookChoice): string {
  return "own" in choice ? `“${choice.own}”` : choice.name;
}

/** The most lines the folded card says of what is seen. */
export const MOST_LINES = 3;

/** The longest one such line runs, in characters: about two lines of the card on a phone. */
const LINE_CHARACTERS = 72;

/** The words a line is never left ending on, since each says that more was coming. */
const DANGLING = /(?:[\s,;:—–-]+(?:and|or|but|with|as|while|then|the|a|an|to|of|in|on|at|from|into|her|his|its|their))*[\s,;:—–-]*$/i;

/** Where a clause ends, so a line may stop there as though it were the whole of it. */
const CLAUSE_END = /[,;:—]|\s(?=(?:and|while|as|then|before|until)\s)/g;

/** The shortest clause worth stopping at, in characters. */
const CLAUSE_CHARACTERS = 24;

/**
 * A line short enough to read at a glance: the first sentence of what is written, its tags said as
 * names; a longer one stops at the end of its last clause that fits, else at a word, never on a
 * comma or a joining word.
 *
 * @param words What is written.
 * @param nameOf The name of a tag, or `undefined`.
 * @returns The line.
 */
function glance(words: string, nameOf: (tag: string) => string | undefined): string {
  const said = words
    .replace(/@[\w-]+/g, (tag, at: number) => {
      const name = nameOf(tag.toLowerCase()) ?? tag.slice(1);
      return at === 0 ? name : name.replace(/^The /, "the ");
    })
    .trim();
  const text = said.charAt(0).toUpperCase() + said.slice(1);
  const sentence = /^.*?[.!?](?=\s|$)/s.exec(text)?.[0] ?? text;
  if (sentence.length <= LINE_CHARACTERS) {
    return sentence;
  }
  const head = sentence.slice(0, LINE_CHARACTERS + 1);
  const clause = [...head.matchAll(CLAUSE_END)]
    .map((found) => found.index)
    .filter((at) => at >= CLAUSE_CHARACTERS)
    .at(-1);
  if (clause !== undefined) {
    return head.slice(0, clause).replace(DANGLING, "");
  }
  return `${head.slice(0, Math.max(head.lastIndexOf(" "), 1)).replace(DANGLING, "")}…`;
}

/** One line of what a card will make: when it is, and what is seen. */
export interface ShotLine {
  /** The seconds it covers, or a take's title on a card of several. */
  when: string;
  /** What is seen. */
  seen: string;
}

/**
 * What the takes show, in at most {@link MOST_LINES} lines. One take's beats are said in order,
 * grouped into that many stretches where there are more, each on what happens first in it. A card
 * of several takes says one line a take, and how many more there are.
 *
 * @param takes The takes to be made.
 * @param named Takes whose references carry their entries' names, as the card was shown.
 * @returns The lines, and the number of takes that got none.
 */
export function shotLines(
  takes: readonly TakeFields[],
  named: readonly TakeFields[] = takes,
): { lines: ShotLine[]; more: number } {
  const names = new Map(
    named.flatMap((take) =>
      take.references.map((reference): [string, string | undefined] => [
        reference.tag.toLowerCase(),
        reference.name,
      ]),
    ),
  );
  const seenIn = (beat: TakeBeat | undefined): string =>
    glance(beat === undefined ? "" : beat.action || (beat.frame ?? ""), (tag) => names.get(tag));
  const [only, ...rest] = takes;
  if (only !== undefined && rest.length === 0) {
    const count = Math.min(only.beats.length, MOST_LINES);
    const lines = Array.from({ length: count }, (_, at): ShotLine => {
      const stretch = only.beats.slice(
        Math.round((at * only.beats.length) / count),
        Math.round(((at + 1) * only.beats.length) / count),
      );
      return {
        when: `${secondsSaid(stretch[0]?.start ?? 0)}–${secondsSaid(stretch.at(-1)?.end ?? 0)}s`,
        seen: seenIn(stretch[0]),
      };
    });
    return { lines, more: 0 };
  }
  return {
    lines: takes.slice(0, MOST_LINES).map((take) => ({ when: take.title, seen: seenIn(take.beats[0]) })),
    more: Math.max(takes.length - MOST_LINES, 0),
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
  /** Another look to write the takes in, for `revise`. */
  look?: LookChoice;
}

/**
 * Reads a locked-in value back as a take card's answer, where it is one.
 *
 * @param value What the card was locked in with.
 * @returns The answer's action, what it approved, its note, and the look it asked for, or `null`.
 */
export function readAnswer(
  value: unknown,
): { action: string; approve: string[]; note: string; look: LookChoice | null } | null {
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
    look: isRecord(value.look)
      ? isString(value.look.own)
        ? { own: value.look.own }
        : isString(value.look.id) && isString(value.look.name)
          ? { id: value.look.id, name: value.look.name }
          : null
      : null,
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
  if (answer?.action === "revise" && answer.look !== null) {
    const rest = answer.note.trim() === "" ? "" : ` ${answer.note.trim()}`;
    return `Change the look of ${title} to ${choiceWords(answer.look)}.${rest}`;
  }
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
