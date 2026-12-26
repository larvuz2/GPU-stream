/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The parts of a game that are screen rather than world, drawn over the canvas so that every game
 * gets them in one look, on a phone and a desktop: named numbers with bars (`game.stat`), buttons
 * (`game.button`), a dialog with choices, which the start screen, a pause, and a level's end are
 * (`game.dialog`), the won and lost screens with a play-again button (`game.win`, `game.lose`), and
 * the gauge of `meter.ts`.
 *
 * The stats, the goal's score, and the scripts' lines share one row along the top ({@link topBar}),
 * and the gauges, the scripts' buttons, and the line of controls one stack along the bottom
 * ({@link bottomBar}); both wrap, so none covers another on a narrow screen, and a flat view keeps
 * clear of both.
 *
 * Everything a script put up is recorded under its name, so stopping the script takes it away. A
 * dialog or an end screen holds the game still ({@link Screen.blocked}) until it is answered.
 * @module
 */
import type { Meter } from './meter';

/** The look of every piece. */
export const UI_STYLE = `
.top { position: fixed; left: calc(env(safe-area-inset-left) + 12px); right: calc(env(safe-area-inset-right) + 12px); top: calc(env(safe-area-inset-top) + 12px);
  display: flex; flex-wrap: wrap; align-items: flex-start; column-gap: 8px; pointer-events: none; }
.top > * { margin-bottom: 8px; }
.top > :empty { display: none; }
.stats { order: 1; display: flex; flex-wrap: wrap; gap: 8px; max-width: 100%; font: 700 15px/1.2 system-ui, -apple-system, 'Segoe UI', sans-serif; color: #fff; }
.stat { min-width: 64px; padding: 6px 12px; border-radius: 12px; background: rgba(20, 24, 32, 0.66); font-variant-numeric: tabular-nums; }
.stat b { font-size: 19px; margin-left: 6px; }
.stat i { display: block; height: 7px; margin-top: 5px; border-radius: 4px; background: rgba(255, 255, 255, 0.22); overflow: hidden; }
.stat i span { display: block; height: 100%; border-radius: 4px; }
.bottom { position: fixed; left: calc(env(safe-area-inset-left) + 12px); right: calc(env(safe-area-inset-right) + 12px); bottom: calc(env(safe-area-inset-bottom) + 14px);
  display: flex; flex-direction: column; align-items: center; pointer-events: none; }
.bottom > * { margin-top: 8px; max-width: 100%; }
.bottom > :empty { display: none; }
.buttons { order: 2; display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; pointer-events: auto; }
.ui-button { min-width: 72px; min-height: 48px; padding: 10px 18px; border: 0; border-radius: 14px; background: #ffd23f; color: #231c05; cursor: pointer;
  font: 800 16px/1.1 system-ui, -apple-system, 'Segoe UI', sans-serif; box-shadow: 0 4px 0 #b8900f, 0 8px 18px rgba(0, 0, 0, 0.3); touch-action: manipulation; }
.ui-button:active { transform: translateY(3px); box-shadow: 0 1px 0 #b8900f; }
.dialog { position: fixed; inset: 0; z-index: 5; display: flex; align-items: center; justify-content: center; padding: 20px; background: rgba(8, 12, 22, 0.55);
  font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; }
.dialog > div { max-width: min(440px, 100%); max-height: 100%; overflow: auto; padding: 24px 28px; border-radius: 22px; background: #fffaf0; color: #221c10;
  text-align: center; box-shadow: 0 18px 60px rgba(0, 0, 0, 0.5); }
.dialog h2 { margin: 0 0 8px; font-size: 30px; }
.dialog p { margin: 0 0 18px; font-size: 16px; line-height: 1.45; white-space: pre-line; }
.dialog nav { display: flex; flex-wrap: wrap; justify-content: center; gap: 12px; }
.meters { order: 1; width: min(360px, 100%); display: flex; flex-direction: column; gap: 10px;
  font: 800 15px system-ui, -apple-system, 'Segoe UI', sans-serif; color: #fff; text-align: center; text-shadow: 0 1px 4px #000; }
.meter { position: relative; height: 26px; margin-top: 4px; border-radius: 13px; background: rgba(12, 16, 24, 0.75); border: 2px solid rgba(255, 255, 255, 0.85); }
.meter .zone { position: absolute; top: 0; bottom: 0; background: rgba(70, 214, 110, 0.8); }
.meter .mark { position: absolute; top: -5px; bottom: -5px; width: 8px; margin-left: -4px; border-radius: 4px; background: #fff; box-shadow: 0 0 6px #000; }
.meter .fill { position: absolute; top: 0; bottom: 0; left: 0; border-radius: 11px; background: #ffd23f; }
.catch { height: 10px; border-radius: 5px; background: rgba(12, 16, 24, 0.75); overflow: hidden; }
.catch span { display: block; height: 100%; background: #46d66e; }
`;

