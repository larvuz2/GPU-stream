/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The panel in which the person says what in the music moves what in the picture.
 *
 * Words of the page that may be set (`data-stage-words`) come first, as text to write over. Then it
 * has a row for each knob the page on the stage names, with a meter of where the knob stands.
 * Opened, a row asks three things in plain words: which sound, what of it, and how far it moves
 * the knob, the last as a share of the knob's range to either side of where it rests; and how
 * quickly it rises and falls. Those stand for a mapping (`soundmap/mapper.ts`), which has more to
 * it than the panel shows. {@link readChoice} and {@link withChoice} go between the two and keep
 * what they do not show, so a mapping the agent made is changed in what was touched and no more; one that is moved
 * by something the panel has no words for is shown as it was made, until something else is chosen.
 *
 * Each choice is carried out at once (`Stage.map`) and the picture goes on running. With nothing
 * on the stage, the panel offers the site's own pictures.
 * @module
 */
import type { Knob } from '../../soundmap/link';
import type { Mapping } from '../../soundmap/mapper';
import { ofMarker, type Stage, type StageView } from './stage';

/** What of a sound can be listened to, and what the panel calls it. */
const CHANNELS = [
  ['level', 'Loudness'],
  ['sub', 'Sub bass'],
  ['bass', 'Bass'],
  ['low', 'Low mids'],
  ['mid', 'Mids'],
  ['high', 'Highs'],
  ['air', 'Air'],
  ['bright', 'Brightness'],
  ['flux', 'Movement'],
] as const;
/** What happens in the mix, as it is heard. */
const MIX_EVENTS = [
  ['onset', 'Every attack'],
  ['kick', 'Kick'],
  ['snare', 'Snare'],
  ['hat', 'Hi-hat'],
  ['note', 'Every note'],
] as const;
/** What happens in one sound. */
const SOUND_EVENTS = [
  ['note', 'Every note'],
  ['start', 'Each time it starts'],
  ['onset', 'Every attack'],
] as const;
/** The pulses of the beat, each with how many beats or bars it takes. */
const PULSES = [
  ['beat', 'Every beat'],
  ['beat:2', 'Every two beats'],
  ['bar', 'Every bar'],
] as const;

/** The panel's words for no sound, the mix, and the beat, among the sounds' names. */
const NOTHING = '';
const MIX = ' mix';
const BEAT = ' beat';
const OTHER = ' other';

/** A mapping as the panel shows it. */
export interface Choice {
  /** A sound's name, or one of the panel's own words. */
  sound: string;
  /** What of it. */
  what: string;
  /** How far it moves the knob, as a share of the knob's range, -1 to 1. */
  amount: number;
  /** Seconds to rise and to fall. */
  attack: number;
  release: number;
}

/** How quickly a knob rises and falls where nothing says. */
const ATTACK = 0.02;
const RELEASE = 0.3;
/** How far a knob is moved where nothing says. */
const AMOUNT = 0.6;
/** Where quiet and loud are on a channel whose range was never heard. */
const USUAL: readonly [number, number] = [0.25, 0.85];

/** Whether something happens at moments, rather than being there all along. */
function happens(what: string): boolean {
  return [...MIX_EVENTS, ...SOUND_EVENTS].some(([kind]) => kind === what);
}

/**
 * Reads a mapping as the panel shows it.
 *
 * @param mapping It, or `null` for nothing.
 * @param knob What it moves.
 * @param sounds The sounds there are.
 * @returns What is chosen.
 */
export function readChoice(mapping: Mapping | null, knob: Knob, sounds: readonly string[]): Choice {
  const range = knob.max - knob.min;
  const [least, most] = mapping?.to ?? [0, 1];
  const rest = { amount: mapping === null ? AMOUNT : Math.min(1, Math.max(-1, (most - least) / range)), attack: mapping?.attack ?? 0, release: mapping?.release ?? 0 };
  if (mapping === null) {
    return { sound: NOTHING, what: 'level', amount: AMOUNT, attack: ATTACK, release: RELEASE };
  }
  const { from, every = 1, low = 0, high = 1 } = mapping;
  if (low === 1 && high === 0 && (from === 'beat' || (from === 'bar' && every === 1)) && (every === 1 || every === 2)) {
    return { ...rest, sound: BEAT, what: every === 2 ? 'beat:2' : from };
  }
  const dot = ofMarker(from) ? -1 : from.lastIndexOf('.');
  const sound = dot < 0 ? MIX : from.slice(0, dot);
  const what = from.slice(dot + 1);
  const known = dot < 0 ? [...CHANNELS, ...MIX_EVENTS] : [...CHANNELS, ...SOUND_EVENTS];
  if ((dot < 0 || sounds.includes(sound)) && known.some(([kind]) => kind === what)) {
    return { ...rest, sound, what, release: mapping.release ?? (happens(what) ? 0.25 : 0) };
  }
  return { ...rest, sound: OTHER, what: from };
}

