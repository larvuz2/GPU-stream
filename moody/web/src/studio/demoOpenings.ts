/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How a project of the demo starts by its kind (`moody/STUDIO.md`, "Contract: starting a project
 * by its kind"): the card that asks the kind, as the control plane writes it, and what the demo's
 * agent does once it is answered.
 *
 * A project made without a format, in a discipline the catalog gives an opening question, opens
 * on {@link kindCard}: one `pick` of the discipline's formats in the catalog's order, each with
 * the line and the pixel icon its `kinds` entry names. Choosing locks it, and the message that
 * locks it sets the project's format before the agent's first turn.
 *
 * From there the agent opens each kind with cards of its own ({@link openingTurn}), never with a
 * list of questions in prose, and every turn ends on one decision made easy:
 *
 * - **Film & TV** asks where the story comes from (a script to bring, an idea, or from scratch),
 *   then takes the script through an `upload` input, the idea in a field, or offers three
 *   directions as pictures.
 * - **Music Videos** asks whether there is a track: one to upload, or one to make together, for
 *   which it asks the feel and then plays three takes as tiles to compare by ear.
 * - **Social Media** asks in one card for the footage, where the clip goes, and what it is for.
 * - **Building** asks where the design starts (a site, an existing building, a plan the person
 *   already has, or an idea). A plan is taken as a file and started from. Otherwise it takes the
 *   site and the program on one card and the size on the next, then shows three directions as
 *   pictures and, for the one chosen, the sizes it would draw.
 * - **Interior** asks what there is of the room, with a file where there is one, then its
 *   measurements; **Product** asks how the thing is made, then what it is. Each ends on the
 *   pictures it would make next.
 * - **A game played in the tab** (a kind whose app is a game, `projectGame`) is on the Screen
 *   already, so the agent says how to play it and asks for a picture of the character; the demo
 *   makes none, and says so once it has the picture. Its world does change: asked for a night, a
 *   neon look, or a disco ball, the agent restyles it in place with one `game_world` call
 *   ({@link worldTurn}), a `game` event the Screen applies to the running game, so the path is
 *   seen with no account.
 * - **An Unreal Engine game** opens on the card of its templates (`kind: "unreal_templates"`),
 *   six kinds of game to start from, one press each; `?demo=unreal-templates` opens on that card
 *   ({@link unrealStartOpening}).
 * - Any other kind is asked what it is about, in one field.
 *
 * Beside the kinds, `?demo=style-picker` opens on a short video whose look is still open, and its
 * agent asks it with a `look_picker` of a style, a light, and a color, whose pictures the site keeps
 * ({@link styleStartOpening}); what is picked, or a style of the person's own, is told back.
 *
 * Each of the three video openings ends on a turn that shows a version of the piece (a `preview`
 * with a `version`), so the Latest module has something to play. That turn is a delivery, so it
 * closes as the agent's does: where it helps, a card of what was made along the way that asks
 * nothing (the film's boards), then a short paragraph of what was made, then the next steps as the
 * agent's question (an `ask` with no recommendation, so it never counts down), never as a card;
 * the step picked comes back as the person's words, which {@link openingTurn} reads. An Architecture opening ends before its first engine, as the agent's does. The openings are keyed by the catalog's names of the kinds; one the catalog renames is
 * opened as any other kind is. They start no engine and generate nothing: the files are the
 * demo's own (`public/media`), and the tiles' pixel icons are the catalog's for the kinds and the
 * card gallery's for the rest (`ui/gallery/icons.ts`).
 * @module
 */
import type {
  BrowserRequest,
  GameManifest,
  GameWorldData,
  PreviewItem,
  Project,
  TurnId,
  UiData,
  UiMedia,
  UnrealTemplate,
} from '../lib/api';
import game from '../../../game.json' with { type: 'json' };
import { asksKind, catalog, projectGame, type Discipline } from '../lib/catalog';
import { SECOND, type Scheduled, type Script } from './demoKit';
import { isLookValue, lookWords } from './ui/values';
import { BULB, EXTEND, HAMMER, LAYERS, PAGE, PHOTO, PIN, RULER, SHEET, SPARK, TRAY, WAVE } from './ui/gallery/icons';

/** What of a project the card that asks its kind sets, which is also the id of the card's one input. */
export const KIND_FIELD = 'format';

/**
 * Builds the card that asks a new project's kind.
 *
 * @param discipline The project's discipline.
 * @param id The card's identifier.
 * @param planned Whether the account has a plan: without one, a kind made on a cloud machine says that it needs one.
 * @returns The card, or `null` for a discipline that asks nothing first.
 */
export function kindCard(discipline: Discipline, id: string, planned: boolean): UiData | null {
  if (discipline.opening === undefined || !asksKind(discipline)) {
    return null;
  }
  return {
    ui_id: id,
    title: discipline.opening,
    kind: 'components',
    spec: {
      type: 'pick',
      id: KIND_FIELD,
      options: discipline.formats.map((format) => {
        const kind = discipline.kinds?.[format];
        const icon = kind === undefined ? undefined : catalog.icons[kind.icon];
        return {
          value: format,
          label: format,
          ...(kind === undefined ? {} : { note: planned || kind.needs_plan !== true ? kind.note : `${kind.note} Needs a plan.` }),
          ...(icon === undefined ? {} : { icon }),
        };
      }),
    },
    submit: null,
    waits: true,
    instant: true,
    sets: KIND_FIELD,
    media: [],
  };
}

/**
 * Reads the kind a locked card chose.
 *
 * @param card The card the message locked.
 * @param value What it was locked with.
 * @returns The kind, or `null` for a card that sets none or a value that names none.
 */
export function chosenKind(card: UiData, value: unknown): string | null {
  if (card.sets !== KIND_FIELD) {
    return null;
  }
  const chosen = answerTo(value, KIND_FIELD);
  return typeof chosen === 'string' ? chosen : null;
}

/**
 * Reads what one input of a locked card held.
 *
 * @param value What the card was locked with: its inputs' values by their ids.
 * @param id The input.
 * @returns Its value, or `undefined` where the card had no such input.
 */
function answerTo(value: unknown, id: string): unknown {
  if (typeof value !== 'object' || value === null || !(id in value)) {
    return undefined;
  }
  const held: Record<string, unknown> = { ...value };
  return held[id];
}

/** A card the agent asks with, before it has its identifier and its files' addresses. */
interface Card {
  /** Which step of the opening it is, which its answer is told by. */
  step: string;
  /** Its heading. */
  title: string;
  /** Its content, in the components of `moody/ui.json`. */
  spec: unknown;
  /** The button that locks it, or `null` for a card whose one choice locks it. */
  submit: string | null;
  /** The files it shows, by the names its content refers to them by. */
  media?: UiMedia[];
}

/** A call of one of the agent's tools, as the conversation shows it. */
interface Work {
  /** The tool. */
  tool: string;
  /** What the call is doing, while it runs. */
  title: string;
  /** What it came to. */
  summary: string;
  /** How long it takes, in seconds. */
  seconds: number;
  /** What the call asks of an app in the person's tab, which the page then really does. */
  ask?: Omit<BrowserRequest, 'request'>;
}

/** A version of the piece the agent shows. */
interface Shown {
  /** What it calls the version. */
  label: string;
  /** What it says of it. */
  caption: string;
  /** The file. */
  item: PreviewItem;
}

/** One turn of an opening: what the agent does, shows, says, and asks. */
interface Step {
  /** The tools it calls first. */
  work?: Work[];
  /** The version of the piece it shows, or several, the oldest first. */
  shown?: Shown | readonly Shown[];
  /** What it says, in a line or two. */
  says: string;
  /** The card the turn ends on. */
  card?: Card;
  /** The heading of the card of an Unreal game's templates the turn ends on, in place of a card of its own. */
  templates?: string;
  /** The card a delivery shows of what was made for it, before its words. */
  made?: Made;
  /** The next steps a turn that delivered something ends on, after its words. */
  next?: Next;
}

/**
 * What a delivery made along the way (pictures, voices), shown on a card to look at and play: no
 * input, no lock-in button, and no wait, so it asks nothing.
 */
interface Made {
  /** Its heading. */
  title: string;
  /** Its content, in the components of `moody/ui.json`, none of them an input. */
  spec: unknown;
  /** The files it shows, by the names its content refers to them by. */
  media: UiMedia[];
}

/**
 * The next steps after a delivery: a question whose options answer by being sent, as the agent's
 * `ask_user` writes it. It carries no recommendation, so it never counts down: nothing more is
 * made until the person picks one.
 */
interface Next {
  /** The question. */
  question: string;
  /** The steps offered. */
  options: readonly string[];
}

/** The demo's three takes of a track, as the files of the card that compares them. */
const TAKES: readonly { value: string; label: string; note: string; file: UiMedia; seconds: number }[] = [
  {
    value: 'a',
    label: 'Take A',
    note: 'Piano alone, slow',
    file: { name: 'take-a.m4a', kind: 'audio', url: '/media/preview-theme.m4a' },
    seconds: 10.2,
  },
  {
    value: 'b',
    label: 'Take B',
    note: 'Low strings, a long swell',
    file: { name: 'take-b.m4a', kind: 'audio', url: '/media/card-cue-harbor.m4a' },
    seconds: 8,
  },
  {
    value: 'c',
    label: 'Take C',
    note: 'Plucked, quicker',
    file: { name: 'take-c.m4a', kind: 'audio', url: '/media/card-cue-market.m4a' },
    seconds: 8,
  },
];

/** The next steps every opening's last turn ends on, once it has delivered something. */
const NEXT: Next = {
  question: 'Where to from here?',
  options: ['Keep going, the same way', 'Change this one', 'Try another take'],
};

/** The cut the demo shows as a first version in pictures. */
const FIRST_CUT: PreviewItem = {
  kind: 'video',
  url: '/media/preview-cut.mp4',
  name: 'first-cut.mp4',
  seconds: 6,
  width: 640,
  height: 360,
};

/** How many bars a demo version's sound is drawn as. */
const SOUND_BARS = 240;

/**
 * Draws the bars of a demo version's sound: phrases of speech with breaths between them, over a
 * bed where the version has music, the same each time it is asked.
 *
 * @param bed The level of the music under the voice, from 0 to 100.
 * @returns The bars.
 */
function soundBars(bed: number): number[] {
  return Array.from({ length: SOUND_BARS }, (_, bar) => {
    const phrase = Math.max(0, Math.sin(bar * 0.105));
    const syllable = 0.55 + 0.45 * Math.abs(Math.sin(bar * 0.9));
    return Math.round(Math.min(100, bed + 62 * phrase * syllable));
  });
}

/** The first clip of the demo's long video as first cut: the first of two versions kept with their edits. */
const CLIP_V1: PreviewItem = {
  kind: 'video',
  url: '/media/preview-boards.mp4',
  name: 'clip-1.mp4',
  seconds: 6,
  width: 640,
  height: 360,
  edit: {
    message: 'The strongest moment, as it was said',
    prompts: ['Cut the three best moments of the stream into clips'],
    saved_at: '2026-11-21T14:02:00Z',
    changes: [
      { from: 0, to: 6, kind: 'video', src: 'jobs/stream/edits/clip-1.mp4', text: 'the strongest moment, six seconds' },
      { from: 0.4, to: 5.6, kind: 'captions', text: 'captions from the transcript' },
      { from: 0.2, to: 5.8, kind: 'voice', src: 'footage/stream.mp4', text: 'the voice as recorded' },
    ],
    sound: soundBars(2),
  },
};

/** The same clip with what the person asked for next: the second version. */
const CLIP_V2: PreviewItem = {
  kind: 'video',
  url: '/media/preview-cut.mp4',
  name: 'clip-1.mp4',
  seconds: 6,
  width: 640,
  height: 360,
  edit: {
    message: 'Opens on its hook, with music under the voice',
    prompts: ['Open on a hook', 'Put some music under it, quiet'],
    saved_at: '2026-11-21T14:09:00Z',
    changes: [
      {
        from: 0,
        to: 1.5,
        kind: 'graphics',
        type: 'added',
        src: 'jobs/stream/edits/clip-1.json',
        text: 'hook “Wait for the second hit”',
      },
      { from: 0, to: 6, kind: 'music', type: 'added', src: 'library/bed.mp3', text: 'a low bed, 18 dB under the voice' },
      { from: 2.4, to: 2.4, kind: 'sfx', type: 'added', src: 'library/hit.wav', text: 'a hit on the cut' },
      { kind: 'captions', text: 'two words at a time, larger' },
    ],
    sound: soundBars(14),
  },
};

/** The boards the demo shows cut together, before anything moves. */
const BOARDS: PreviewItem = {
  kind: 'video',
  url: '/media/preview-boards.mp4',
  name: 'boards-cut.mp4',
  seconds: 6,
  width: 640,
  height: 360,
};

/** The next step of the film opening that lays its boards on a timeline in FilmCraft. */
const ON_TIMELINE = 'Lay it on a timeline';

/** The next step of the film opening that changes its boards. */
const CHANGE_BOARDS = 'Change the boards';

/** The next steps the film opening offers once the boards are cut together. */
const FILM_NEXT: Next = {
  question: 'Where do the boards go from here?',
  options: [ON_TIMELINE, CHANGE_BOARDS, 'Try another take'],
};

/**
 * The film opening's turn in FilmCraft: the app opens in the person's own tab, takes the boards
 * in, and gets a sequence made of them. The calls are the ones the agent makes, and the page
 * carries them out in the real app.
 */
const FILM_TIMELINE: Step = {
  work: [
    {
      tool: 'engine_start',
      title: 'Starting FilmCraft in your browser',
      summary: 'FilmCraft is running',
      seconds: 4,
      ask: { app: 'filmcraft', op: 'open' },
    },
    {
      tool: 'engine_import',
      title: 'Bringing the boards into FilmCraft',
      summary: 'Imported 1 file',
      seconds: 3,
      ask: { app: 'filmcraft', op: 'import', files: [{ name: BOARDS.name, tag: '@boards', url: BOARDS.url }] },
    },
    {
      tool: 'filmcraft',
      title: 'FilmCraft: file.newSequence',
      summary: 'FilmCraft: file.newSequence done',
      seconds: 2,
      ask: {
        app: 'filmcraft',
        op: 'call',
        method: 'engine.execute',
        params: { command: 'file.newSequence', params: { name: 'Opening', fromItem: 1 } },
      },
    },
  ],
  says: 'FilmCraft is open on the Screen with the boards on a timeline. It runs in this tab, on your own computer. Press the Screen to work in it yourself.',
};

/** The film opening's last turn: the opening as boards, cut together. */
const FILM_BOARDS: Step = {
  work: [{ tool: 'generate_image', title: 'Boards for the opening', summary: '2 boards', seconds: 3 }],
  shown: {
    label: 'Boards cut',
    caption: 'The opening as boards, three seconds each: no motion yet, only the order.',
    item: BOARDS,
  },
  made: {
    title: 'Made for the opening',
    spec: {
      type: 'gallery',
      columns: 2,
      items: [
        { src: 'board-1', caption: 'Board 1: the street at night' },
        { src: 'board-2', caption: 'Board 2: the flats at dusk' },
      ],
    },
    media: [
      { name: 'board-1', kind: 'image', url: '/media/discipline-media.webp' },
      { name: 'board-2', kind: 'image', url: '/media/discipline-experiences.webp' },
    ],
  },
  says: 'I cut the opening together as boards, three seconds each, so you can judge the order before anything moves.',
  next: FILM_NEXT,
};

/** What a card of an Unreal game's templates sets, which is also the step its answer is told by. */
const TEMPLATE_STEP = 'template';

/**
 * The templates the demo's card offers, as the control plane cuts them from its registry
 * (`addons/modal/unreal/templates.json`), the default first.
 */
const TEMPLATES: readonly UnrealTemplate[] = [
  { id: 'third-person', name: 'Third person', line: 'Run and jump with a character seen from behind, in an open level.' },
  { id: 'top-down', name: 'Top down', line: 'Click to move a character you see from above, like a strategy or dungeon game.' },
  { id: 'racing', name: 'Racing', line: 'Drive a car around a track against the clock.' },
  { id: 'shooter', name: 'Shooter', line: 'Aim and shoot through your own eyes, with a weapon in hand.' },
  { id: 'platformer', name: 'Platformer', line: 'Jump between platforms and climb through a level of obstacles.' },
  { id: 'side-scroller', name: 'Side scroller', line: 'Run left and right through a level seen from the side.' },
];

/** What the agent opens an Unreal game with: the templates, one press from a game to play. */
const FIRST_UNREAL: Step = {
  says: 'Pick a game to start from. It opens ready to play, and we make it yours from there.',
  templates: 'Pick a kind of game',
};

/** The project `?demo=unreal-templates` opens on: an Unreal game whose kind was just chosen. */
export const UNREAL_START_PROJECT = 'demo-unreal';

/**
 * The project of the `unreal-templates` scene, made a moment before the page opens.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function unrealStartProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: UNREAL_START_PROJECT,
    name: 'New game',
    discipline: 'games',
    format: 'Unreal Engine game',
    pinned: false,
    created_at: time,
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: [],
    plan: [],
    permissions: {},
  };
}

/**
 * The `unreal-templates` scene as it opens: the person asks for an Unreal game, and the agent
 * answers with the card of its templates.
 *
 * @param now The time the demo opens at.
 * @returns The turn, already played.
 */
export function unrealStartOpening(now: number): Script {
  const turn = 'unreal-1';
  const project = unrealStartProject(now);
  const answer = play(project, FIRST_UNREAL, turn, now - 10 * SECOND);
  return {
    ...answer,
    events: [
      { at: now - 10 * SECOND, event: { turn_id: turn, kind: 'user_message', data: { text: 'Let’s make a game in Unreal.' } } },
      ...answer.events,
    ],
  };
}

/** What a look picker is answered by, which is also the step its answer is told by. */
const STYLE_STEP = 'look';

/**
 * What the demo's look picker offers for a harbor at dawn, in the order the agent gives them, each
 * with the name the control plane writes beside it: the art styles, led by hyper-realistic and 3D
 * animated as every open look is, then the light and the color of the hour.
 */
const DEMO_LOOK = {
  styles: ['mf-hyperreal', 'mf-3d', 'mf-cinematic', 'mf-anime', 'mf-watercolor', 'mf-clay'],
  lights: ['lt-golden-hour-place', 'lt-blue-hour-place', 'lt-overcast-place', 'lt-haze-place'],
  colors: ['cl-amber-place', 'cl-teal-orange-place', 'cl-natural-place', 'cl-pastel-place'],
  names: {
    'mf-hyperreal': 'Hyper-realistic',
    'mf-3d': '3D animated',
    'mf-cinematic': 'Cinematic',
    'mf-anime': 'Anime',
    'mf-watercolor': 'Watercolor',
    'mf-clay': 'Clay',
    'lt-golden-hour-place': 'Golden hour',
    'lt-blue-hour-place': 'Blue hour',
    'lt-overcast-place': 'Overcast',
    'lt-haze-place': 'Haze and shafts',
    'cl-amber-place': 'Warm amber',
    'cl-teal-orange-place': 'Teal and orange',
    'cl-natural-place': 'True to life',
    'cl-pastel-place': 'Pastel',
  },
} as const;

/** What the agent opens a short video with when its look is still open: a look picker. */
const FIRST_STYLE: Step = {
  says: 'Before I make anything, here is the look I would give your harbor. Press to use it, or change any of it.',
  card: {
    step: STYLE_STEP,
    title: 'How should it look?',
    spec: { type: 'look_picker', id: STYLE_STEP, scene: 'place', ...DEMO_LOOK },
    submit: 'Use this look',
  },
};

/** The project `?demo=style-picker` opens on: a short video whose look is still open. */
export const STYLE_START_PROJECT = 'demo-video';

/**
 * The project of the `style-picker` scene, made a moment before the page opens.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function styleStartProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: STYLE_START_PROJECT,
    name: 'Harbor at dawn',
    discipline: 'media',
    format: 'Social Media',
    pinned: false,
    created_at: time,
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: [],
    plan: [],
    permissions: {},
  };
}

/**
 * The `style-picker` scene as it opens: the person asks for a short video, and the agent answers
 * with a look picker.
 *
 * @param now The time the demo opens at.
 * @returns The turn, already played.
 */
export function styleStartOpening(now: number): Script {
  const turn = 'video-1';
  const project = styleStartProject(now);
  const answer = play(project, FIRST_STYLE, turn, now - 10 * SECOND);
  return {
    ...answer,
    events: [
      {
        at: now - 10 * SECOND,
        event: { turn_id: turn, kind: 'user_message', data: { text: 'A short video of the harbor waking up at dawn.' } },
      },
      ...answer.events,
    ],
  };
}

/**
 * The `versions` scene as it opens: the same short video further on, with two versions of its
 * first clip shown with their edits, so the Screen opens on the versions over their tracks.
 *
 * @param now The time the demo opens at.
 * @returns The turn, already played.
 */
export function versionsOpening(now: number): Script {
  const turn = 'video-versions';
  const answer = play(styleStartProject(now), AFTER.brief?.(undefined) ?? { says: '' }, turn, now - 20 * SECOND);
  return {
    ...answer,
    events: [
      {
        at: now - 20 * SECOND,
        event: { turn_id: turn, kind: 'user_message', data: { text: 'Cut the best moment of my stream into a clip.' } },
      },
      ...answer.events,
    ],
  };
}

/**
 * What the demo's agent says to a look picked on its card, as the control plane's agent is told
 * it: the style, light, and color by their names, or a style of the person's own.
 *
 * @param value What the card was locked with.
 * @returns The agent's step.
 */
function afterStyle(value: unknown): Step {
  const answer = answerTo(value, STYLE_STEP);
  if (isLookValue(answer) && answer.own !== undefined) {
    return { says: 'Your own style, then. I study what you gave me and make the first shots in it next.' };
  }
  if (isLookValue(answer)) {
    return { says: `${lookWords(answer)}. Every shot keeps to that, and I make the first ones next.` };
  }
  return { says: 'Got it. I make the first shots next.' };
}

/** What the agent opens each kind with, by the catalog's name of the kind. */
const FIRST: Readonly<Record<string, Step>> = {
  'Unreal Engine game': FIRST_UNREAL,
  'Film & TV': {
    says: 'A film, then. One thing decides how we start.',
    card: {
      step: 'story',
      title: 'Where does the story come from?',
      spec: {
        type: 'pick',
        id: 'story',
        columns: 3,
        options: [
          { value: 'script', label: 'I have a script', note: 'Bring the pages. I break them into scenes and shots.', icon: PAGE },
          { value: 'idea', label: 'I have an idea', note: 'A premise, a character, an image. We grow it.', icon: BULB },
          { value: 'scratch', label: 'From scratch', note: 'Nothing yet. I put three directions on the table.', icon: SPARK },
        ],
      },
      submit: null,
    },
  },
  'Music Videos': {
    says: 'A music video starts from its track.',
    card: {
      step: 'track',
      title: 'Do you have the track?',
      spec: {
        type: 'pick',
        id: 'track',
        columns: 2,
        options: [
          { value: 'upload', label: 'I have the track', note: 'Upload it, and I cut to its beat.', icon: TRAY },
          { value: 'make', label: 'Make one together', note: 'Tell me the feel, and I write a few to compare.', icon: WAVE },
        ],
      },
      submit: null,
    },
  },
  'Social Media': {
    says: 'Three quick things, and I can cut the first one.',
    card: {
      step: 'brief',
      title: 'What are we posting?',
      spec: {
        type: 'stack',
        children: [
          { type: 'upload', id: 'footage', label: 'Footage to cut from', accept: 'video', section: 'Footage' },
          {
            type: 'pick',
            id: 'shape',
            label: 'Where it goes',
            columns: 3,
            value: 'vertical',
            options: [
              { value: 'vertical', label: 'Short vertical', note: '9:16, under a minute', icon: catalog.icons.vertical },
              { value: 'feed', label: 'Feed post', note: '4:5, where a scroll stops', icon: catalog.icons.social },
              { value: 'wide', label: 'Long form', note: '16:9, for a channel', icon: catalog.icons.film },
            ],
          },
          {
            type: 'segmented',
            id: 'goal',
            label: 'What it is for',
            value: 'reach',
            options: [
              { value: 'reach', label: 'Reach new people' },
              { value: 'sell', label: 'Sell something' },
              { value: 'teach', label: 'Teach something' },
            ],
          },
        ],
      },
      submit: 'Cut the first one',
    },
  },
  Building: {
    says: 'A building, then. One thing decides how we start.',
    card: {
      step: 'start',
      title: 'Where does it start?',
      spec: {
        type: 'pick',
        id: 'start',
        columns: 2,
        options: [
          { value: 'site', label: 'I have a site', note: 'A plot, photos, or a survey', icon: PIN },
          { value: 'existing', label: 'An existing building', note: 'To extend, convert, or rework', icon: EXTEND },
          { value: 'plan', label: 'I have a plan', note: 'A layout I drew: a file or a sketch', icon: PAGE },
          { value: 'idea', label: 'Just an idea', note: 'No site yet. We choose a setting', icon: BULB },
        ],
      },
      submit: null,
    },
  },
  Interior: {
    says: 'An interior, then. First, what do we have of the room?',
    card: {
      step: 'room',
      title: 'What do we have of the room?',
      spec: {
        type: 'stack',
        children: [
          {
            type: 'pick',
            id: 'have',
            columns: 2,
            options: [
              { value: 'plan', label: 'A plan or a drawing', note: 'A file, a scan, or a sketch with sizes', icon: PAGE },
              { value: 'photos', label: 'Photos', note: 'And a few measurements', icon: PHOTO },
              { value: 'measures', label: 'Only the measurements', note: 'Length, width, height', icon: RULER },
              { value: 'nothing', label: 'Nothing yet', note: 'A room I imagine', icon: SPARK },
            ],
          },
          {
            type: 'upload',
            id: 'file',
            label: 'Drop it here',
            accept: 'any',
            section: 'Room',
            when: { have: ['plan', 'photos'] },
          },
        ],
      },
      submit: 'Start',
    },
  },
  Product: {
    says: 'A product, then. How it is made decides its form.',
    card: {
      step: 'made',
      title: 'How will it be made?',
      spec: {
        type: 'pick',
        id: 'made',
        columns: 2,
        options: [
          { value: 'print', label: '3D printed', note: 'On a printer you can reach', icon: LAYERS },
          { value: 'cut', label: 'Cut from sheet', note: 'Laser, router, or by hand', icon: SHEET },
          { value: 'workshop', label: 'Built in a workshop', note: 'Wood, metal, upholstery', icon: HAMMER },
          { value: 'open', label: 'Not decided', note: 'Show me the object first', icon: SPARK },
        ],
      },
      submit: null,
    },
  },
};

/** The demo's three directions for a building, as the files of the card that compares them. */
const DIRECTIONS: readonly { value: string; label: string; note: string; file: UiMedia; sizes: string }[] = [
  {
    value: '@idea-court',
    label: 'The court',
    note: 'One floor around a sheltered garden',
    file: { name: 'idea-court', kind: 'image', url: '/media/concept-court.webp' },
    sizes: 'living and kitchen 36 m², bedroom 14 m², study 9 m², bath 6 m², around a court of 5 by 5 m: 11 by 11 m overall',
  },
  {
    value: '@idea-bar',
    label: 'The long bar',
    note: 'A narrow house along the slope, every room to the view',
    file: { name: 'idea-bar', kind: 'image', url: '/media/concept-bar.webp' },
    sizes: 'living and kitchen 40 m², bedroom 16 m², study 10 m², bath 6 m², in a row: 20 by 4.5 m, with a terrace 2.4 m deep',
  },
  {
    value: '@idea-tower',
    label: 'The small tower',
    note: 'Three small floors, a tiny footprint',
    file: { name: 'idea-tower', kind: 'image', url: '/media/concept-tower.webp' },
    sizes: 'three floors of 30 m², 5.5 by 5.5 m: kitchen and living below, study in the middle, bedroom and bath on top',
  },
];

/** The card an Architecture opening ends on: the next stage, prepared, and the ways to change course. */
function designNext(first: string, change: string): Card {
  return {
    step: 'design-next',
    title: 'What next?',
    spec: {
      type: 'pick',
      id: 'next',
      columns: 3,
      options: [
        { value: 'on', label: first },
        { value: 'change', label: change },
        { value: 'other', label: 'Something else', note: 'Tell me what you have in mind.' },
      ],
    },
    submit: null,
  };
}

/** What the agent opens any other kind with. */
const FIRST_OTHER: Step = {
  says: 'Good. Tell me what it is, and I will propose how to make it.',
  card: {
    step: 'about',
    title: 'What is it about?',
    spec: {
      type: 'stack',
      children: [
        {
          type: 'field',
          id: 'about',
          label: 'In a sentence or two',
          placeholder: 'Who it is for, and what they should take from it',
          lines: 3,
          required: true,
        },
        { type: 'upload', id: 'material', label: 'Anything to start from', accept: 'any' },
      ],
    },
    submit: 'Start',
  },
};

/** What the agent opens a game played in the tab with: the game is on the Screen, and the character comes next. */
const FIRST_GAME: Step = {
  says: 'Your game is on the Screen. Click it and move with W A S D, or touch it on a phone. Give me a picture of your character and I put it in the game.',
  card: {
    step: 'character',
    title: 'Your character',
    spec: {
      type: 'stack',
      children: [
        {
          type: 'upload',
          id: 'character',
          label: 'A picture of one character, head to feet, on a plain background',
          accept: 'image',
          section: 'Characters',
          required: true,
        },
      ],
    },
    submit: 'Use it',
  },
};

/** What the agent does once a card of an opening is answered, by the card's step. */
const AFTER: Readonly<Record<string, (value: unknown) => Step>> = {
  [STYLE_STEP]: afterStyle,
  [TEMPLATE_STEP]: (value) => {
    const picked = TEMPLATES.find((template) => template.id === answerTo(value, TEMPLATE_STEP));
    return { says: `${picked?.name ?? 'That one'} it is. I start Unreal Engine with it next.` };
  },
  story: (value) => {
    const story = answerTo(value, 'story');
    if (story === 'script') {
      return {
        says: 'Good. Bring the pages, and I will break them into scenes and shots.',
        card: {
          step: 'script',
          title: 'Bring the script',
          spec: {
            type: 'stack',
            children: [
              { type: 'upload', id: 'script', label: 'The script', accept: 'any', section: 'Script', required: true },
              { type: 'field', id: 'note', label: 'Anything I should know before I read it?', lines: 2 },
            ],
          },
          submit: 'Read it',
        },
      };
    }
    if (story === 'idea') {
      return {
        says: 'Then tell it to me the way you would to a friend.',
        card: {
          step: 'idea',
          title: 'The idea',
          spec: {
            type: 'stack',
            children: [
              {
                type: 'field',
                id: 'idea',
                label: 'What happens, or what do we see?',
                placeholder: 'A lighthouse keeper, the night the light fails',
                lines: 4,
                required: true,
              },
              {
                type: 'segmented',
                id: 'length',
                label: 'How long',
                value: 'short',
                options: [
                  { value: 'short', label: 'A minute or two' },
                  { value: 'medium', label: 'Five to ten minutes' },
                  { value: 'long', label: 'Longer' },
                ],
              },
            ],
          },
          submit: 'Develop it',
        },
      };
    }
    return {
      says: 'Then here are three directions. Pick the one that pulls at you.',
      card: {
        step: 'direction',
        title: 'Three directions',
        spec: {
          type: 'pick',
          id: 'direction',
          columns: 3,
          options: [
            { value: 'night', label: 'The last take', note: 'A film crew, one street, one night.', image: 'direction-night.webp' },
            { value: 'flats', label: 'Violet flats', note: 'Two travelers cross a land that glows.', image: 'direction-flats.webp' },
            { value: 'still', label: 'The portrait', note: 'A photographer and the face she cannot forget.', image: 'direction-portrait.webp' },
          ],
        },
        submit: null,
        media: [
          { name: 'direction-night.webp', kind: 'image', url: '/media/discipline-media.webp' },
          { name: 'direction-flats.webp', kind: 'image', url: '/media/discipline-experiences.webp' },
          { name: 'direction-portrait.webp', kind: 'image', url: '/media/discipline-photography.webp' },
        ],
      },
    };
  },
  script: () => FILM_BOARDS,
  idea: () => FILM_BOARDS,
  direction: () => FILM_BOARDS,
  track: (value) =>
    answerTo(value, 'track') === 'upload'
      ? {
          says: 'Bring it in, and I will find its beats and its sections.',
          card: {
            step: 'song',
            title: 'Bring the track',
            spec: { type: 'upload', id: 'song', label: 'The track', accept: 'audio', section: 'Music', required: true },
            submit: 'Use this track',
          },
        }
      : {
          says: 'Then give me the feel of it.',
          card: {
            step: 'feel',
            title: 'What should it sound like?',
            spec: {
              type: 'stack',
              children: [
                {
                  type: 'pick',
                  id: 'mood',
                  label: 'Mood',
                  columns: 3,
                  value: 'warm',
                  options: [
                    { value: 'warm', label: 'Warm and slow' },
                    { value: 'bright', label: 'Bright and quick' },
                    { value: 'dark', label: 'Dark and heavy' },
                  ],
                },
                {
                  type: 'segmented',
                  id: 'voice',
                  label: 'Voice',
                  value: 'instrumental',
                  options: [
                    { value: 'instrumental', label: 'Instrumental' },
                    { value: 'sung', label: 'Sung' },
                  ],
                },
                { type: 'field', id: 'about', label: 'What is the song about?', lines: 2 },
              ],
            },
            submit: 'Write three',
          },
        },
  feel: () => ({
    work: [
      { tool: 'generate_audio', title: 'Writing three takes', summary: '3 takes of the opening bars', seconds: 4 },
    ],
    says: 'Three takes on that feel. Play them, and choose the one the video is cut to.',
    card: {
      step: 'take',
      title: 'Which one is the track?',
      spec: {
        type: 'pick',
        id: 'take',
        columns: 3,
        options: TAKES.map((take) => ({ value: take.value, label: take.label, note: take.note, audio: take.file.name })),
      },
      submit: null,
      media: TAKES.map((take) => take.file),
    },
  }),
  take: (value) => {
    const take = TAKES.find((candidate) => candidate.value === answerTo(value, 'take')) ?? TAKES[0];
    return {
      shown:
        take === undefined
          ? undefined
          : {
              label: `Track, ${take.label}`,
              caption: `${take.label} is the track: ${take.note.toLowerCase()}.`,
              item: { kind: 'audio', url: take.file.url, name: take.file.name, seconds: take.seconds },
            },
      says: 'That is the track. Next I would sketch the pictures to its beats.',
      next: NEXT,
    };
  },
  song: () => ({
    shown: {
      label: 'Beat sketch',
      caption: 'Your track with a cut on every fourth beat: stand-in pictures, to judge the rhythm alone.',
      item: FIRST_CUT,
    },
    says: 'That is the rhythm of the cut against your track. The pictures are stand-ins.',
    next: NEXT,
  }),
  start: (value) => {
    const start = answerTo(value, 'start');
    const about = {
      type: 'field',
      id: 'about',
      label: start === 'existing' ? 'What should change, and why?' : 'What should stand there, and for whom?',
      placeholder:
        start === 'existing'
          ? 'A second floor, a kitchen opened to the garden, an attic made into rooms'
          : 'A cabin for two, a studio in the garden, a house for a family of five',
      lines: 2,
      required: true,
    };
    if (start === 'plan') {
      return {
        says: 'Then we start from your plan. Give it to me as it is.',
        card: {
          step: 'plan',
          title: 'Your plan',
          spec: {
            type: 'stack',
            children: [
              {
                type: 'upload',
                id: 'plan',
                label: 'The plan: a DXF or a DWG, a PDF, or a photo of a sketch',
                accept: 'any',
                section: 'Drawings',
                required: true,
              },
              {
                type: 'segmented',
                id: 'state',
                label: 'How far is it?',
                options: [
                  { value: 'rough', label: 'A first layout' },
                  { value: 'settled', label: 'Mostly settled' },
                  { value: 'final', label: 'Final, to draw up' },
                ],
                value: 'rough',
              },
              {
                type: 'field',
                id: 'wish',
                label: 'What should happen to it?',
                placeholder: 'Check the room sizes, add a bedroom, draw it up properly, show me what it looks like',
                lines: 2,
              },
            ],
          },
          submit: 'Start from my plan',
        },
      };
    }
    if (start === 'idea') {
      return {
        says: 'Then we choose where it stands. A setting gives the design something to answer.',
        card: {
          step: 'site',
          title: 'The idea',
          spec: {
            type: 'stack',
            children: [
              about,
              {
                type: 'select',
                id: 'setting',
                label: 'Where would it stand?',
                options: ['In a city street', 'In a suburb', 'In open country', 'On a coast', 'In mountains', 'In a forest'],
                value: 'In a forest',
              },
            ],
          },
          submit: 'Start from here',
        },
      };
    }
    return {
      says:
        start === 'existing'
          ? 'Good. Show me the building as it is, and say what should change.'
          : 'Good. Show me the site, and say what should stand there.',
      card: {
        step: 'site',
        title: start === 'existing' ? 'The building as it is' : 'The site',
        spec: {
          type: 'stack',
          children: [
            {
              type: 'upload',
              id: 'site',
              label: start === 'existing' ? 'A plan or photos of it' : 'A photo, a survey, or a plan of the plot',
              accept: 'any',
              section: 'Site',
            },
            { type: 'field', id: 'place', label: 'Where is it?', placeholder: 'A town or a region is enough' },
            about,
          ],
        },
        submit: 'Start from here',
      },
    };
  },
  plan: () => ({
    says: 'I have it. Next I open it in CADCraft, read its sizes back to you, and ask for one you know, so we agree on its scale before anything is built on it.',
    card: designNext('Open my plan', 'First, show me how it could look'),
  }),
  site: () => ({
    says: 'A house for two there needs about 90 m²: a room to live and cook in, a bedroom, a study, a bath. Set the size.',
    card: {
      step: 'size',
      title: 'The size of it',
      spec: {
        type: 'stack',
        children: [
          { type: 'slider', id: 'area', label: 'Floor area', min: 15, max: 400, step: 5, value: 90, unit: 'm²' },
          {
            type: 'segmented',
            id: 'floors',
            label: 'Floors',
            options: [
              { value: 1, label: 'One' },
              { value: 2, label: 'Two' },
              { value: 3, label: 'Three' },
            ],
            value: 1,
          },
          {
            type: 'segmented',
            id: 'roof',
            label: 'Roof',
            options: [
              { value: 'flat', label: 'Flat' },
              { value: 'pitched', label: 'Pitched' },
              { value: 'open', label: 'You propose' },
            ],
            value: 'open',
          },
          { type: 'slider', id: 'pictures', label: 'Budget for pictures', min: 1, max: 30, step: 1, value: 5, unit: '$' },
        ],
      },
      submit: 'Set the size',
    },
  }),
  size: () => ({
    work: [{ tool: 'generate_image', title: 'Three directions for the house', summary: '3 pictures, about $0.10', seconds: 4 }],
    says: 'Three ideas for it. They differ in how the house sits on the slope, not in color. A picture is an idea, not yet a design: the sizes come next, in numbers.',
    card: {
      step: 'concept',
      title: 'Three directions',
      spec: {
        type: 'pick',
        id: 'direction',
        columns: 3,
        options: DIRECTIONS.map((direction) => ({
          value: direction.value,
          label: direction.label,
          note: direction.note,
          image: direction.file.name,
        })),
      },
      submit: 'Develop this one',
      media: DIRECTIONS.map((direction) => direction.file),
    },
  }),
  concept: (value) => {
    const chosen = DIRECTIONS.find((direction) => direction.value === answerTo(value, 'direction')) ?? DIRECTIONS[0];
    return {
      says:
        chosen === undefined
          ? 'Then the sizes come next, in numbers.'
          : `${chosen.label} it is. These are the sizes I would draw: ${chosen.sizes}. The plan is drawn in CADCraft, about ten minutes.`,
      card: designNext('Draw these', 'Change a room'),
    };
  },
  room: () => ({
    says: 'Then the measurements. A layout drawn in a room of the wrong size helps nobody.',
    card: {
      step: 'measure',
      title: 'The room',
      spec: {
        type: 'stack',
        children: [
          {
            type: 'row',
            children: [
              { type: 'number', id: 'length', label: 'Length', min: 1, max: 50, step: 0.05, value: 5.2, unit: 'm' },
              { type: 'number', id: 'width', label: 'Width', min: 1, max: 50, step: 0.05, value: 3.8, unit: 'm' },
              { type: 'number', id: 'height', label: 'Ceiling', min: 2, max: 10, step: 0.05, value: 2.6, unit: 'm' },
            ],
          },
          {
            type: 'segmented',
            id: 'windows',
            label: 'Windows are on',
            options: [
              { value: 'long', label: 'A long wall' },
              { value: 'short', label: 'A short wall' },
              { value: 'two', label: 'Two walls' },
              { value: 'none', label: 'No windows' },
            ],
            value: 'long',
          },
          {
            type: 'field',
            id: 'fixed',
            label: 'What has to stay?',
            placeholder: 'The radiator under the window, the kitchen’s water point, the piano',
          },
        ],
      },
      submit: 'This is the room',
    },
  }),
  measure: () => ({
    says: 'That is the room. Three looks for it come next, seen from the doorway.',
    card: designNext('Show me three looks', 'First, what it is for'),
  }),
  made: () => ({
    says: 'Good. Now the object itself.',
    card: {
      step: 'object',
      title: 'The object',
      spec: {
        type: 'stack',
        children: [
          {
            type: 'field',
            id: 'what',
            label: 'What is it, and what does it have to do?',
            placeholder: 'A stool that stacks, a wall hook for a bicycle, a lamp for a desk',
            lines: 2,
            required: true,
          },
          {
            type: 'upload',
            id: 'drawing',
            label: 'A drawing or a sketch of it, if you have one',
            accept: 'any',
            section: 'Drawings',
          },
          { type: 'number', id: 'size', label: 'Its largest dimension', min: 1, max: 300, step: 1, value: 45, unit: 'cm' },
          {
            type: 'select',
            id: 'material',
            label: 'Material',
            options: ['Plywood', 'Solid wood', 'Steel', 'Aluminum', 'Acrylic', 'PLA', 'PETG', 'You propose'],
            value: 'You propose',
          },
          { type: 'slider', id: 'pictures', label: 'Budget for pictures', min: 1, max: 20, step: 1, value: 3, unit: '$' },
        ],
      },
      submit: 'Start',
    },
  }),
  object: () => ({
    says: 'Three concepts come next, the same view of each on a plain backdrop.',
    card: designNext('Show me three concepts', 'First, what it must fit'),
  }),
  character: () => ({
    says: 'Got it. The demo plays with the stand-in figure: making the character from your picture takes an account. The world changes here, though: ask me to make it night with neon.',
  }),
  brief: () => ({
    shown: [
      { label: 'v1', caption: 'The strongest moment as a first cut, six seconds.', item: CLIP_V1 },
      { label: 'v2', caption: 'The same clip opening on its hook, with music under the voice.', item: CLIP_V2 },
    ],
    says: 'Two versions of the first clip are on the Screen with their tracks: play either, or put them side by side. The others are cut the same way once you like this one.',
    next: NEXT,
  }),
};

/** The engine the openings' previews name: none of the project's, since an opening starts none. */
const NO_ENGINE = 'demo-no-engine';

/**
 * Writes one turn of an opening as the events of the log.
 *
 * @param project The project.
 * @param step The turn.
 * @param turn The turn's identifier.
 * @param start When the turn starts.
 * @returns The turn.
 */
function play(project: Project, step: Step, turn: TurnId, start: number): Script {
  const events: Scheduled[] = [];
  let seconds = 0.8;
  const add = (event: Scheduled['event'], after = 0.4): void => {
    seconds += after;
    events.push({ at: start + seconds * SECOND, event });
  };
  (step.work ?? []).forEach((work, index) => {
    const call = `${turn}-${index}`;
    add({ turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: work.tool, title: work.title } });
    if (work.ask !== undefined) {
      add({ turn_id: turn, kind: 'browser_request', data: { request: call, ...work.ask } }, 0.1);
    }
    add({ turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary: work.summary } }, work.seconds);
  });
  [step.shown ?? []].flat().forEach((shown, index) => {
    const call = `${turn}-shown-${index}`;
    add({ turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: 'preview', title: 'Preparing a preview' } });
    add(
      {
        turn_id: turn,
        kind: 'preview',
        data: {
          engine_id: NO_ENGINE,
          caption: shown.caption,
          items: [shown.item],
          compare: false,
          version: shown.label,
        },
      },
      2,
    );
    add({ turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary: `Showed ${shown.label}` } });
  });
  if (step.made !== undefined) {
    const { made } = step;
    add({
      turn_id: turn,
      kind: 'ui',
      data: {
        ui_id: `${project.id}:${turn}:made`,
        title: made.title,
        kind: 'components',
        spec: made.spec,
        submit: null,
        waits: false,
        media: made.media,
      },
    });
  }
  add({ turn_id: turn, kind: 'text', data: { text: step.says } }, 0.8);
  if (step.card !== undefined) {
    const { card } = step;
    add({
      turn_id: turn,
      kind: 'ui',
      data: {
        ui_id: `${project.id}:${turn}:${card.step}`,
        title: card.title,
        kind: 'components',
        spec: card.spec,
        submit: card.submit,
        waits: true,
        ...(card.submit === null ? { instant: true } : {}),
        media: card.media ?? [],
      },
    });
  }
  if (step.templates !== undefined) {
    add({
      turn_id: turn,
      kind: 'ui',
      data: {
        ui_id: `${project.id}:${turn}:${TEMPLATE_STEP}`,
        title: step.templates,
        kind: 'unreal_templates',
        templates: [...TEMPLATES],
        sets: TEMPLATE_STEP,
        submit: null,
        instant: true,
        waits: true,
        media: [],
      },
    });
  }
  if (step.next !== undefined) {
    add({ turn_id: turn, kind: 'ask', data: { question: step.next.question, options: [...step.next.options] } });
  }
  add({ turn_id: turn, kind: 'turn_end', data: {} }, 0.2);
  return { events };
}

