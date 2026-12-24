/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A card's answer: the state its inputs start with, whether the person has changed it since,
 * what still has to be chosen before it can be locked in, and the answer in words.
 *
 * The answer the agent receives is the card's state, `{id: value}` for a `components` card and
 * whatever the document reported for an `html` one. A person reads it as words: on a locked card
 * as a line per input ({@link summarize}), and in the message that carries it as one sentence
 * ({@link describeAnswer}), which the conversation can send as the message's text beside the
 * value.
 * @module
 */
import { isRecord } from '../../lib/narrow';
import { COMPONENTS } from './registry';
import { flag, holds, idOf, instantOf, readTree, show, text, walk, type UiData, type UiNode, type UiState } from './tree';
import { isEmpty, isLookValue, sameValue } from './values';
import { answerWords } from '../take/take';
import { cardOf } from './unrealTemplates';

/** One input's value, in words. */
export interface AnswerLine {
  /** The input's id. */
  id: string;
  /** What the input is called. */
  label: string;
  /** Its value as a person reads it. */
  words: string;
}

/**
 * The nodes of a tree that answer, by their ids.
 *
 * @param root The card's tree.
 * @returns Each input's node.
 */
export function inputsOf(root: UiNode): Map<string, UiNode> {
  const inputs = new Map<string, UiNode>();
  for (const node of walk(root)) {
    const id = idOf(node);
    if (id !== null && COMPONENTS[node.type].start !== undefined) {
      inputs.set(id, node);
    }
  }
  return inputs;
}

/**
 * Whether a card asks the person anything: it has a way to be answered (a lock-in button or a
 * choice that locks it) and, for a `components` card, an input to answer with.
 *
 * A card that only shows something, such as a delivery beside the voices and pictures made for
 * it, has neither, so it is drawn with no lock-in bar, no line on whether it can be locked in, and
 * no countdown. The control plane refuses a lock-in label over a tree with no input; an event that
 * carries one anyway reads here as showing only.
 *
 * @param given The card, read as it is drawn (a template card as its pick).
 * @returns Whether the card can be answered at all.
 */
export function asksAnything(given: UiData): boolean {
  const ui = cardOf(given);
  if (ui.submit === null && !instantOf(ui)) {
    return false;
  }
  if (ui.kind !== 'components') {
    return true;
  }
  const root = readTree(ui.spec);
  return root !== null && inputsOf(root).size > 0;
}

/**
 * The state a card starts with.
 *
 * @param inputs The card's inputs.
 * @returns Each input's starting value, by id.
 */
export function startState(inputs: ReadonlyMap<string, UiNode>): Record<string, unknown> {
  return Object.fromEntries([...inputs].map(([id, node]) => [id, COMPONENTS[node.type].start?.(node)]));
}

/**
 * An id as the words a person reads: `key_light` as "Key light".
 *
 * @param id The id.
 * @returns The words, the first capitalized, so an input without a label reads like one with.
 */