/**
 * Makes the mapping a choice stands for.
 *
 * @param choice What is chosen.
 * @param knob What it moves.
 * @param rest Where the knob rests.
 * @param was The mapping as it was, whose other fields stay while it listens to the same thing.
 * @param range The quiet and the loud of what it listens to, where that was heard.
 * @returns The mapping, or `null` for nothing.
 */
export function withChoice(choice: Choice, knob: Knob, rest: number, was: Mapping | null, range: readonly [number, number] | null): Mapping | null {
  if (choice.sound === NOTHING) {
    return null;
  }
  const from = choice.sound === OTHER || choice.sound === MIX ? choice.what : choice.sound === BEAT ? (choice.what.split(':')[0] ?? 'beat') : `${choice.sound}.${choice.what}`;
  const every = choice.sound === BEAT && choice.what === 'beat:2' ? 2 : undefined;
  const same = was !== null && was.from === from && (choice.sound !== BEAT || was.every === every);
  const start = same ? (was.to?.[0] ?? 0) : rest;
  const end = Math.min(knob.max, Math.max(knob.min, start + choice.amount * (knob.max - knob.min)));
  const to: [number, number] = [start, end];
  if (same) {
    return { ...was, to, ...(choice.sound === BEAT ? {} : { attack: choice.attack, release: choice.release }) };
  }
  if (choice.sound === BEAT) {
    // The beat runs from 0 to 1, so it is turned over: all at the beat, and falling to the next.
    return { from, ...(every === undefined ? {} : { every }), low: 1, high: 0, curve: 'ease-in', to };
  }
  const lag = { attack: choice.attack, release: choice.release };
  if (happens(choice.what)) {
    return { from, ...lag, to };
  }
  const [low, high] = range ?? USUAL;
  return { from, low, high, ...lag, curve: 'smooth', to };
}

/** What a mapping is, in the few words of a closed row. */
function wordsOf(choice: Choice): string {
  const named = (list: readonly (readonly [string, string])[]): string => list.find(([kind]) => kind === choice.what)?.[1] ?? choice.what;
  switch (choice.sound) {
    case NOTHING:
      return 'Still';
    case BEAT:
      return named(PULSES);
    case MIX:
      return named([...CHANNELS, ...MIX_EVENTS]);
    case OTHER:
      return choice.what.replace(/^(?:cue|since):/, 'From ').replace(/^until:/, 'Up to ').replace(/^hit:/, 'At ');
    default:
      return `${choice.sound}, ${named([...CHANNELS, ...SOUND_EVENTS]).toLowerCase()}`;
  }
}

/** A length of time as the panel writes it. */
function timeWords(seconds: number): string {
  return seconds < 1 ? `${Math.round(seconds * 1000)} ms` : `${seconds.toFixed(1)} s`;
}

/** The sliders' seconds: fine where they are short. A slider runs from 0 to 100. */
const LONGEST = { attack: 1, release: 4 } as const;
const toSlider = (seconds: number, most: number): number => Math.round(100 * Math.sqrt(Math.min(1, seconds / most)));
const fromSlider = (value: number, most: number): number => Math.round((value / 100) ** 2 * most * 1000) / 1000;

/** Makes an element with words in it. */
function made<K extends keyof HTMLElementTagNameMap>(tag: K, className: string, words = ''): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = words;
  return element;
}

/** Fills a list to choose from, in groups where they have names. */
function fill(select: HTMLSelectElement, groups: readonly { name: string; items: readonly (readonly [string, string])[] }[], chosen: string): void {
  select.replaceChildren(
    ...groups.flatMap(({ name, items }): HTMLElement[] => {
      const options = items.map(([value, words]) => new Option(words, value, false, value === chosen));
      if (name === '') {
        return options;
      }
      const group = document.createElement('optgroup');
      group.label = name;
      group.append(...options);
      return [group];
    }),
  );
  select.value = chosen;
}

/** One knob's row. */
interface Row {
  knob: Knob;
  details: HTMLDetailsElement;
  words: HTMLElement;
  fill: HTMLElement;
  meter: HTMLElement;
  sound: HTMLSelectElement;
  what: HTMLSelectElement;
  amount: HTMLInputElement;
  attack: HTMLInputElement;
  release: HTMLInputElement;
  refresh(view: StageView): void;
}

/** What the panel has the page do. */
export interface PanelDoing {
  /** Runs what was asked, saying why where it cannot. */
  act(work: () => unknown): void;
  /** Closes the panel. */
  close(): void;
  /** Shows the stage over the whole screen. */
  enlarge(): void;
}