/** What the agent does once one of an opening's next steps is picked, by the step's words. */
const AFTER_NEXT: Readonly<Record<string, Step>> = {
  [ON_TIMELINE]: FILM_TIMELINE,
  [CHANGE_BOARDS]: { says: 'Tell me what should change in the boards, and I cut them together again.' },
};

/**
 * The demo agent's turn after the person answered a card of an opening, or picked one of the next
 * steps a delivery of an opening ended on.
 *
 * @param project The project, with the kind the answer may just have given it.
 * @param answered The card the person's message locked, or `null` for a message that locked none.
 * @param value What the card was locked with.
 * @param text The message's words, which name a next step when one was picked.
 * @param turn The turn the message starts.
 * @param start When the turn starts.
 * @returns The turn, or `null` for a message that answers nothing of an opening.
 */
export function openingTurn(
  project: Project,
  answered: UiData | null,
  value: unknown,
  text: string,
  turn: TurnId,
  start: number,
): Script | null {
  if (answered === null) {
    const picked = Object.hasOwn(AFTER_NEXT, text) ? AFTER_NEXT[text] : undefined;
    return picked === undefined ? null : play(project, picked, turn, start);
  }
  if (answered.sets === KIND_FIELD) {
    const first = Object.hasOwn(FIRST, project.format) ? FIRST[project.format] : undefined;
    return play(project, projectGame(project) === undefined ? (first ?? FIRST_OTHER) : FIRST_GAME, turn, start);
  }
  const step = answered.ui_id.startsWith(`${project.id}:`) ? answered.ui_id.split(':').at(-1) : undefined;
  const next = step !== undefined && Object.hasOwn(AFTER, step) ? AFTER[step] : undefined;
  return next === undefined ? null : play(project, next(value), turn, start);
}