/** A named number on screen. */
export interface StatLook {
  value: string | number;
  /** A bar under it, of this much out of the value. */
  max?: number;
  color?: string;
}

/** A button's label and what pressing it does. */
export interface Button {
  label: string;
  press: () => void;
  /** A keyboard key's `code` that presses it too. */
  key: string | null;
}

/** A dialog's words and choices. */
export interface Dialog {
  title: string;
  text: string;
  choices: ReadonlyMap<string, () => void>;
}

/** How a round ended. */
export type Outcome = 'won' | 'lost';

/** The words of an end screen. */
export interface Ending {
  title: string;
  text: string;
  /** The play-again button's label. */
  button: string;
}

/**
 * The row along the top that the stats, the score, and the scripts' lines share, made as it is
 * first asked for.
 *
 * @returns The row.
 */
export function topBar(): HTMLElement {
  const found = document.querySelector<HTMLElement>('.top');
  if (found !== null) {
    return found;
  }
  const made = element('div', 'top');
  document.body.append(made);
  return made;
}

/**
 * The stack along the bottom that the gauges, the buttons, and the line of controls share, made as
 * it is first asked for.
 *
 * @returns The stack.
 */
export function bottomBar(): HTMLElement {
  const found = document.querySelector<HTMLElement>('.bottom');
  if (found !== null) {
    return found;
  }
  const made = element('div', 'bottom');
  document.body.append(made);
  return made;
}

/** A gauge on screen. */
export interface Gauge {
  owner: string;
  label: string;
  meter: Meter;
  root: HTMLElement;
  mark: HTMLElement;
  done: HTMLElement | null;
}

/**
 * Makes an element.
 *
 * @param tag Its tag.
 * @param className Its class.
 * @param text Its text.
 * @returns The element.
 */
function element(tag: string, className: string, text = ''): HTMLElement {
  const made = document.createElement(tag);
  made.className = className;
  if (text !== '') {
    made.textContent = text;
  }
  return made;
}

/** The screen's pieces. */
export class Screen {
  /** How the round ended, or `null` while it is on. */
  outcome: Outcome | null = null;
  private readonly statRow = element('div', 'stats');
  private readonly buttonRow = element('div', 'buttons');
  private readonly meterRow = element('div', 'meters');
  private readonly stats = new Map<string, { owner: string; look: StatLook; root: HTMLElement }>();
  private readonly buttons = new Map<string, { owner: string; button: Button; root: HTMLElement }>();
  private readonly gauges = new Map<string, Gauge>();
  private open: { owner: string; dialog: Dialog; root: HTMLElement } | null = null;

  /** The end screen up, or `null` while the round is on. */
  ending: Ending | null = null;

  /** Puts the empty rows on the page. */
  constructor() {
    topBar().append(this.statRow);
    bottomBar().append(this.meterRow, this.buttonRow);
  }

  /** Whether a dialog or an end screen holds the game still. */
  get blocked(): boolean {
    return this.open !== null;
  }

