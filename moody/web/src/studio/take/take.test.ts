/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of a take card's editing model (`take.ts`), which run under Node with no page.
 *
 * They hold what the card depends on and a plausible change could break unseen: a tag stays a chip
 * through every edit of the words around it, and every edit of the time leaves a timeline the
 * control plane takes (from 0 to the take's length, no gap, no overlap, no beat under half a
 * second). The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/take/take.test.ts --file /tmp/take-test.mjs --platform node
 * node /tmp/take-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { Asset, TakeBeat, TakeFields } from "../../lib/api";
import {
  addReference,
  answerWords,
  entryTagged,
  historyOf,
  moveBeat,
  moveBoundary,
  pickable,
  pushed,
  redone,
  removeBeat,
  removeReference,
  segmentsOf,
  setDuration,
  setModel,
  splitBeat,
  textOf,
  timelineProblem,
  undone,
} from "./take";

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Throws where two values differ, as JSON.
 *
 * @param actual What came out.
 * @param expected What should have.
 */
function same(actual: unknown, expected: unknown): void {
  const [a, b] = [JSON.stringify(actual), JSON.stringify(expected)];
  if (a !== b) {
    throw new Error(`expected ${b}, got ${a}`);
  }
}

/**
 * A beat with words.
 *
 * @param start Where it starts.
 * @param end Where it ends.
 * @param action What happens.
 * @returns The beat.
 */
function beat(start: number, end: number, action: string): TakeBeat {
  return { start, end, action, camera: "", sound: "" };
}

/** A take of three beats over ten seconds. */
const TAKE: TakeFields = {
  take_id: "knock",
  title: "The knock",
  model: "standard",
  duration_seconds: 10,
  aspect_ratio: "9:16",
  resolution: "720p",
  audio: null,
  references: [
    { tag: "@mara", role: "character" },
    { tag: "@kitchen", role: "place" },
  ],
  beats: [
    beat(0, 3, "@mara waits in @kitchen"),
    beat(3, 7, "A knock"),
    beat(7, 10, "@mara opens the door"),
  ],
  standing: {},
};

/** The times of a take's beats, as `[start, end]` pairs. */
const times = (beats: readonly TakeBeat[]): number[][] =>
  beats.map(({ start, end }) => [start, end]);

check(
  "a tag the take names reads as a chip and joins back to the same words",
  () => {
    const named = new Set(["@mara", "@kitchen"]);
    const segments = segmentsOf("@Mara waits in @kitchen, near @stove.", named);
    same(segments, [
      { kind: "tag", tag: "@mara" },
      { kind: "text", text: " waits in " },
      { kind: "tag", tag: "@kitchen" },
      { kind: "text", text: ", near @stove." },
    ]);
    same(textOf(segments), "@mara waits in @kitchen, near @stove.");
  },
);

check("a chip survives an edit of the words around it", () => {
  const named = new Set(["@mara"]);
  const segments = segmentsOf("@mara waits", named);
  const edited = segments.map((segment) =>
    segment.kind === "text"
      ? { ...segment, text: " stands and waits, still" }
      : segment,
  );
  same(segmentsOf(textOf(edited), named), [
    { kind: "tag", tag: "@mara" },
    { kind: "text", text: " stands and waits, still" },
  ]);
});

check("removing a reference writes its name where its tag was", () => {
  const dropped = removeReference(TAKE, "@kitchen", "the kitchen");
  same(dropped.references, [{ tag: "@mara", role: "character" }]);
  same(dropped.beats[0]?.action, "@mara waits in the kitchen");
  same(
    addReference(dropped, { tag: "@Kitchen", role: "place" }).references.at(-1),
    { tag: "@kitchen", role: "place" },
  );
  same(addReference(TAKE, { tag: "@mara", role: "other" }), TAKE);
});

check(
  "moving the line between two beats gives one what the other loses",
  () => {
    same(times(moveBoundary(TAKE.beats, 0, 4.25)), [
      [0, 4.3],
      [4.3, 7],
      [7, 10],
    ]);
    same(times(moveBoundary(TAKE.beats, 0, 9)), [
      [0, 6.5],
      [6.5, 7],
      [7, 10],
    ]);
    same(moveBoundary(TAKE.beats, 2, 8), TAKE.beats);
  },
);