/** What asks the demo's agent to restyle a game's world. */
const RESTYLE = /\b(night|neon|cyberpunk|disco|dark|restyle|world)\b/i;

/**
 * Whether a message asks to restyle a game's world.
 *
 * @param project The project.
 * @param text The message.
 * @returns Whether the project plays a game and the message asks for its world to change.
 */
export function asksWorld(project: Project, text: string): boolean {
  return projectGame(project) !== undefined && RESTYLE.test(text);
}

/**
 * The world the demo's agent restyles a game to: night, two neon posts, and a mirrored ball
 * spinning ahead of where the player starts. The base pieces stay where they are, darkened, so the
 * character keeps its ground; the look and the things are the vocabulary of `moody/game.json`.
 */
const NIGHT: GameWorldData = {
  look: {
    sky: '#07061a',
    horizon: '#24124a',
    fog: 70,
    sun: '#8f7dff',
    sunStrength: 0.25,
    ambient: '#4a3a8a',
    ambientGround: '#1a1030',
    ambientStrength: 0.7,
    floor: '#15131f',
    grid: '#ff3fb4',
    gridStrength: 2.5,
    glow: true,
  },
  things: [
    ...game.world.base.map((thing) => ({ ...thing, color: '#2a2540' })),
    {
      id: 'disco-ball',
      shape: 'sphere',
      at: [0, 1.6, 5],
      size: [1.4, 1.4, 1.4],
      color: '#e8e8f4',
      glow: 0.3,
      metal: 1,
      rough: 0.15,
      facets: true,
      spin: 90,
      solid: false,
      light: 6,
      range: 14,
    },
    { id: 'neon-pink', shape: 'box', at: [-2.5, 0, 8], size: [0.2, 2.6, 0.2], color: '#ff3fb4', glow: 3, solid: false },
    { id: 'neon-cyan', shape: 'box', at: [2.5, 0, 8], size: [0.2, 2.6, 0.2], color: '#3ff2ff', glow: 3, solid: false },
  ],
};

/**
 * The demo agent's turn that restyles a game's world in place.
 *
 * @param turn The turn.
 * @param start When the turn starts.
 * @param rev The revision the game's manifest takes, one above the last.
 * @returns The turn.
 */
export function worldTurn(turn: TurnId, start: number, rev: number): Script {
  const call = `${turn}-world`;
  const at = (seconds: number): number => start + seconds * SECOND;
  const manifest: GameManifest = { rev, character: null, tuning: {}, world: NIGHT, scripts: [], files: [] };
  return {
    events: [
      { at: at(1.2), event: { turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: 'game_world', title: 'Changing the world' } } },
      { at: at(2), event: { turn_id: turn, kind: 'game', data: manifest } },
      {
        at: at(2.3),
        event: { turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary: 'Night, neon, and a disco ball' } },
      },
      {
        at: at(2.8),
        event: {
          turn_id: turn,
          kind: 'text',
          data: { text: 'It is night now, with two neon posts and a disco ball spinning ahead of you. Your figure is where you left it.' },
        },
      },
      { at: at(3), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}
