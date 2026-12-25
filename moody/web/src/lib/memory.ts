/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Account memory: what Moody keeps about a person across all their projects, its wire shapes, the
 * guards that check them, and the rules the Memory tab and the chat's chips read it by.
 *
 * An account holds three things: its preferences, one text the person writes; its memories, short
 * notes of one fact each, which the agent saves as it works, the person adds, or the control plane
 * learns from the person's sessions (a learned note has a `topic` and the sessions it came from,
 * and {@link learnedTopics} is how the tab shows those); and its skills,
 * procedures of a name, a description, and a body, which the agent offers beside the deployed ones.
 * `GET /v1/memory` reads all of it at once ({@link AccountMemory}) with the bounds the control plane
 * holds it to (`limits`), which the tab counts against rather than constants of its own, and with
 * `migrated`, false where the control plane's database does not have the tables yet. A control
 * plane from before the feature answers that route with 404, a project without `memory`, and no
 * `memory` events: the tab then says memory is not available, and nothing else changes.
 *
 * Every write the agent makes is a `memory` event in the project's log ({@link MemoryChange}),
 * which the chat shows as one small line ({@link lineWords}) whose detail says what changed
 * ({@link noteChange}), undoes it, and takes a comment on the note. An undo is the request that puts
 * the account back as the event found it ({@link undoOf}): a note saved is forgotten, a note updated
 * is changed back to the `previous` the event carries, and a note forgotten is added again from it,
 * under a new identifier. A skill saved has no undo here, since the event does not carry the skill
 * it may have replaced; the line leads to the Memory tab, where it can be edited or deleted. A
 * comment is answered with the change it made, in an event's own shape, so it reads and undoes as
 * one.
 *
 * What the control plane learned by itself is one `memory` event too ({@link MemoryLearned}), in
 * the session the newest message it read was written in, naming each note added or rewritten. It
 * carries no note as it stood, so each is undone by forgetting it ({@link learnedChange}).
 *
 * What the agent suggests rather than saves is a `memory` event too ({@link MemoryProposal}): a
 * skill, and, in logs from before notes were always kept in silence, a note. Nothing waits on it;
 * keeping it sends the ordinary request the Memory tab would ({@link acceptProposal}), whose answer
 * reads as the change the agent would have made; except a note the control plane already held
 * (`existing`, the person added it by hand, or kept it in another browser), which changed nothing
 * and so has no undo: undoing it would forget a note that is not this suggestion's to forget.
 *
 * Responses are read as the design states them, bare; a body that wraps the object under its own
 * name (`{"memory": ...}`, `{"skill": ...}`, the shape other routes answer in) is read the same way,
 * so either form of the contract works. Characters are counted as the database counts them
 * (`char_length`): by code point, so an emoji is one ({@link characters}).
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from './narrow';

/** The kinds of note a memory is, in the order the tab groups them. */
export const MEMORY_KINDS = ['preference', 'fact', 'correction', 'decision', 'reference'] as const;

/** One kind of memory. */
export type MemoryKind = (typeof MEMORY_KINDS)[number];

/**
 * Who wrote a memory or a skill: the agent, as it worked, the person, in Settings, or, for a
 * memory alone, the pass that learns from the person's sessions.
 */
const MEMORY_ORIGINS = ['agent', 'person', 'learned'] as const;

/** One origin of a memory or a skill. */
export type MemoryOrigin = (typeof MEMORY_ORIGINS)[number];

/** The project a memory was saved in. */
export interface MemoryProject {
  /** The project's identifier. */
  id: string;
  /** Its name as it stands now. */
  name: string;
}

/** One note of the account's memory. */
export interface Memory {
  /** The note's identifier. */
  id: string;
  /** What kind of note it is. */
  kind: MemoryKind;
  /** The note itself. */
  text: string;
  /** Who wrote it. */
  origin: MemoryOrigin;
  /** The project it was saved in, or `null` for one the person added, or whose project is gone. */
  project: MemoryProject | null;
  /** The few words a learned note is filed under; empty or absent for any other. */
  topic?: string;
  /** The sessions a learned note came from, newest first; empty or absent for any other. */
  sessions?: MemoryProject[];
  /** When it was saved, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
  /**
   * True where `POST /v1/memory/items` found the text already in the account's memory and answered
   * with that note rather than adding a second; absent or false otherwise, and from an older
   * control plane.
   */
  existing?: boolean;
}

