/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Agent view works out before it draws: the shapes of what the control plane says of the
 * agent (`moody/control/workings.py`), their guards, and how the operator's settings are changed.
 *
 * The settings are one document that holds only what differs from what the deployment ships
 * (`moody/control/controls.py`), so putting a control back where it shipped takes it out of the
 * document ({@link withEntry}, {@link withValue}), and two documents are the same where their
 * {@link changesBetween} is empty. The control plane checks every value again as it is saved.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from '../lib/narrow';

/** What a dial holds. */
export type DialValue = string | number | boolean;

/** One value of how a turn runs, with what it takes to draw it. */
export interface Dial {
  /** Its name in the document. */
  id: string;
  /** The heading it goes under. */
  group: string;
  /** What it is called. */
  label: string;
  /** What moving it does. */
  help: string;
  /** How it is drawn. */
  kind: 'number' | 'choice' | 'switch';
  /** The value the deployment ships with. */
  shipped: DialValue;
  /** A number's least. */
  least: number;
  /** A number's most. */
  most: number;
  /** A number's step. */
  step: number;
  /** What a number counts, or empty. */
  unit: string;
  /** What a choice offers. */
  choices: { value: string; label: string }[];
}

/** One step code holds the agent to. */
export interface Rule {
  /** Its name in the document. */
  id: string;
  /** What it is called. */
  label: string;
  /** What it does while it is on. */
  help: string;
  /** What changes where it is off. */
  off: string;
}

/** A tool as the deployment has it. */
export interface AgentTool {
  /** The name the model calls. */
  name: string;
  /** What the model is told it does. */
  description: string;
  /** The kind of work the page shows for it. */
  activity: string;
  /** About how many tokens its definition takes of a request. */
  tokens: number;
  /** Whether it only reads. */
  reads: boolean;
  /** Whether the person always approves it, which nothing here changes. */
  approval: boolean;
  /** Whether the operator may have the person approve it. */
  askable: boolean;
  /** Whether a request carries it as shipped where the rest are searched for. */
  core: boolean;
  /** Calls in the period. */
  uses: number;
}

/** A skill as the deployment has it. */
export interface AgentSkill {
  /** Its name. */
  name: string;
  /** When to use it, which is what the model picks it by. */
  description: string;
  /** The kinds of project it is offered to. */
  disciplines: string[];
  /** About how many tokens it takes once opened. */
  tokens: number;
  /** The repository it was taken from, or empty for Moody's own. */
  source: string;
  /** Times it was opened in the period. */
  uses: number;
}

/** A subagent as the deployment has it. */
export interface AgentHelper {
  /** Its id. */
  name: string;
  /** What the person sees it called. */
  title: string;
  /** What the agent hands it. */
  description: string;
  /** The model tier it runs on. */
  model: string;
  /** The kinds of project it is offered to. */
  disciplines: string[];
  /** Its tools, or patterns over them. */
  tools: string[];
  /** The skills it reads. */
  skills: string[];
  /** Whether it drives one engine. */
  engine: boolean;
  /** Times it was sent to work in the period. */
  uses: number;
}

/** A way of making something, as far as this view reads it. */
export interface AgentWay {
  /** Its id. */
  id: string;
  /** What it is called. */
  name: string;
  /** The heading it goes under. */
  group: string;
  /** What it makes. */
  what: string;
  /** What to use it for. */
  good_for: string;
  /** The skill that holds it. */
  skill: string;
  /** The models it makes with. */
  models: string[];
}

/** What the operator set of one tool, skill, subagent, or way: only what differs from the deployment's. */
export interface Entry {
  /** `false` where it is switched off. */
  on?: boolean;
  /** Whether a request carries a tool or leaves it to be searched for. */
  loading?: string;
  /** Whether the person approves each call of a tool. */
  ask?: boolean;
  /** Words added under a tool's description. */
  note?: string;
  /** Where a skill stands among the others. */
  priority?: number;
  /** When to use a skill, over its own words. */
  when?: string;
  /** The kinds of project a skill is offered to. */
  disciplines?: string[];
  /** A subagent's model tier. */
  model?: string;
  /** What a way's score is multiplied by. */
  weight?: number;
}

/** The parts of a document that hold entries by name. */
export const PARTS = ['tools', 'skills', 'agents', 'approaches'] as const;

/** One of those parts. */
export type Part = (typeof PARTS)[number];

/** The operator's settings. */
export type Controls = Partial<Record<Part, Record<string, Entry>>> & {
  /** The dials that were moved, by name. */
  dials?: Record<string, DialValue>;
  /** The rules that were switched off, by name. */
  rules?: Record<string, boolean>;
  /** The operator's own words, which close the prompt. */
  house_rules?: string;
};

