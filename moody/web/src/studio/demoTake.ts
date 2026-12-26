/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's take scenes: the film with a last turn in which the person asked to animate the cold
 * open, and the agent showed it as a take card (`take/TakeCard.tsx`) before making anything. The
 * card opens folded on what it is about to make, and View details shows the rest.
 *
 * - `take`: the first shot, ten seconds of Mara at the glasshouse door in three beats, with its
 *   references, its standing paragraphs, and its price.
 * - `take-sequence`: the whole cold open as one card of three takes, two on Kling 4.5 draft and one
 *   on Happy Wan, one of whose references is a sound with no picture and one an entry with no file
 *   yet.
 * - `take-answered`: the first shot's card already answered with Generate, and the video made.
 * - `take-acted`: the first shot at twenty seconds on Happy Wan, long enough to make that the card
 *   offers its fast first version, which it switches to; past thirty seconds the offer is two takes,
 *   which the agent is asked for.
 *
 * Generate answers with the made video beside the card, and "Ask for changes" with the take shown
 * again on a fresh card. The prompt and the price the card asks for as it is edited are this
 * module's stand-in for the control plane's (`demoTakePreview`): the same sections, in the same
 * order, as `takes.TimedFamily` writes them, at the demo's own prices and waits (`waitOf`).
 * The film's library carries statuses in this scene (`takeLibrary`), so the card's chips and its
 * "Add from the library" picker show the approved entries first and leave a rejected one out.
 * @module
 */
import {
  assetStatus,
  type Asset,
  type AssetStatus,
  type FastFirst,
  type ShownTake,
  type TakeFields,
  type TakePreview,
  type TakeStanding,
  type TurnId,
  type UiData,
  type UiMedia,
} from "../lib/api";
import { SECOND, type Scheduled, type Script } from "./demoKit";
import {
  answerWords,
  fieldsOf,
  readAnswer,
  secondsSaid,
  setDuration,
} from "./take/take";

/** The scene of one take, unanswered. */
const TAKE_SCENE = "take";

/** The scene of a card of several takes. */
const SEQUENCE_SCENE = "take-sequence";

/** The scene of a card already answered. */
const ANSWERED_SCENE = "take-answered";

/** The scene of an acted take that is long to make. */
const ACTED_SCENE = "take-acted";

/**
 * Whether a scene is one this module plays.
 *
 * @param scene The demo's scene.
 * @returns Whether it is.
 */
export function isTakeScene(scene: string | null): boolean {
  return (
    scene === TAKE_SCENE ||
    scene === SEQUENCE_SCENE ||
    scene === ANSWERED_SCENE ||
    scene === ACTED_SCENE
  );
}

/** The standing paragraphs, with the house's words, as `takes.STANDING` has them. */
const STANDING: TakeStanding[] = [
  {
    key: "look",
    label: "Look and quality",
    default:
      "The same style in every shot, as the references show it: the medium first, then the palette, the light, the lens, and the texture. Clean, detailed frames with steady exposure and color from the first second to the last.",
  },
  {
    key: "camera",
    label: "Camera discipline",
    default:
      "One camera move a shot, named after its size and lens and done once, smoothly, at the speed written; a shot with no move is locked off. Cut only where a beat begins, as a hard cut with no dissolve, and keep the camera on one side of the line between the characters.",
  },
  {
    key: "acting",
    label: "Acting and motion",
    default:
      "Natural, motivated movement with weight and follow-through: the eyes lead each turn, eyelines match across cuts, and each beat is one clear action with its start and its end. Lips move only on a spoken line, in sync with it.",
  },
  {
    key: "continuity",
    label: "Continuity",
    default:
      "The same faces, bodies, costumes, props, and place as the references in every shot. Each character keeps their side of the frame, and the light stays the place's.",
  },
  {
    key: "avoid",
    label: "Avoid",
    default:
      "No music. No text, subtitles, logos, or watermarks. No morphing, melting, extra limbs or fingers, flicker, or warping. No one speaks but the characters named, and nothing happens that the beats do not say.",
  },
];

/** The roles a reference may have, as `takes.ROLES` has them. */
const ROLES = [
  "character",
  "place",
  "style",
  "frame",
  "prop",
  "voice",
  "other",
];