/** The panel. */
export class MappingPanel {
  private readonly rows = new Map<string, Row>();
  private shape = '';
  private readonly root: HTMLElement;
  private readonly stage: Stage;
  private readonly doing: PanelDoing;

  /**
   * @param root The element it is drawn in.
   * @param stage The stage.
   * @param doing What it has the page do.
   */
  constructor(root: HTMLElement, stage: Stage, doing: PanelDoing) {
    this.root = root;
    this.stage = stage;
    this.doing = doing;
  }

  /** Draws the stage as it is; the rows stay while the knobs and the sounds do, so a slider held is not taken away. */
  draw(): void {
    const view = this.stage.view();
    const shape = JSON.stringify(view === null ? null : [view.title, view.driven, view.knobs, view.sounds, view.words]);
    if (shape !== this.shape) {
      this.shape = shape;
      const open = new Set([...this.rows].filter(([, row]) => row.details.open).map(([name]) => name));
      const held = this.root.contains(document.activeElement);
      this.rows.clear();
      this.root.replaceChildren(this.head(view), view === null ? this.offers() : this.knobs(view, open));
      if (held) {
        this.focus();
      }
    }
    if (view !== null) {
      for (const row of this.rows.values()) {
        row.refresh(view);
      }
      this.meters();
    }
  }

  /** Gives the keyboard the first picture to choose or knob to map, else the first button. */
  focus(): void {
    (this.root.querySelector<HTMLElement>('.offers button, summary') ?? this.root.querySelector('button'))?.focus();
  }

  /** Moves the meters, on a frame drawn. */
  meters(): void {
    const view = this.stage.view();
    for (const [name, row] of this.rows) {
      const { min, max, value } = row.knob;
      const share = Math.min(1, Math.max(0, ((view?.meter[name] ?? value) - min) / (max - min)));
      row.fill.style.transform = `scaleX(${share.toFixed(3)})`;
    }
  }

  private head(view: StageView | null): HTMLElement {
    const head = made('div', 'head');
    const title = made('h2', '', view?.title ?? 'A picture that moves with the music');
    title.id = 'mapping-title';
    head.append(title);
    const button = (words: string, hint: string, work: () => void): void => {
      const one = made('button', 'quiet', words);
      one.type = 'button';
      one.title = hint;
      one.addEventListener('click', work);
      head.append(one);
    };
    if (view !== null) {
      button('Full screen', 'Show the picture over the whole screen', () => {
        this.doing.enlarge();
      });
      button('Take off', 'Take the picture off; the music stays', () => {
        this.doing.act(() => {
          this.stage.close();
        });
      });
    }
    button('Close', 'Close this panel', () => {
      this.doing.close();
    });
    return head;
  }

  private offers(): HTMLElement {
    const list = made('ul', 'offers');
    list.append(
      ...this.stage.offered().map((template) => {
        const item = document.createElement('li');
        const button = made('button', '');
        button.type = 'button';
        button.append(made('span', 'name', template.name), made('span', 'line', template.line));
        button.addEventListener('click', () => {
          this.doing.act(() => this.stage.open({ template: template.id }));
        });
        item.append(button);
        return item;
      }),
    );
    return list;
  }

  private knobs(view: StageView, open: ReadonlySet<string>): HTMLElement {
    const entries = Object.entries(view.knobs);
    if (entries.length === 0) {
      return made('p', 'empty', view.driven ? 'This picture has nothing to set.' : 'This page does not follow the music.');
    }
    const list = made('div', 'knobs');
    list.append(
      ...view.words.map(({ id, label, text }) => {
        const wrap = made('label', 'words');
        const field = document.createElement('textarea');
        field.rows = 2;
        field.value = text;
        field.maxLength = 400;
        field.addEventListener('change', () => {
          this.doing.act(() => this.stage.write({ [id]: field.value }));
        });
        wrap.append(made('span', 'title', label), field);
        return wrap;
      }),
      ...entries.map(([name, knob]) => {
        const row = this.row(name, knob, view.sounds);
        row.details.open = open.has(name);
        this.rows.set(name, row);
        return row.details;
      }),
    );
    return list;
  }

