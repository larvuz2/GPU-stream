/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's account memory: the preferences, notes, and skills of a person who has worked with
 * Moody for a few weeks, kept in memory and checked as the control plane checks them.
 *
 * The rules are the control plane's, refused in the same statuses: a kind it does not know, a text
 * of no characters or past its limit, a skill's name outside `SKILL_NAME`, and a text that looks
 * like a credential with 400; a note past the account's limit, a skill past its limit, and a skill
 * named as a deployed skill is with 409; a note or a skill that is not there with 404. A note whose
 * text the account already holds is not added again: the note held is answered, marked `existing`.
 * Characters are counted by code point, as the database counts them. Which texts look like a
 * credential is a short conservative list of the shapes keys and tokens take ({@link SECRET_SHAPES}).
 *
 * The account starts with notes of every kind, from several of the demo's projects and from the
 * person, notes learned from those projects under four topics, three ideas of what to make next,
 * three skills, and preferences; with nothing in the `empty` scene; and in the
 * `memory-unmigrated` scene on a control plane whose database does not hold memory yet, which reads
 * as empty with `migrated` false and refuses every write with 503.
 *
 * The `memory` scene ({@link memoryTurns}) is the film with two later turns and, after them, the
 * line for what was learned. In the first, the
 * person asks for lowercase titles, corrects a frame rate, and has a note forgotten, and the agent
 * suggests a skill: a line for each change, over the same notes this module holds, so their Undo and
 * comments change what the Memory tab shows. The second read a web page, so what it keeps, as the
 * page opens, is the person's own sentence.
 * @module
 */
import { ApiError, type Idea } from '../lib/api';
import {
  characters,
  isMemoryKind,
  SKILL_NAME,
  SKILL_NAME_RULE,
  sortSkills,
  type AccountMemory,
  type Memory,
  type MemoryChange,
  type MemoryChanges,
  type MemoryExport,
  type MemoryKind,
  type MemoryLimits,
  type MemoryProject,
  type MemorySource,
  type MemorySettings,
  type Skill,
  type SkillFields,
} from '../lib/memory';
import { DAY, HOUR, MINUTE, SECOND, type Scheduled, type Script } from './demoKit';

/** The bounds the demo's control plane holds memory to, as the design sets them. */
const LIMITS: MemoryLimits = {
  memories: 200,
  memory_characters: 500,
  preferences_characters: 4000,
  skills: 30,
  skill_description_characters: 300,
  skill_body_characters: 20000,
};

/** The names of the skills deployed with the demo's agent, which an account's skill may not take. */
const DEPLOYED: ReadonlySet<string> = new Set(['studio', 'movie', 'brand', 'filmcraft', 'unreal', 'soundcraft']);

/** Shapes a credential takes, which no note, preference, or skill may hold. */
const SECRET_SHAPES: readonly RegExp[] = [
  /\b(?:sk|sk_live|sk_test|rk_live|whsec|ghp|gho|github_pat|xox[abpr])[-_][A-Za-z0-9_-]{12,}/,
  /-----BEGIN [A-Z ]*PRIVATE KEY-----/,
  /\bBearer\s+[A-Za-z0-9._~+/-]{20,}/,
  /\bAKIA[0-9A-Z]{16}\b/,
];

/** What a text that looks like a credential is refused with. */
const SECRET_REFUSAL =
  'That looks like a key or a token. Memory never keeps secrets: add it under Settings, Secrets, where it stays sealed.';

/** The demo's projects a note may have been saved in. */
const FILM: MemoryProject = { id: 'demo-film', name: 'The Beacon' };
const GAME: MemoryProject = { id: 'demo-game', name: 'Ember Ridge' };
const SCORE: MemoryProject = { id: 'demo-score', name: 'Lighthouse theme' };
const COMMERCIAL: MemoryProject = { id: 'demo-commercial', name: 'Northwind runner launch' };
const PROJECTS: readonly MemoryProject[] = [FILM, GAME, SCORE, COMMERCIAL];

