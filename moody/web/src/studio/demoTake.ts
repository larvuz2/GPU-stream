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
 * - `take-packed`: a whole story asked for as 45 seconds, shown as the longest one take runs, 43
 *   seconds on Kling 4.5 draft, in ten shots, each written in all five parts (camera, frame, what
 *   happens, the world around it, and sound), with its staging and its score.
 *
 * Generate answers with the made video beside the card, and "Ask for changes" with the take shown
 * again on a fresh card. The prompt and the price the card asks for as it is edited are this
 * module's stand-in for the control plane's (`demoTakePreview`): the same sections, in the same
 * order, as `takes.TimedFamily` writes them (header, references, look, staging, lighting, camera,
 * acting, shots, sound, music, and constraints, an empty part left out), at the demo's own prices and
 * waits (`waitOf`).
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
  type TakeLook,
  type TakePreview,
  type TakeStanding,
  type TurnId,
  type UiData,
  type UiMedia,
} from "../lib/api";
import { SECOND, type Scheduled, type Script } from "./demoKit";
import {
  answerWords,
  choiceWords,
  fieldsOf,
  paragraphOf,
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
    scene === ACTED_SCENE ||
    scene === PACKED_SCENE
  );
}

/** The scene of a packed 45-second story. */
const PACKED_SCENE = "take-packed";

/** The standing paragraphs, with the house's words, as `takes.STANDING` has them. */
const STANDING: TakeStanding[] = [
  {
    key: "look",
    label: "Look and quality",
    default:
      "The same style in every shot, as the references show it: the medium first, then the palette, the light, the lens, and the texture. Clean, detailed frames with steady exposure and color from the first second to the last.",
  },
  { key: "staging", label: "Staging", default: "" },
  { key: "lighting", label: "Lighting", default: "" },
  {
    key: "camera",
    label: "Camera discipline",
    default:
      "The camera moves in most shots, as each shot writes it: smoothly, at its speed, from its start to its end, and a move in two phases plays them in order. A locked-off shot is alive inside. Cut only where a beat begins, as a hard cut with no dissolve, and keep the camera on one side of the line between the characters.",
  },
  {
    key: "acting",
    label: "Acting and motion",
    default:
      "Natural, motivated movement with weight and follow-through: the eyes lead each turn, then the head, then the hands, and eyelines match across cuts. Each shot plays one or two large actions and the reaction they cause, before a living backdrop whose parts move by themselves, each with its own direction, speed, and rhythm. Lips move only on a spoken line, in sync with it.",
  },
  {
    key: "continuity",
    label: "Continuity",
    default:
      "The same faces, bodies, costumes, props, and place as the references in every shot. Each character keeps their side of the frame, what stands where stays there, and the light keeps the place's direction.",
  },
  { key: "music", label: "Music", default: "" },
  {
    key: "avoid",
    label: "Avoid",
    default:
      "No music. No text, subtitles, logos, or watermarks. No morphing, melting, extra limbs or fingers, flicker, or warping. No one speaks but the characters named.",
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

/** What a film take's reference takes where it has no note of its own, by role, as `takes.CINEMATIC_NOTES` has them; every take here is a film's. */
const CINEMATIC_NOTES: Readonly<Record<string, string>> = {
  character:
    "Their character sheet: face, body, and costume from the front, three-quarter, profile, and back; ignore the plain ground and the layout of the views.",
  place: "Environment, layout, and light only; never copy its framing.",
  prop: "Shape and material only.",
  frame:
    "The last frame of the take before: begin from it, with the same positions, light, and costume.",
  voice: "Voice, pitch, and manner only; ignore its words.",
};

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
 * The demo's minutes of waiting for a take. A Kling take takes 140 seconds and 12 seconds for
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
    return Math.ceil((140 + 12 * sent) / 60);
  }
  const each = take.model === "happy-wan" ? WAIT_PER_SECOND[take.resolution] : undefined;
  return each === undefined ? undefined : Math.ceil(each * take.duration_seconds);
}