function asWords(id: string): string {
  const words = id.replaceAll('_', ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/**
 * What each input of a card is called: its own label, else the heading it stands under, else its
 * id as words.
 *
 * A heading is the label of a component the input is inside, such as a `stack` of a paragraph
 * and the slot that records it, where that component holds no other input: the person reads it
 * above the input, so it names the input better than its id ("Calm", not "Para 1"). A heading
 * over several inputs names none of them, so each falls back to its id rather than sharing it.
 *
 * @param root The card's tree.
 * @returns Each input's name, by its id.
 */
export function inputNames(root: UiNode): Map<string, string> {
  const names = new Map<string, string>();
  const isInput = (node: UiNode): boolean => idOf(node) !== null && COMPONENTS[node.type].start !== undefined;
  const visit = (node: UiNode, heading: string | null): void => {
    const id = idOf(node);
    if (id !== null && isInput(node)) {
      names.set(id, text(node, 'label') ?? heading ?? asWords(id));
      return;
    }
    const own = text(node, 'label');
    const next = own === null ? heading : walk(node).filter(isInput).length === 1 ? own : null;
    for (const child of node.children) {
      visit(child, next);
    }
  };
  visit(root, null);
  return names;
}

/**
 * What an input is called ({@link inputNames}).
 *
 * @param names Each input's name, by its id.
 * @param id The input's id.
 * @returns The name.
 */
function nameOf(names: ReadonlyMap<string, string>, id: string): string {
  return names.get(id) ?? asWords(id);
}

/**
 * One input's value in words.
 *
 * @param node The input.
 * @param value Its value.
 * @returns The words, by the component's own reading of its value where it has one.
 */
export function wordsOf(node: UiNode, value: unknown): string {
  return COMPONENTS[node.type].words?.(node, value) ?? show(value);
}

/**
 * Whether a card's values differ from the ones it opened with.
 *
 * @param inputs The card's inputs.
 * @param state The card's values.
 * @param opened The state the card started with.
 * @returns `true` once any input holds something else.
 */
export function changed(inputs: ReadonlyMap<string, UiNode>, state: UiState, opened: UiState): boolean {
  return [...inputs.keys()].some((id) => !sameValue(state[id], opened[id]));
}

/**
 * The inputs in view: those whose own condition holds, and that of everything they are inside.
 *
 * @param root The card's tree.
 * @param state The card's values.
 * @returns The ids of the inputs the person can see.
 */
function inView(root: UiNode, state: UiState): Set<string> {
  const seen = new Set<string>();
  const visit = (node: UiNode): void => {
    if (!holds(node, state)) {
      return;
    }
    const id = idOf(node);
    if (id !== null) {
      seen.add(id);
    }
    node.children.forEach(visit);
  };
  visit(root);
  return seen;
}

/**
 * The first thing that still has to be chosen before a card can be locked in.
 *
 * @param root The card's tree.
 * @param inputs The card's inputs.
 * @param state The card's values.
 * @returns The name of the first required input in view that holds nothing, or `null`.
 */
export function missing(root: UiNode, inputs: ReadonlyMap<string, UiNode>, state: UiState): string | null {
  const seen = inView(root, state);
  const names = inputNames(root);
  for (const [id, node] of inputs) {
    if (flag(node, 'required') && seen.has(id) && isEmpty(state[id])) {
      return nameOf(names, id);
    }
  }
  return null;
}

/**
 * A card's answer as a line per input the person was shown.
 *
 * An input whose condition did not hold was never in view, so its value is no part of what the
 * person answered, though the card's state still carries it for the agent.
 *
 * @param root The card's tree.
 * @param inputs The card's inputs.
 * @param state The values locked in.
 * @returns The lines, in the order of the card.
 */
export function summarize(root: UiNode, inputs: ReadonlyMap<string, UiNode>, state: UiState): AnswerLine[] {
  const seen = inView(root, state);
  const names = inputNames(root);
  return [...inputs]
    .filter(([id]) => seen.has(id))
    .map(([id, node]) => ({ id, label: nameOf(names, id), words: wordsOf(node, state[id]) }));
}

/**
 * A value of an `html` card as lines: an object's fields each a line, anything else one line.
 *
 * @param value What the document reported.
 * @returns The lines.
 */
export function summarizeValue(value: unknown): AnswerLine[] {
  if (isRecord(value)) {
    return Object.entries(value).map(([key, field]) => ({
      id: key,
      label: asWords(key),
      words: isRecord(field) || (Array.isArray(field) && field.some(isRecord)) ? JSON.stringify(field) : show(field),
    }));
  }
  return value === null || value === undefined ? [] : [{ id: 'value', label: 'Answer', words: show(value) }];
}

/**
 * A locked-in card as one sentence, for the message that carries its answer.
 *
 * An instant card is a question answered by one press, so its sentence is the choice alone, as
 * the person would have said it; naming the card and its input would repeat the question above.
 * A look's words name its own parts, so they are not named again by the input they were picked on.
 *
 * @param given The card, read as it is drawn (a template card as its pick).
 * @param value What was locked in.
 * @returns Words such as "Locked in The look of shot 3: Warmth 20, Grain 12.", or "Film & TV." for
 *   an instant card.
 */
export function describeAnswer(given: UiData, value: unknown): string {
  if (given.kind === 'take') {
    return answerWords(given.title, value);
  }
  const ui = cardOf(given);
  const root = ui.kind === 'components' ? readTree(ui.spec) : null;
  const lines =
    root !== null && isRecord(value) ? summarize(root, inputsOf(root), value) : summarizeValue(value);
  const only = lines.length === 1 ? lines[0] : undefined;
  if (instantOf(ui) && only !== undefined) {
    return `${only.words}.`;
  }
  const said = lines
    .map((line) => (isRecord(value) && isLookValue(value[line.id]) ? line.words : `${line.label} ${line.words}`))
    .join(', ');
  return said === '' ? `Locked in ${ui.title}.` : `Locked in ${ui.title}${ui.title.endsWith('?') ? '' : ':'} ${said}.`;
}