/**
 * The notes learned from the demo's projects: the identifier, the topic, the note, the projects it
 * came from, and how long ago it last changed.
 */
const LEARNED: readonly (readonly [string, string, string, readonly MemoryProject[], number])[] = [
  ['demo-learned-light', 'light and color', 'Warm, low light with deep shadow suits them; flat daylight gets sent back.', [FILM, GAME], 2 * HOUR],
  ['demo-learned-dusk', 'light and color', 'They reach for teal against amber when a picture has to feel like evening.', [FILM], DAY],
  ['demo-learned-sky', 'light and color', 'Posters work for them with one strong shape and a lot of empty sky.', [GAME, COMMERCIAL], 4 * DAY],
  ['demo-learned-grow', 'music', 'They like a score that opens on one instrument and grows slowly.', [SCORE, FILM], 3 * HOUR],
  ['demo-learned-drums', 'music', 'They turn down big drum hits under a quiet moment.', [SCORE], 5 * DAY],
  ['demo-learned-brief', 'how you brief', 'A short brief, with the small choices made for them and then shown, is how they like to start.', [COMMERCIAL, FILM, GAME], 2 * DAY],
  ['demo-learned-machines', 'what you return to', 'Small, hand-built machines with a bit of wear keep coming back in their work.', [GAME, FILM], 6 * DAY],
];

/** The ideas the demo offers on a new project. */
const IDEAS: readonly Idea[] = [
  {
    label: 'The lighthouse waking, cut to your theme',
    ask: 'Let’s make a short scene where the lighthouse comes on, cut to the lighthouse theme: one instrument first, then let it grow.',
    from: [SCORE.id, FILM.id],
  },
  {
    label: 'A level on the harbor at dusk',
    ask: 'Design a new level on the harbor at dusk, lit low and warm, with one of the small machines waiting at the end of the pier.',
    from: [GAME.id, FILM.id],
  },
  {
    label: 'Three posters for the runner, mostly sky',
    ask: 'Make three posters for the runner launch: one strong shape each and a lot of empty sky.',
    from: [COMMERCIAL.id],
  },
];

/** The identifiers of the notes the `memory` scene's chat names. */
export const MEMORY_SCENE_NOTES = {
  /** The note its agent saved. */
  saved: 'demo-memory-lowercase',
  /** The note its agent updated. */
  updated: 'demo-memory-frame-rate',
} as const;

/** The demo's account memory and what changes it. */
export interface DemoMemory {
  /** Reads the whole of it; throws as the control plane refuses. */
  read: () => AccountMemory;
  /** Changes the switch or the preferences. */
  settings: (changes: Partial<MemorySettings>) => MemorySettings;
  /** Adds a note: the person's, or, with `source`, the agent's from a project. */
  add: (kind: MemoryKind, text: string, source?: MemorySource) => Memory;
  /** Changes a note. */
  change: (id: string, changes: MemoryChanges) => Memory;
  /** Forgets a note. */
  forget: (id: string) => void;
  /** Corrects a note by a comment: forgotten where it says so, else the comment added to it. */
  comment: (id: string, comment: string) => MemoryChange;
  /** Forgets every note. */
  forgetAll: () => void;
  /** Reads a skill. */
  skill: (name: string) => Skill;
  /** Saves a skill. */
  saveSkill: (name: string, fields: SkillFields) => Skill;
  /** Deletes a skill. */
  deleteSkill: (name: string) => void;
  /** Reads everything for a download. */
  exported: () => MemoryExport;
  /** The ideas of what to make next; none while memory is off or holds nothing. */
  ideas: () => Idea[];
}

/**
 * Builds the demo's account memory.
 *
 * @param scene The demo's scene.
 * @param now When the page opened, which the notes' times count back from.
 * @returns The memory.
 */