/** One saved version. */
export interface Version {
  /** Its id, larger for a newer one. */
  id: number;
  /** What the operator said of it. */
  note: string;
  /** When it was saved. */
  created_at: string;
}

/** A saved version with its document. */
export interface PastVersion extends Version {
  /** What it set. */
  controls: Controls;
}

/** The settings in use. */
export interface StoredControls {
  /** The document. */
  controls: Controls;
  /** Which version it is, or `null` where nothing was ever saved. */
  version: Version | null;
  /** Whether the database can keep any: its migration has run. */
  ready: boolean;
}

/** `GET /v1/admin/agent`: everything the agent has as shipped, and the settings in use. */
export interface Workings extends StoredControls {
  /** How a turn runs. */
  dials: Dial[];
  /** What code holds the agent to. */
  rules: Rule[];
  /** Where each control starts and ends. */
  bounds: {
    /** A skill's priority as shipped. */
    priority: number;
    /** The highest priority. */
    priority_most: number;
    /** A way's weight as shipped. */
    weight: number;
    /** The highest weight. */
    weight_most: number;
    /** The most characters of the house rules. */
    house_rules: number;
    /** The most characters of when to use a skill. */
    when: number;
    /** The most characters of a tool's note. */
    note: number;
    /** The model tiers, the agent's own first. */
    tiers: string[];
    /** What stands for every kind of project. */
    every_discipline: string;
  };
  /** The kinds of project. */
  disciplines: { id: string; name: string }[];
  /** Its tools. */
  tools: AgentTool[];
  /** Its skills, in the order they are offered. */
  skills: AgentSkill[];
  /** Its subagents. */
  agents: AgentHelper[];
  /** Its ways of making. */
  approaches: AgentWay[];
  /** What the uses are counted over. */
  used: { days: number; turns: number };
}

/** What code decides for a tried request. */
export interface Preview {
  /** The ways nearest the words, best first. */
  ways: { id: string; name: string; group: string; skill: string; base: number; weight: number; score: number }[];
  /** The least score at which one is the answer. */
  fits: number;
  /** The way picked, or `null` where none is sure enough. */
  picked: string | null;
  /** The skills offered, in order. */
  skills: { name: string; priority: number }[];
  /** The subagents offered. */
  agents: string[];
  /** The tools the first request carries. */
  carried: string[];
  /** The tools left to be searched for. */
  searched: string[];
  /** The system prompt. */
  prompt: string;
  /** About how large the prompt and the tools' definitions are. */
  tokens: { prompt: number; tools: number };
  /** The model that would be asked and about what that costs in US dollars, or `null` where there is none. */
  asks: { model: string; usd: number } | null;
}

/** The model's own first step for a tried request, none of which was run. */
export interface FirstStep {
  /** The model that answered. */
  model: string;
  /** What it called. */
  calls: { tool: string; arguments: Record<string, unknown> }[];
  /** What it wrote. */
  words: string;
  /** What the request read and wrote. */
  tokens: { input: number; output: number };
  /** What it cost, in US dollars. */
  cost_usd: number;
}

const isTexts = arrayOf(isString);
const isOptional =
  <T>(guard: Guard<T>) =>
  (value: unknown): boolean =>
    value === undefined || guard(value);

/** Checks a value into a {@link DialValue}. */
const isDialValue: Guard<DialValue> = (value): value is DialValue =>
  isString(value) || isNumber(value) || isBoolean(value);

/** Checks a value into a {@link Dial}. */
const isDial: Guard<Dial> = (value): value is Dial =>
  isRecord(value) &&
  ['id', 'group', 'label', 'help', 'unit'].every((name) => isString(value[name])) &&
  ['number', 'choice', 'switch'].some((kind) => kind === value.kind) &&
  isDialValue(value.shipped) &&
  ['least', 'most', 'step'].every((name) => isNumber(value[name])) &&
  arrayOf((one: unknown): one is { value: string; label: string } => isRecord(one) && isString(one.value) && isString(one.label))(
    value.choices,
  );

/** Checks a value into a {@link Rule}. */
const isRule: Guard<Rule> = (value): value is Rule =>
  isRecord(value) && ['id', 'label', 'help', 'off'].every((name) => isString(value[name]));

/** Checks a value into an {@link AgentTool}. */
const isTool: Guard<AgentTool> = (value): value is AgentTool =>
  isRecord(value) &&
  ['name', 'description', 'activity'].every((name) => isString(value[name])) &&
  ['tokens', 'uses'].every((name) => isNumber(value[name])) &&
  ['reads', 'approval', 'askable', 'core'].every((name) => isBoolean(value[name]));