  /** The words of the dialog or end screen open, or `''`. */
  get dialogText(): string {
    return this.open === null ? '' : [this.open.dialog.title, this.open.dialog.text].filter((part) => part !== '').join(': ');
  }

  /** The choices of the dialog open. */
  get choices(): string[] {
    return this.open === null ? [] : [...this.open.dialog.choices.keys()];
  }

  /** The labels of the buttons shown. */
  get buttonLabels(): string[] {
    return [...this.buttons.values()].map((entry) => entry.button.label);
  }

  /** The named numbers as lines. */
  get statLines(): string[] {
    return [...this.stats].map(([name, { look }]) => `${name}: ${look.value}${look.max === undefined ? '' : ` / ${look.max}`}`);
  }

  /**
   * Shows, changes, or takes away a named number.
   *
   * @param owner The script it belongs to.
   * @param name Its name, shown before it.
   * @param look Its value and look, or `null` to take it away.
   */
  stat(owner: string, name: string, look: StatLook | null): void {
    const had = this.stats.get(name);
    if (look === null) {
      had?.root.remove();
      this.stats.delete(name);
      return;
    }
    if (had?.look.value === look.value && had.look.max === look.max && had.look.color === look.color) {
      return;
    }
    const root = had?.root ?? element('div', 'stat');
    root.textContent = name;
    root.append(element('b', '', String(look.value)));
    if (look.max !== undefined && look.max > 0) {
      const bar = element('i', '');
      const fill = element('span', '');
      fill.style.width = `${Math.max(0, Math.min(1, Number(look.value) / look.max)) * 100}%`;
      fill.style.background = look.color ?? '#46d66e';
      bar.append(fill);
      root.append(bar);
    } else if (look.color !== undefined) {
      root.style.color = look.color;
    }
    if (had === undefined) {
      this.statRow.append(root);
    }
    this.stats.set(name, { owner, look: { ...look }, root });
  }

  /**
   * Shows, changes, or takes away a button.
   *
   * @param owner The script it belongs to.
   * @param id Its name among the buttons.
   * @param button Its label and press, or `null` to take it away.
   */
  button(owner: string, id: string, button: Button | null): void {
    const had = this.buttons.get(id);
    if (button === null) {
      had?.root.remove();
      this.buttons.delete(id);
      return;
    }
    let root = had?.root;
    if (root === undefined) {
      root = element('button', 'ui-button');
      root.addEventListener('click', () => {
        this.buttons.get(id)?.button.press();
      });
      this.buttonRow.append(root);
    }
    if (root.textContent !== button.label) {
      root.textContent = button.label;
    }
    this.buttons.set(id, { owner, button, root });
  }

  /**
   * Presses a button or a dialog's choice by its label, case aside.
   *
   * @param label The label, or a button's id.
   * @returns Whether there was one.
   */
  press(label: string): boolean {
    const want = label.toLowerCase();
    for (const [choice, run] of this.open?.dialog.choices ?? []) {
      if (choice.toLowerCase() === want) {
        this.close();
        run();
        return true;
      }
    }
    if (this.blocked) {
      return false;
    }
    const found = [...this.buttons].find(([id, entry]) => id.toLowerCase() === want || entry.button.label.toLowerCase() === want);
    found?.[1].button.press();
    return found !== undefined;
  }

  /**
   * Presses whatever a key is bound to.
   *
   * @param code The key's `code`.
   * @returns Whether anything was.
   */
  key(code: string): boolean {
    if (this.open !== null) {
      const first = this.open.dialog.choices.keys().next().value;
      return (code === 'Enter' || code === 'Space') && first !== undefined && this.press(first);
    }
    const found = [...this.buttons.values()].find((entry) => entry.button.key === code);
    found?.button.press();
    return found !== undefined;
  }