/** The frames every Kling and Seedance model takes, `auto` following what it is given. */
const SHAPES = ["auto", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"];

/** The frames Kling takes and the rest, as the card offers each model. */
const OFFERS = {
  kling: { seconds: [3, 43], shapes: SHAPES, pictures: 9, clips: 0, sounds: 0, silent: false },
  wan: { seconds: [2, 45], shapes: SHAPES, pictures: 50, clips: 10, sounds: 10, silent: true },
  seedance: { seconds: [4, 30], shapes: SHAPES, pictures: 30, clips: 3, sounds: 3, silent: true },
  muse: { seconds: [4, 30], shapes: SHAPES.filter((shape) => shape !== "auto"), pictures: 20, clips: 0, sounds: 5, silent: false },
};

/** The models a card may be switched to, in the order the control plane offers them. */
const MODELS = [
  { ...OFFERS.kling, id: "kling-draft", label: "Kling 4.5 draft", resolutions: ["480p"], resolution: "480p" },
  { ...OFFERS.kling, id: "kling", label: "Kling 4.5", resolutions: ["1080p"], resolution: "1080p" },
  { ...OFFERS.wan, id: "happy-wan", label: "Happy Wan", resolutions: ["480p", "720p", "1080p"], resolution: "720p" },
  { ...OFFERS.seedance, id: "standard", label: "Seedance 2.5", resolutions: ["480p", "720p", "1080p", "4k"], resolution: "720p" },
  { ...OFFERS.seedance, id: "fast", label: "Seedance 2.5 Flash", resolutions: ["480p", "720p"], resolution: "720p" },
  { ...OFFERS.seedance, id: "draft", label: "Seedance 2.5 draft", resolutions: ["480p"], resolution: "480p" },
  { ...OFFERS.muse, id: "long", label: "Muse Video 2", resolutions: ["720p"], resolution: "720p" },
];

/** The demo's credits a second of video, by resolution, at the model's own rate. */
const PER_SECOND: Readonly<Record<string, number>> = {
  "480p": 4.6,
  "720p": 9.2,
  "1080p": 20.7,
  "4k": 41.4,
};

/** How much less a second costs on each model than on Seedance 2.5. */
const MODEL_RATE: Readonly<Record<string, number>> = {
  "kling-draft": 0.4,
  kling: 0.6,
  "happy-wan": 1.15,
  standard: 1,
  fast: 0.6,
  draft: 0.4,
  long: 0.8,
};

/** The demo's minutes of waiting a second of Happy Wan, by resolution. */
const WAIT_PER_SECOND: Readonly<Record<string, number>> = {
  "480p": 0.36,
  "720p": 0.57,
  "1080p": 1.02,
};

/** The demo's minutes of waiting for a take on Muse Video 2, whatever its length. */
const FAST_MINUTES = 2;

/** The minutes past which the demo's card offers a fast first version. */
const LONG_MINUTES = 10;

/**
 * The models that take a take's references, by kind and count, as the control plane lists them for
 * its card. A voice is a sound and every other reference here a picture.
 *
 * @param take The take.
 * @returns The models.
 */
function modelsFor(take: TakeFields): typeof MODELS {
  const sounds = take.references.filter((reference) => reference.role === "voice").length;
  return MODELS.filter(
    (model) => sounds <= model.sounds && take.references.length - sounds <= model.pictures,
  );
}

/** The take the agent shows. */
const TAKE: TakeFields = {
  take_id: "cold-open-1",
  title: "The knock",
  model: "kling-draft",
  duration_seconds: 10,
  aspect_ratio: "9:16",
  resolution: "480p",
  audio: true,
  references: [
    {
      tag: "@mara",
      role: "character",
      note: "Her face, coat, and build; ignore the background.",
    },
    { tag: "@glasshouse", role: "place", note: "" },
  ],
  beats: [
    {
      start: 0,
      end: 3,
      action:
        "@mara stands at the door of @glasshouse at blue hour, coat buttoned to the chin, and lifts her hand.",
      camera: "Wide, eye level; a slow push in.",
      sound: "Wind over the cliff, glass ticking in the cold.",
    },
    {
      start: 3,
      end: 7,
      action:
        "She knocks three times and waits, breath fogging; her eyes go to the dark panes.",
      camera: "Medium on her face, held.",
      sound: "Three knocks, then nothing.",
    },
    {
      start: 7,
      end: 10,
      action:
        "A light comes on deep inside @glasshouse; @mara steps back, half a smile.",
      camera: "Over her shoulder toward the light; a gentle rack focus.",
      sound: "A latch, far off.",
    },
  ],
  standing: Object.fromEntries(
    STANDING.map((paragraph) => [paragraph.key, paragraph.default]),
  ),
};

/** The rest of the cold open, which the `take-sequence` scene shows after the first shot. */
const SEQUENCE: TakeFields[] = [
  {
    ...TAKE,
    title: "The light inside",
    take_id: "cold-open-2",
    duration_seconds: 8,
    references: [
      { tag: "@glasshouse", role: "place", note: "" },
      { tag: "@mara", role: "character", note: "" },
    ],
    beats: [
      {
        start: 0,
        end: 4,
        action:
          "Inside @glasshouse a single lamp swings between the vines, throwing long shadows across the panes.",
        camera: "Wide from inside, low; a slow drift left.",
        sound: "The lamp's chain creaking, rain starting on the glass.",
      },
      {
        start: 4,
        end: 8,
        action:
          "Through the fogged glass, @mara's shape at the door leans closer.",
        camera: "Medium through the glass, held; soft focus on her.",
        sound: "Her knuckles on the pane, once.",
      },
    ],
  },
  {
    ...TAKE,
    title: "Cog answers",
    take_id: "cold-open-3",
    // Its recorded chime is a sound, which Kling does not take.
    model: "happy-wan",
    resolution: "720p",
    duration_seconds: 6,
    references: [
      { tag: "@cog", role: "character", note: "" },
      { tag: "@mara", role: "character", note: "" },
      { tag: "@cog-chime", role: "voice", note: "" },
    ],
    beats: [
      {
        start: 0,
        end: 3,
        action:
          "The door opens a crack; @cog peers out at knee height, its music-box lid half up.",
        camera: "Low, at Cog's height; locked off.",
        sound: "@cog-chime, twice.",
      },
      {
        start: 3,
        end: 6,
        action: "@mara crouches to meet it and laughs under her breath.",
        camera: "Two-shot, eye level with Cog; a gentle push in.",
        sound: "Wind dropping away.",
      },
    ],
  },
];

/** The first shot at twenty seconds on Happy Wan, which the `take-acted` scene shows. */
const ACTED: TakeFields = {
  ...setDuration(TAKE, 20),
  model: "happy-wan",
  resolution: "720p",
};

/**
 * The demo's minutes of waiting for a take. A Kling take takes three minutes and seven seconds for
 * each second sent, which counts the second or two its reference pictures take at the front.
 *
 * @param take The take.
 * @returns The minutes, rounded up, or `undefined` where the model's pace was not measured.
 */
function minutesOf(take: TakeFields): number | undefined {
  if (take.model === "long") {
    return FAST_MINUTES;
  }
  if (take.model === "kling-draft" || take.model === "kling") {
    const pictures = take.references.filter((reference) => reference.role !== "voice").length;
    const sent = take.duration_seconds + (pictures > 6 ? 2 : 1);
    return Math.ceil((180 + 7 * sent) / 60);
  }
  const each = take.model === "happy-wan" ? WAIT_PER_SECOND[take.resolution] : undefined;
  return each === undefined ? undefined : Math.ceil(each * take.duration_seconds);
}

/**
 * The demo's wait for a take, and the fast first version offered beside a long one: this module's
 * stand-in for `takes.expected_minutes` and `takes.fast_first`.
 *
 * @param take The take.
 * @returns Both, each absent where the control plane would send none.
 */
function waitOf(
  take: TakeFields,
): Pick<ShownTake, "expected_minutes" | "fast"> {
  const minutes = minutesOf(take);
  if (minutes === undefined) {
    return {};
  }
  if (take.model === "long" || minutes <= LONG_MINUTES) {
    return { expected_minutes: minutes };
  }
  const parts = Math.ceil(take.duration_seconds / 30);
  const fast: FastFirst = {
    model: "long",
    takes: parts,
    expected_minutes: FAST_MINUTES,
    switch:
      parts === 1 &&
      take.audio !== false &&
      take.aspect_ratio !== "auto" &&
      modelsFor(take).some((model) => model.id === "long"),
  };
  return { expected_minutes: minutes, fast };
}

/**
 * The demo's price of a take.
 *
 * @param take The take.
 * @returns Its credits.
 */
function priceOf(take: TakeFields): number {
  return (
    Math.round(
      take.duration_seconds *
        (PER_SECOND[take.resolution] ?? 9.2) *
        (MODEL_RATE[take.model] ?? 1) *
        10,
    ) / 10
  );
}

/**
 * A take's prompt, as the timed family writes one.
 *
 * @param take The take.
 * @param names Each tag's name.
 * @returns The prompt.
 */
function promptOf(
  take: TakeFields,
  names: ReadonlyMap<string, string>,
): string {
  const standing = (key: string): string =>
    take.standing[key] ??
    STANDING.find((paragraph) => paragraph.key === key)?.default ??
    "";
  const sentence = (words: string): string =>
    /[.!?]$/.test(words.trim()) ? words.trim() : `${words.trim()}.`;
  const span = (start: number, end: number): string =>
    `[${secondsSaid(start)}-${secondsSaid(end)}s]`;
  const sounds = take.beats.filter((beat) => beat.sound.trim() !== "");
  return [
    `[${take.title.toUpperCase()} - ${String(take.duration_seconds)}s - ${String(take.beats.length)} SHOTS]`,
    [
      "REFERENCES",
      ...take.references.map(
        (reference) =>
          `${reference.tag} - ${names.get(reference.tag) ?? reference.tag} (${reference.role}).${reference.note === undefined || reference.note === "" ? "" : ` ${sentence(reference.note)}`}`,
      ),
    ].join("\n"),
    `LOOK\n${standing("look")}`,
    `CAMERA\n${standing("camera")}`,
    `ACTING\n${standing("acting")}`,
    [
      "SHOTS",
      ...take.beats.map(
        (beat, index) =>
          `${String(index + 1)}. ${span(beat.start, beat.end)} ${beat.camera.trim() === "" ? "" : `${sentence(beat.camera)} `}${sentence(beat.action)}`,
      ),
    ].join("\n"),
    ...(sounds.length === 0
      ? []
      : [
          [
            "SOUND",
            ...sounds.map(
              (beat) => `${span(beat.start, beat.end)} ${sentence(beat.sound)}`,
            ),
          ].join("\n"),
        ]),
    `CONSTRAINTS\n${standing("continuity")} ${standing("avoid")}`,
  ].join("\n\n");
}

/** The statuses the film's entries carry in this scene: Mara, the glasshouse, and the peaks approved, Pip proposed, Spire City rejected. */
const STATUSES: Readonly<Record<string, AssetStatus>> = {
  "@mara": "approved",
  "@glasshouse": "approved",
  "@ember-peaks": "approved",
  "@pip": "proposed",
  "@spire-city": "rejected",
};

/**
 * The film's library as this scene has it, each entry in {@link STATUSES} marked with its status.
 *
 * @param library The film's library.
 * @returns The library, the marked entries' metadata carrying their status.
 */
export function takeLibrary(library: readonly Asset[]): Asset[] {
  return library.map((entry) => {
    const status = entry.tag === null ? undefined : STATUSES[entry.tag];
    return status === undefined
      ? entry
      : { ...entry, metadata: { ...entry.metadata, status } };
  });
}

/**
 * The library's names, by tag.
 *
 * @param library The project's library.
 * @returns Each tagged entry's name.
 */
function namesOf(library: readonly Asset[]): Map<string, string> {
  return new Map(
    library.flatMap((entry) =>
      entry.tag === null ? [] : [[entry.tag, entry.name]],
    ),
  );
}

/**
 * The library status of the entry a tag names, as the control plane puts it on a card's reference.
 *
 * @param library The project's library.
 * @param tag The entry's tag.
 * @returns Its status, or null where it has none.
 */
function statusOf(library: readonly Asset[], tag: string): AssetStatus | null {
  const entry = library.find((each) => each.tag === tag);
  return entry === undefined ? null : assetStatus(entry);
}

/**
 * A take as the card shows it.
 *
 * @param take The take.
 * @param library The project's library.
 * @returns The take, with what it makes and costs.
 */
function shownTake(take: TakeFields, library: readonly Asset[]): ShownTake {
  const names = namesOf(library);
  const label =
    MODELS.find((model) => model.id === take.model)?.label ?? take.model;
  return {
    ...take,
    references: take.references.map((reference) => ({
      ...reference,
      name: names.get(reference.tag) ?? reference.tag,
      section:
        library.find((entry) => entry.tag === reference.tag)?.section ?? null,
      status: statusOf(library, reference.tag),
    })),
    headline: `A ${String(take.duration_seconds)}-second video on ${label}, ${take.aspect_ratio} at ${take.resolution}`,
    model_label: label,
    models: modelsFor(take),
    prompt: promptOf(take, names),
    family: "timed",
    credits: priceOf(take),
    ...waitOf(take),
  };
}

/**
 * The first shot's card, for a scene of another module.
 *
 * @param uiId The card's identifier.
 * @param library The project's library.
 * @returns The card.
 */
export function firstShotCard(uiId: string, library: readonly Asset[]): UiData {
  return takeCard(uiId, [TAKE], library);
}

/**
 * A take card of the takes.
 *
 * @param uiId The card's identifier.
 * @param takes The takes.
 * @param library The project's library.
 * @returns The card.
 */
function takeCard(
  uiId: string,
  takes: readonly TakeFields[],
  library: readonly Asset[],
): UiData {
  const tags = [
    ...new Set(
      takes.flatMap((take) =>
        take.references.map((reference) => reference.tag),
      ),
    ),
  ];
  const media = tags.flatMap((tag): UiMedia[] => {
    const file = library.find((entry) => entry.tag === tag)?.media[0];
    return file === undefined
      ? []
      : [
          {
            name: tag,
            kind: file.kind,
            url: file.url,
            ...(file.thumb_url === undefined
              ? {}
              : { thumb_url: file.thumb_url }),
          },
        ];
  });
  return {
    ui_id: uiId,
    title:
      takes.length === 1 ? (takes[0]?.title ?? "The video") : "The cold open",
    kind: "take",
    takes: takes.map((take) => shownTake(take, library)),
    standing: STANDING,
    roles: ROLES,
    aspects: ["auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"],
    submit: "Generate",
    waits: true,
    media,
  };
}

/**
 * The film's last turn in a take scene: the person asks to animate the cold open, and the agent
 * shows it as a take card and waits; in the `take-answered` scene the person then pressed
 * Generate, and the video was made.
 *
 * @param library The film's library.
 * @param at When the person wrote.
 * @param scene The take scene ({@link isTakeScene}).
 * @returns The events, with their times.
 */
export function takeOpening(
  library: readonly Asset[],
  at: number,
  scene: string | null,
): Scheduled[] {
  const turn = "turn-take";
  const sequence = scene === SEQUENCE_SCENE;
  const takes = sequence
    ? [TAKE, ...SEQUENCE]
    : [scene === ACTED_SCENE ? ACTED : TAKE];
  const card = takeCard(sequence ? "take-cold-open" : "take-knock", takes, library);
  const opening: Scheduled[] = [
    {
      at,
      event: {
        turn_id: turn,
        kind: "user_message",
        data: {
          text: sequence
            ? "The boards are approved. Animate the cold open, all three shots."
            : "The boards are approved. Animate the first shot of the cold open.",
        },
      },
    },
    {
      at: at + 4 * SECOND,
      event: {
        turn_id: turn,
        kind: "text",
        data: {
          text: sequence
            ? "Here is the cold open before I make it: three takes, drafts on Kling 4.5, and Happy Wan for the one with Cog’s recorded chime. Look them over, then press Generate."
            : `Here is the first shot before I make it: ${String(takes[0]?.duration_seconds)} seconds, three beats. Change anything, then press Generate.`,
        },
      },
    },
    {
      at: at + 5 * SECOND,
      event: {
        turn_id: turn,
        kind: "tool_start",
        data: {
          call_id: "k1",
          tool: "show_take",
          title: `Showing ${card.title} before it is made`,
        },
      },
    },
    {
      at: at + 5 * SECOND,
      event: { turn_id: turn, kind: "ui", data: card },
    },
    {
      at: at + 5 * SECOND,
      event: {
        turn_id: turn,
        kind: "tool_end",
        data: { call_id: "k1", ok: true, summary: `Showed ${card.title}` },
      },
    },
    {
      at: at + 6 * SECOND,
      event: { turn_id: turn, kind: "turn_end", data: {} },
    },
  ];
  if (scene !== ANSWERED_SCENE) {
    return opening;
  }
  const value = {
    action: "generate",
    takes: takes.map(fieldsOf),
    approve: takes.map((take) => take.take_id),
  };
  const answered: Scheduled = {
    at: at + 20 * SECOND,
    event: {
      turn_id: "turn-take-made",
      kind: "user_message",
      data: {
        text: answerWords(card.title, value),
        ui: { ui_id: card.ui_id, value },
      },
    },
  };
  const made = takeReply(card, value, library, "turn-take-made", at + 20 * SECOND);
  return [...opening, answered, ...(made?.events ?? [])];
}

/**
 * The agent's answer to a take card: the video made from the approved take, or the take shown again.
 *
 * @param answered The card the message answers, or `null`.
 * @param value What it was locked in with.
 * @param library The project's library.
 * @param turn The turn the answer starts.
 * @param start When it starts.
 * @returns The turn, or `null` for a message that answers no take card.
 */
export function takeReply(
  answered: UiData | null,
  value: unknown,
  library: readonly Asset[],
  turn: TurnId,
  start: number,
): Script | null {
  if (answered?.kind !== "take") {
    return null;
  }
  const answer = readAnswer(value);
  const takes = Array.isArray(answered.takes) ? answered.takes : [];
  if (answer?.action === "revise") {
    return {
      events: [
        {
          at: start + 3 * SECOND,
          event: {
            turn_id: turn,
            kind: "text",
            data: { text: `Revised: ${answer.note} Here it is again.` },
          },
        },
        {
          at: start + 4 * SECOND,
          event: {
            turn_id: turn,
            kind: "ui",
            data: takeCard(`${answered.ui_id}-r`, takes, library),
          },
        },
        {
          at: start + 5 * SECOND,
          event: { turn_id: turn, kind: "turn_end", data: {} },
        },
      ],
    };
  }
  const made = takes.filter(
    (take) => answer?.approve.includes(take.take_id) ?? false,
  );
  const events: Scheduled[] = [];
  made.forEach((take, index) => {
    const call = `v${String(index + 1)}`;
    const at = start + (2 + index) * SECOND;
    events.push(
      {
        at,
        event: {
          turn_id: turn,
          kind: "tool_start",
          data: {
            call_id: call,
            tool: "generate_video",
            title: `Making ${take.title}`,
          },
        },
      },
      {
        at: at + 6 * SECOND,
        event: {
          turn_id: turn,
          kind: "tool_end",
          data: {
            call_id: call,
            ok: true,
            summary: `${take.title} · ${String(take.duration_seconds)} s · ${take.aspect_ratio}`,
            media: [
              {
                kind: "video",
                url: "/media/preview-boards.mp4",
                thumb_url: "/media/preview-boards-poster.webp",
                name: `${take.take_id}.mp4`,
              },
            ],
          },
        },
      },
    );
  });
  const end = start + (8 + made.length) * SECOND;
  events.push(
    {
      at: end,
      event: {
        turn_id: turn,
        kind: "text",
        data: {
          text: "Made it as you approved it. Generate again on the card makes another.",
        },
      },
    },
    { at: end, event: { turn_id: turn, kind: "turn_end", data: {} } },
  );
  return { events };
}

/**
 * The demo's stand-in for the control plane's assembly and price of a take as it is edited.
 *
 * @param take The take as it stands.
 * @param library The project's library.
 * @returns Its prompt and price, or what is wrong.
 */
export function demoTakePreview(
  take: TakeFields,
  library: readonly Asset[],
): TakePreview {
  const names = namesOf(library);
  const missing = take.references.find(
    (reference) => !names.has(reference.tag),
  );
  if (missing !== undefined) {
    return { problem: `No library entry is tagged ${missing.tag}.` };
  }
  const shown = shownTake(take, library);
  return {
    prompt: shown.prompt,
    family: shown.family,
    headline: shown.headline,
    model_label: shown.model_label,
    credits: shown.credits,
    expected_minutes: shown.expected_minutes,
    fast: shown.fast,
  };
}