/** A skill of the account as the list names it, without its body. */
export interface SkillSummary {
  /** Its name, which {@link SKILL_NAME} describes. */
  name: string;
  /** When the agent should use it, in a sentence or two. */
  description: string;
  /** Whether the agent is offered it. */
  enabled: boolean;
  /** Who wrote it. */
  origin: MemoryOrigin;
  /** When it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
}

/** A skill of the account, whole. */
export interface Skill extends SkillSummary {
  /** The procedure itself, as Markdown. */
  body: string;
}

/** The bounds the control plane holds an account's memory to. */
export interface MemoryLimits {
  /** The most memories an account keeps. */
  memories: number;
  /** The most characters a memory takes. */
  memory_characters: number;
  /** The most characters the preferences take. */
  preferences_characters: number;
  /** The most skills an account keeps. */
  skills: number;
  /** The most characters a skill's description takes. */
  skill_description_characters: number;
  /** The most characters a skill's body takes. */
  skill_body_characters: number;
}

/** The account's memory, as `GET /v1/memory` answers. */
export interface AccountMemory {
  /** Whether memory is on for the account: off pauses it in every project. */
  on: boolean;
  /** How the person wants Moody to work with them, in their own words. */
  preferences: string;
  /** The notes, in the order the control plane sent them. */
  memories: Memory[];
  /** The skills, without their bodies. */
  skills: SkillSummary[];
  /** The bounds of all of it. */
  limits: MemoryLimits;
  /** Whether the control plane's database holds memory yet; nothing can be saved until it does. */
  migrated: boolean;
}

/** The account-wide settings of memory, as `PUT /v1/memory/settings` takes and answers them. */
export interface MemorySettings {
  /** Whether memory is on. */
  on: boolean;
  /** The preferences. */
  preferences: string;
}

/** The fields of a note that can be changed; each is left as it is when absent. */
export interface MemoryChanges {
  /** Its new kind. */
  kind?: MemoryKind;
  /** Its new text. */
  text?: string;
}

/** What a skill is saved with; its name is in the address. */
export interface SkillFields {
  /** Its description. */
  description: string;
  /** Its body. */
  body: string;
  /** Whether the agent is offered it; left as it is (on, for a new one) when absent. */
  enabled?: boolean;
  /** Who wrote it: `agent` for one the agent proposed; the person's when absent. */
  origin?: MemoryOrigin;
}

/** Where a note the agent proposed comes from, which adding it on the person's word records. */
export interface MemorySource {
  /** The agent wrote it. */
  origin: 'agent';
  /** In this project. */
  project_id: string;
}

/** Everything the account's memory holds, as `GET /v1/memory/export` answers, for the person to keep. */
export interface MemoryExport {
  /** When it was read, as an ISO 8601 timestamp. */
  exported_at: string;
  /** The preferences. */
  preferences: string;
  /** Every note. */
  memories: Memory[];
  /** Every skill, whole. */
  skills: Skill[];
}

/** A note as it stood before a change, which a `memory` event carries so the change can be undone. */
export interface MemoryNote {
  /** Its kind. */
  kind: MemoryKind;
  /** Its text. */
  text: string;
}

/** What the agent did to a note. */
const NOTE_ACTIONS = ['saved', 'updated', 'forgot'] as const;

/** One thing the agent did to a note. */
export type NoteAction = (typeof NOTE_ACTIONS)[number];

/**
 * A change the agent made to the account's memory (`memory` in the project's log): a note saved,
 * updated, or forgotten, with the note as it stood before for the last two, or a skill saved.
 */
export type MemoryChange =
  | {
      /** What happened to the note. */
      action: NoteAction;
      /** The note's identifier. */
      id: string;
      /** Its kind, as it now stands, or as it stood for one forgotten. */
      kind: MemoryKind;
      /** Its text, likewise. */
      text: string;
      /** The note before the change; present for `updated` and `forgot`. */
      previous?: MemoryNote;
    }
  | {
      /** A skill was saved. */
      action: 'skill_saved';
      /** The skill's name. */
      name: string;
      /** Its description. */
      description: string;
    }
  | {
      /**
       * A note proposed was accepted and found already in the account's memory, so nothing
       * changed. Only this page says it, of a proposal it settled; the log never does.
       */
      action: 'already';
      /** The note that was there. */
      id: string;
      /** Its kind. */
      kind: MemoryKind;
      /** Its text. */
      text: string;
    };

/** A note the agent proposes keeping, or a change it proposes to one, for the person to accept. */
export interface NoteProposal {
  /** A note is proposed. */
  action: 'proposed';
  /** Its kind. */
  kind: MemoryKind;
  /** Its text. */
  text: string;
  /** The note it would change; absent for a new one. */
  id?: string;
  /** That note as it stands; present with `id`. */
  previous?: MemoryNote;
}

/** A skill the agent proposes saving, for the person to accept. */
export interface SkillProposal {
  /** A skill is proposed. */
  action: 'skill_proposed';
  /** Its name. */
  name: string;
  /** Its description. */
  description: string;
  /** Its body. */
  body: string;
  /** Whether the account has a skill of that name, which saving it replaces. */
  replaces: boolean;
}

/** One note a learning pass added or rewrote, as its `memory` event names it. */
export interface LearnedNote {
  /** The note's identifier. */
  id: string;
  /** The few words it is filed under, or empty. */
  topic: string;
  /** The note as the pass left it. */
  text: string;
  /** Whether the pass added it, rather than rewrote it. */
  new: boolean;
}

/** What the control plane learned from the person's sessions, in one event. */
export interface MemoryLearned {
  /** Notes were learned. */
  action: 'learned';
  /** The notes, each once. */
  notes: LearnedNote[];
}

/** Something the agent proposes keeping in the account's memory. */
export type MemoryProposal = NoteProposal | SkillProposal;

/** What a `memory` event in the project's log says: a change made, one proposed, or notes learned. */
export type MemoryEventData = MemoryChange | MemoryProposal | MemoryLearned;

/**
 * Tells a proposal from a change made.
 *
 * @param data The event's data.
 * @returns Whether it is a proposal.
 */
export function isProposal(data: MemoryEventData): data is MemoryProposal {
  return data.action === 'proposed' || data.action === 'skill_proposed';
}

/**
 * What a skill's name may be: a lowercase letter, then 1 to 39 lowercase letters, digits, and
 * hyphens. The control plane refuses any other with 400, and a deployed skill's name with 409.
 */
export const SKILL_NAME = /^[a-z][a-z0-9-]{1,39}$/;

/** {@link SKILL_NAME} in words, as the editor says it before the control plane is asked. */
export const SKILL_NAME_RULE =
  'A name starts with a lowercase letter and has only lowercase letters, digits, and hyphens, 2 to 40 in all.';

/** How each kind of note is named on its own, in the add form and in a line's detail. */
export const KIND_NAMES: Readonly<Record<MemoryKind, string>> = {
  preference: 'Preference',
  fact: 'Fact',
  correction: 'Correction',
  decision: 'Decision',
  reference: 'Reference',
};

/** The heading of each kind's group in the Memory tab. */
const GROUP_HEADINGS: Readonly<Record<MemoryKind, string>> = {
  preference: 'How you like to work',
  fact: 'About you and your work',
  correction: 'Corrections',
  decision: 'Decisions',
  reference: 'References',
};

/**
 * Builds a guard for one of a fixed set of strings.
 *
 * @param values The strings the guard accepts.
 * @returns The guard.
 */
function oneOf<T extends string>(values: readonly T[]): Guard<T> {
  return (value: unknown): value is T => values.some((candidate) => candidate === value);
}

/** Checks a value into a {@link MemoryKind}; a kind this page does not know is refused. */
export const isMemoryKind: Guard<MemoryKind> = oneOf(MEMORY_KINDS);

/** Checks a value into a {@link MemoryOrigin}. */
const isMemoryOrigin: Guard<MemoryOrigin> = oneOf(MEMORY_ORIGINS);

/** Checks a value into a {@link MemoryProject}. */
const isMemoryProject: Guard<MemoryProject> = (value): value is MemoryProject =>
  isRecord(value) && isString(value.id) && isString(value.name);

/** Checks a value into a {@link Memory}. */
export const isMemory: Guard<Memory> = (value): value is Memory =>
  isRecord(value) &&
  isString(value.id) &&
  isMemoryKind(value.kind) &&
  isString(value.text) &&
  isMemoryOrigin(value.origin) &&
  nullable(isMemoryProject)(value.project) &&
  (value.topic === undefined || isString(value.topic)) &&
  (value.sessions === undefined || arrayOf(isMemoryProject)(value.sessions)) &&
  isString(value.created_at) &&
  isString(value.updated_at) &&
  (value.existing === undefined || isBoolean(value.existing));

/** Checks a value into a {@link SkillSummary}. */
export const isSkillSummary: Guard<SkillSummary> = (value): value is SkillSummary =>
  isRecord(value) &&
  isString(value.name) &&
  isString(value.description) &&
  isBoolean(value.enabled) &&
  isMemoryOrigin(value.origin) &&
  isString(value.updated_at);

/** Checks a value into a {@link Skill}. */
export const isSkill: Guard<Skill> = (value): value is Skill =>
  isRecord(value) && isString(value.body) && isSkillSummary(value);

/** Checks a value into {@link MemoryLimits}. */
const isMemoryLimits: Guard<MemoryLimits> = (value): value is MemoryLimits =>
  isRecord(value) &&
  isNumber(value.memories) &&
  isNumber(value.memory_characters) &&
  isNumber(value.preferences_characters) &&
  isNumber(value.skills) &&
  isNumber(value.skill_description_characters) &&
  isNumber(value.skill_body_characters);

/** Checks a value into {@link MemorySettings}. */
export const isMemorySettings: Guard<MemorySettings> = (value): value is MemorySettings =>
  isRecord(value) && isBoolean(value.on) && isString(value.preferences);

/** Checks a value into a {@link MemoryNote}. */
const isMemoryNote: Guard<MemoryNote> = (value): value is MemoryNote =>
  isRecord(value) && isMemoryKind(value.kind) && isString(value.text);

/** Checks a value into a {@link MemoryExport}. */
export const isMemoryExport: Guard<MemoryExport> = (value): value is MemoryExport =>
  isRecord(value) &&
  isString(value.exported_at) &&
  isString(value.preferences) &&
  arrayOf(isMemory)(value.memories) &&
  arrayOf(isSkill)(value.skills);

/**
 * Reads the account's memory as `GET /v1/memory` answers it.
 *
 * The answer's frame is held to its shape: an answer without its switch, preferences, lists, or
 * limits is no answer. Of the lists, a note or a skill this page cannot read (a kind a newer
 * control plane added) is left out on its own, so the rest still shows. A `migrated` that is absent
 * reads as true, since a control plane that does not say has the tables it reads from.
 *
 * @param body The response body.
 * @returns The memory, or `null` for a body that is not one.
 */
export function toAccountMemory(body: unknown): AccountMemory | null {
  const value = unwrapped(body, 'memory');
  if (
    !isRecord(value) ||
    !isBoolean(value.on) ||
    !isString(value.preferences) ||
    !Array.isArray(value.memories) ||
    !Array.isArray(value.skills) ||
    !isMemoryLimits(value.limits)
  ) {
    return null;
  }
  return {
    on: value.on,
    preferences: value.preferences,
    memories: value.memories.filter(isMemory),
    skills: value.skills.filter(isSkillSummary),
    limits: value.limits,
    migrated: value.migrated !== false,
  };
}

/**
 * Reads an object that a body is, or that it holds under its own name.
 *
 * @param body The response body.
 * @param name The name the object may be wrapped under.
 * @returns The object.
 */
export function unwrapped(body: unknown, name: string): unknown {
  return isRecord(body) && isRecord(body[name]) ? body[name] : body;
}

/**
 * Reads the data of a `memory` event.
 *
 * @param data The event's data.
 * @returns The data, typed, or `null` for data of another shape, or of a kind of note or an
 *   action this page does not know, which leaves the event out of the conversation.
 */
export function toMemoryEvent(data: unknown): MemoryEventData | null {
  if (!isRecord(data)) {
    return null;
  }
  if (data.action === 'skill_saved') {
    return isString(data.name) && isString(data.description)
      ? { action: 'skill_saved', name: data.name, description: data.description }
      : null;
  }
  if (data.action === 'skill_proposed') {
    return isString(data.name) && isString(data.description) && isString(data.body) && isBoolean(data.replaces)
      ? {
          action: 'skill_proposed',
          name: data.name,
          description: data.description,
          body: data.body,
          replaces: data.replaces,
        }
      : null;
  }
  if (data.action === 'proposed') {
    return toNoteProposal(data);
  }
  if (data.action === 'learned') {
    const notes = Array.isArray(data.notes) ? data.notes.flatMap(toLearnedNote) : [];
    return notes.length === 0 ? null : { action: 'learned', notes };
  }
  if (!oneOf(NOTE_ACTIONS)(data.action) || !isString(data.id) || !isMemoryKind(data.kind) || !isString(data.text)) {
    return null;
  }
  const previous = isMemoryNote(data.previous) ? { kind: data.previous.kind, text: data.previous.text } : undefined;
  return {
    action: data.action,
    id: data.id,
    kind: data.kind,
    text: data.text,
    ...(previous === undefined ? {} : { previous }),
  };
}

/**
 * Reads one note of a learning pass's event.
 *
 * @param note The note.
 * @returns The note alone in a list, or nothing for one without an identifier or a text.
 */
function toLearnedNote(note: unknown): LearnedNote[] {
  return isRecord(note) && isString(note.id) && isString(note.text)
    ? [{ id: note.id, topic: isString(note.topic) ? note.topic : '', text: note.text, new: note.new === true }]
    : [];
}

/**
 * Says a learned note as the change its line acts on: a note saved, which Undo forgets and a
 * comment corrects. The event names no kind, and nothing reads this one's: the line heads the note
 * with its topic, and a comment answers with the note's own.
 *
 * @param note The note.
 * @returns The change.
 */
export function learnedChange(note: LearnedNote): MemoryChange {
  return { action: 'saved', id: note.id, kind: 'fact', text: note.text };
}

/**
 * Reads a note the agent proposes.
 *
 * @param data The event's data.
 * @returns The proposal, or `null` for one whose note, or whose `id` or `previous` where present, is
 *   of another shape.
 */
function toNoteProposal(data: Record<string, unknown>): NoteProposal | null {
  if (!isMemoryKind(data.kind) || !isString(data.text)) {
    return null;
  }
  if (data.id === undefined) {
    return { action: 'proposed', kind: data.kind, text: data.text };
  }
  if (!isString(data.id) || (data.previous !== undefined && !isMemoryNote(data.previous))) {
    return null;
  }
  return {
    action: 'proposed',
    kind: data.kind,
    text: data.text,
    id: data.id,
    ...(isMemoryNote(data.previous) ? { previous: { kind: data.previous.kind, text: data.previous.text } } : {}),
  };
}

/**
 * Counts the characters of a text as the database's `char_length` does: one per code point.
 *
 * @param text The text.
 * @returns How many characters it has.
 */
export function characters(text: string): number {
  return Array.from(text).length;
}

/** The notes of one kind, as the tab shows them. */
export interface MemoryGroup {
  /** The kind. */
  kind: MemoryKind;
  /** The group's heading. */
  heading: string;
  /** Its notes, most recently changed first. */
  memories: Memory[];
}

/**
 * Groups the notes that were not learned by kind, in {@link MEMORY_KINDS}' order, each group most
 * recently changed first.
 *
 * @param memories The notes.
 * @returns The groups that hold any.
 */
export function groupMemories(memories: readonly Memory[]): MemoryGroup[] {
  return MEMORY_KINDS.flatMap((kind) => {
    const held = memories.filter((memory) => memory.origin !== 'learned' && memory.kind === kind).sort(newestFirst);
    return held.length === 0 ? [] : [{ kind, heading: GROUP_HEADINGS[kind], memories: held }];
  });
}

/**
 * Orders notes most recently changed first, and by identifier where two changed together.
 *
 * @param a One note.
 * @param b Another.
 * @returns Which comes first, as `Array.sort` reads it.
 */
function newestFirst(a: Memory, b: Memory): number {
  return a.updated_at < b.updated_at ? 1 : a.updated_at > b.updated_at ? -1 : a.id < b.id ? -1 : 1;
}

/** The learned notes of one topic, as the tab shows them. */
export interface LearnedTopic {
  /** The topic, or empty for notes that have none. */
  topic: string;
  /** Its notes, most recently changed first. */
  memories: Memory[];
}

/**
 * Groups the learned notes by topic, however a note capitalizes it: the topics with the most notes
 * first, those as full by their newest note, and the notes without a topic after all of them.
 *
 * @param memories The notes, learned and not.
 * @returns The topics that hold any.
 */
export function learnedTopics(memories: readonly Memory[]): LearnedTopic[] {
  const topics = new Map<string, LearnedTopic>();
  for (const memory of memories.filter((candidate) => candidate.origin === 'learned').sort(newestFirst)) {
    const topic = memory.topic ?? '';
    const held = topics.get(topic.toLowerCase()) ?? { topic, memories: [] };
    topics.set(topic.toLowerCase(), { ...held, memories: [...held.memories, memory] });
  }
  // The map holds the topics by their newest note already, and the sort keeps that order among equals.
  return Array.from(topics.values()).sort(
    (a, b) => Number(a.topic === '') - Number(b.topic === '') || b.memories.length - a.memories.length,
  );
}

/**
 * Sorts skills by name.
 *
 * @param skills The skills.
 * @returns A new list, sorted.
 */
export function sortSkills<T extends SkillSummary>(skills: readonly T[]): T[] {
  return [...skills].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
}

/**
 * Puts a note into a list in place of one with its identifier, or adds it.
 *
 * @param memories The list.
 * @param kept The note.
 * @returns The new list.
 */
export function withMemory(memories: readonly Memory[], kept: Memory): Memory[] {
  return memories.some((memory) => memory.id === kept.id)
    ? memories.map((memory) => (memory.id === kept.id ? kept : memory))
    : [kept, ...memories];
}

/** What undoing a `memory` event asks of the control plane. */
export type MemoryUndo =
  | {
      /** Forget the note the agent saved. */
      type: 'forget';
      /** The note. */
      id: string;
    }
  | {
      /** Change the note the agent updated back to what it was. */
      type: 'restore';
      /** The note. */
      id: string;
      /** Its kind and text before the update. */
      changes: Required<MemoryChanges>;
    }
  | {
      /** Add the note the agent forgot back, under a new identifier. */
      type: 'add';
      /** Its kind and text. */
      note: MemoryNote;
    };

/**
 * Says what undoes a change the agent made.
 *
 * @param data The change.
 * @returns The request, or `null` for an event that cannot be undone here: a skill saved, or an
 *   update or a forget whose event does not carry the note as it was.
 */
export function undoOf(data: MemoryChange): MemoryUndo | null {
  switch (data.action) {
    case 'saved':
      return { type: 'forget', id: data.id };
    case 'updated':
      return data.previous === undefined
        ? null
        : { type: 'restore', id: data.id, changes: { kind: data.previous.kind, text: data.previous.text } };
    case 'forgot':
      return data.previous === undefined ? null : { type: 'add', note: data.previous };
    case 'skill_saved':
    case 'already':
      return null;
  }
}

/** The requests the conversation's memory lines send, which the control plane answers. */
export interface MemoryWrites {
  /** Adds a note: the person's, or the agent's from a project. */
  addMemory(kind: MemoryKind, text: string, source?: MemorySource): Promise<Memory>;
  /** Changes a note. */
  changeMemory(id: string, changes: MemoryChanges): Promise<Memory>;
  /** Forgets a note. */
  forgetMemory(id: string): Promise<void>;
  /** Corrects a note by what the person says of it, and answers the change that made. */
  commentMemory(id: string, comment: string): Promise<MemoryChange>;
  /** Saves a skill. */
  saveSkill(name: string, fields: SkillFields): Promise<Skill>;
}

/**
 * Sends the request that undoes a `memory` event.
 *
 * @param writes What answers it.
 * @param undo The request, from {@link undoOf}.
 * @returns Once it is done; rejects as the request does.
 */
export async function applyUndo(writes: MemoryWrites, undo: MemoryUndo): Promise<void> {
  switch (undo.type) {
    case 'forget':
      await writes.forgetMemory(undo.id);
      return;
    case 'restore':
      await writes.changeMemory(undo.id, undo.changes);
      return;
    case 'add':
      await writes.addMemory(undo.note.kind, undo.note.text);
      return;
  }
}

/**
 * Sends the request that accepts a proposal: a new note added as the agent's, from the project
 * that proposed it; a change made to the note it names; a skill saved as the agent's.
 *
 * @param writes What answers it.
 * @param proposal The proposal.
 * @param projectId The project whose agent proposed it.
 * @returns The change made, as the agent's own `memory` event would say it, so it reads and undoes
 *   the same, or `already` for a note the account held before; rejects as the request does.
 */
export async function acceptProposal(
  writes: MemoryWrites,
  proposal: MemoryProposal,
  projectId: string,
): Promise<MemoryChange> {
  if (proposal.action === 'skill_proposed') {
    const skill = await writes.saveSkill(proposal.name, {
      description: proposal.description,
      body: proposal.body,
      origin: 'agent',
    });
    return { action: 'skill_saved', name: skill.name, description: skill.description };
  }
  if (proposal.id === undefined) {
    const note = await writes.addMemory(proposal.kind, proposal.text, { origin: 'agent', project_id: projectId });
    return { action: note.existing === true ? 'already' : 'saved', id: note.id, kind: note.kind, text: note.text };
  }
  const note = await writes.changeMemory(proposal.id, { kind: proposal.kind, text: proposal.text });
  return {
    action: 'updated',
    id: note.id,
    kind: note.kind,
    text: note.text,
    ...(proposal.previous === undefined ? {} : { previous: proposal.previous }),
  };
}

/**
 * Reads the change a line stands for from what a browser keeps about it: the one that accepting a
 * suggestion made, or that a comment on the note made since the event.
 *
 * @param kept The value kept, or `null` for none.
 * @returns The change, or `null` for none, or for a value this page cannot read, which leaves the
 *   line as the event has it.
 */
export function toKept(kept: string | null): MemoryChange | null {
  if (kept === null) {
    return null;
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(kept);
  } catch {
    return null;
  }
  if (isRecord(parsed) && parsed.action === 'already') {
    return isString(parsed.id) && isMemoryKind(parsed.kind) && isString(parsed.text)
      ? { action: 'already', id: parsed.id, kind: parsed.kind, text: parsed.text }
      : null;
  }
  return toMemoryChange(parsed);
}

/**
 * Reads a change to the account's memory: an event's data, or what a comment on a note answers.
 *
 * @param body The data.
 * @returns The change, or `null` for a proposal or data of another shape.
 */
export function toMemoryChange(body: unknown): MemoryChange | null {
  const data = toMemoryEvent(body);
  return data === null || data.action === 'learned' || isProposal(data) ? null : data;
}

/** What the conversation's small line says of each event, before its detail is opened. */
const LINE_WORDS: Readonly<Record<MemoryEventData['action'], string>> = {
  saved: 'Memory updated',
  updated: 'Memory updated',
  forgot: 'Memory updated',
  already: 'Memory updated',
  skill_saved: 'Skill saved',
  learned: 'Memory updated',
  proposed: 'Memory suggested',
  skill_proposed: 'Skill suggested',
};

/**
 * Says what a `memory` event's line reads.
 *
 * @param data The event's data.
 * @param undone Whether the person undid it.
 * @returns The words.
 */
export function lineWords(data: MemoryEventData, undone: boolean): string {
  return undone ? 'Memory change undone' : LINE_WORDS[data.action];
}

/** A note as a change left it, and as it was where the change replaced or removed it. */
export interface NoteChange {
  /** The note that is now kept, or would be for one suggested; `null` where it is not. */
  now: MemoryNote | null;
  /** The note that no longer stands, or `null` where nothing was replaced or removed. */
  before: MemoryNote | null;
}

/**
 * Says what a change of a note left and what it took away, undone or not.
 *
 * @param data The change, or the note suggested.
 * @param undone Whether the person undid it, which turns the two around.
 * @returns Both sides.
 */
export function noteChange(data: Exclude<MemoryChange, { action: 'skill_saved' }> | NoteProposal, undone: boolean): NoteChange {
  const note = { kind: data.kind, text: data.text };
  const previous = data.action === 'already' ? undefined : data.previous;
  const done =
    data.action === 'forgot' ? { now: null, before: previous ?? note } : { now: note, before: previous ?? null };
  return undone ? { now: done.before, before: done.now } : done;
}