  private row(name: string, knob: Knob, sounds: readonly string[]): Row {
    const label = knob.label ?? name;
    const details = made('details', 'knob');
    const summary = document.createElement('summary');
    const words = made('span', 'from');
    const meter = made('span', 'meter');
    const level = made('span', 'fill');
    meter.append(level);
    summary.append(made('span', 'name', label), words, meter);
    const body = made('div', 'set');
    const field = (title: string, control: HTMLElement): HTMLElement => {
      const wrap = document.createElement('label');
      wrap.append(made('span', 'title', title), control);
      body.append(wrap);
      return wrap;
    };
    const sound = document.createElement('select');
    const what = document.createElement('select');
    field('Moved by', sound);
    const whatField = field('What of it', what);
    const slider = (title: string, min: number): { input: HTMLInputElement; told: HTMLElement; wrap: HTMLElement } => {
      const input = document.createElement('input');
      input.type = 'range';
      input.min = String(min);
      input.max = '100';
      const wrap = field(title, input);
      const told = made('output', 'told');
      wrap.append(told);
      return { input, told, wrap };
    };
    const amount = slider('Amount', -100);
    const attack = slider('Rises in', 0);
    const release = slider('Falls in', 0);
    const fit = made('button', 'quiet', 'Fit to what is heard');
    fit.type = 'button';
    fit.title = 'Takes the quiet and the loud of this sound, as played so far, for the two ends';
    body.append(fit);
    details.append(summary, body);

    const now = (): { was: Mapping | null; choice: Choice } => {
      const was = this.stage.view()?.bindings[name] ?? null;
      return { was, choice: readChoice(was, knob, sounds) };
    };
    const put = (choice: Choice, was: Mapping | null): void => {
      const address = choice.sound === MIX ? choice.what : `${choice.sound}.${choice.what}`;
      this.doing.act(() => {
        this.stage.map({ [name]: withChoice(choice, knob, this.stage.restOf(name), was, this.stage.range(address)) });
      });
    };
    sound.addEventListener('change', () => {
      const { was, choice } = now();
      const beat = sound.value === BEAT;
      const kept = [...CHANNELS, ...(sound.value === MIX ? MIX_EVENTS : SOUND_EVENTS)].some(([kind]) => kind === choice.what);
      put({ ...choice, sound: sound.value, what: beat ? 'beat' : kept ? choice.what : 'level', ...(choice.sound === BEAT || choice.sound === OTHER ? { attack: ATTACK, release: RELEASE } : {}) }, was);
    });
    what.addEventListener('change', () => {
      const { was, choice } = now();
      put({ ...choice, what: what.value }, was);
    });
    const turned = (): void => {
      const { was, choice } = now();
      put({ ...choice, amount: Number(amount.input.value) / 100, attack: fromSlider(Number(attack.input.value), LONGEST.attack), release: fromSlider(Number(release.input.value), LONGEST.release) }, was);
    };
    for (const { input } of [amount, attack, release]) {
      input.addEventListener('input', turned);
    }
    fit.addEventListener('click', () => {
      const { was } = now();
      const range = was === null ? null : this.stage.range(was.from);
      if (was !== null && range !== null) {
        this.doing.act(() => {
          this.stage.map({ [name]: { ...was, low: range[0], high: range[1] } });
        });
      }
    });

    const refresh = (view: StageView): void => {
      const mapping = view.bindings[name] ?? null;
      const choice = readChoice(mapping, knob, sounds);
      words.textContent = wordsOf(choice);
      const other = choice.sound === OTHER;
      fill(
        sound,
        [
          { name: '', items: [[NOTHING, 'Nothing'], ...(other ? [[OTHER, `As set: ${wordsOf(choice)}`] as const] : []), [MIX, 'The whole mix'], [BEAT, 'The beat']] },
          ...(sounds.length === 0 ? [] : [{ name: 'One sound', items: sounds.map((one) => [one, one] as const) }]),
        ],
        choice.sound,
      );
      const moved = choice.sound !== NOTHING;
      whatField.hidden = !moved || other;
      fill(
        what,
        choice.sound === BEAT
          ? [{ name: '', items: PULSES }]
          : [
              { name: 'How much', items: CHANNELS },
              { name: 'When', items: choice.sound === MIX ? MIX_EVENTS : SOUND_EVENTS },
            ],
        choice.what,
      );
      for (const [{ input, told, wrap }, value, text, shown] of [
        [amount, Math.round(choice.amount * 100), `${Math.round(choice.amount * 100)}%`, moved],
        [attack, toSlider(choice.attack, LONGEST.attack), timeWords(choice.attack), moved && choice.sound !== BEAT],
        [release, toSlider(choice.release, LONGEST.release), timeWords(choice.release), moved && choice.sound !== BEAT],
      ] as const) {
        wrap.hidden = !shown;
        told.textContent = text;
        input.setAttribute('aria-valuetext', text);
        if (document.activeElement !== input) {
          input.value = String(value);
        }
      }
      fit.hidden = !moved || choice.sound === BEAT || other || happens(choice.what);
    };
    return { knob, details, words, fill: level, meter, sound, what, amount: amount.input, attack: attack.input, release: release.input, refresh };
  }
}