/** Checks a value into an {@link AgentSkill}. */
const isSkill: Guard<AgentSkill> = (value): value is AgentSkill =>
  isRecord(value) &&
  ['name', 'description', 'source'].every((name) => isString(value[name])) &&
  ['tokens', 'uses'].every((name) => isNumber(value[name])) &&
  isTexts(value.disciplines);

/** Checks a value into an {@link AgentHelper}. */
const isHelper: Guard<AgentHelper> = (value): value is AgentHelper =>
  isRecord(value) &&
  ['name', 'title', 'description', 'model'].every((name) => isString(value[name])) &&
  ['disciplines', 'tools', 'skills'].every((name) => isTexts(value[name])) &&
  isBoolean(value.engine) &&
  isNumber(value.uses);

/** Checks a value into an {@link AgentWay}. */
const isWay: Guard<AgentWay> = (value): value is AgentWay =>
  isRecord(value) &&
  ['id', 'name', 'group', 'what', 'good_for', 'skill'].every((name) => isString(value[name])) &&
  isTexts(value.models);

/** Checks a value into an {@link Entry}. */
const isEntry: Guard<Entry> = (value): value is Entry =>
  isRecord(value) &&
  [value.on, value.ask].every(isOptional(isBoolean)) &&
  [value.loading, value.note, value.when, value.model].every(isOptional(isString)) &&
  [value.priority, value.weight].every(isOptional(isNumber)) &&
  isOptional(isTexts)(value.disciplines);

/**
 * Makes a guard of an object whose every value passes another.
 *
 * @param guard What each value is.
 * @returns The guard.
 */
const isEach =
  <T>(guard: Guard<T>): Guard<Record<string, T>> =>
  (value): value is Record<string, T> =>
    isRecord(value) && Object.values(value).every(guard);

/** Checks a value into {@link Controls}. */
export const isControls: Guard<Controls> = (value): value is Controls =>
  isRecord(value) &&
  isOptional(isEach(isDialValue))(value.dials) &&
  isOptional(isEach(isBoolean))(value.rules) &&
  isOptional(isString)(value.house_rules) &&
  PARTS.every((part) => isOptional(isEach(isEntry))(value[part]));

/** Checks a value into a {@link Version}. */
const isVersion: Guard<Version> = (value): value is Version =>
  isRecord(value) && isNumber(value.id) && isString(value.note) && isString(value.created_at);

/** Checks a value into {@link StoredControls}. */
export const isStoredControls: Guard<StoredControls> = (value): value is StoredControls =>
  isRecord(value) && isControls(value.controls) && nullable(isVersion)(value.version) && isBoolean(value.ready);

/** Checks a value into a list of {@link PastVersion}. */
export const isHistory: Guard<{ versions: PastVersion[] }> = (value): value is { versions: PastVersion[] } =>
  isRecord(value) &&
  arrayOf((one: unknown): one is PastVersion => isRecord(one) && isControls(one.controls) && isVersion(one))(value.versions);

/** Checks a value into {@link Workings}. */
export const isWorkings: Guard<Workings> = (value): value is Workings => {
  if (!isRecord(value) || !isStoredControls(value)) {
    return false;
  }
  const all: Record<string, unknown> = value;
  const { bounds, used } = all;
  return (
    isRecord(bounds) &&
    ['priority', 'priority_most', 'weight', 'weight_most', 'house_rules', 'when', 'note'].every((name) =>
      isNumber(bounds[name]),
    ) &&
    isTexts(bounds.tiers) &&
    isString(bounds.every_discipline) &&
    isRecord(used) &&
    isNumber(used.days) &&
    isNumber(used.turns) &&
    arrayOf(isDial)(all.dials) &&
    arrayOf(isRule)(all.rules) &&
    arrayOf((one: unknown): one is { id: string; name: string } => isRecord(one) && isString(one.id) && isString(one.name))(
      all.disciplines,
    ) &&
    arrayOf(isTool)(all.tools) &&
    arrayOf(isSkill)(all.skills) &&
    arrayOf(isHelper)(all.agents) &&
    arrayOf(isWay)(all.approaches)
  );
};

