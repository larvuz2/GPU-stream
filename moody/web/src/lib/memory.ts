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
 * notes of one fact each, which the agent saves as it works or the person adds; and its skills,
 * procedures of a name, a description, and a body, which the agent offers beside the deployed ones.
 * `GET /v1/memory` reads all of it at once ({@link AccountMemory}) with the bounds the control plane
 * holds it to (`limits`), which the tab counts against rather than constants of its own, and with
 * `migrated`, false where the control plane's database does not have the tables yet. A control
 * plane from before the feature answers that route with 404, a project without `memory`, and no
 * `memory` events: the tab then says memory is not available, and nothing else changes.
 *
 * Every write the agent makes is a `memory` event in the project's log ({@link MemoryEventData}),
 * which the chat shows as a chip the person can undo. An undo is the request that puts the account
 * back as the event found it ({@link undoOf}): a note saved is forgotten, a note updated is changed
 * back to the `previous` the event carries, and a note forgotten is added again from it, under a
 * new identifier. A skill saved has no undo here, since the event does not carry the skill it may
 * have replaced; the chip opens the Memory tab, where it can be edited or deleted.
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

/** Who wrote a memory or a skill: the agent, as it worked, or the person, in Settings. */
const MEMORY_ORIGINS = ['agent', 'person'] as const;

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
  /** When it was saved, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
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
export type MemoryEventData =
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
    };

/** What the agent asks to remember, which an approval of `memory_save` may carry. */
export type MemoryProposal = MemoryNote;

/** The skill the agent asks to save, which an approval of `skill_save` may carry. */
export interface SkillProposal {
  /** Its name. */
  name: string;
  /** Its description. */
  description: string;
  /** Its body. */
  body: string;
}

/**
 * What a skill's name may be: a lowercase letter, then 1 to 39 lowercase letters, digits, and
 * hyphens. The control plane refuses any other with 400, and a deployed skill's name with 409.
 */
export const SKILL_NAME = /^[a-z][a-z0-9-]{1,39}$/;

/** {@link SKILL_NAME} in words, as the editor says it before the control plane is asked. */
export const SKILL_NAME_RULE =
  'A name starts with a lowercase letter and has only lowercase letters, digits, and hyphens, 2 to 40 in all.';

/** How each kind of note is named on its own, in the add form and on a chip. */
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
  isString(value.created_at) &&
  isString(value.updated_at);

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
 * Reads what an approval of `memory_save` or `skill_save` proposes, where it says.
 *
 * @param tool The tool that waits.
 * @param memory The approval's `memory` field.
 * @param skill The approval's `skill` field.
 * @returns The note or the skill, or `null` where the approval carries none of its shape.
 */
export function toProposal(
  tool: string,
  memory: unknown,
  skill: unknown,
): { memory: MemoryProposal } | { skill: SkillProposal } | null {
  if (tool === 'memory_save' && isMemoryNote(memory)) {
    return { memory: { kind: memory.kind, text: memory.text } };
  }
  if (tool === 'skill_save' && isRecord(skill) && isString(skill.name) && isString(skill.description) && isString(skill.body)) {
    return { skill: { name: skill.name, description: skill.description, body: skill.body } };
  }
  return null;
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
 * Groups notes by kind, in {@link MEMORY_KINDS}' order, each group most recently changed first.
 *
 * @param memories The notes.
 * @returns The groups that hold any.
 */
export function groupMemories(memories: readonly Memory[]): MemoryGroup[] {
  return MEMORY_KINDS.flatMap((kind) => {
    const held = memories
      .filter((memory) => memory.kind === kind)
      .sort((a, b) => (a.updated_at < b.updated_at ? 1 : a.updated_at > b.updated_at ? -1 : a.id < b.id ? -1 : 1));
    return held.length === 0 ? [] : [{ kind, heading: GROUP_HEADINGS[kind], memories: held }];
  });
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
 * Says what undoes a `memory` event.
 *
 * @param data The event's data.
 * @returns The request, or `null` for an event that cannot be undone here: a skill saved, or an
 *   update or a forget whose event does not carry the note as it was.
 */
export function undoOf(data: MemoryEventData): MemoryUndo | null {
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
      return null;
  }
}

/** The requests an undo is made of, which the control plane answers. */
export interface MemoryWrites {
  /** Adds a note of the person's. */
  addMemory(kind: MemoryKind, text: string): Promise<Memory>;
  /** Changes a note. */
  changeMemory(id: string, changes: MemoryChanges): Promise<Memory>;
  /** Forgets a note. */
  forgetMemory(id: string): Promise<void>;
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

/** How a chip says what the agent did, before the note or skill it names. */
const CHIP_WORDS: Readonly<Record<MemoryEventData['action'], string>> = {
  saved: 'Remembered',
  updated: 'Updated memory',
  forgot: 'Forgot',
  skill_saved: 'Saved skill',
};

/** How a chip says an undo was made. */
const UNDONE_WORDS: Readonly<Record<NoteAction, string>> = {
  saved: 'No longer remembered',
  updated: 'Changed back',
  forgot: 'Remembered again',
};

/**
 * Says what a `memory` event did, as its chip reads.
 *
 * @param data The event's data.
 * @param undone Whether the person undid it.
 * @returns The chip's words and what they name: the note's text as the change left it, or as it
 *   stood before for a note forgotten and for an update undone; or the skill's name.
 */
export function chipWords(data: MemoryEventData, undone: boolean): { lead: string; subject: string } {
  if (data.action === 'skill_saved') {
    return { lead: CHIP_WORDS.skill_saved, subject: data.name };
  }
  const before = data.action === 'forgot' || (data.action === 'updated' && undone);
  const subject = before ? (data.previous?.text ?? data.text) : data.text;
  return { lead: undone ? UNDONE_WORDS[data.action] : CHIP_WORDS[data.action], subject };
}