export function demoMemory(scene: string | null, now: number): DemoMemory {
  const unmigrated = scene === 'memory-unmigrated';
  const empty = scene === 'empty' || unmigrated;
  let on = true;
  let preferences = empty
    ? ''
    : 'Keep answers short and lead with what you changed.\n' +
      'I work in 24 fps unless a project says otherwise.\n' +
      'Ask before spending more than 20 credits on one step.\n' +
      'British spelling in anything a viewer reads.';
  let counter = 0;
  const at = (ago: number): string => new Date(now - ago).toISOString();
  const note = (
    id: string,
    kind: MemoryKind,
    text: string,
    origin: Memory['origin'],
    project: MemoryProject | null,
    ago: number,
  ): Memory => ({ id, kind, text, origin, project, created_at: at(ago + DAY), updated_at: at(ago) });
  let memories: Memory[] = empty
    ? []
    : [
        note(MEMORY_SCENE_NOTES.saved, 'preference', 'Titles and captions are set in lowercase.', 'agent', FILM, 2 * DAY),
        note(MEMORY_SCENE_NOTES.updated, 'preference', 'Works in 24 fps for film, 30 fps for social cuts.', 'agent', FILM, 9 * DAY),
        note('demo-memory-2', 'preference', 'Prefers warm, low-key lighting over flat daylight.', 'agent', GAME, 6 * DAY),
        note('demo-memory-3', 'fact', 'Runs a two-person studio, Harbor Lights, with a sound designer named Priya.', 'person', null, 14 * DAY),
        note('demo-memory-4', 'fact', 'Edits on a 27-inch display calibrated to Rec. 709.', 'agent', FILM, 11 * DAY),
        note('demo-memory-5', 'correction', 'Cog is a robot, never a dog: do not draw fur.', 'agent', FILM, 4 * DAY),
        note('demo-memory-6', 'decision', 'Every trailer ends on the studio card for two seconds.', 'agent', COMMERCIAL, 3 * DAY),
        note('demo-memory-7', 'decision', 'Scores stay under 90 BPM unless asked.', 'agent', SCORE, 8 * HOUR),
        note('demo-memory-8', 'reference', 'Studio handle on X and Instagram: @harborlights.', 'person', null, 20 * DAY),
        ...LEARNED.map(
          ([id, topic, text, sessions, ago]): Memory => ({
            ...note(id, 'fact', text, 'learned', null, ago),
            topic,
            sessions: [...sessions],
          }),
        ),
      ];
  let skills: Skill[] = empty
    ? []
    : [
        {
          name: 'trailer-cut',
          description: 'How I cut a teaser or trailer from a finished animatic: length, pacing, and the end card.',
          enabled: true,
          origin: 'person',
          updated_at: at(5 * DAY),
          body:
            '# Trailer cut\n\n1. Start from the newest animatic in the library.\n2. Keep it under 45 seconds; ' +
            'open on movement, never on a title.\n3. Cut on the beat of the temp score.\n4. End on the Harbor Lights ' +
            'card for two seconds.\n5. Export a 16:9 and a 9:16 version.',
        },
        {
          name: 'shot-notes',
          description: 'Writes shot notes in the format my animator reads: shot, length, action, camera.',
          enabled: true,
          origin: 'agent',
          updated_at: at(2 * DAY + 3 * HOUR),
          body: '# Shot notes\n\n| Shot | Length | Action | Camera |\n|---|---|---|---|\n\nOne row per shot, lengths in frames at 24 fps.',
        },
        {
          name: 'mix-check',
          description: 'Checks a mix against the loudness I deliver at before it leaves the studio.',
          enabled: false,
          origin: 'person',
          updated_at: at(12 * DAY),
          body: '# Mix check\n\nMeasure integrated loudness; deliver at -14 LUFS for the web and -23 LUFS for broadcast.',
        },
      ];

  /**
   * Refuses every write where the database does not hold memory yet.
   *
   * @throws ApiError With status 503 there.
   */
  const writable = (): void => {
    if (unmigrated) {
      throw new ApiError(503, 'Memory is not set up on this server yet. Apply the database migration and try again.');
    }
  };

  /**
   * Checks a text against a limit and the shapes of credentials.
   *
   * @param text The text.
   * @param most The most characters it may take.
   * @param least The fewest it must take.
   * @param what What it is, in the refusal.
   * @throws ApiError With status 400 where it is out of bounds or looks like a credential.
   */
  const check = (text: string, most: number, least: number, what: string): void => {
    const length = characters(text);
    if (length < least || length > most) {
      throw new ApiError(400, least === 0 ? `${what} takes at most ${most} characters.` : `${what} takes ${least} to ${most} characters.`);
    }
    if (SECRET_SHAPES.some((shape) => shape.test(text))) {
      throw new ApiError(400, SECRET_REFUSAL);
    }
  };

  /**
   * Finds a note.
   *
   * @param id Its identifier.
   * @returns The note.
   * @throws ApiError With status 404 for none.
   */
  const found = (id: string): Memory => {
    const memory = memories.find((candidate) => candidate.id === id);
    if (memory === undefined) {
      throw new ApiError(404, 'No such memory.');
    }
    return memory;
  };

  /**
   * Keeps a new note.
   *
   * @param kind Its kind.
   * @param text Its text.
   * @param origin Who wrote it.
   * @param project Where.
   * @returns The note.
   * @throws ApiError As the control plane refuses one.
   */
  const keep = (kind: MemoryKind, text: string, origin: Memory['origin'], project: MemoryProject | null): Memory => {
    writable();
    if (!isMemoryKind(kind)) {
      throw new ApiError(400, 'A memory is a preference, a fact, a correction, a decision, or a reference.');
    }
    check(text.trim(), LIMITS.memory_characters, 1, 'A memory');
    const held = memories.find((memory) => memory.text === text.trim());
    if (held !== undefined) {
      return { ...held, existing: true };
    }
    if (memories.length >= LIMITS.memories) {
      throw new ApiError(409, `An account keeps at most ${LIMITS.memories} memories. Edit or forget one first.`);
    }
    counter += 1;
    const time = new Date().toISOString();
    const kept: Memory = { id: `demo-memory-new-${counter}`, kind, text: text.trim(), origin, project, created_at: time, updated_at: time };
    memories = [kept, ...memories];
    return kept;
  };

  /**
   * Finds a skill.
   *
   * @param name Its name.
   * @returns The skill.
   * @throws ApiError With status 404 for none.
   */
  const foundSkill = (name: string): Skill => {
    const kept = skills.find((candidate) => candidate.name === name);
    if (kept === undefined) {
      throw new ApiError(404, 'No such skill.');
    }
    return kept;
  };

  return {
    read: () => ({
      on,
      preferences,
      memories,
      skills: skills.map((kept) => ({
        name: kept.name,
        description: kept.description,
        enabled: kept.enabled,
        origin: kept.origin,
        updated_at: kept.updated_at,
      })),
      limits: LIMITS,
      migrated: !unmigrated,
    }),
    settings: (changes) => {
      writable();
      if (changes.preferences !== undefined) {
        check(changes.preferences, LIMITS.preferences_characters, 0, 'Your preferences');
        preferences = changes.preferences;
      }
      if (changes.on !== undefined) {
        on = changes.on;
      }
      return { on, preferences };
    },
    add: (kind, text, source) =>
      source === undefined
        ? keep(kind, text, 'person', null)
        : keep(kind, text, source.origin, PROJECTS.find((project) => project.id === source.project_id) ?? null),
    change: (id, changes) => {
      writable();
      const memory = found(id);
      if (changes.kind !== undefined && !isMemoryKind(changes.kind)) {
        throw new ApiError(400, 'A memory is a preference, a fact, a correction, a decision, or a reference.');
      }
      const text = changes.text?.trim() ?? memory.text;
      check(text, LIMITS.memory_characters, 1, 'A memory');
      const changed: Memory = {
        ...memory,
        kind: changes.kind ?? memory.kind,
        text,
        // A learned note the person rewrites is theirs.
        ...(memory.origin === 'learned' ? { origin: 'person', sessions: [] } : {}),
        updated_at: new Date().toISOString(),
      };
      memories = memories.map((candidate) => (candidate.id === id ? changed : candidate));
      return changed;
    },
    forget: (id) => {
      writable();
      found(id);
      memories = memories.filter((memory) => memory.id !== id);
    },
    comment: (id, comment) => {
      writable();
      const memory = found(id);
      const previous = { kind: memory.kind, text: memory.text };
      if (/\b(forget|joke|remove|delete)\b/i.test(comment)) {
        memories = memories.filter((candidate) => candidate.id !== id);
        return { action: 'forgot', id, ...previous, previous };
      }
      const text = `${memory.text.replace(/[.\s]+$/, '')} (${comment.trim().replace(/[.\s]+$/, '')}).`;
      check(text, LIMITS.memory_characters, 1, 'A memory');
      const rewritten: Memory = {
        ...memory,
        text,
        ...(memory.origin === 'learned' ? { origin: 'agent', sessions: [] } : {}),
        updated_at: new Date().toISOString(),
      };
      memories = memories.map((candidate) => (candidate.id === id ? rewritten : candidate));
      return { action: 'updated', id, kind: memory.kind, text, previous };
    },
    forgetAll: () => {
      writable();
      memories = [];
    },
    skill: foundSkill,
    saveSkill: (name, fields) => {
      writable();
      if (!SKILL_NAME.test(name)) {
        throw new ApiError(400, SKILL_NAME_RULE);
      }
      if (DEPLOYED.has(name)) {
        throw new ApiError(409, `${name} is the name of a skill Moody already has. Choose another name.`);
      }
      check(fields.description, LIMITS.skill_description_characters, 1, 'A description');
      check(fields.body, LIMITS.skill_body_characters, 1, 'A skill');
      const before = skills.find((candidate) => candidate.name === name);
      if (before === undefined && skills.length >= LIMITS.skills) {
        throw new ApiError(409, `An account keeps at most ${LIMITS.skills} skills. Delete one first.`);
      }
      const kept: Skill = {
        name,
        description: fields.description,
        body: fields.body,
        enabled: fields.enabled ?? before?.enabled ?? true,
        origin: fields.origin ?? before?.origin ?? 'person',
        updated_at: new Date().toISOString(),
      };
      skills = sortSkills([...skills.filter((candidate) => candidate.name !== name), kept]);
      return kept;
    },
    deleteSkill: (name) => {
      writable();
      foundSkill(name);
      skills = skills.filter((candidate) => candidate.name !== name);
    },
    exported: () => ({ exported_at: new Date().toISOString(), preferences, memories, skills }),
    ideas: () => (on && !empty ? [...IDEAS] : []),
  };
}