check(
  "a longer take gives the last beat the difference, a much shorter one scales every beat",
  () => {
    const longer = setDuration(TAKE, 12);
    same(times(longer.beats), [
      [0, 3],
      [3, 7],
      [7, 12],
    ]);
    const shorter = setDuration(TAKE, 4);
    same(timelineProblem(shorter.beats, 4), null);
    same(shorter.beats.at(-1)?.end, 4);
    same(
      shorter.beats.map((each) => each.action),
      TAKE.beats.map((each) => each.action),
    );
  },
);

check(
  "adding, removing, and moving beats re-flows the times with no gap or overlap",
  () => {
    const split = splitBeat(TAKE.beats, 1);
    same(times(split), [
      [0, 3],
      [3, 5],
      [5, 7],
      [7, 10],
    ]);
    same(split[2]?.action, "");
    const removed = removeBeat(TAKE.beats, 0);
    same(times(removed), [
      [0, 7],
      [7, 10],
    ]);
    same(removed[0]?.action, "A knock");
    const moved = moveBeat(TAKE.beats, 2, -1);
    same(times(moved), [
      [0, 3],
      [3, 6],
      [6, 10],
    ]);
    same(
      moved.map((each) => each.action),
      ["@mara waits in @kitchen", "@mara opens the door", "A knock"],
    );
    for (const beats of [
      split.map((each) => ({ ...each, action: each.action || "x" })),
      removed,
      moved,
    ]) {
      same(timelineProblem(beats, 10), null);
    }
  },
);

check("a broken timeline is named as the control plane names it", () => {
  same(
    timelineProblem([beat(0, 3, "a"), beat(4, 10, "b")], 10),
    "There is a gap from 3s to 4s before beat 2.",
  );
  same(
    timelineProblem([beat(0, 3, "a"), beat(3, 9, "b")], 10),
    "The beats end at 9s and the take runs 10s.",
  );
  same(
    timelineProblem([beat(0, 3, "a"), beat(3, 10, " ")], 10),
    "Beat 2 says nothing of what happens.",
  );
});

check(
  "switching model holds the length and the resolution to what it makes",
  () => {
    const draft = setModel(TAKE, {
      id: "draft",
      label: "Draft",
      seconds: [4, 8],
      resolutions: ["480p"],
    });
    same(
      [
        draft.model,
        draft.duration_seconds,
        draft.resolution,
        draft.beats.at(-1)?.end,
      ],
      ["draft", 8, "480p", 8],
    );
  },
);

check("undo and redo walk the states an edit pushed", () => {
  const longer = setDuration(TAKE, 12);
  const history = pushed(historyOf(TAKE), longer);
  same(undone(history).present, TAKE);
  same(redone(undone(history)).present, longer);
  same(pushed(history, history.present), history);
});

check("an answer reads as the person would say it", () => {
  same(
    answerWords("The knock", { action: "generate", approve: ["knock"] }),
    "Generate The knock.",
  );
  same(
    answerWords("The knock", { action: "revise", note: "Slower." }),
    "Changes to The knock: Slower.",
  );
});

/**
 * A library entry with a status.
 *
 * @param tag Its tag.
 * @param status Its status, or `null` for none.
 * @returns The entry.
 */
function entry(tag: string, status: string | null): Asset {
  return {
    id: tag,
    section: "Characters",
    name: tag.slice(1),
    tag,
    description: null,
    metadata: status === null ? null : { status },
    created_at: "",
    updated_at: "",
    media: [],
    thumbnail_url: null,
  };
}

check(
  "the picker lists approved entries first and leaves rejected and named ones out",
  () => {
    const library = [
      entry("@ann", null),
      entry("@bo", "proposed"),
      entry("@cy", "rejected"),
      entry("@di", "approved"),
      entry("@mara", "approved"),
    ];
    same(
      pickable(library, new Set(["@mara"])).map(
        ({ asset, standing }) => `${asset.tag ?? ""}:${standing}`,
      ),
      ["@di:approved", "@bo:proposed", "@ann:unmarked"],
    );
  },
);

check("a typed tag finds its entry, a rejected one included", () => {
  const library = [entry("@cy", "rejected"), entry("@di", "approved")];
  same(entryTagged(library, "CY")?.tag, "@cy");
  same(entryTagged(library, " @di ")?.tag, "@di");
  same(entryTagged(library, "@nobody"), null);
  same(entryTagged(library, "@"), null);
});

console.log(
  `${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join("\n")}`,
);