/** Checks a value into a {@link Preview}. */
export const isPreview: Guard<Preview> = (value): value is Preview =>
  isRecord(value) &&
  arrayOf(
    (one: unknown): one is Preview['ways'][number] =>
      isRecord(one) &&
      ['id', 'name', 'group', 'skill'].every((name) => isString(one[name])) &&
      ['base', 'weight', 'score'].every((name) => isNumber(one[name])),
  )(value.ways) &&
  isNumber(value.fits) &&
  nullable(isString)(value.picked) &&
  arrayOf(
    (one: unknown): one is Preview['skills'][number] => isRecord(one) && isString(one.name) && isNumber(one.priority),
  )(value.skills) &&
  ['agents', 'carried', 'searched'].every((name) => isTexts(value[name])) &&
  isString(value.prompt) &&
  isRecord(value.tokens) &&
  isNumber(value.tokens.prompt) &&
  isNumber(value.tokens.tools) &&
  (value.asks === null || (isRecord(value.asks) && isString(value.asks.model) && isNumber(value.asks.usd)));

/** Checks a value into a {@link FirstStep}. */
export const isFirstStep: Guard<FirstStep> = (value): value is FirstStep =>
  isRecord(value) &&
  isString(value.model) &&
  isString(value.words) &&
  isNumber(value.cost_usd) &&
  isRecord(value.tokens) &&
  isNumber(value.tokens.input) &&
  isNumber(value.tokens.output) &&
  arrayOf(
    (one: unknown): one is FirstStep['calls'][number] => isRecord(one) && isString(one.tool) && isRecord(one.arguments),
  )(value.calls);

/**
 * Leaves the fields of an object that hold something.
 *
 * @param record The object.
 * @returns A copy without the fields that are `undefined`.
 */
function held<T>(record: Record<string, T | undefined>): Record<string, T> {
  return Object.fromEntries(Object.entries(record).filter((pair): pair is [string, T] => pair[1] !== undefined));
}

/**
 * Changes what a document sets of one tool, skill, subagent, or way.
 *
 * @param controls The document.
 * @param part Which part it is in.
 * @param name Its name.
 * @param change The fields to set; `undefined` puts one back as shipped.
 * @returns The changed document, without the entry, or the part, where nothing is set in it any more.
 */
export function withEntry(controls: Controls, part: Part, name: string, change: Entry): Controls {
  const entry: Entry = held<unknown>({ ...controls[part]?.[name], ...change });
  const entries = held({ ...controls[part], [name]: Object.keys(entry).length > 0 ? entry : undefined });
  return tidied({ ...controls, [part]: entries });
}

/**
 * Moves a dial or switches a rule.
 *
 * @param controls The document.
 * @param part Which of the two.
 * @param id The dial or the rule.
 * @param value The value, or `undefined` to put it back as shipped.
 * @returns The changed document.
 */
export function withValue(controls: Controls, part: 'dials' | 'rules', id: string, value: DialValue | undefined): Controls {
  if (part === 'dials') {
    return tidied({ ...controls, dials: held({ ...controls.dials, [id]: value }) });
  }
  return tidied({ ...controls, rules: held({ ...controls.rules, [id]: value === false ? false : undefined }) });
}

/**
 * Writes the operator's own words.
 *
 * @param controls The document.
 * @param text The words, empty for none.
 * @returns The changed document.
 */
export function withHouseRules(controls: Controls, text: string): Controls {
  return tidied({ ...controls, house_rules: text });
}

/**
 * Leaves out the parts of a document that say nothing.
 *
 * @param controls The document.
 * @returns It without them.
 */
function tidied(controls: Controls): Controls {
  const says = (value: unknown): boolean => (isRecord(value) ? Object.keys(value).length > 0 : Boolean(value));
  return Object.fromEntries(Object.entries(controls).filter(([, value]) => says(value)));
}

/** The words a change is told in, for each field of an entry. */
const FIELD_NAMES: Record<keyof Entry, string> = {
  on: 'on',
  loading: 'loading',
  ask: 'ask first',
  note: 'note',
  priority: 'priority',
  when: 'when to use it',
  disciplines: 'kinds of project',
  model: 'model',
  weight: 'weight',
};

/** The fields of an {@link Entry}, in the order a change tells them. */
const FIELDS = ['on', 'priority', 'weight', 'model', 'loading', 'ask', 'note', 'when', 'disciplines'] as const;

/**
 * Words a value of a setting.
 *
 * @param value The value, `undefined` as shipped.
 * @returns Such as `off`, `80`, `as shipped`, or `changed` for a text.
 */
function worded(value: unknown): string {
  if (value === undefined) {
    return 'as shipped';
  }
  if (typeof value === 'boolean') {
    return value ? 'on' : 'off';
  }
  return typeof value === 'number' || (typeof value === 'string' && value.length <= 24) ? value.toLocaleString('en-US') : 'changed';
}