/** The scene that plays {@link memoryTurns}. */
export const MEMORY_SCENE = 'memory';

/** The note the scene's first turn has the agent forget, as it stood. */
const FORGOTTEN = { kind: 'reference', text: 'Edits in Premiere Pro, then moves the cut to FilmCraft.' } as const;

/** The skill the scene's first turn proposes. */
const TITLE_SKILL = {
  name: 'title-cards',
  description: 'How I set title cards: lowercase, the studio font, centered low, two seconds on screen.',
  body:
    '# Title cards\n\n- Lowercase, always.\n- Set in the studio font at 6% of the frame height.\n' +
    '- Centered, a third up from the bottom.\n- Two seconds on screen, a 6-frame fade each way.',
};

/**
 * The `memory` scene's turns in the film: one with a line for each kind of change and a skill
 * suggested, and one that read the web, whose note arrives a moment after the page opens.
 *
 * @param memory The account's memory, which the turns write to as the control plane would.
 * @param now When the page opened.
 * @returns The turns.
 */
export function memoryTurns(memory: DemoMemory, now: number): Script {
  const first = 'turn-memory';
  const second = 'turn-memory-web';
  const start = now - 5 * MINUTE;
  const say = (turn: string, at: number, text: string): Scheduled => ({ at, event: { turn_id: turn, kind: 'text', data: { text } } });
  const call = (turn: string, at: number, id: string, tool: string, title: string, summary: string): Scheduled[] => [
    { at, event: { turn_id: turn, kind: 'tool_start', data: { call_id: id, tool, title } } },
    { at: at + SECOND, event: { turn_id: turn, kind: 'tool_end', data: { call_id: id, ok: true, summary } } },
  ];
  const updated = memory.change(MEMORY_SCENE_NOTES.updated, { text: 'Works in 24 fps for film, 30 fps for social cuts.' });
  const events: Scheduled[] = [
    {
      at: start,
      event: {
        turn_id: first,
        kind: 'user_message',
        data: {
          text:
            'From now on set every title in lowercase. And social cuts are 30 fps, not 24. You can forget the ' +
            'Premiere note too: I moved to FilmCraft for good.',
        },
      },
    },
    ...call(first, start + 4 * SECOND, 'm1', 'memory_save', 'Remembering', 'Saved a preference'),
    {
      at: start + 6 * SECOND,
      event: {
        turn_id: first,
        kind: 'memory',
        data: { action: 'saved', id: MEMORY_SCENE_NOTES.saved, kind: 'preference', text: 'Titles and captions are set in lowercase.' },
      },
    },
    ...call(first, start + 8 * SECOND, 'm2', 'memory_save', 'Updating a memory', 'Updated a preference'),
    {
      at: start + 10 * SECOND,
      event: {
        turn_id: first,
        kind: 'memory',
        data: {
          action: 'updated',
          id: updated.id,
          kind: updated.kind,
          text: updated.text,
          previous: { kind: 'preference', text: 'Works in 24 fps for everything.' },
        },
      },
    },
    ...call(first, start + 12 * SECOND, 'm3', 'memory_forget', 'Forgetting a memory', 'Forgot a reference'),
    {
      at: start + 14 * SECOND,
      event: {
        turn_id: first,
        kind: 'memory',
        data: { action: 'forgot', id: 'demo-memory-premiere', ...FORGOTTEN, previous: FORGOTTEN },
      },
    },
    say(first, start + 16 * SECOND, 'The title card on the opening is lowercase now. I can keep the way I set it as a skill for your other films.'),
    {
      at: start + 18 * SECOND,
      event: { turn_id: first, kind: 'memory', data: { action: 'skill_proposed', ...TITLE_SKILL, replaces: false } },
    },
    say(first, start + 20 * SECOND, 'Titles are lowercase from here on, and socials cut at 30 fps.'),
    { at: start + 21 * SECOND, event: { turn_id: first, kind: 'turn_end', data: {} } },
  ];
  const web = now - 7 * SECOND;
  const said = 'I love teal and amber together';
  const loved = memory.add('preference', said, { origin: 'agent', project_id: 'demo-film' });
  events.push(
    {
      at: web,
      event: {
        turn_id: second,
        kind: 'user_message',
        data: { text: `Take the palette from harborlights.studio for the poster. ${said}.` },
      },
    },
    ...call(second, web + 2 * SECOND, 'w1', 'web_fetch', 'Reading harborlights.studio', 'harborlights.studio · 2 colors, 1 font'),
    say(second, web + 5 * SECOND, 'The site uses a deep teal and an amber. I used both on the poster.'),
    {
      at: web + 10 * SECOND,
      event: { turn_id: second, kind: 'memory', data: { action: 'saved', id: loved.id, kind: loved.kind, text: loved.text } },
    },
    { at: web + 11 * SECOND, event: { turn_id: second, kind: 'turn_end', data: {} } },
    {
      at: web + 12 * SECOND,
      event: {
        turn_id: null,
        kind: 'memory',
        data: {
          action: 'learned',
          notes: LEARNED.filter((_, index) => [0, 3, 5].includes(index)).map(([id, topic, text]) => ({ id, topic, text, new: true })),
        },
      },
    },
  );
  return { events };
}
