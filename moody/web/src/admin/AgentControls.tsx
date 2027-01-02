/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The controls the Agent view is built from: a switch, a slider with its number, a dropdown, and the row
 * a tool, a skill, a subagent, or a way opens from.
 *
 * Each shows what it holds against what the deployment ships, and one that was moved offers the way back.
 * @module
 */
import { ChevronDown, ChevronRight, RotateCcw } from 'lucide-react';
import { useId, useState, type ReactNode } from 'react';

/** Props of {@link Toggle}. */
interface ToggleProps {
  /** What it switches, for a screen reader. */
  label: string;
  /** Whether it is on. */
  on: boolean;
  /** Takes what it was switched to. */
  onChange: (on: boolean) => void;
}

/**
 * Renders a switch.
 *
 * @param props The component's props.
 * @returns The switch.
 */
export function Toggle({ label, on, onChange }: ToggleProps) {
  return (
    <button
      type="button"
      role="switch"
      className="admin-toggle"
      aria-checked={on}
      aria-label={label}
      onClick={() => {
        onChange(!on);
      }}
    />
  );
}

/** Props of {@link Slider}. */
interface SliderProps {
  /** What it sets, for a screen reader. */
  label: string;
  /** Its value. */
  value: number;
  /** Its least. */
  least: number;
  /** Its most. */
  most: number;
  /** Its step. */
  step: number;
  /** What it counts, or empty. */
  unit?: string;
  /** Takes a value within its bounds. */
  onChange: (value: number) => void;
}

/**
 * Renders a slider with the number beside it, which can be typed.
 *
 * A typed number is taken once the field is left or Enter is pressed, held to the bounds the control plane keeps,
 * so one may be typed through values that are out of them.
 *
 * @param props The component's props.
 * @returns The slider.
 */
export function Slider({ label, value, least, most, step, unit = '', onChange }: SliderProps) {
  const [typed, setTyped] = useState<string | null>(null);
  /** Takes what was typed, or goes back to the value where it is no number. */
  const take = (): void => {
    const number = typed === null || typed === '' ? Number.NaN : Number(typed);
    if (!Number.isNaN(number)) {
      onChange(Math.min(most, Math.max(least, Number.isInteger(step) ? Math.round(number) : number)));
    }
    setTyped(null);
  };
  return (
    <span className="admin-slider">
      <input
        type="range"
        aria-label={label}
        min={least}
        max={most}
        step={step}
        value={value}
        onChange={(event) => {
          onChange(event.target.valueAsNumber);
        }}
      />
      <input
        type="number"
        className="field admin-form-input"
        aria-label={`${label}, as a number`}
        min={least}
        max={most}
        step={step}
        value={typed ?? value}
        onChange={(event) => {
          setTyped(event.target.value);
        }}
        onBlur={take}
        onKeyDown={(event) => {
          if (event.key === 'Enter') {
            take();
          }
        }}
      />
      {unit !== '' && <span className="admin-sub">{unit}</span>}
    </span>
  );
}

/** Props of {@link Pick}. */
interface PickProps {
  /** What it sets. */
  label: string;
  /** Whether the label is shown beside it, or only read out. */
  shown?: boolean;
  /** The value chosen. */
  value: string;
  /** What it offers. */
  choices: { value: string; label: string }[];
  /** Takes the value chosen. */
  onChange: (value: string) => void;
}

/**
 * Renders a dropdown.
 *
 * @param props The component's props.
 * @returns The dropdown.
 */
export function Pick({ label, shown = false, value, choices, onChange }: PickProps) {
  return (
    <label className="admin-pick">
      <span className={shown ? 'admin-sub' : 'sr-only'}>{label}</span>
      <select
        className="field admin-form-input"
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      >
        {choices.map((choice) => (
          <option key={choice.value} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </label>
  );
}

/**
 * Renders the way back to what the deployment ships, or nothing where it is there already.
 *
 * @param props The component's props.
 * @param props.of What it puts back, for a screen reader.
 * @param props.changed Whether there is anything to put back.
 * @param props.onReset Puts it back.
 * @returns The button.
 */
export function Reset({ of, changed, onReset }: { of: string; changed: boolean; onReset: () => void }) {
  return changed ? (
    <button type="button" className="btn btn-quiet btn-sm" aria-label={`Put ${of} back as shipped`} onClick={onReset}>
      <RotateCcw className="size-3.5" aria-hidden="true" />
      Reset
    </button>
  ) : null;
}

/** Props of {@link Item}. */
interface ItemProps {
  /** Its name. */
  name: string;
  /** What stands beside the name. */
  tags?: ReactNode;
  /** One line on it. */
  line: string;
  /** Whether it is on. */
  on: boolean;
  /** Switches it. */
  onSwitch: (on: boolean) => void;
  /** The control that stands in the row, if it has one. */
  control?: ReactNode;
  /** Whether it is open. */
  open: boolean;
  /** Opens or closes it. */
  onToggle: () => void;
  /** What it shows when open. */
  children: ReactNode;
}

/**
 * Renders one of the agent's tools, skills, subagents, or ways: its row, and its details when open.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function Item({ name, tags, line, on, onSwitch, control, open, onToggle, children }: ItemProps) {
  const details = useId();
  const Chevron = open ? ChevronDown : ChevronRight;
  return (
    <li className="admin-way" data-off={!on}>
      <div className="admin-item-row">
        <Toggle label={`${name} on`} on={on} onChange={onSwitch} />
        <button type="button" className="admin-way-open" aria-expanded={open} aria-controls={details} onClick={onToggle}>
          <Chevron className="size-4 shrink-0 text-muted" aria-hidden="true" />
          <span className="min-w-0">
            <span className="admin-way-name">
              {name}
              {tags}
            </span>
            <span className="admin-way-what admin-item-line">{line}</span>
          </span>
        </button>
        {control}
      </div>
      {open && (
        <div id={details} className="admin-item-detail">
          {children}
        </div>
      )}
    </li>
  );
}

/**
 * Renders a small label beside a name.
 *
 * @param props The component's props.
 * @param props.lit Whether it stands out.
 * @param props.children What it says.
 * @returns The label.
 */
export function Tag({ lit = false, children }: { lit?: boolean; children: ReactNode }) {
  return (
    <span className="admin-tag" data-lit={lit}>
      {children}
    </span>
  );
}

/** Props of {@link Words}. */
interface WordsProps {
  /** What is written. */
  label: string;
  /** What it is for. */
  hint: string;
  /** The text. */
  value: string;
  /** The most characters. */
  most: number;
  /** The rows it is tall. */
  rows?: number;
  /** What stands in it while empty. */
  placeholder?: string;
  /** Takes the text. */
  onChange: (value: string) => void;
}

/**
 * Renders a field of several lines.
 *
 * @param props The component's props.
 * @returns The field.
 */
export function Words({ label, hint, value, most, rows = 3, placeholder, onChange }: WordsProps) {
  return (
    <label className="admin-form-field">
      <span className="admin-form-label">{label}</span>
      <textarea
        className="field admin-words"
        rows={rows}
        maxLength={most}
        value={value}
        placeholder={placeholder}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
      <span className="admin-form-hint">
        {hint} {value.length.toLocaleString('en-US')} of {most.toLocaleString('en-US')} characters.
      </span>
    </label>
  );
}
