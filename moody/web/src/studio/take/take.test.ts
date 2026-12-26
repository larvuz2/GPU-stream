/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of a take card's editing model (`take.ts`), which run under Node with no page.
 *
 * They hold what the card depends on and a plausible change could break unseen: the one text the
 * shots are edited in reads back as the beats the control plane takes, the folded card's sentence
 * counts what is about to be made, and every edit of the time leaves a timeline the control plane
 * takes (from 0 to the take's length, no gap, no overlap, no beat under half a second). The package
 * has no test runner, so the file runs as a bundle:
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
  askFastWords,
  entryTagged,
  fastFirst,
  fastWords,
  historyOf,
  lengthFor,
  madeFrom,
  madeLine,
  MOST_BEATS,
  pickable,
  pushed,
  readShots,
  redone,
  setDuration,
  setModel,
  shotsText,
  timelineProblem,
  undone,
  waitLine,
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

check("a take's text reads back as the beats it was written from", () => {
  const beats: TakeBeat[] = [
    { ...beat(0, 2.5, "@mara waits in @kitchen"), camera: "Wide, held." },
    { ...beat(2.5, 7, "A knock"), sound: "Three knocks." },
    beat(7, 10, "@mara opens the door"),
  ];
  same(readShots(shotsText(beats)), { beats, problem: null });
});

check(
  "a line that opens on a time starts a shot, and its Camera and Sound lines set what the camera does and what is heard",
  () => {
    const read = readShots(
      [
        "0-3s: @mara waits",
        "by the door.",
        "camera: Wide.",
        "",
        "3 to 10 s",
        "She knocks.",
        "Sound: Three knocks.",
      ].join("\n"),
    );
    same(read, {
      beats: [
        { start: 0, end: 3, action: "@mara waits by the door.", camera: "Wide.", sound: "" },
        { start: 3, end: 10, action: "She knocks.", camera: "", sound: "Three knocks." },
      ],
      problem: null,
    });
  },
);

check("words before the first time do not read as a shot", () => {
  same(readShots("She knocks.\n0–3s\nShe waits.").problem, "Start each shot with its time, like 0–3s.");
  same(readShots("  \n").problem, "Write at least one shot, starting with its time, like 0–3s.");
});

check("a text of more shots than a take holds is refused", () => {
  const many = Array.from({ length: MOST_BEATS + 1 }, (_, at) => beat(at, at + 1, "x"));
  same(readShots(shotsText(many)).problem, `A take has at most ${String(MOST_BEATS)} shots; make it two takes.`);
});

check("one take is said by its length, its shots, and its model", () => {
  same(madeLine([TAKE], () => "Happy Wan"), "A 10-second video in 3 shots, made with Happy Wan.");
});

check(
  "several takes are said by their count, their total length, and their shots, each model named once",
  () => {
    const short = { ...setDuration(TAKE, 4), take_id: "short", beats: [beat(0, 4, "x")] };
    const labels: Readonly<Record<string, string>> = { knock: "Happy Wan", short: "Seedance 2.5" };
    same(
      madeLine([TAKE, short, { ...TAKE, take_id: "again" }], (take) => labels[take.take_id] ?? "Happy Wan"),
      "3 videos, 24 seconds and 7 shots in all, made with Happy Wan and Seedance 2.5.",
    );
  },
);

check("adding a reference names its tag once, in lowercase", () => {
  same(
    addReference(TAKE, { tag: "@Stove", role: "prop" }).references.at(-1),
    { tag: "@stove", role: "prop" },
  );
  same(addReference(TAKE, { tag: "@mara", role: "other" }), TAKE);
});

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
  "the pictures of what is made come in the takes' order, each tag once, leaving out what has none",
  () => {
    const other: TakeFields = {
      ...TAKE,
      references: [
        { tag: "@Mara", role: "character" },
        { tag: "@voice", role: "voice" },
        { tag: "@stove", role: "prop" },
      ],
    };
    same(
      madeFrom([TAKE, other], (tag) => (tag === "@voice" ? null : tag)).map((each) => each.shows),
      ["@mara", "@kitchen", "@stove"],
    );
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

check(
  "switching takes the model's own resolution and a frame it takes, and keeps a frame it takes",
  () => {
    const kling = {
      id: "kling-draft",
      label: "Kling 4.5 draft",
      seconds: [3, 43],
      resolutions: ["480p"],
      resolution: "480p",
      shapes: ["auto", "16:9"],
    };
    const wide = setModel(TAKE, kling);
    same([wide.resolution, wide.aspect_ratio], ["480p", "auto"]);
    same(setModel({ ...TAKE, aspect_ratio: "16:9" }, kling).aspect_ratio, "16:9");
    const bare = setModel(TAKE, { ...kling, resolutions: [], resolution: "", shapes: [] });
    same([bare.resolution, bare.aspect_ratio], ["", TAKE.aspect_ratio]);
  },
);

check("a length moves to the next one a model makes, else its longest", () => {
  const some = {
    id: "veo",
    label: "Veo",
    seconds: [4, 8],
    lengths: [4, 6, 8],
    resolutions: ["720p"],
  };
  same(
    [3, 6, 7, 10].map((seconds) => lengthFor(some, seconds)),
    [4, 6, 8, 8],
  );
  same(lengthFor({ ...some, lengths: [] }, 7), 7);
});

check("a card says the longest wait of its takes, and that it may be more where one's is unknown", () => {
  same(waitLine([26]), "About 26 minutes to make.");
  same(waitLine([1]), "About 1 minute to make.");
  same(waitLine([26, 8]), "About 26 minutes to make.");
  same(waitLine([undefined, 8]), "About 8 minutes or more to make.");
  same(waitLine([undefined]), null);
  same(waitLine([]), null);
});

check("a take's fast first version is offered once, as a switch only where every take it is of can be switched", () => {
  const long = { ...TAKE, model: "happy-wan", duration_seconds: 20 };
  const other = { ...long, take_id: "walk", title: "The walk" };
  const fast = { model: "long", takes: 1, expected_minutes: 2, switch: true };
  same(fastFirst([{ take: TAKE, fast: undefined }]), null);
  same(fastFirst([{ take: long, fast }, { take: TAKE, fast: undefined }]), { ...fast, of: [long] });
  same(
    fastFirst([{ take: long, fast }, { take: other, fast: { ...fast, takes: 2, expected_minutes: 3, switch: false } }]),
    { model: "long", takes: 3, expected_minutes: 3, switch: false, of: [long, other] },
  );
  same(fastFirst([{ take: { ...long, model: "long" }, fast }]), null);
});

check("the offer names the takes it is of where the card has others, and the takes it is made in where they are more", () => {
  const long = { ...TAKE, model: "happy-wan", duration_seconds: 45 };
  const offer = { model: "long", takes: 1, expected_minutes: 2, switch: true, of: [long] };
  same(
    fastWords(offer, "Muse Video 2 (long)", 1),
    "Want to see it move first? A fast version on Muse Video 2 (long) takes about 2 minutes, and the full one can follow.",
  );
  same(
    fastWords({ ...offer, takes: 2 }, "Muse Video 2 (long)", 3),
    "Want to see The knock move first? A fast version on Muse Video 2 (long), in 2 takes made at the same time, takes about 2 minutes, and the full one can follow.",
  );
  same(
    askFastWords({ ...offer, takes: 2 }, "Muse Video 2 (long)", 1),
    "A fast version first, on Muse Video 2 (long), in 2 takes made at the same time. Leave out what it cannot take.",
  );
  same(
    askFastWords(offer, "Muse Video 2 (long)", 2),
    "A fast version of The knock first, on Muse Video 2 (long). Leave out what it cannot take.",
  );
});

console.log(
  `${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join("\n")}`,
);