/** A whole story in one take of 43 seconds, which the `take-packed` scene shows: every shot written in full. */
const PACKED: TakeFields = {
  take_id: "knocks-back",
  title: "Something knocks back",
  model: "kling-draft",
  duration_seconds: 43,
  aspect_ratio: "9:16",
  resolution: "480p",
  audio: true,
  references: [
    {
      tag: "@mara",
      role: "character",
      note: "Mara, the keeper of the cliff glasshouse and the one we follow: a woman of about thirty, average height and slight, three heads taller than Cog's perch. An oval face, warm brown skin, dark eyes, hair bound in a plum wrap. A buttoned sand-colored field coat, plum scarf, dark trousers, and laced brown boots. Take face, build, and clothes; ignore the background.",
    },
    {
      tag: "@cog",
      role: "character",
      note: "Cog, her companion and the one who knows the house: a small walking music box no taller than her boot, dented warm brass with a hinged lid, one round glass eye, two short jointed legs, and a fine scratch across the front plate. It speaks only in chimes, quick and bright. Take shape, metal, and marks; ignore the plain ground around it.",
    },
    {
      tag: "@glasshouse",
      role: "place",
      note: "The glasshouse, a narrow old house of iron ribs and small square panes on a green cliff above a gray sea, with one door at the near end, a brick aisle, a wooden potting bench at the far end, clay pots, and climbing vines overhead. Take the layout, the materials, and the light; never copy the picture's framing or its daytime sky.",
    },
  ],
  beats: [
    {
      start: 0,
      end: 4,
      camera:
        "Over @mara's right shoulder, medium close, 50mm at her eye height, standing on the wet path. A slow push in from her shoulder to her raised knuckles, stopping a hand's width from the glass, focus racking from her wet hair to the pane.",
      frame:
        "Foreground right: her shoulder and collar, soft and dark, filling the lower right third. Middle: the glass door of @glasshouse, her hand raised dead center. Top left: the iron lantern on its bracket. Background, beyond the fogged panes: black leaves and one small amber lamp, out of focus.",
      action:
        "0 to 1.5 s: @mara lifts her fist, draws a breath, and holds it. 1.5 to 2.5 s: before her knuckles touch, three knocks land from the other side and the pane jumps. 2.5 to 4 s: her eyes widen first, then her hand opens and drifts back to her chest.",
      world:
        "Rain slides down the glass from top right to bottom left in thin crooked lines. The lantern swings slowly, its light crossing her cheek and leaving it. Grass at the path's edge flattens in gusts. Her breath fogs, thins, and fogs again, never in step with the lantern. At the bottom edge a puddle shivers with each gust and breaks the lantern's reflection into gold pieces. Far behind the house a gull struggles sideways across the sky from left to right.",
      sound: "Rain on glass, wind over the cliff, then three hollow knocks from inside, evenly spaced. The sea booms far below, and her sleeve creaks as she lifts her arm.",
    },
    {
      start: 4,
      end: 8,
      camera:
        "Low, at @cog's height, 35mm, from just behind its brass lid, looking up the door. The camera cranes up a little as the latch moves, from Cog's ears to the handle, then holds.",
      frame:
        "Foreground bottom left: @cog's lid and one round eye, sharp, large. Middle: @mara's boots and coat hem on the right third. Center top: the iron latch against pale wet glass. Background left: the cliff path fading into blue rain, the sea a gray band under it.",
      action:
        "0 to 1 s: @cog's eye rolls up to @mara. 1 to 2.5 s: it shakes its lid from side to side, a small, fast no. 2.5 to 4 s: above it the latch lifts by itself, slowly, with no hand near it, and the door swings inward a finger's width.",
      world:
        "Droplets bead on the brass and run off the lid one at a time. The coat hem flaps toward the left, late after each gust. Far behind, a wave bursts white against the rocks and falls back. Warm light widens from the gap and draws a growing stripe across the stones. A snail creeps up the door frame at the top left, stopping and starting. Loose straw skates across the step from right to left, and the lamp glow on the brass lid trembles with the wind.",
      sound: "Cog's quick double chime, the latch scraping up, a long hinge groan. Rain ticks on the brass lid while her boots shift on wet stone.",
    },
    {
      start: 8,
      end: 12,
      camera:
        "Wide from inside @glasshouse, 24mm, chest height, looking back at the door through the plants. A slow sideways track from left to right, leaves passing close before the lens, ending with the door framed between two tall stems.",
      frame:
        "Foreground left and top: broad wet leaves, soft, sliding past. Middle: the potting bench across the lower third, clay pots in a row. Center back: @mara small in the open doorway, facing us, @cog at her ankle. Top right: the swinging lamp. Behind her: the blue storm.",
      action:
        "0 to 2 s: @mara pushes the door with two fingers and steps over the sill, chin first. 2 to 4 s: she stops; every vine and leaf in the house is bent toward the door, toward her, and she sees it, eyes moving left to right along them.",
      world:
        "The hanging lamp circles on its chain at the top right, sweeping long leaf shadows across the panes. Rain drums on the roof and leaks in one bright thread at the left. A moth batters the lamp glass. Steam lifts off the warm soil, curling upward at different speeds from each pot. Condensation gathers on the pane at the top left and runs down in one sudden bead. A curl of seed paper on the bench lifts, turns over, and lies flat again as the draft from the door reaches it.",
      sound: "The storm suddenly muffled, the lamp chain creaking, one drop ticking into a tin can. A fern brushes the glass and, behind the wall, the sea thuds once, deep and slow.",
    },
    {
      start: 12,
      end: 17,
      camera:
        "High angle from above the bench, 35mm, looking straight down the brick aisle. The camera tilts up slowly from the floor at her boots to her face, following a line of prints from the bottom edge of the frame to the far bench.",
      frame:
        "Foreground bottom edge: the first small wet footprint, sharp and shining. Middle: @mara in left third, half turned, coat dripping. Right third: seed trays and a coiled hose. Background top: the far bench with a cloth hanging to the floor, where the prints end.",
      action:
        "0 to 1.5 s: she looks down. 1.5 to 3 s: she sets her own boot beside a print; it is the same size with the same sole marks. 3 to 5 s: she lifts her eyes to the far bench, swallows, and walks, one careful step for each print.",
      world:
        "The prints shine and slowly dull as they dry from the far end toward us. Water drips from her sleeve in uneven taps. The cloth at the back stirs although the door is now nearly closed. A fern frond nods on the right, and lamp light slides back and forth over the bricks. A thread of steam rises from the hose coil on the right. High at the top left a loose pane rattles in its frame, and the shadow of the circling lamp crosses her back a beat late.",
      sound: "Wet boots on brick, slow steps, her breathing close, a soft rustle from the far bench. A loose pane buzzes high up, and water runs somewhere in an old pipe.",
    },
    {
      start: 17,
      end: 21,
      camera:
        "Tight insert, 85mm macro, level with the rim of a single clay pot on the far bench. Locked off, shallow focus on the soil's surface.",
      frame:
        "The pot fills the lower two thirds, its rim curving across the frame. Center: the dark soil. Top left, far out of focus: the warm disc of the lamp. Right edge, soft: @mara's fingertips coming to rest on the wood.",
      action:
        "0 to 1.5 s: the soil bulges and cracks. 1.5 to 3 s: a small brass key pushes up, teeth first, like a shoot, shedding crumbs. 3 to 4 s: it stands, wobbles, and turns a quarter turn by itself; her fingertips jerk back.",
      world:
        "Crumbs tumble down the little mound toward the left. A drop from the roof strikes the rim and darkens the clay. The lamp's blur drifts across the top, brightening the key, then leaving it in shadow. A thin root twitches at the pot's edge. A tiny green shoot beside the key leans toward the lamp. Grains of sand slide down the inside of the rim, one after another, and a faint haze of warm damp drifts from right to left over the soil.",
      sound: "Grit shifting, a tiny metal ring as the key turns, one drop striking clay. A faint hum from the lamp and one short breath drawn in close by.",
    },
    {
      start: 21,
      end: 26,
      camera:
        "Medium two-shot, 40mm, at bench height, @cog close and @mara behind. A slow arc a quarter way around @cog from its front to its side, ending with the hanging cloth in the middle of the frame.",
      frame:
        "Foreground left: @cog on the bench, lid rising, sharp. Middle right: @mara crouched, the key in her fist, face lit from below by the brass. Center back: the cloth to the floor. Top right: rain streaking a tall pane, the cliff dim behind it.",
      action:
        "0 to 2 s: @cog opens its lid and plays four notes. 2 to 3 s: silence; @mara and @cog turn their eyes to each other. 3 to 5 s: the same four notes answer, slower and cracked, from under the cloth, and the cloth bulges outward once.",
      world:
        "Tiny gears turn inside the open lid, catching sparks of light. The cloth's hem lifts from left to right and settles a beat later. The rain on the pane thickens into sheets, then eases. A vine tip creeps down behind @mara, unnoticed, while the lamp keeps swinging out of step. Seed husks jump on the bench boards with each low note. Far behind, through the pane, a wave climbs the rocks and drops while a torn leaf slides down the glass, catching and letting go.",
      sound: "Cog's bright four-note tune, a pause, the same tune answering low and out of tune. The bench boards tick between the notes and rain sweeps the roof from left to right.",
    },
    {
      start: 26,
      end: 31,
      camera:
        "From under the bench looking out, 28mm, floor height, through the dark. The cloth lifts like a curtain and the camera pulls back slowly to keep both the small shape in front and @mara's face in frame, focus racking from one to the other.",
      frame:
        "Foreground center: a second music box like @cog, green with rust, lid jammed, very large and soft at first. Middle: @mara's hand and the key entering from the left. Background: her face tilted sideways under the bench, and @cog peering down from the top right.",
      action:
        "0 to 2 s: @mara lifts the cloth and lowers her cheek to the bricks. 2 to 3 s: her mouth opens at the sight of the rusted twin. 3 to 5 s: she fits the key into its side, hesitates, looks to @cog, gets one small nod, and turns it.",
      world:
        "Dust lifts in the wedge of light and floats upward. A spider thread between the bench legs trembles and breaks. Water creeps along a brick joint from the right toward the box. Flakes of rust drop as the key turns, and light ripples across her face from the rain above. A beetle hurries along the bench leg from bottom to top and vanishes into the dark. Overhead a slow drip strikes the boards and throws a fine spray that sparkles in the wedge of light.",
      sound: "Cloth dragging, the key grinding, a spring catching with a loud clack. Her coat buttons click on the bricks and Cog gives one soft, low note.",
    },
    {
      start: 31,
      end: 36,
      camera:
        "Wide, 24mm, from the doorway, waist height. The camera cranes up from the bench to the roof as the lamps wake, then pushes gently forward down the aisle.",
      frame:
        "Foreground bottom: the wet bricks and the last footprint. Middle: @mara kneeling in the left third, the two music boxes side by side on the bench at center. Top: the glass roof, rows of small unlit lamps among the vines. Background: the storm, dark blue, pressing on every pane.",
      action:
        "0 to 1.5 s: the rusted box sits up and sings; @cog joins it a note behind. 1.5 to 4 s: lamps blink on one after another from the back toward us, and @mara rises with them, turning slowly. 4 to 5 s: she laughs, eyes wet.",
      world:
        "Vines lift off the panes and uncurl upward, each at its own pace. White blossoms open top left, then bottom right. Moths spiral around the new lamps. Outside, lightning flickers far off behind the sea, and reflections of the lamps multiply across the streaming glass. Loose petals lift and circle above the aisle, some falling while others rise. Water on the bricks mirrors each new lamp a moment after it lights, and the sea beyond heaves slower than the tune.",
      sound: "Both tunes joining in harmony, small lamps popping alight, rain softening to a light tapping. Leaves rustle upward all along the roof, and far thunder rolls out over the water.",
    },
    {
      start: 36,
      end: 40,
      camera:
        "Medium close on @mara, 50mm, eye level, from across the bench between the two boxes. A slow push in that stops dead when the door slams; focus snaps from her smile to the door behind her.",
      frame:
        "Foreground: the two boxes, one bright, one green, soft at the bottom left and right. Middle center: @mara's face and shoulders, warm. Background center, over her head: the open door and the black path beyond it.",
      action:
        "0 to 2 s: @mara nudges the two boxes together and smiles down at them. 2 to 3 s: behind her the door swings shut and the latch drops. 3 to 4 s: her smile stops; she does not turn yet, only her eyes move, then her head, slowly, over her left shoulder.",
      world:
        "The lamps behind her dim one by one from the back toward the front. Blossoms close again along the right side. Rain returns hard on the roof. Her breath begins to fog although the air was warm, and the loose key swings on its ribbon from her wrist. A petal settles on the lid of the rusted box. The vines overhead sag one by one, a drip swings at the end of a leaf at the top right, and the warm haze thins into cold blue.",
      sound: "The music cut off mid-note, the door slamming, the latch clanking down. Her ribbon creaks as the key swings, and the roof drums harder and harder.",
    },
    {
      start: 40,
      end: 43,
      camera:
        "Over @mara's left shoulder toward the closed door, 65mm, the mirror of the first shot. A slow push past her ear to the fogged pane, landing on the hand outside and holding through the last knock.",
      frame:
        "Foreground left: her shoulder and wet hair, soft. Center: the fogged glass door. Beyond it, right of center: a figure in the same buttoned coat, face hidden by condensation, one fist raised. Top left: the iron lantern, swinging outside.",
      action:
        "0 to 0.5 s: @mara holds her breath. 0.5 to 2 s: the figure outside lifts its fist and knocks three times, exactly as she did. 2 to 3 s: a palm flattens on the glass, and the fog clears around it to show one eye, hers.",
      world:
        "Condensation spreads inward from the edges of the pane while the palm melts a clear shape at its center. The lantern throws the figure's shadow across @mara and takes it away. The last lamp flickers at the top right. Water runs under the door toward her boots. Beyond the figure the cliff grass whips flat from left to right and the sea flashes pale once. A moth walks up the inside of the pane, pauses at the clear patch, and folds its wings.",
      sound: "Three knocks, evenly spaced, a sharp intake of breath, then only rain. The lantern bracket squeaks outside and water trickles under the door.",
    },
  ],
  standing: {
    ...Object.fromEntries(
      STANDING.map((paragraph) => [paragraph.key, paragraph.default]),
    ),
    staging:
      "A narrow glasshouse on a sea cliff at blue hour in a storm, four steps wide and twelve long. The only door is at the near end, opening inward from the path, an iron lantern to its left. A brick aisle runs straight from the door to a wooden potting bench at the far end, a floor-length cloth under it. The left wall holds seed trays on two shelves and the coiled hose; the right wall holds tall plants in tubs, and one hanging lamp swings over the middle of the aisle. Vines cross the pitched glass roof. Beyond the left panes the path and the sea; beyond the right, the dark headland. @mara enters from the door and keeps the left of frame, the bench and pots hold the right, and the camera stays on the seaward side of the aisle.",
    lighting:
      "The key is one hanging oil lamp over the middle of the aisle, a little above head height, small, amber, and fairly hard; it lights the bench, the brass, and the near side of faces, and leaves the corners under the benches black. Cold blue fill comes through every pane, soft and broad, from the storm sky. The iron lantern outside the door is a low warm practical that rims whoever stands on the sill. Shadows fall long toward the door and swing with the lamp. Damp air puts a faint halo around each flame. From 31 s the small lamps among the vines wake and lift the whole house to warm gold; at 36 s they die from the back, and by 40 s only the blue, the lantern, and one flickering lamp remain.",
    look:
      "The same style in every shot, as the references show it: a warm painted animation feature, soft brush texture on skin, cloth, and brick, clean shapes with a thin darker edge and two or three steps of shading. Brass takes small sharp highlights, wet glass smears and doubles what is behind it, and water keeps painted ripples rather than photographic ones. Deep blues against amber, never washed out. A gentle lens with shallow depth on close shots, slight bloom around flames, and no grain. Characters move on smooth full animation with weight, while rain, leaves, and steam drift at their own pace.",
    camera:
      "The camera of a small thriller told gently: lenses from 24 to 85mm, wide only to show the house, long only to isolate a hand, an eye, or a key. It favors eye height and Cog's height, rarely looks straight down, and moves slowly with a clear start and end, a push, a crane, a tilt, or an arc, holding still only for the insert. Cuts are hard and land on a sound. The last shot mirrors the first.",
    acting:
      "Mara wants to learn what is in her house; the fear is that it wants her. She advances in short careful steps, holds her hands close to her chest, looks before she turns her head, and tucks her chin when she doubts. Her tactic is to copy what she finds and see what answers. Cog wants to keep her safe and cannot speak: it rocks on its legs, lifts its lid to agree, shakes it to refuse, and rolls its one eye toward danger before she sees it. For both: eyes first, then head, then hands, every move with weight and follow-through, nothing in sync, and no mouth moving without a sound of its own.",
    continuity:
      "Mara wears the same buttoned coat, plum wrap, scarf, and boots in every shot, wet at the hem from the first. She holds the brass key from shot six and wears it on a ribbon at her wrist from shot nine. Cog keeps the scratch on its front plate; the second box stays green with rust. The door is open from shot two until it slams in shot nine, and every pot, tray, and lamp stays where the staging puts it.",
    avoid:
      "No text, subtitles, logos, or watermarks. No morphing, melting, extra limbs or fingers, flicker of the picture, or warping of the panes.",
    music:
      "0 to 8 s: a single low cello note under the rain, very quiet, with no beat. 8 to 21 s: soft plucked strings, one at a time, slowly quickening, a high glass tone touching in on each new discovery. 21 to 31 s: Cog's four-note tune on a music box, answered off key and a little late, the cello holding beneath. 31 to 36 s: the two boxes in harmony as the strings swell into a warm full chord with the waking lamps. 36 s: everything stops dead with the door. 40 to 43 s: silence, then one low drum hit on the last knock and no tail.",
  },
};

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
  // A Kling draft is itself the quick first look, so nothing faster is offered beside one.
  if (take.model === "long" || take.model === "kling-draft" || minutes <= LONG_MINUTES) {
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
  const standing = (key: string): string => {
    const house = STANDING.find((paragraph) => paragraph.key === key);
    return house === undefined ? "" : paragraphOf(take, house).value.trim();
  };
  const sentence = (words: string): string => {
    const said = words.trim();
    return said === "" || /[.!?"'”]$/.test(said) ? said : `${said}.`;
  };
  /** A standing paragraph under its heading, or nothing where it is empty. */
  const section = (heading: string, key: string): string[] =>
    standing(key) === "" ? [] : [`${heading}\n${standing(key)}`];
  const span = (start: number, end: number): string =>
    `[${secondsSaid(start)}-${secondsSaid(end)}s]`;
  const sounds = take.beats.filter((beat) => beat.sound.trim() !== "");
  return [
    `[${take.title.toUpperCase()} - ${String(take.duration_seconds)}s - ${String(take.beats.length)} ${take.beats.length === 1 ? "SHOT" : "SHOTS"}]`,
    [
      "REFERENCES",
      ...take.references.map((reference) => {
        const note =
          (reference.note ?? "") === ""
            ? (CINEMATIC_NOTES[reference.role] ?? "")
            : (reference.note ?? "");
        return `${reference.tag} - ${names.get(reference.tag) ?? reference.tag} (${reference.role}).${note === "" ? "" : ` ${sentence(note)}`}`;
      }),
    ].join("\n"),
    `LOOK\n${standing("look")}`,
    ...section("STAGING", "staging"),
    ...section("LIGHTING", "lighting"),
    `CAMERA\n${standing("camera")}`,
    `ACTING\n${standing("acting")}`,
    [
      "SHOTS",
      ...take.beats.map(
        (beat, index) =>
          `${String(index + 1)}. ${span(beat.start, beat.end)} ${[beat.camera, beat.frame ?? "", beat.action, beat.world ?? ""]
            .map(sentence)
            .filter((said) => said !== "")
            .join(" ")}`,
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
    ...section("MUSIC", "music"),
    `CONSTRAINTS\n${sentence(standing("continuity"))} ${sentence(standing("avoid"))}`,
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
 * @param look The look the takes are written in: the one recommended, or one picked on the card before.
 * @returns The card.
 */
function takeCard(
  uiId: string,
  takes: readonly TakeFields[],
  library: readonly Asset[],
  look: TakeLook = { id: "mf-hyperreal", name: "Hyper-realistic", source: "recommended", scene: "person" },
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
    look,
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
  const packed = scene === PACKED_SCENE;
  const takes = sequence
    ? [TAKE, ...SEQUENCE]
    : [scene === ACTED_SCENE ? ACTED : packed ? PACKED : TAKE];
  const card = takeCard(sequence ? "take-cold-open" : "take-knock", takes, library);
  const asked = sequence
    ? "The boards are approved. Animate the cold open, all three shots."
    : packed
      ? "Make me a 45-second story at the glasshouse, packed, with a twist at the end."
      : "The boards are approved. Animate the first shot of the cold open.";
  const answering = sequence
    ? "Here is the cold open before I make it: three takes, drafts on Kling 4.5, and Happy Wan for the one with Cog’s recorded chime. Look them over, then press Generate."
    : packed
      ? "Here is the whole story before I make it: 43 seconds, the longest one take runs, in ten shots. Open any shot to change it, then press Generate."
      : `Here is the first shot before I make it: ${String(takes[0]?.duration_seconds)} seconds, three beats. Change anything, then press Generate.`;
  const opening: Scheduled[] = [
    {
      at,
      event: {
        turn_id: turn,
        kind: "user_message",
        data: { text: asked },
      },
    },
    {
      at: at + 4 * SECOND,
      event: {
        turn_id: turn,
        kind: "text",
        data: { text: answering },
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
            data: {
              text:
                answer.look === null
                  ? `Revised: ${answer.note} Here it is again.`
                  : `Written again as ${choiceWords(answer.look)}. Here it is.`,
            },
          },
        },
        {
          at: start + 4 * SECOND,
          event: {
            turn_id: turn,
            kind: "ui",
            data: takeCard(
              `${answered.ui_id}-r`,
              takes,
              library,
              answer.look === null
                ? answered.look
                : {
                    id: "id" in answer.look ? answer.look.id : "",
                    name: "own" in answer.look ? answer.look.own : answer.look.name,
                    source: "words",
                    scene: "person",
                  },
            ),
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