  /**
   * Opens a dialog, in place of one already open.
   *
   * @param owner The script it belongs to.
   * @param dialog Its words and choices; choosing closes it and then runs the choice.
   */
  dialog(owner: string, dialog: Dialog): void {
    this.close();
    const root = element('div', 'dialog');
    const panel = element('div', '');
    if (dialog.title !== '') {
      panel.append(element('h2', '', dialog.title));
    }
    if (dialog.text !== '') {
      panel.append(element('p', '', dialog.text));
    }
    const row = element('nav', '');
    for (const [label, run] of dialog.choices) {
      const button = element('button', 'ui-button', label);
      button.addEventListener('click', () => {
        this.close();
        run();
      });
      row.append(button);
    }
    panel.append(row);
    root.append(panel);
    document.body.append(root);
    this.open = { owner, dialog, root };
  }

  /** Closes the dialog. */
  close(): void {
    this.open?.root.remove();
    this.open = null;
  }

  /**
   * Ends the round on a won or lost screen.
   *
   * @param outcome Which.
   * @param words Its title, the words under it, and its button's label.
   * @param again Starts the game over.
   */
  end(outcome: Outcome, words: Ending, again: () => void): void {
    if (this.outcome !== null) {
      return;
    }
    this.outcome = outcome;
    this.ending = words;
    this.dialog('', { title: words.title, text: words.text, choices: new Map([[words.button, again]]) });
  }

  /**
   * Puts a gauge on screen, in place of one of the same name.
   *
   * @param owner The script it belongs to.
   * @param name Its name.
   * @param label The words over it.
   * @param meter The gauge.
   */
  gauge(owner: string, name: string, label: string, meter: Meter): void {
    this.dropGauge(name);
    const root = element('div', '', label);
    const bar = element('div', 'meter');
    const [from, to] = meter.settings.zone;
    const zone = element('div', 'zone');
    zone.style.left = `${from * 100}%`;
    zone.style.width = `${(to - from) * 100}%`;
    const mark = element('div', meter.settings.kind === 'charge' ? 'fill' : 'mark');
    bar.append(...(meter.settings.kind === 'charge' ? [mark, zone] : [zone, mark]));
    if (meter.settings.kind === 'charge') {
      zone.style.opacity = '0.6';
    }
    root.append(bar);
    let done: HTMLElement | null = null;
    if (meter.settings.kind === 'tug') {
      const track = element('div', 'catch');
      done = element('span', '');
      track.append(done);
      root.append(track);
    }
    this.meterRow.append(root);
    this.gauges.set(name, { owner, label, meter, root, mark, done });
    this.paint();
  }

  /**
   * A gauge by name.
   *
   * @param name The name.
   * @returns The gauge, or `null`.
   */
  meterOf(name: string): Meter | null {
    return this.gauges.get(name)?.meter ?? null;
  }

  /** Takes a gauge away. */
  dropGauge(name: string): void {
    this.gauges.get(name)?.root.remove();
    this.gauges.delete(name);
  }

  /** Draws every gauge as it stands. */
  paint(): void {
    for (const { meter, mark, done } of this.gauges.values()) {
      const at = `${meter.value * 100}%`;
      if (meter.settings.kind === 'charge') {
        mark.style.width = at;
      } else {
        mark.style.left = at;
      }
      if (done !== null) {
        done.style.width = `${meter.progress * 100}%`;
      }
    }
  }

  /**
   * Takes away what a script put up.
   *
   * @param owner The script.
   */
  removeOwned(owner: string): void {
    for (const [name, entry] of this.stats) {
      if (entry.owner === owner) {
        this.stat(owner, name, null);
      }
    }
    for (const [id, entry] of this.buttons) {
      if (entry.owner === owner) {
        this.button(owner, id, null);
      }
    }
    for (const [name, entry] of this.gauges) {
      if (entry.owner === owner) {
        this.dropGauge(name);
      }
    }
    if (this.open?.owner === owner) {
      this.close();
    }
  }

  /** Forgets how the last round ended, and takes the end screen down. */
  reset(): void {
    this.outcome = null;
    this.ending = null;
    this.close();
  }
}