/** One difference between two documents. */
export interface Change {
  /** What it is of, unique among a document's changes. */
  key: string;
  /** What it is, in words. */
  text: string;
}

/**
 * Tells what differs between two documents.
 *
 * @param before The one changed from.
 * @param after The one changed to.
 * @param workings What the agent has, for the names of dials and rules.
 * @returns Each difference, in words.
 */
export function changesBetween(before: Controls, after: Controls, workings: Pick<Workings, 'dials' | 'rules'>): Change[] {
  const changes: Change[] = [];
  const note = (key: string, label: string, from: unknown, to: unknown): void => {
    if (JSON.stringify(from) !== JSON.stringify(to)) {
      changes.push({ key, text: `${label}: ${worded(from)} → ${worded(to)}` });
    }
  };
  for (const { id, label, choices } of workings.dials) {
    const named = (value: DialValue | undefined): DialValue | undefined =>
      choices.find((choice) => choice.value === value)?.label ?? value;
    note(`dials.${id}`, label, named(before.dials?.[id]), named(after.dials?.[id]));
  }
  for (const { id, label } of workings.rules) {
    note(`rules.${id}`, label, before.rules?.[id], after.rules?.[id]);
  }
  for (const part of PARTS) {
    const names = new Set([...Object.keys(before[part] ?? {}), ...Object.keys(after[part] ?? {})]);
    for (const name of [...names].sort()) {
      for (const field of FIELDS) {
        const label = field === 'on' ? name : `${name}, ${FIELD_NAMES[field]}`;
        note(`${part}.${name}.${field}`, label, before[part]?.[name]?.[field], after[part]?.[name]?.[field]);
      }
    }
  }
  if ((before.house_rules ?? '') !== (after.house_rules ?? '')) {
    changes.push({ key: 'house_rules', text: `House rules: ${after.house_rules ? 'changed' : 'cleared'}` });
  }
  return changes;
}

/**
 * Puts skills in the order the agent is offered them.
 *
 * @param skills The skills, in shipped order.
 * @param controls The settings whose priorities count.
 * @param shipped The priority of one nobody ranked.
 * @returns The highest priority first, in shipped order among equals.
 */
export function byPriority(skills: AgentSkill[], controls: Controls, shipped: number): AgentSkill[] {
  const priority = (skill: AgentSkill): number => controls.skills?.[skill.name]?.priority ?? shipped;
  return skills.toSorted((one, other) => priority(other) - priority(one));
}

/**
 * Whether a skill or a subagent is offered to a kind of project.
 *
 * @param disciplines The kinds it names.
 * @param discipline The kind, or empty for any.
 * @param every What stands for every kind.
 * @returns `true` where it is.
 */
export function offeredTo(disciplines: string[], discipline: string, every: string): boolean {
  return discipline === '' || disciplines.includes(discipline) || disciplines.includes(every);
}

/** The parts of the Agent view, in the order of their tabs. */
export const AGENT_TABS = ['decides', 'skills', 'tools', 'helpers', 'ways', 'behavior', 'try', 'history'] as const;

/** One part of the view. */
export type AgentTab = (typeof AGENT_TABS)[number];

/**
 * Whether the tools a request does not carry are searched for, under some settings.
 *
 * @param workings What the agent has.
 * @param controls The settings.
 * @returns `true` where they are, `false` where every request carries them all.
 */
export function searchesTools(workings: Pick<Workings, 'dials'>, controls: Controls): boolean {
  const shipped = workings.dials.find((dial) => dial.id === 'tool_loading')?.shipped;
  return (controls.dials?.tool_loading ?? shipped) === 'on_demand';
}

/**
 * Whether every typed word is somewhere in some texts.
 *
 * @param query What was typed.
 * @param texts The texts.
 * @returns `true` where nothing was typed.
 */
export function found(query: string, ...texts: string[]): boolean {
  const all = texts.join(' ').toLowerCase();
  return query
    .toLowerCase()
    .split(/\s+/)
    .every((word) => all.includes(word));
}

/**
 * About how many tokens of tool definitions the first request of a turn carries.
 *
 * @param tools The tools.
 * @param controls The settings.
 * @param onDemand Whether the rest are searched for.
 * @returns The sum over those carried.
 */
export function carriedTokens(tools: AgentTool[], controls: Controls, onDemand: boolean): number {
  return tools
    .filter((tool) => controls.tools?.[tool.name]?.on !== false)
    .filter((tool) => !onDemand || (controls.tools?.[tool.name]?.loading ?? (tool.core ? 'always' : 'searched')) === 'always')
    .reduce((sum, tool) => sum + tool.tokens, 0);
}
