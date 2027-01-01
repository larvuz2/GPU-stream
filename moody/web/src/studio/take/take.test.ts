/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of a take card's editing model (`take.ts`), which run under Node with no page.
 *
 * They hold what the card depends on and a plausible change could break unseen: a take with no
 * frame or world still reads, each part of a shot is written where it is typed, the demo's stand-in
 * assembles the new parts in their places and an old take's prompt unchanged, the folded card's
 * sentence counts what is about to be made, and every edit of the time leaves a timeline the control plane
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
import { demoTakePreview } from "../demoTake";
import {
  addReference,
  addShot,
  answerWords,
  askFastWords,
  BEAT_PARTS,
  canAddShot,
  choiceOf,
  entryTagged,
  fastFirst,
  fastWords,
  fieldsOf,
  historyOf,
  isTakeFields,
  lengthFor,
  madeFrom,
  madeLine,
  MOST_BEATS,
  moveShot,
  paragraphOf,
  pickable,
  pushed,
  readShots,
  redone,
  removeShot,
  sameLook,
  setCut,
  setDuration,
  setModel,
  setPart,
  shotLines,
  shownChoice,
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

/** A take as it was stored before a shot had a frame and a world, which {@link TAKE} is. */
const stored: unknown = JSON.parse(JSON.stringify(TAKE));

check("a take with no frame and no world is a take, and reads them as empty", () => {
  same(isTakeFields(stored), true);
  if (!isTakeFields(stored)) {
    return;
  }
  same(fieldsOf(stored).beats[0], {
    start: 0,
    end: 3,
    camera: "",
    frame: "",
    action: "@mara waits in @kitchen",
    world: "",
    sound: "",
  });
  same(timelineProblem(stored.beats, 10), null);
});

check("a shot's five parts are written where they are typed and nowhere else", () => {
  const edited = BEAT_PARTS.reduce(
    (take, part) => setPart(take, 1, part.key, `${part.label} words`),
    TAKE,
  );
  same(
    fieldsOf(edited).beats[1],
    {
      start: 3,
      end: 7,
      camera: "Camera words",
      frame: "In the frame words",
      action: "What happens words",
      world: "The world around it words",
      sound: "Sound words",
    },
  );
  same(edited.beats[0], TAKE.beats[0]);
  same(isTakeFields(edited), true);
});

check("moving a cut moves both shots and leaves neither under half a second", () => {
  same(times(setCut(TAKE, 0, 4).beats), [[0, 4], [4, 7], [7, 10]]);
  same(times(setCut(TAKE, 0, 9).beats), [[0, 6.5], [6.5, 7], [7, 10]]);
  same(times(setCut(TAKE, 1, 0).beats), [[0, 3], [3, 3.5], [3.5, 10]]);
  same(setCut(TAKE, 2, 8), TAKE);
  same(setCut(TAKE, 0, Number.NaN), TAKE);
});

check("adding and removing a shot keep the timeline whole", () => {
  const added = addShot(TAKE, 1);
  same(times(added.beats), [[0, 3], [3, 5], [5, 7], [7, 10]]);
  same(added.beats[2]?.action, "");
  same(timelineProblem(added.beats, 10), "Beat 3 says nothing of what happens.");
  same(times(removeShot(TAKE, 0).beats), [[0, 7], [7, 10]]);
  same(times(removeShot(TAKE, 2).beats), [[0, 3], [3, 10]]);
  same(removeShot(TAKE, 1).beats.map((each) => each.action), ["@mara waits in @kitchen", "@mara opens the door"]);
  const one = removeShot(removeShot(TAKE, 0), 0);
  same(removeShot(one, 0), one);
});

check("a moved shot keeps its words and its length, and the timeline stays whole", () => {
  const moved = moveShot(TAKE, 0, 1);
  same(times(moved.beats), [[0, 4], [4, 7], [7, 10]]);
  same(moved.beats.map((each) => each.action), ["A knock", "@mara waits in @kitchen", "@mara opens the door"]);
  same(moveShot(moved, 1, -1), TAKE);
  same(moveShot(TAKE, 0, -1), TAKE);
  same(moveShot(TAKE, 2, 1), TAKE);
});

check("a shot too short to halve, or a full take, takes no shot more", () => {
  const short = { ...TAKE, duration_seconds: 0.9, beats: [beat(0, 0.9, "x")] };
  same(canAddShot(short, 0), false);
  same(addShot(short, 0), short);
  const full = { ...TAKE, beats: Array.from({ length: MOST_BEATS }, (_, at) => beat(at, at + 1, "x")) };
  same(canAddShot(full, 0), false);
});

check("a take assembles with each new part in its place, and an old take's prompt as before", () => {
  const library = [entry("@mara", null), entry("@kitchen", null)];
  const old = demoTakePreview(TAKE, library).prompt ?? "";
  same(old.includes("STAGING") || old.includes("MUSIC"), false);
  same(old.includes("1. [0-3s] @mara waits in @kitchen.\n2. [3-7s] A knock.\n3."), true);
  same(demoTakePreview(fieldsOf(TAKE), library).prompt, old);
  const full = setPart(
    setPart(setPart(setPart(TAKE, 0, "camera", "Wide"), 0, "frame", "A table left"), 0, "world", "Steam drifts up"),
    0,
    "sound",
    "A kettle",
  );
  const prompt = demoTakePreview(
    { ...full, standing: { staging: "The door is frame right.", lighting: "One lamp, high left.", music: "A low cello." } },
    library,
  ).prompt ?? "";
  same(prompt.includes("1. [0-3s] Wide. A table left. @mara waits in @kitchen. Steam drifts up.\n"), true);
  const order = ["REFERENCES", "LOOK", "STAGING", "LIGHTING", "CAMERA", "ACTING", "SHOTS", "SOUND", "MUSIC", "CONSTRAINTS"].map(
    (heading) => prompt.indexOf(`\n\n${heading}\n`),
  );
  same(order.every((at, index) => at > (order[index - 1] ?? -1)), true);
});

check("the house's Avoid words say there is no music only while the take has none", () => {
  const avoid = { key: "avoid", label: "Avoid", default: "No music. No logos." };
  const scored = { ...TAKE, standing: { music: "A low cello.", avoid: avoid.default } };
  same(paragraphOf(TAKE, avoid).value, "No music. No logos.");
  same(paragraphOf(scored, avoid), { value: "No logos.", house: "No logos." });
  same(paragraphOf({ ...scored, standing: { avoid: "No logos." } }, avoid).value, "No music. No logos.");
  same(paragraphOf({ ...TAKE, standing: { avoid: "No rain." } }, avoid).value, "No rain.");
  same(paragraphOf(TAKE, { key: "music", label: "Music", default: "" }).value, "");
});

check("a take's text reads back as the shots it was written from, part by part", () => {
  const beats = [
    { start: 0, end: 2.5, camera: "Wide, held.", frame: "A table left.", action: "0 to 1 s: @mara waits.", world: "Steam: rising.", sound: "A kettle." },
    { start: 2.5, end: 10, camera: "", frame: "", action: "A knock", world: "", sound: "" },
  ];
  same(readShots(shotsText(beats)), { beats, problem: null });
});

check("a typed text reads by its labels, a line with none going on with the part above, and a part left out as empty", () => {
  same(
    readShots(["0-3s: @mara waits", "by the door.", "frame: A door,", "frame right.", "", "3 to 10 s", "WHAT HAPPENS: She knocks.", "Sound: Three knocks."].join("\n")),
    {
      beats: [
        { start: 0, end: 3, camera: "", frame: "A door, frame right.", action: "@mara waits by the door.", world: "", sound: "" },
        { start: 3, end: 10, camera: "", frame: "", action: "She knocks.", world: "", sound: "Three knocks." },
      ],
      problem: null,
    },
  );
});

check("words before the first time, no words, or too many shots do not read", () => {
  same(readShots("She knocks.\n0–3s\nShe waits.").problem, "Start each shot with its time, like 0–3s.");
  same(readShots("  \n").problem, "Write at least one shot, starting with its time, like 0–3s.");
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

check("a switch to a shorter model keeps every part of a take written in full", () => {
  const full: TakeFields = {
    ...TAKE,
    beats: TAKE.beats.map((each) => ({ ...each, camera: "c", frame: "f", world: "w", sound: "s" })),
    standing: { staging: "st", lighting: "li", music: "mu" },
  };
  const short = setModel(full, { id: "short", label: "Short", seconds: [4, 8], resolutions: ["480p"] });
  same(short.duration_seconds, 8);
  same(timelineProblem(short.beats, 8), null);
  const words = (take: TakeFields) => take.beats.map(({ camera, frame, action, world, sound }) => [camera, frame, action, world, sound]);
  same(words(short), words(full));
  same([short.standing, short.references], [full.standing, full.references]);
});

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

{
  // The folded card says at most three lines, however many shots, each with the seconds it covers.
  const beat = (start: number, end: number, action: string): TakeBeat => ({
    start, end, camera: "", action, sound: "",
  });
  const many: TakeFields = {
    ...TAKE,
    duration_seconds: 8,
    references: [{ tag: "@mara", role: "character", name: "Mara" }],
    beats: [beat(0, 2, "@mara knocks. She waits."), beat(2, 4, "The door opens."), beat(4, 6, "A cat slips out."), beat(6, 8, "Rain starts.")],
  };
  const { lines, more } = shotLines([many]);
  same(more, 0);
  same(lines.length, 3);
  same(lines[0]?.seen, "Mara knocks.");
  same(shotLines([{ ...many, references: [] }], [many]).lines[0]?.seen, "Mara knocks.");
  same(lines.map((line) => line.when).join(" "), "0–2s 2–6s 6–8s");
  // A card of several takes says one line a take, and how many more there are.
  const several = shotLines([many, many, many, many, many]);
  same(several.lines.length, 3);
  same(several.more, 2);
}
{
  // A look picked on the card is another look only where it names another style or line.
  const look = { id: "mf-hyperreal", name: "Hyper-realistic", source: "recommended" };
  const other = choiceOf({ style: { id: "mf-3d", name: "3D animated" } });
  same(other !== null && sameLook(other, shownChoice(look)), false);
  same(sameLook(shownChoice(look), shownChoice(look)), true);
  same(JSON.stringify(choiceOf({ own: { line: "  " } })), JSON.stringify({ own: "Like the attached picture" }));
  same(
    answerWords("The knock", { action: "revise", note: "", look: other }),
    "Change the look of The knock to 3D animated.",
  );
}

{
  // A long line stops at a clause or a word, never mid-word and never on a comma or "and".
  const said = (action: string): string =>
    shotLines([{ ...TAKE, references: [], beats: [{ start: 0, end: 5, camera: "", action, sound: "" }] }]).lines[0]?.seen ?? "";
  same(
    said("Mara stands at the door of the glasshouse at blue hour, coat buttoned to the chin, and lifts her hand."),
    "Mara stands at the door of the glasshouse at blue hour",
  );
  same(said("She knocks three times and waits, breath fogging; her eyes go to the dark panes."), "She knocks three times and waits, breath fogging");
  same(
    said("The slow grey tide carries every one of the little painted wooden boats past the old harbor wall"),
    "The slow grey tide carries every one of the little painted wooden boats…",
  );
}
